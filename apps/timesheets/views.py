"""The timesheet: what you were rostered, what you say you worked, and the month.

**One row builder.** ``_day_row`` is the whole of what a date is worth to this
person, and ``build_month`` (the timesheet) and ``day_rows`` (a few dates, for
whoever needs fewer than a month) are two windows onto the same function. A
manager and an employee looking at one day and seeing different figures is the
single most damaging bug this app could have, and two implementations is how it
happens — so there is one, and the windows differ only in which dates they ask
about and what they add up afterwards.

The month is what somebody opens. ``apps/timesheets/bookings.py`` says why the
hours are entered as a column of comings and goings while the database goes on
storing pairs.
"""

import csv
import datetime as dt
import io

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_POST

from apps.absences.models import (
    Absence, AbsenceKind, BankHoliday, Balance, IN_FORCE, RequestStatus, UNDECIDED,
)
from apps.employees.models import Employee
from apps.employees.permissions import is_manager, manager_required, own_or_manager
from apps.organisation.models import OrgSettings
from apps.roster.models import planned_spans
from apps.audit.access import record_export, record_view
from apps.timesheets import bookings, clocking, limits
from apps.timesheets.balance import hours_balance
from apps.timesheets.fields import SignedMinutesField
from apps.timesheets.forms import DayForm, SegmentFormSet
from apps.timesheets.hours import contracted_minutes
from apps.timesheets.templatetags.hours import hhmm, hhmm_signed
from apps.timesheets.models import (
    DayLock, DayRecord, EntrySource, LimitAcceptance, assert_unlocked,
)
from apps.timesheets.zones import local_today, zone_for


# What every refusal says, in one place. The same sentence whichever door it
# came through, because it is the same fact — and because a lock explained four
# different ways is one nobody trusts.
LOCKED_MESSAGE = _(
    "%(date)s is locked, so it cannot be changed. Ask your manager to unlock "
    "the day."
)


# The twin of LOCKED_MESSAGE, and deliberately a different sentence: a locked
# day is finished and a manager can reopen it, a future one is not yet and
# nobody can do anything but wait.
FUTURE_MESSAGE = _(
    "%(date)s is still to come. You can enter times from that day on. An "
    "absence can be entered in advance."
)


def _refuse_future(request, employee, date, back):
    """``redirect`` to send back, or ``None`` when the date is fine.

    Returns rather than raises so each caller keeps its own idea of where "back"
    is — the day form and the confirm button land on different pages.
    """
    if date > dt.date.today():
        messages.error(request, FUTURE_MESSAGE % {"date": date.strftime("%d.%m.%Y")})
        return redirect(back)
    return None


# --------------------------------------------------------------------------
# One day, and the two windows onto a run of them
# --------------------------------------------------------------------------

# How many bookings a row shows before the rest go behind a count. Named here
# rather than written into the template, because the template's `forloop.counter`
# test and this arithmetic have to agree — two fours in two files is one four
# somebody changes.
BOOKINGS_SHOWN = 4


def _facts_for(employee, first, last):
    """The four queries a run of dates needs, whatever its length.

    Fetched once for the whole range rather than per day, which is what keeps a
    month at the same query count as a week: the rosters, the records with their
    segments, the public holidays and the absences that touch the range.
    """
    # Joined into stretches: somebody in three consecutive slots of the roster
    # grid was asked to work one stretch, and comparing their single honest
    # entry against three would mark every such day "different from the
    # roster". roster.models.planned_spans is the one door.
    shifts = planned_spans(employee, first, last)

    # **One day earlier than the window asks for**, and the extra row is never
    # drawn. §5 ArbZG is a question about the gap *between* two days, so the
    # first of the month cannot be answered without the last of the month
    # before — and fetching it per row would be a query the month does not
    # otherwise need. It costs nothing: the same query, one date wider.
    records = {
        record.date: record
        for record in DayRecord.objects
        .filter(employee=employee, date__gte=first - dt.timedelta(days=1), date__lte=last)
        .prefetch_related("segments")
    }

    holidays = {
        row.date: row.name
        for row in BankHoliday.objects.filter(date__gte=first, date__lte=last)
    }

    absences = list(
        employee.absences
        .filter(start_date__lte=last, end_date__gte=first)
        .exclude(status__in=(RequestStatus.REJECTED, RequestStatus.WITHDRAWN))
        .select_related("special_type", "closure")
    )
    # One query for the month rather than one per row — the fifth, and the only
    # one this added.
    locks = DayLock.dates_between(employee, first, last)

    # **The contract changes that take effect inside the window**, so the month
    # can say on the day it happened that the hours the rows below are measured
    # against are not the hours the rows above were.
    #
    # The *earliest* period is excluded and that is the whole of the rule:
    # everybody has one, it is their contract rather than a change to it, and a
    # note reading "the hours changed" on somebody's first day would be on every
    # timesheet in the house saying nothing. `.first()` on the ascending order
    # is that row; a window that does not contain it gets every period it does
    # contain, because a change is a change whether or not this month is where
    # the employment began.
    periods = list(employee.contract_periods.order_by("valid_from"))
    changes = {
        period.valid_from: period
        for period in periods[1:]
        if first <= period.valid_from <= last
    }
    # What was in force the day before each of them, so the note can say what
    # the hours moved *from*. A change is two figures and one of them is not on
    # the row that announces it.
    previous = {
        period.valid_from: periods[index]
        for index, period in enumerate(periods[1:])
        if first <= period.valid_from <= last
    }
    return shifts, records, holidays, absences, locks, changes, previous


def _day_row(employee, day, facts, settings, rules, today=None):
    """Everything one date is worth to one person.

    **The single place any of this is decided.** The week window and the month
    window both come through here, so a figure cannot read one way on the start
    page and another on the timesheet — which is the bug this app can least
    afford, and two implementations is the only way to get it.

    The row carries the facts a day has:

    * what was **rostered** (the plan, from ``apps.roster``),
    * what was **entered** (the record, or ``None`` for a day nobody has
      answered for — which is not the same as a day of zero hours),
    * whether the two **agree**, which is the line a manager reads first,
    * what else was true of the date: a public holiday, an absence, or a day the
      contract gives no hours,
    * and the figures the month's columns are: what the bookings came to, what
      the break took off, what was corrected by hand, and the saldo.
    """
    shifts, records, holidays, absences, locks, changes, previous = facts
    today = today or dt.date.today()

    record = records.get(day)
    planned = shifts.get(day, [])
    absence = next((a for a in absences if a.start_date <= day <= a.end_date), None)

    # `on=day`, not today. Somebody who dropped their Wednesdays in April still
    # worked them in February, and a month reprinted afterwards has to say so —
    # that is the whole reason the contract is a history.
    contracted = contracted_minutes(employee.hours_on_weekday(day.weekday(), on=day))
    is_working_day = employee.works_on(day)
    due = contracted if is_working_day else 0

    # **A record carrying only a comment is not an answer about hours.**
    #
    # The month lets somebody write a note against any date, so a row can exist
    # with no bookings and no correction on it. Reading that as nought hours
    # worked would print "0:00" where the page has always printed "—", and the
    # two are different statements: one says they worked none of it, the other
    # says nobody has answered yet. The saldo is unaffected either way — the
    # contracted hours are owed regardless — so this changes only what the
    # column claims to know.
    has_hours = bool(record) and bool(
        list(record.segments.all()) or record.correction_minutes
    )
    worked = record.worked_minutes if has_hours else None

    # What an absence hands back. A sick day is paid as though it had been
    # worked (§3 EFZG) and so is a day of leave (§11 BUrlG), so both credit the
    # contracted hours and the week comes out level instead of showing a
    # shortfall the employee does not owe. Time off in lieu credits nothing,
    # deliberately — the shortfall *is* the overtime being spent. A public
    # holiday credits too, for the same reason as leave.
    credited = 0
    if absence is not None and day not in holidays:
        credited = absence.credited_minutes(day, due)
    elif day in holidays and is_working_day:
        credited = due

    # **An absence lowers what is owed; it does not pose as work.** The Actual
    # column is what was worked and nothing else, and a day of leave reduces the
    # Supposed column by what it credits. The saldo comes out exactly as before —
    # worked − (due − credited) is (worked + credited) − due — so the balance,
    # the running column and `hours_balance` do not move. What changes is that
    # the Actual column no longer claims eight hours on a day nobody was there.
    counted = worked or 0
    owed = due - credited

    # Whether this day's status is a question one cell can answer. A closure
    # belongs to everybody at once and a range is not one date; both are
    # read-only here and say so, and both send somebody to the Time off page.
    status_editable = absence is None or bool(
        absence.closure_id is None and absence.start_date == absence.end_date
    )

    # An absence nobody has decided yet. The cell draws it as a dotted edge on
    # the pill rather than as a second pill beside it, and this is what it hangs
    # on to. The sentence is built here rather than in the template because
    # `{% translate … as x %}` does not unset itself between rows of a loop, so
    # the first undecided day would make every day after it look undecided too.
    #
    # **One sentence for every kind now, sickness included.** It used to be two,
    # because a reported sick day counted before anybody had answered and a day
    # off did not; that difference has gone with the rule behind it. The one
    # that is left is a cancellation, which is undecided in the other direction
    # — the day *is* booked, and what is waiting is the asking to remove it.
    # §3 and §5 ArbZG. Flagged and never refused — `apps/timesheets/limits.py`
    # says why at length, and the short version is that an unlawful day still
    # has to be recordable, because the record is the only evidence it happened.
    # The previous date comes out of the same `records` dict, which is fetched
    # one day wider than the window for exactly this.
    #
    # **Judged on the recorded times, never on a correction.** A correction is
    # not a booking (see `DayRecord.correction_minutes`): nobody knows whether
    # the half hour it adds was worked in one stretch, on this day, or at all,
    # so it cannot be what makes a day "more than 8 hours". The bookings after
    # the break are what somebody demonstrably stood through. That cuts both
    # ways: a ten-hour day stays flagged when a correction takes time off it.
    recorded = worked - record.correction_minutes if worked is not None else None
    limit_flags = limits.for_day(
        record, records.get(day - dt.timedelta(days=1)),
        zone_for(employee), recorded,
    )

    status_pending_note = ""
    if absence is not None and absence.status == RequestStatus.REQUESTED:
        status_pending_note = _(
            "Waiting for a decision. Nothing is credited and no days are spent "
            "until it is approved."
        )
    elif absence is not None and absence.status == RequestStatus.CANCELLING:
        status_pending_note = _(
            "Booked, and waiting for a manager to answer a request to cancel it."
        )

    return {
        "date": day,
        "record": record,
        "shifts": planned,
        "planned_minutes": sum(shift.minutes for shift in planned),
        "worked_minutes": worked,
        # What the day is supposed to be worth *after* any absence: the
        # contract less what was credited. `contract_minutes` keeps the
        # contract's own figure for the day, for anything that needs it.
        "contracted_minutes": owed,
        "contract_minutes": due,
        # Hours the day is worth without anybody having worked them, and what
        # the row names as the reason. Kept beside the worked figure rather than
        # folded into it, because "you were ill" and "you worked eight hours"
        # are different sentences and a timesheet that could not tell them apart
        # would be no use in the argument it exists for.
        "credited_minutes": credited,
        "counted_minutes": counted,
        # The three the month prints separately, because a day that adds up is a
        # day somebody can check: the bookings, what came off them, and what was
        # put on by hand.
        "gross_minutes": record.gross_minutes if record else None,
        "break_minutes": record.break_minutes if record else None,
        "correction_minutes": record.correction_minutes if record else 0,
        "correction_reason": record.correction_reason if record else "",
        "note": record.note if record else "",
        "bookings": record.bookings if record else [],
        # How many punches the cell has no room for. Four is what fits without
        # the row growing, and the row must not grow: this is a grid read down a
        # column, and a day that gets taller pushes every figure below it out of
        # the place the eye last found it. The rest are one click away in the
        # pop-up, which is where they can be corrected as well as read.
        "hidden_bookings": max(0, (len(record.bookings) if record else 0) - BOOKINGS_SHOWN),
        # **Actual minus supposed**, so a longer day is a surplus and reads
        # green. The other way round would disagree in sign with `difference`
        # here, with `hours_balance` and with every figure on the start page —
        # one page saying +0:30 while another says -0:30 about the same Tuesday
        # is not a presentation choice, it is a wrong number.
        #
        # Nothing at all in two cases, and they are different questions.
        #
        # A day with no record, no credit and no contracted hours has no saldo
        # because there is nothing to compare: a Sunday nobody worked is not a
        # saldo of nought, and a column of 0:00 down every weekend buries the
        # days that are actually level.
        #
        # **A day in the future has none either.** A contract that says eight
        # hours next Tuesday is not a debt somebody has already failed to pay,
        # and drawing it in red down the rest of the month says exactly that —
        # on the first of the month it made an ordinary employee look 176 hours
        # short. The same clamp `hours_balance` makes, for the same reason.
        "saldo": (
            (counted - owed) if (has_hours or credited or due) and day <= today else None
        ),
        # Only meaningful when both exist *and the day is finished*. A day with a
        # record and no roster is not "different from what was asked" — nothing
        # was asked. And a day still running is not different either; it is not
        # yet anything, and flagging it would put an attention pill on every
        # shift the moment somebody pressed Start.
        "differs_from_roster": bool(
            has_hours and planned and not record.is_running
            and not record.matches_roster(planned)
        ),
        "break_is_override": bool(record and record.break_is_override),
        "break_reason": record.break_reason if record else "",
        # What §3 and §5 make of the day, and how badly. Two keys rather than
        # one because the template needs the severity without looping: it
        # colours a cell, and a `{% for %}` that exists only to find out whether
        # anything in the list is serious is logic in a place no test reaches.
        "limit_flags": limit_flags,
        "limit_level": limits.worst(limit_flags),
        "limit_note": " ".join(str(flag["text"]) for flag in limit_flags),
        # A stretch started and not stopped. The row draws it as running rather
        # than as a day of nought hours, which is what the totals would
        # otherwise make it look like.
        "is_running": bool(record and record.is_running),
        "running_since": record.running_segment.start if record and record.is_running else None,
        "required_break": (
            settings.required_break(*record.shape, rules=rules) if record else None
        ),
        "holiday": holidays.get(day),
        "absence": absence,
        "is_half_day": bool(absence and absence.is_half_day),
        # What the status cell's dropdown opens on, and whether it has one.
        #
        # **A closure is the employer's and a range is not one date.** Withdrawing
        # either from a single cell would be answering a question the cell did
        # not ask: a closure belongs to everybody at once, and taking one date
        # out of a fortnight's holiday is a split, which is four more states and
        # no clearer than editing it where it was booked. Both send somebody to
        # the absences page instead, which is where those live.
        "status_kind": absence.kind if absence else "",
        # Which entry of the dropdown this day is on, written by the same
        # function that writes the entries. See `status_value`.
        "status_value": status_value(
            absence.kind, absence.special_type_id or "", absence.is_half_day,
        ) if absence else "",
        "status_pending_note": status_pending_note,
        "status_editable": status_editable,
        # `status_editable` and the lock together — the pair the cell actually
        # keys off, the same shape `can_edit_hours` is below. The lock is a
        # separate question from "can this one be answered from a cell at all",
        # and a template that had to spell out `editable and not locked` three
        # times would be three chances to spell it differently.
        "can_set_status": status_editable and day not in locks,
        "is_working_day": is_working_day,
        # **Locked: finished, and not to be changed.** Every write path checks
        # it again — this is only what the page draws, and a row that merely
        # *looked* locked would be a lock made of CSS.
        "is_locked": day in locks,
        "is_today": day == today,
        "is_future": day > today,
        # **Whether hours may be entered at all.** Two reasons they may not, and
        # the page draws them the same way because the answer is the same: there
        # is nothing to press. The *status* cell is not covered by this — a day
        # that has not happened is exactly when leave is booked, and only a lock
        # closes that.
        "can_edit_hours": day not in locks and day <= today,
        "is_weekend": day.weekday() >= 5,
        # **The day the contract changed**, and what it changed from.
        #
        # The month is a column of `Soll` figures read downwards, and the one
        # thing that column cannot say for itself is why it steps: a row of 4:00
        # under a run of 8:00 looks exactly like a mistake, and the answer —
        # that these are different contracts — is on a page nobody opening a
        # timesheet has any reason to visit. So the date the new period begins
        # carries the period with it, and the month draws a line of its own
        # above that row saying what moved.
        #
        # Decided here rather than in `build_month` because it is a fact about a
        # *date*, which is what this function is for. The week window gets it
        # for nothing as a result, which is right — the same step is just as
        # unreadable across seven days as across thirty-one.
        "contract_change": changes.get(day),
        "contract_before": previous.get(day),
        # A day worth asking somebody to answer: they were rostered, it is not
        # in the future, and there is no record and no absence.
        "awaiting": bool(
            planned and not record and absence is None and day <= today
        ),
    }


def _rows_for(employee, days, settings=None, rules=None):
    """``_day_row`` over a run of dates, with the queries done once."""
    settings = settings or OrgSettings.current()
    if rules is None and settings.is_stored:
        rules = list(settings.break_rules.all())
    employee.load_contracts()
    facts = _facts_for(employee, days[0], days[-1])
    today = dt.date.today()
    return settings, rules, [
        _day_row(employee, day, facts, settings, rules, today) for day in days
    ]


# --------------------------------------------------------------------------
# The week — the start page and the team overview
# --------------------------------------------------------------------------

def day_rows(employee, first, last, settings=None):
    """One row per date from ``first`` to ``last``, exactly as the month draws them.

    What is left of the old ``build_week`` now that nothing shows a week of anybody's
    hours — the timesheet is the month, the team page is an overview, and the
    roster is the one page in the app that is a week. Kept as a door of its own
    for the callers that want a few days rather than a month: they get the very
    rows ``build_month`` is made of, from the same ``_day_row``, so neither can
    say something different about one Tuesday.
    """
    days = [first + dt.timedelta(days=offset) for offset in range((last - first).days + 1)]
    _settings, _rules, rows = _rows_for(employee, days, settings)
    return rows


# --------------------------------------------------------------------------
# The month — the timesheet itself
# --------------------------------------------------------------------------

def month_start(day):
    """The first of the month ``day`` falls in."""
    return day.replace(day=1)


def month_shift(first, months):
    """``months`` whole months either side of a first-of-the-month.

    Written out rather than reached for in a library, because the arithmetic is
    two lines and a month is the one calendar unit that cannot be added as a
    ``timedelta`` — ``+ 30 days`` lands in February twice a year and in the same
    month once.
    """
    index = (first.year * 12 + first.month - 1) + months
    return dt.date(index // 12, index % 12 + 1, 1)


def month_end(first):
    """The last date of the month beginning at ``first``."""
    return month_shift(first, 1) - dt.timedelta(days=1)


def _month_from(request):
    """``?month=YYYY-MM`` off the query string, or this month.

    ``YYYY-MM-DD`` is accepted too and read as the month it falls in, so a link
    carrying a date — from the roster, or from a message naming a day — lands on
    the right page instead of on today's.
    """
    raw = (request.GET.get("month") or request.POST.get("month") or "").strip()
    for text in (raw, raw + "-01"):
        try:
            return month_start(dt.date.fromisoformat(text))
        except (TypeError, ValueError):
            continue
    return month_start(dt.date.today())


def status_value(kind, special_id="", half=False):
    """The key that names one entry of the status dropdown.

    It is **opaque**, and that is the point: it exists so the template can mark
    the option that is current and so the browser can tell "you changed it" from
    "you arrowed away and back". What gets *posted* comes off the option's data
    attributes, so this encoding is never parsed anywhere and can be any string
    that is unique per entry.

    One function rather than two, because the row's current value and the
    option's value are the same question asked from two places, and the day they
    are spelled differently is the day the dropdown opens on the wrong entry
    with nothing on the page to show it.
    """
    parts = [kind]
    if special_id:
        parts.append(str(special_id))
    if half:
        parts.append("half")
    return ".".join(parts)


def _status_pair(kind, label, special=""):
    """One status, and the half day of it.

    **Adjacent, not in a group of their own.** Twelve entries with every half
    day beside the whole day it halves is a list read in pairs; the same twelve
    split into "whole" and "half" sections is a list somebody has to scroll to
    the bottom of to find that Urlaub is offered twice.
    """
    half_label = _("%(status)s, half day") % {"status": label}
    return [
        {
            "value": status_value(kind, special),
            "label": label,
            "kind": kind, "special": special, "half": "",
        },
        {
            "value": status_value(kind, special, half=True),
            "label": half_label,
            "kind": kind, "special": special, "half": "1",
        },
    ]


def _month_picker(current):
    """What the month picker needs: the twelve cells of the year on screen, and
    where the two year arrows above them point.

    This replaces a pair of functions that built a bounded list of months for a
    ``<select>`` — four years back, one forward, and the month being looked at
    forced in because a select whose selected option is missing renders as the
    first entry instead. **A year and a grid needs none of that.** The bound
    only ever existed because a dropdown four hundred entries long is one nobody
    scrolls, and clamping it was what made the missing-option case possible in
    the first place; a grid shows twelve months and a year arrow reaches any
    other year in one press, so every month is reachable and none has to be
    special-cased.

    The two arrows keep the month and move the year, so they are real links to a
    real month — which is what lets the picker work with no script at all, where
    a control that only redrew a panel could not.
    """
    return {
        "year_months": [dt.date(current.year, index, 1) for index in range(1, 13)],
        "previous_year": dt.date(current.year - 1, current.month, 1),
        "next_year": dt.date(current.year + 1, current.month, 1),
    }


def build_month(employee, first, settings=None):
    """One person's month: a row per date, and the running saldo down the side.

    The running column is the reason ``carried`` exists. It starts from what
    this person carried into the month — their opening balance plus everything
    up to the last day of the previous month — so the figure on the last row of
    the month *is* their balance to date, and the same number ``hours_balance``
    gives for that date. A column that reset to nought every month would be a
    different number from the one on the start page, about the same person, on
    the same day.
    """
    last = month_end(first)
    days = [first + dt.timedelta(days=offset) for offset in range((last - first).days + 1)]
    settings, rules, rows = _rows_for(employee, days, settings)

    # Everything up to the day before this month began. `hours_balance` clamps
    # `until` at today of its own accord, so a month in the future carries in
    # today's balance and adds nothing to it — which is right: next March is not
    # a shortfall anybody has already failed to pay.
    carried = hours_balance(employee, until=first - dt.timedelta(days=1), settings=settings)
    today = dt.date.today()

    running = carried["total"]
    for row in rows:
        if row["saldo"] is not None:
            running += row["saldo"]
            row["running_saldo"] = running
        else:
            row["running_saldo"] = None

    # **Every total is to date, and the whole month's contracted hours are
    # reported separately.**
    #
    # Summing the future's contracted hours into the month's figures is what
    # made an ordinary employee read as 176 hours short on the first of the
    # month. It is also what stops the table adding up: the saldo column would
    # total one number while the last row of the running column reached
    # another, about the same person on the same day, in two cells a centimetre
    # apart.
    #
    # So the footer is the sum of the cells it is under, and the month's own
    # plan — what is still to come — is `contracted_month`, said in its own row
    # rather than folded into a figure that is about what has happened.
    done = [row for row in rows if row["date"] <= today]
    worked_total = sum(row["worked_minutes"] or 0 for row in done)
    credited_total = sum(row["credited_minutes"] for row in done)
    contracted_total = sum(row["contracted_minutes"] for row in done)
    return {
        "employee": employee,
        "month": first,
        "month_end": last,
        "rows": rows,
        **_month_picker(first),
        "previous_month": month_shift(first, -1),
        "next_month": month_shift(first, 1),
        "this_month": month_start(today),
        "today": today,
        # No "carried" here any more. The opening balance is still what the
        # running column starts from — it is `running` above — but the row that
        # announced it at the top of the table has gone: a running total that
        # says where it started is saying twice what its first row already
        # says, and it cost a line of a grid that is read down.
        "opening": carried["opening"],
        "opening_on": carried["opening_on"],
        "worked_total": worked_total,
        "credited_total": credited_total,
        "counted_total": worked_total,
        "contracted_total": contracted_total,
        "correction_total": sum(row["correction_minutes"] for row in done),
        "break_total": sum(row["break_minutes"] or 0 for row in done),
        # What the whole month is contracted for, future days included. The one
        # figure on the page that is about the plan rather than about what has
        # happened, which is why it is named apart from `contracted_total`.
        "contracted_month": sum(row["contracted_minutes"] for row in rows),
        "is_finished": last <= today,
        # How much of the month is closed. Three states rather than two, because
        # "partly" is a real one: a manager unlocks a single day to correct it
        # and the month is neither open nor shut until they lock it again.
        "locked_days": sum(1 for row in rows if row["is_locked"]),
        "is_locked": all(row["is_locked"] for row in rows),
        "has_locks": any(row["is_locked"] for row in rows),
        # So the template's "show the first four" and `hidden_bookings` cannot
        # disagree about how many four is.
        "bookings_shown": BOOKINGS_SHOWN,
        "difference": worked_total - contracted_total,
        "balance_to_date": running,
        "awaiting": sum(1 for row in rows if row["awaiting"]),
        # **How many days the month breaks a working time limit on, counted
        # rather than only marked.** A flag on a row is found by somebody who
        # is already looking at that row; the duty is to *detect*, which means
        # the answer has to be visible from the top of the page without reading
        # thirty-one of them. Two figures and not one, because §3's eight hours
        # and its ten are different statements — one is lawful if it is paid
        # back and the other never is.
        "limit_breaches": sum(1 for row in rows if row["limit_level"] == limits.BREACH),
        "limit_cautions": sum(1 for row in rows if row["limit_level"] == limits.CAUTION),
        "settings": settings,
        "rules": rules,
        # **No `clock` key.** Start and Stop are the topbar's now, supplied by
        # `apps.timesheets.context.clock` on every page — and a `clock` here
        # would *shadow* it, because a view's context wins over a processor's.
        # It did, silently: the bar kept working and the half of it the
        # processor adds simply rendered blank.
    }


@login_required
def home(request):
    """The start page: the month, for anybody who has a timesheet.

    The month is the app's main view, and a start page that put a *week* of the
    same hours beside it was a second reading of one thing that the person then
    had to reconcile with the first. So somebody with a contract goes straight
    to their month. What is left here is for an account with no timesheet — an
    administrator, or a superuser rescuing an installation — which still has
    things to be told: that it has no contract, and, if it may manage, what is
    waiting.
    """
    employee = Employee.for_user(request.user)
    if employee is not None:
        # The query string goes along, so /?month=2026-10 opens October: a
        # bookmark or a shared link means the month it names.
        target = reverse("timesheets:mine")
        query = request.GET.urlencode()
        return redirect(f"{target}?{query}" if query else target)

    context = {"no_contract": True}

    from apps.employees.permissions import is_manager as _is_manager

    if _is_manager(request.user):
        context["waiting_requests"] = (
            Absence.objects.filter(status__in=UNDECIDED)
            .select_related("employee").order_by("start_date")[:5]
        )
        context["unconfirmed_people"] = _people_with_unconfirmed_days()

    return render(request, "timesheets/home.html", context)


def _people_with_unconfirmed_days():
    """Who has entered hours nobody has agreed to, in the last fortnight.

    A fortnight rather than everything, because the useful question is "who
    needs chasing now" — a list that grows without bound is one nobody reads
    twice.
    """
    since = dt.date.today() - dt.timedelta(days=14)
    rows = (
        DayRecord.objects.filter(confirmed_at__isnull=True, date__gte=since)
        .select_related("employee").order_by("employee__first_name", "date")
    )
    grouped = {}
    for record in rows:
        grouped.setdefault(record.employee, []).append(record)
    return sorted(grouped.items(), key=lambda pair: pair[0].full_name)


def _employee_picker(employee):
    """The people a manager can step between, and the two either side of this one.

    The order is ``Employee.Meta.ordering`` — the same order the People page
    lists them in — so "the next one" means the next name somebody would have
    found by scrolling, rather than an order invented here that agrees with no
    other page.

    **Somebody switched off is kept when it is their own page being looked at.**
    A manager opens a leaver's September precisely because they have left, and
    a picker whose list did not contain the person it is naming would either
    show the wrong name or have to say nothing at all — which is the fault the
    month picker's grid replaced a ``<select>`` to escape. They are not added
    to anybody else's list, because stepping *into* a leaver is not what the
    arrows are for.
    """
    people = list(Employee.objects.filter(is_active=True))
    if all(person.pk != employee.pk for person in people):
        people.append(employee)
    where = next(
        (index for index, person in enumerate(people) if person.pk == employee.pk),
        None,
    )
    return {
        "people": people,
        "previous_person": people[where - 1] if where else None,
        "next_person": (
            people[where + 1] if where is not None and where + 1 < len(people) else None
        ),
    }


def _offer_statuses(rows, options, special_options, acts_as_manager):
    """Which entries each row's status dropdown holds — only the ones that work.

    **A list that offers a choice `set_status` will refuse is worse than no
    list.** It used to open on every editable row and answer "not allowed" only
    after somebody had picked something. So each row is given exactly the
    entries that will be accepted, and a row where none would be gets no
    dropdown at all and a `title` saying why:

    * an employee on an **approved** absence may only ask for it to be taken
      off again — "this cell cannot swap one for another" is `set_status`'s own
      rule, and a manager on somebody else's row is not bound by it;
    * one already **waiting to be cancelled** has nothing left to ask;
    * a day that is **not a working day** — a public holiday, a weekend, a day
      the contract gives no hours — has nothing to book off, which is what
      `AbsenceRequestForm` says when it refuses one. An absence already on such
      a day may still be cleared.

    Decided here and not in `_day_row`, because the first rule depends on who
    is looking, and `_day_row` is deliberately the same for everybody.
    """
    for row in rows:
        absence = row["absence"]
        row["status_choices"] = options
        row["status_special_choices"] = special_options
        row["status_clear_label"] = _("No absence")
        row["status_refusal"] = ""
        offer = "all"
        if not row["can_set_status"]:
            offer = "none"
        elif absence is not None and absence.status in IN_FORCE and not acts_as_manager:
            if absence.status == RequestStatus.CANCELLING:
                offer = "none"
                row["status_refusal"] = _(
                    "You have asked for this to be cancelled. It stays booked until a "
                    "manager answers."
                )
            else:
                offer = "clear"
                row["status_clear_label"] = _("Ask for this to be cancelled")
        elif not row["is_working_day"] or row["holiday"]:
            if absence is None:
                offer = "none"
                row["status_refusal"] = (
                    _("%(holiday)s is a public holiday, so there is nothing to book off.")
                    % {"holiday": row["holiday"]}
                    if row["holiday"] else
                    _("You are not due to work on this day, so there is nothing to book off.")
                )
            else:
                offer = "clear"
        if offer == "clear":
            # The entry the day is on now, and nothing else beside "clear it":
            # the select has to open on the current status, or it would be
            # showing somebody a day that is not theirs.
            current = [
                option for option in [*options, *special_options]
                if option["value"] == row["status_value"]
            ]
            row["status_choices"] = current
            row["status_special_choices"] = []
        row["status_offer"] = offer


def _month_context(request, employee):
    """The month page's context. One function, two doors, for the usual reason."""
    from apps.organisation.models import SpecialLeaveType

    settings = OrgSettings.current()
    rules = list(settings.break_rules.all()) if settings.is_stored else None
    context = build_month(employee, _month_from(request), settings)
    # The four a status cell may set. A closure is the employer's to declare and
    # is deliberately absent — offering it here would let somebody record "the
    # workplace was shut" for one person on one day, which is not a thing that
    # can be true.
    # The three that need nothing else said about them. **Special leave is not
    # among them**: it cannot be saved without naming which entitlement it comes
    # out of, so offering it as one option would be offering the one choice the
    # form always refuses. Each granted type is its own option in the cell's
    # dropdown instead, grouped under the same word — which is what let the
    # "which special leave?" box, and the dialog holding it, go.
    kinds = [
        (AbsenceKind.HOLIDAY, AbsenceKind.HOLIDAY.label),
        (AbsenceKind.SICK, AbsenceKind.SICK.label),
        (AbsenceKind.OVERTIME, AbsenceKind.OVERTIME.label),
    ]
    # Only the types this person has been granted — the same restriction
    # `AbsenceRequestForm` makes, for the same reason: a type nobody granted is
    # not theirs, and offering it produces a request a manager has to decline
    # and then explain.
    special_types = SpecialLeaveType.objects.filter(
        grants__employee=employee, is_active=True,
    )
    context["status_options"] = [
        option
        for kind, label in kinds
        for option in _status_pair(kind, label)
    ]
    context["status_special_options"] = [
        option
        for leave_type in special_types
        for option in _status_pair(
            AbsenceKind.SPECIAL, leave_type.name, special=leave_type.pk,
        )
    ]
    context["is_own"] = (
        employee.user_id is not None and employee.user_id == request.user.id
    )
    _offer_statuses(
        context["rows"], context["status_options"], context["status_special_options"],
        acts_as_manager=is_manager(request.user) and not context["is_own"],
    )
    # Who else a manager could be looking at, and who is either side of this
    # person in the list. Only on somebody else's page: on your own there is
    # nowhere to step to, and offering the control would be offering eleven
    # timesheets to somebody entitled to one.
    if not context["is_own"] and is_manager(request.user):
        context.update(_employee_picker(employee))
    # The break table as plain data, so the pop-up can say what the break will
    # be while somebody is still typing the bookings rather than only after the
    # save. The browser gets the *rules* and applies the same formula — the only
    # version that stays right as the times change. `hours.js` carries the four
    # lines and a test holds the two implementations to the same answers.
    context["break_rules_json"] = _break_rules_json(settings, rules)
    # Presentation only, from figures `_day_row` already decided. The Times
    # cell shows a day as In/Out pairs; two of them fit, the rest are counted.
    for row in context["rows"]:
        row["pairs"] = _pairs(row["bookings"])
        row["hidden_pairs"] = max(0, len(row["pairs"]) - PAIRS_SHOWN)
    context["pairs_shown"] = f":{PAIRS_SHOWN}"
    # The days the working time law flags, listed above the table with their
    # sentences so they are read without scanning thirty-one rows.
    # Less the ones this reader has accepted, while the day still says exactly
    # what was accepted; the map goes to the script so a repaint after a save
    # leaves out the same ones.
    first = context["rows"][0]["date"] if context["rows"] else None
    accepted = _accepted_limits(request, employee, first)
    context["limit_rows"] = [
        row for row in context["rows"]
        if row["limit_level"] and accepted.get(row["date"].isoformat()) != row["limit_note"]
    ]
    context["accepted_limits"] = accepted
    # Whether "days without times" means anything here: a month entirely in
    # the future or entirely locked has nothing to answer.
    context["can_enter"] = any(row["can_edit_hours"] for row in context["rows"])
    return context


# Two pairs fit the Times cell without the row growing: BOOKINGS_SHOWN punches.
PAIRS_SHOWN = BOOKINGS_SHOWN // 2


def _pairs(bookings):
    """``[{"kind": "in", "time": …}, …]`` → ``[{"start": "08:00", "end": "12:30"|None}]``.

    The display half of what ``apps.timesheets.bookings`` does for saving. A
    stored day always alternates, so this never has to refuse anything: an
    "in" opens a pair and the next "out" closes it, and a trailing "in" is the
    shift still running.
    """
    pairs = []
    for booking in bookings:
        text = booking["time"].strftime("%H:%M")
        if booking["kind"] == "in":
            pairs.append({"start": text, "end": None})
        elif pairs and pairs[-1]["end"] is None:
            pairs[-1]["end"] = text
    return pairs


@login_required
def mine(request):
    employee = Employee.for_user(request.user)
    if employee is None:
        return render(request, "absences/no_contract.html")
    return render(request, "timesheets/month.html", _month_context(request, employee))


@manager_required
def employee_month(request, pk):
    """Somebody else's month.

    ``@manager_required`` rather than ``own_or_manager`` — the route is the
    manager's prefix — which means the read is recorded here rather than by the
    door. `apps/audit/access.py` says why the log exists at all; the short
    version is that "the manager looked at my hours" is the one piece of
    processing this app does that the people recorded in it could not otherwise
    see.
    """
    employee = get_object_or_404(Employee, pk=pk)
    record_view(request, employee=employee)
    return render(request, "timesheets/month.html", _month_context(request, employee))


@manager_required
def team(request):
    """Everybody, as two figures each: what is left of their leave, and where
    their hours stand.

    **An overview, and deliberately not a week.** This page used to be a grid of
    seven day-cells per person — a small copy of the timesheet, for eleven
    people at once — and it was answering a question it was in the wrong shape
    to answer. A cell that says whether last Wednesday was confirmed is a
    question about *one person's* month, and the page for that already exists
    and is better at it: it has thirty-one rows, the bookings, the break and the
    saldo, and it is one click away from every name here. What was left was a
    grid too small to read the detail out of and too detailed to read the
    summary out of, and a manager opening it on a Monday morning got neither.

    So the two questions that are genuinely about *everybody at once* are what
    is on it: how many days off has each person got left, and how do their hours
    stand. Both are figures nobody can arrive at by looking at a week — leave is
    a year and the balance is everything since they started — which is exactly
    why they belong on a page about the team rather than on a page about a
    month.

    ``Balance`` and ``hours_balance`` are the same two the employee sees on
    their own pages. One implementation, deliberately: a figure that reads
    differently depending on who is looking at it is the single most damaging
    bug this app could have.
    """
    settings = OrgSettings.current()
    year = dt.date.today().year
    # Everybody at once, so there is no single person to name — the note says
    # which page it was. An entry per employee would be eleven rows for one
    # glance at a list, which is the read log burying itself.
    record_view(request, note=f"team {year}")

    people = list(
        Employee.objects.filter(is_active=True).prefetch_related("contract_periods")
    )
    this_month = month_start(dt.date.today())
    rows = []
    for employee in people:
        balance = Balance(employee, year, settings=settings)
        rows.append({
            "employee": employee,
            "balance": balance,
            # The hours balance to date — the same number the last row of that
            # person's running column reaches, because it is the same function.
            "running": hours_balance(employee, settings=settings),
            # What is still waiting on the manager, per person rather than as a
            # total: "three requests" at the top of a page is a number nobody
            # can act on until they know whose.
            "waiting": employee.absences.filter(status__in=UNDECIDED).count(),
            # Rostered days of this month, up to today, with no answer yet: the
            # same count the month-end page and the person's own month show,
            # because it is the same `_day_row` underneath.
            "awaiting": _month_summary(employee, this_month, settings)["awaiting"],
        })

    # **Last month, if it is not closed yet.** The one periodic act this page can
    # remind a manager of: a month nobody has locked is a month whose figures
    # can still move. Counted the way the month-end page counts it, a day at a
    # time, so "not locked" here and "open" there are the same answer.
    last_month = month_shift(this_month, -1)
    last_days = (month_end(last_month) - last_month).days + 1
    locked = {}
    for employee_id in DayLock.objects.filter(
        employee__in=people, date__gte=last_month, date__lte=month_end(last_month),
    ).values_list("employee_id", flat=True):
        locked[employee_id] = locked.get(employee_id, 0) + 1

    return render(request, "timesheets/team.html", {
        "year": year,
        "rows": rows,
        "settings": settings,
        "waiting_total": sum(row["waiting"] for row in rows),
        "awaiting_people": sum(1 for row in rows if row["awaiting"]),
        "last_month": last_month,
        "last_month_open": sum(
            1 for person in people if locked.get(person.pk, 0) < last_days
        ),
    })


# --------------------------------------------------------------------------
# Start and Stop
# --------------------------------------------------------------------------

@login_required
@require_POST
def clock(request, pk):
    """One button, doing whichever of the two things makes sense.

    A single route rather than a start route and a stop route, because the page
    only ever offers one of them and a second URL would be a second thing that
    could get out of step with the state. Which one it is is decided *here*,
    from the database, and not from what the form said — a page left open in
    another tab must not be able to start a second shift by being the older of
    the two.

    ``apps/timesheets/clocking.py`` holds the rules; this is the door.
    """
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404

    # Back to the page the button was pressed on. It is in the topbar now, so
    # that is any page in the app — landing everybody on the timesheet would
    # throw away whatever they were doing when they remembered to clock in.
    back = _safe_next(request) or _month_url(request, employee, local_today(zone_for(employee)))

    try:
        # A locked day cannot be clocked into either. Rare — it means somebody
        # closed the month that is still running — but Start writes a record
        # like anything else, and a lock with an exception nobody documented is
        # not a lock.
        assert_unlocked(employee, local_today(zone_for(employee)))
        if request.POST.get("discard") and clocking.open_stretch(employee) is not None:
            segment = clocking.discard(employee, by=request.user)
            messages.success(request, _("The clock in at %(time)s was deleted.") % {
                "time": segment.start.strftime("%H:%M"),
            })
        elif clocking.open_stretch(employee) is None:
            segment = clocking.start(employee, by=request.user)
            messages.success(request, _("Started at %(time)s.") % {
                "time": segment.start.strftime("%H:%M"),
            })
        else:
            segment = clocking.stop(employee, by=request.user)
            messages.success(request, _(
                "Stopped at %(time)s. %(hours)s recorded for %(date)s so far."
            ) % {
                "time": segment.end.strftime("%H:%M"),
                "hours": _hours_label(segment.day.worked_minutes, request.user),
                "date": segment.day.date.strftime("%d.%m.%Y"),
            })
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect(back)

    return redirect(back)


def _safe_next(request):
    """``?next``/``next=`` if it is a URL on this site, else ``None``.

    A redirect target taken on trust is an open redirect, and this one arrives
    on a POST from a form that anybody can put on their own page — a "clock in"
    button on somebody else's site would otherwise be able to bounce a signed-in
    employee anywhere at all, from a URL that starts with the name of the app
    they trust.
    """
    from django.utils.http import url_has_allowed_host_and_scheme

    target = request.POST.get("next") or request.GET.get("next")
    if not target:
        return None
    if url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return target
    return None

# --------------------------------------------------------------------------
# One day
# --------------------------------------------------------------------------

@login_required
def day(request, pk, date):
    """Enter or correct one day's hours.

    ``pk`` is the employee and the route is the same one a manager uses, gated
    by ``own_or_manager``: your own day always, somebody else's only as a
    manager. One view rather than two, for the same reason the week is one
    function.
    """
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404

    try:
        the_date = dt.date.fromisoformat(date)
    except ValueError as error:
        raise Http404 from error

    settings = OrgSettings.current()
    rules = list(settings.break_rules.all()) if settings.is_stored else None
    record = DayRecord.objects.filter(employee=employee, date=the_date).first()
    shifts = planned_spans(employee, the_date, the_date).get(the_date, [])
    locked = DayLock.is_locked(employee, the_date)

    if request.method == "POST":
        if locked:
            messages.error(request, LOCKED_MESSAGE % {
                "date": the_date.strftime("%d.%m.%Y"),
            })
            return redirect(_month_url(request, employee, the_date))
        refused = _refuse_future(
            request, employee, the_date, _month_url(request, employee, the_date),
        )
        if refused:
            return refused
        instance = record or DayRecord(employee=employee, date=the_date)
        form = DayForm(request.POST, instance=instance)
        # Bound to the instance whether or not it has been saved: an inline
        # formset on a pk-less parent simply has an empty queryset, which is
        # exactly right for a day being entered for the first time.
        formset = SegmentFormSet(request.POST, instance=instance)

        # **Both validated before anything is written.** The version that saved
        # the record first and then validated the segments left an empty
        # DayRecord behind every time a day was rejected — and an empty record
        # is not nothing: the week view renders it as a day somebody entered and
        # worked nought hours, which is a confident wrong answer rather than an
        # error.
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                # The order inside here is what the whole view turns on: save
                # the record, save the segments, *then* let the form work the
                # break out — it is computed from the segments, and computing it
                # first gives every new day a break of nought.
                draft = form.save(commit=False)
                draft.employee = employee
                draft.date = the_date
                draft.source = EntrySource.MANUAL
                draft.save()

                formset.instance = draft
                formset.save()

                draft.refresh_from_db()
                form.instance = draft
                form.save(settings=settings, rules=rules)

                # The hours have just changed, so an earlier agreement to them
                # is no longer an agreement to anything somebody has seen.
                draft.unconfirm()

            messages.success(request, _("The day was saved."))
            return redirect(_month_url(request, employee, the_date))
    else:
        form = DayForm(instance=record)
        formset = SegmentFormSet(instance=record)

    return render(request, "timesheets/day.html", {
        "employee": employee,
        "date": the_date,
        "record": record,
        "shifts": shifts,
        "planned_minutes": sum(shift.minutes for shift in shifts),
        "form": form,
        "formset": formset,
        "is_own": employee.user_id == request.user.id,
        "contracted_minutes": contracted_minutes(
            employee.hours_on_weekday(the_date.weekday(), on=the_date)
        ),
        "settings": settings,
        "locked": locked,
        "today": dt.date.today(),
        # The break table, so the page can answer while somebody is typing
        # rather than only on save. The browser gets the *rules*, not a computed
        # answer, and applies the same formula — which is the only version that
        # stays right as the times change. `hours.js` carries the four lines and
        # a test holds the two implementations to the same answers.
        "break_rules_json": _break_rules_json(settings, rules),
    })


def _break_rules_json(settings, rules):
    """The break tiers as plain data for the page.

    Falls back to the defaults when the table is empty, exactly as
    ``OrgSettings.required_break`` does — otherwise a fresh installation would
    show "0 min" in the browser while the server saved 30, and the disagreement
    would look like the save having gone wrong.
    """
    from apps.organisation.models import DEFAULT_BREAK_RULES

    if rules:
        return [{"over": rule.over_minutes, "break": rule.break_minutes} for rule in rules]
    return [{"over": over, "break": length} for over, length in DEFAULT_BREAK_RULES]


def _month_url(request, employee, date):
    """Back to whichever timesheet the day was reached from.

    Decided by whose day it is rather than by a ``?next=``, so a manager editing
    somebody's Tuesday lands back on that person's month and an employee lands
    on their own. Sending everybody to ``mine`` would drop a manager onto a page
    that does not contain the change they just made.
    """
    month = month_start(date).strftime("%Y-%m")
    if employee.user_id is not None and employee.user_id == request.user.id:
        return f"{reverse('timesheets:mine')}?month={month}"
    return f"{reverse('timesheets:employee', args=[employee.pk])}?month={month}"


@login_required
@require_POST
def confirm_day(request, pk, date):
    """"Yes, I worked what I was rostered" — the one-tap path.

    Copies the shifts into a record and marks it agreed. This is the gesture the
    whole app is arranged around: on a normal day nothing needs typing, and the
    manual form exists for the days that are not normal.
    """
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404
    try:
        the_date = dt.date.fromisoformat(date)
    except ValueError as error:
        raise Http404 from error

    # **The timesheet's Bestätigen posts here with fetch** and repaints from the
    # month it gets back, exactly as a save does (save_day). The same checks in
    # the same order; only the answer's shape differs. A plain form post still
    # gets a message and a redirect.
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return _confirm_day_json(request, employee, the_date)

    if DayLock.is_locked(employee, the_date):
        messages.error(request, LOCKED_MESSAGE % {
            "date": the_date.strftime("%d.%m.%Y"),
        })
        return redirect(_month_url(request, employee, the_date))
    refused = _refuse_future(
        request, employee, the_date, _month_url(request, employee, the_date),
    )
    if refused:
        return refused

    settings = OrgSettings.current()
    rules = list(settings.break_rules.all()) if settings.is_stored else None
    shifts = planned_spans(employee, the_date, the_date).get(the_date, [])

    if not shifts:
        messages.error(request, _(
            "There is nothing rostered on that day, so there is nothing to confirm. "
            "Enter the hours instead."
        ))
        return redirect(_month_url(request, employee, the_date))

    record = DayRecord.from_shifts(
        employee, the_date, shifts, by=request.user, settings=settings, rules=rules,
    )
    messages.success(request, _("%(date)s was confirmed: %(hours)s worked.") % {
        "date": the_date.strftime("%d.%m.%Y"),
        "hours": _hours_label(record.worked_minutes, request.user),
    })
    return redirect(_month_url(request, employee, the_date))


def _accepted_limits(request, employee, first):
    """``{"YYYY-MM-DD": sentence}`` this reader has accepted in the month."""
    if first is None:
        return {}
    first = month_start(first)
    last = (first + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    return {
        day.isoformat(): note
        for day, note in LimitAcceptance.for_reader(employee, request.user, first, last).items()
    }


@login_required
@require_POST
def accept_limits(request, pk):
    """Accept the working time warnings on the dates posted, for this reader.

    The sentence stored is the one the server says for that day now, never
    one the browser sent, so what was accepted is what the page showed. A date
    with no warning is skipped. Nothing about the day changes: the mark stays
    on its row and no figure reads this. Answers with what this reader has
    accepted in the month, for the list above the table.
    """
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404
    try:
        dates = sorted({dt.date.fromisoformat(raw) for raw in request.POST.getlist("date")})
    except ValueError:
        return JsonResponse({"ok": False}, status=400)
    if not dates:
        return JsonResponse({"ok": False}, status=400)
    settings = OrgSettings.current()
    months = {}
    for day in dates:
        first = month_start(day)
        if first not in months:
            months[first] = {
                row["date"]: row for row in build_month(employee, first, settings)["rows"]
            }
        row = months[first].get(day)
        if row and row["limit_level"]:
            LimitAcceptance.objects.update_or_create(
                employee=employee, date=day, accepted_by=request.user,
                defaults={"note": row["limit_note"]},
            )
    return JsonResponse({
        "ok": True,
        "accepted_limits": _accepted_limits(request, employee, dates[0]),
    })


def _clock_html(request, back):
    """The topbar clock as it stands after this save.

    The day editor can delete a running stretch, or leave an In with no Out,
    and the bar was drawn when the page loaded; without this it kept ticking
    a shift that no longer existed. Rendered for whoever is signed in, from
    the same context processor as every page, so it cannot disagree with them.
    ``back`` is where a press returns to: the path of *this* request is the
    save route, which answers only to a POST.
    """
    from django.template.loader import render_to_string

    return render_to_string("_clock.html", {"clock_next": back}, request=request)


def _confirm_day_json(request, employee, the_date):
    """Confirm one day as rostered and answer with the month, for the page.

    ``DayRecord.from_shifts`` is the one door: it copies the roster in, sets the
    source to "confirmed as rostered", works out the break and records when and
    by whom it was confirmed. Refused, with the reason as text, on a locked day,
    a day still to come, a day with times already on it (Bestätigen is only
    offered on an empty day, and replacing somebody's own times with the roster
    is not what the button says), and a day with nothing rostered.
    """
    refuse = lambda text: JsonResponse({"ok": False, "error": text}, status=400)  # noqa: E731
    if DayLock.is_locked(employee, the_date):
        return refuse(LOCKED_MESSAGE % {"date": the_date.strftime("%d.%m.%Y")})
    if the_date > dt.date.today():
        return refuse(FUTURE_MESSAGE % {"date": the_date.strftime("%d.%m.%Y")})
    existing = DayRecord.objects.filter(employee=employee, date=the_date).first()
    if existing is not None and existing.segments.exists():
        return refuse(_(
            "%(date)s already has times. Open the day to change them."
        ) % {"date": the_date.strftime("%d.%m.%Y")})
    shifts = planned_spans(employee, the_date, the_date).get(the_date, [])
    if not shifts:
        return refuse(_(
            "There is nothing rostered on %(date)s. Enter the times instead."
        ) % {"date": the_date.strftime("%d.%m.%Y")})
    settings = OrgSettings.current()
    rules = list(settings.break_rules.all()) if settings.is_stored else None
    DayRecord.from_shifts(
        employee, the_date, shifts, by=request.user, settings=settings, rules=rules,
    )
    return JsonResponse({
        "ok": True,
        "month": _month_payload(employee, month_start(the_date), settings),
        "clock": _clock_html(request, _month_url(request, employee, the_date)),
        "accepted_limits": _accepted_limits(request, employee, month_start(the_date)),
    })


# --------------------------------------------------------------------------
# Saving the month
# --------------------------------------------------------------------------

class _DayRejected(Exception):
    """One date the month cannot be saved with. Carries the date and the reason.

    An exception rather than a collected list, because the save is atomic and
    has to stop: half a month written and half refused is a page whose figures
    are neither what was there before nor what somebody asked for, and no
    message can make that legible afterwards.
    """

    def __init__(self, date, message):
        super().__init__(message)
        self.date = date
        self.message = message


def _wanted_correction(request, raw):
    """``(minutes, reason)`` for one date, off the POST. Raises ``_DayRejected``.

    A correction with nothing saying why is refused here as well as in
    ``DayRecord.clean``, because this is where the message can name the date —
    "on 14.09." rather than "on one of the days below".
    """
    field = SignedMinutesField()
    raw_value = (request.POST.get(f"correction-{raw}") or "").strip()
    reason = (request.POST.get(f"why-{raw}") or "").strip()[:200]
    if not raw_value:
        return 0, ""
    try:
        minutes = field.clean(raw_value) or 0
    except ValidationError as error:
        raise _DayRejected(raw, error.messages[0]) from error
    if minutes and not reason:
        raise _DayRejected(raw, _(
            "There is a correction with nothing saying why. A correction nobody can "
            "account for is the one entry on a timesheet that cannot be defended."
        ))
    return minutes, (reason if minutes else "")


def _wanted_break(request, raw):
    """``None`` to leave the break alone, ``""`` to give it back to the rules, or
    ``(minutes, reason)`` for a break typed over them. Raises ``_DayRejected``.

    **Absent is not empty.** The pop-ups for the bookings, the correction and
    the comment post the whole day but never touch the break, and reading their
    silence as "clear the override" would quietly undo somebody's typed break
    every time they wrote a comment.

    Bare digits are minutes, the way the break box has always read them — the
    label says break and nobody means forty-five hours by 45.
    """
    from apps.timesheets.fields import BreakMinutesField

    name = f"break-{raw}"
    if name not in request.POST:
        return None
    raw_value = (request.POST.get(name) or "").strip()
    if not raw_value:
        return ""
    reason = (request.POST.get(f"break-why-{raw}") or "").strip()[:200]
    try:
        minutes = BreakMinutesField().clean(raw_value)
    except ValidationError as error:
        raise _DayRejected(raw, error.messages[0]) from error
    if minutes is None or minutes < 0:
        raise _DayRejected(raw, _("That is not a length this app can read. Try 45 or 0:45."))
    if not reason:
        raise _DayRejected(raw, _(
            "Say why the break was entered by hand. A break typed over the rules "
            "with nothing beside it is a figure nobody can account for afterwards."
        ))
    return minutes, reason


def _apply_day(request, employee, date, raw, record, settings, rules, tz):
    """Write one date, or leave it exactly as it was. Returns what happened.

    ``"kept"`` when nothing about the row differs from what is stored — which is
    most of a month, most of the time, and is why a Save on a page of thirty-one
    rows is a handful of writes rather than thirty-one.

    ``"removed"`` when the row has been emptied: no bookings, no correction and
    no comment. That is the only way to take a day off a timesheet, and it has
    to exist — a record of nought hours and no record at all are different
    statements, and the app has always drawn them differently.
    """
    times = request.POST.getlist(f"time-{raw}")
    kinds = request.POST.getlist(f"kind-{raw}")
    note = (request.POST.get(f"note-{raw}") or "").strip()[:200]
    correction, why = _wanted_correction(request, raw)
    wanted_break = _wanted_break(request, raw)

    try:
        pairs = bookings.clean(date, list(zip(kinds, times)), tz)
    except ValidationError as error:
        raise _DayRejected(raw, error.messages[0]) from error

    stored = (
        [(s.start, s.end) for s in record.segments.all()] if record else []
    )
    hours_changed = pairs != stored or (record.correction_minutes if record else 0) != correction
    note_changed = (record.note if record else "") != note
    why_changed = (record.correction_reason if record else "") != why

    break_changed = False
    if wanted_break is not None:
        if wanted_break and not pairs:
            raise _DayRejected(raw, _(
                "There are no bookings on this day, so there is no break to take off them."
            ))
        if wanted_break == "":
            break_changed = bool(record and record.break_is_override)
        else:
            break_changed = (
                record is None or not record.break_is_override
                or record.break_minutes != wanted_break[0]
                or record.break_reason != wanted_break[1]
            )
        hours_changed = hours_changed or break_changed

    if not (hours_changed or note_changed or why_changed):
        return "kept"

    if not pairs and not correction and not note:
        if record is None:
            return "kept"
        record.delete()
        return "removed"

    if record is None:
        record = DayRecord(employee=employee, date=date)
        record.save()

    if pairs != stored:
        record.set_bookings(pairs)
        # By hand, whatever it was before. A day whose times were copied from
        # the roster and then edited is no longer "confirmed as rostered", and
        # leaving the source saying so would make the timesheet claim an
        # agreement that is not what is on the row.
        record.source = EntrySource.MANUAL
        record.apply_break_rules(settings=settings, rules=rules)

    if break_changed:
        if wanted_break == "":
            # Back to the rules — and worked out again at once, so the cell does
            # not go on showing the typed figure without its amber.
            record.break_is_override = False
            record.break_reason = ""
            record.apply_break_rules(settings=settings, rules=rules)
        else:
            record.break_is_override = True
            record.break_minutes, record.break_reason = wanted_break

    record.correction_minutes = correction
    record.correction_reason = why
    record.note = note
    record.save()

    if hours_changed:
        # The figures have changed underneath any earlier agreement to them, so
        # the agreement is no longer an agreement to anything somebody has seen.
        # A comment is not hours and deliberately does not do this.
        record.unconfirm()
    return "saved"


def _month_payload(employee, first, settings=None):
    """The month as plain data, for a page that has just changed one day of it.

    Everything the browser needs to repaint and **nothing it has to work out**.
    An edit to the third of the month moves the running total on every row below
    it and all six figures in the footer; a reply carrying only the edited row
    would leave the rest of the column stale, and the alternative — repeating the
    prefix sum, the break rules and the credited-hours branches in JavaScript —
    is exactly the duplication ``build_month`` exists to avoid.

    Every duration arrives **already written**, in the page's own ``hh:mm``.
    Handing over minutes and letting the browser format them is one more place
    for the two to disagree about a rounding, and the figures on this page are
    ones somebody is paid against.

    It costs what rendering the month cost: the same four queries.
    """
    month = build_month(employee, first, settings)
    for row in month["rows"]:
        row["pairs"] = _pairs(row["bookings"])
        row["hidden_pairs"] = max(0, len(row["pairs"]) - PAIRS_SHOWN)
    return {
        "rows": [
            {
                "date": row["date"].isoformat(),
                # **The cells the save changed, rendered by the partials the page
                # itself is drawn with** (templates/timesheets/_*_cell.html). The
                # browser puts them in place as they are. A second copy of this
                # markup in JavaScript would be a second answer to "what does a
                # day with a typed break look like", and the day the two
                # disagreed the page would look different after a save than
                # after a reload. Escaped by the template like any page.
                "cells": _row_cells(row),
                "bookings": [
                    {"kind": booking["kind"], "time": booking["time"].strftime("%H:%M")}
                    for booking in row["bookings"]
                ],
                # None where the cell should read "—": a date with no record at
                # all has no break, which is a different statement from a break
                # of nought.
                "break_display": hhmm(row["break_minutes"]) if row["record"] else None,
                "break_is_override": row["break_is_override"],
                "break_minutes": row["break_minutes"],
                "break_reason": row["break_reason"],
                "required_break": (
                    hhmm(row["required_break"]) if row["required_break"] is not None else None
                ),
                "correction_minutes": row["correction_minutes"],
                "correction": hhmm_signed(row["correction_minutes"]),
                "correction_reason": row["correction_reason"],
                "note": row["note"],
                "counted": (
                    hhmm(row["counted_minutes"]) if row["worked_minutes"] is not None else None
                ),
                "credited": bool(row["credited_minutes"]),
                "saldo": hhmm_signed(row["saldo"]) if row["saldo"] is not None else None,
                "saldo_minutes": row["saldo"],
                "running": (
                    hhmm_signed(row["running_saldo"])
                    if row["running_saldo"] is not None else None
                ),
                "running_minutes": row["running_saldo"],
                "is_running": row["is_running"],
                "differs_from_roster": row["differs_from_roster"],
                # Whether the day still waits for an answer: the page counts
                # these above the table and the count has to follow a save.
                "awaiting": row["awaiting"],
                # Locked, or not yet happened: whether the Times cell may offer
                # its buttons after a repaint.
                "can_edit_hours": row["can_edit_hours"],
                "has_record": row["record"] is not None,
                # **The whole column, not only the edited row.** A day's hours
                # decide the *next* day's rest period, so shortening Tuesday
                # settles a flag on Wednesday — a reply carrying one row would
                # leave that flag on the page saying something the database no
                # longer says. The same argument the running total makes, and
                # the reason this payload is the month rather than the day.
                "limit_level": row["limit_level"],
                "limit_note": row["limit_note"],
            }
            for row in month["rows"]
        ],
        "totals": {
            "break_display": hhmm(month["break_total"]),
            "correction": (
                hhmm_signed(month["correction_total"]) if month["correction_total"] else ""
            ),
            "counted": hhmm(month["counted_total"]),
            "contracted": hhmm(month["contracted_total"]),
            "difference": hhmm_signed(month["difference"]),
            "difference_minutes": month["difference"],
            "balance": hhmm_signed(month["balance_to_date"]),
            "balance_minutes": month["balance_to_date"],
        },
        "limits": {
            "breaches": month["limit_breaches"],
            "cautions": month["limit_cautions"],
        },
    }


_ROW_CELLS = {
    "times": "timesheets/_times_cell.html",
    "extra": "timesheets/_extra_cell.html",
    "break": "timesheets/_break_cell.html",
    "correction": "timesheets/_correction_cell.html",
    "worked": "timesheets/_worked_cell.html",
}


def _row_cells(row):
    """One row's redrawn cells, as HTML from the page's own partials."""
    context = {"row": row, "pairs_shown": f":{PAIRS_SHOWN}"}
    cells = {name: render_to_string(path, context) for name, path in _ROW_CELLS.items()}
    cells["diff"] = render_to_string("timesheets/_saldo.html", {"value": row["saldo"]})
    cells["balance"] = render_to_string(
        "timesheets/_saldo.html", {"value": row["running_saldo"]},
    )
    return cells


@login_required
@require_POST
def set_status(request, pk, date):
    """Record — or clear — one day's absence, from the timesheet's status cell.

    **The forms are the absences app's own**, not a second implementation. Every
    rule about who may ask for what, which special types are theirs, whether the
    dates are working days at all and whether something already covers them
    lives in ``AbsenceRequestForm`` and ``SickForm``; this only ever fills in the
    one date the cell is on and hands them the rest. A parallel path here would
    be a second answer to "may this person book this day", and the two would
    disagree the first time either was changed.

    A form POST and a redirect rather than the JSON the rest of this page uses,
    and deliberately: a status changes what the *whole* month is worth — the
    credited hours, the saldo, the balance, the pills on the row — and a reload
    is both simpler and certainly right. It is also a thing somebody does a few
    times a month, not a few times an hour.
    """
    from apps.absences.forms import AbsenceRequestForm, SickForm
    from apps.absences.models import AbsenceKind, RequestStatus

    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404
    try:
        the_date = dt.date.fromisoformat(date)
    except ValueError as error:
        raise Http404 from error

    back = _month_url(request, employee, the_date)

    if DayLock.is_locked(employee, the_date):
        messages.error(request, LOCKED_MESSAGE % {
            "date": the_date.strftime("%d.%m.%Y"),
        })
        return redirect(back)

    existing = (
        employee.absences
        .exclude(status__in=(RequestStatus.REJECTED, RequestStatus.WITHDRAWN))
        .filter(start_date__lte=the_date, end_date__gte=the_date)
        .first()
    )

    if existing is not None:
        if existing.closure_id is not None:
            messages.error(request, _(
                "That day is a workplace closure, which is the employer's to declare "
                "and not something one timesheet can take back."
            ))
            return redirect(back)
        if existing.start_date != existing.end_date:
            messages.error(request, _(
                "That absence runs from %(from)s to %(to)s. Change it where it was "
                "booked: taking one day out of a range from here would have to split "
                "it, and a split nobody asked for is worse than an extra click."
            ) % {
                "from": existing.start_date.strftime("%d.%m.%Y"),
                "to": existing.end_date.strftime("%d.%m.%Y"),
            })
            return redirect(back)

    kind = request.POST.get("kind") or ""

    # **Who is pressing this decides what "remove it" means**, and it is the
    # same line `absences.request_cancel` draws. Nothing a manager has not
    # answered is theirs yet, so the employee may take it back. Something
    # approved is a day the roster was built around, so the employee *asks* — a
    # manager, who would otherwise be answering their own request one press
    # later, does it outright. On their own row a manager is the employee: a
    # self-approving shortcut is exactly the audit trail this app keeps.
    acts_as_manager = is_manager(request.user) and employee.user_id != request.user.id
    if existing is not None and existing.status in IN_FORCE and not acts_as_manager:
        if kind:
            messages.error(request, _(
                "%(date)s is already booked and approved. Ask for that to be cancelled "
                "first: this cell cannot swap one for another."
            ) % {"date": the_date.strftime("%d.%m.%Y")})
            return redirect(back)
        if existing.status == RequestStatus.CANCELLING:
            messages.error(request, _("You have already asked for that to be cancelled."))
            return redirect(back)
        existing.status = RequestStatus.CANCELLING
        existing.save(update_fields=["status"])
        messages.success(request, _(
            "Your manager has been asked to cancel %(date)s. It stays booked until "
            "they answer."
        ) % {"date": the_date.strftime("%d.%m.%Y")})
        return redirect(back)

    with transaction.atomic():
        if existing is not None:
            # Withdrawn rather than deleted, the same as `absences.request_cancel`:
            # the record still says the conversation happened, and a manager who
            # remembers approving something is not left with no trace of it.
            if existing.status in IN_FORCE:
                existing.cancel(by=request.user)
            else:
                existing.status = RequestStatus.WITHDRAWN
                existing.save(update_fields=["status"])

        if not kind:
            messages.success(request, _("%(date)s has no status any more.") % {
                "date": the_date.strftime("%d.%m.%Y"),
            })
            return redirect(back)

        data = {
            "start_date": the_date.isoformat(),
            "end_date": the_date.isoformat(),
            "is_half_day": request.POST.get("is_half_day", ""),
        }
        if kind == AbsenceKind.SICK:
            form = SickForm(data, employee=employee)
        else:
            data.update({
                "kind": kind,
                "special_type": request.POST.get("special_type", ""),
                # No note on a sick day, here as everywhere else: a sick absence
                # records that somebody was ill and never why, and a free-text
                # box beside it is where a diagnosis ends up.
                "reason": request.POST.get("reason", ""),
            })
            form = AbsenceRequestForm(data, employee=employee)

        if not form.is_valid():
            # The rollback matters: without it a status that could not be saved
            # would still have withdrawn the one that was there, so a mistyped
            # correction would silently clear the day.
            transaction.set_rollback(True)
            from apps.absences.views import with_clash_link
            messages.error(request, with_clash_link(request, form, _(
                "%(date)s could not be saved: %(why)s"
            ) % {
                "date": the_date.strftime("%d.%m.%Y"),
                "why": " ".join(
                    message for errors in form.errors.values() for message in errors
                ),
            }))
            return redirect(back)

        absence = form.save(commit=False)
        absence.employee = employee
        if kind != AbsenceKind.SICK:
            # Always REQUESTED, even when a manager enters it — approving is a
            # separate press that leaves a row saying who decided it, and a
            # self-approving shortcut is exactly the audit trail this app keeps.
            absence.status = RequestStatus.REQUESTED
        absence.save()

    # Said as what it is: a request until somebody decides it, sickness too.
    # "Recorded" read as final beside a label marked as waiting.
    if absence.status == RequestStatus.REQUESTED:
        done = _("%(status)s on %(date)s is requested and waits for a decision.")
    else:
        done = _("%(date)s was recorded as %(status)s.")
    messages.success(request, done % {
        "date": the_date.strftime("%d.%m.%Y"),
        "status": absence.special_type.name if (
            absence.kind == AbsenceKind.SPECIAL and absence.special_type
        ) else absence.get_kind_display(),
    })
    from apps.absences.views import warn_about_times
    warn_about_times(request, absence)
    return redirect(back)


@login_required
@require_POST
def set_status_mine(request, date):
    """The same, for the page whose path names no employee."""
    employee = Employee.for_user(request.user)
    if employee is None:
        raise Http404
    return set_status(request, employee.pk, date)


@login_required
@require_POST
def save_day(request, pk, date):
    """Write one day and answer with the month.

    **There is no Save button any more**, and this is what replaced it: a box
    that is left, or a pop-up that is accepted, writes that one day. The
    all-or-nothing question the month form had to answer does not arise — one
    day is the unit, so a day that cannot be read is refused on its own and
    every other day is untouched by construction.

    The refusal comes back as text for the pop-up to print rather than as a
    message on the next page load, because there is no next page load: the
    person is still looking at the box they typed into.
    """
    employee = get_object_or_404(Employee, pk=pk)
    if not own_or_manager(request, employee):
        raise Http404
    try:
        the_date = dt.date.fromisoformat(date)
    except ValueError as error:
        raise Http404 from error

    if DayLock.is_locked(employee, the_date):
        return JsonResponse({"ok": False, "error": LOCKED_MESSAGE % {
            "date": the_date.strftime("%d.%m.%Y"),
        }}, status=400)
    if the_date > dt.date.today():
        return JsonResponse({"ok": False, "error": FUTURE_MESSAGE % {
            "date": the_date.strftime("%d.%m.%Y"),
        }}, status=400)

    settings = OrgSettings.current()
    rules = list(settings.break_rules.all()) if settings.is_stored else None
    record = (
        DayRecord.objects.filter(employee=employee, date=the_date)
        .prefetch_related("segments").first()
    )

    try:
        with transaction.atomic():
            _apply_day(
                request, employee, the_date, date, record,
                settings, rules, zone_for(employee),
            )
            # One open stretch per person, checked over everything rather than
            # over this month: somebody clocked in yesterday and given a second
            # open booking today is a state Stop cannot read, and this is the
            # one door besides `clocking.start` that could create it.
            open_days = list(
                DayRecord.objects
                .filter(employee=employee, segments__end__isnull=True)
                .distinct().values_list("date", flat=True)
            )
            if len(open_days) > 1:
                raise _DayRejected(date, _(
                    "There is more than one day with an In and no Out: %(dates)s. "
                    "Only one stretch can be left open at a time, or Clock out has no way "
                    "of knowing which one it ended."
                ) % {"dates": ", ".join(d.strftime("%d.%m.") for d in sorted(open_days))})
    except _DayRejected as rejected:
        return JsonResponse({"ok": False, "error": rejected.message}, status=400)

    return JsonResponse({
        "ok": True,
        "month": _month_payload(employee, month_start(the_date), settings),
        "clock": _clock_html(request, _month_url(request, employee, the_date)),
        "accepted_limits": _accepted_limits(request, employee, month_start(the_date)),
    })


@login_required
@require_POST
def save_day_mine(request, date):
    """The same, for the page whose path names no employee."""
    employee = Employee.for_user(request.user)
    if employee is None:
        raise Http404
    return save_day(request, employee.pk, date)


# --------------------------------------------------------------------------
# Closing a month
# --------------------------------------------------------------------------

def _month_summary(employee, first, settings=None):
    """One person's month as four figures and two counts, for the lock page.

    Deliberately **not** ``build_month``. That walks the balance back to the
    person's opening date to work out what they carried in, which is the one
    expensive thing on the page and is not a question this page asks — and it
    would ask it once per employee. What is wanted here is the month itself.
    """
    from apps.absences.models import RequestStatus

    last = month_end(first)
    days = [first + dt.timedelta(days=offset) for offset in range((last - first).days + 1)]
    settings, _rules, rows = _rows_for(employee, days, settings)
    today = dt.date.today()
    done = [row for row in rows if row["date"] <= today]

    worked = sum(row["worked_minutes"] or 0 for row in done)
    contracted = sum(row["contracted_minutes"] for row in done)
    locked = sum(1 for row in rows if row["is_locked"])

    return {
        "employee": employee,
        "counted": worked,
        "contracted": contracted,
        "difference": worked - contracted,
        # Days somebody was rostered for and has not answered. A month with any
        # of these is one nobody should be signing off yet.
        "awaiting": sum(1 for row in done if row["awaiting"]),
        # **What stops the lock.** An undecided request inside the month would
        # change the credited hours the moment it was approved — after the month
        # had been signed off on the figures without it.
        "waiting": employee.absences.filter(
            status__in=UNDECIDED,
            start_date__lte=last, end_date__gte=first,
        ).count(),
        "locked_days": locked,
        "total_days": len(rows),
        "is_locked": locked == len(rows),
        "is_partly_locked": 0 < locked < len(rows),
    }


@manager_required
def month_end_page(request):
    """Closing a month: who is ready, and the button that shuts it.

    The parallel of ``absences.year_end`` and deliberately shaped like it — a
    periodic act a manager performs over everybody at once, with the figures
    they need in order to decide in front of them rather than one navigation
    away.
    """
    first = _month_from(request)
    settings = OrgSettings.current()
    record_view(request, note=f"month-end {first:%Y-%m}")
    people = [
        _month_summary(employee, first, settings)
        for employee in Employee.objects.filter(is_active=True).select_related("division")
    ]
    return render(request, "timesheets/month_end.html", {
        "month": first,
        "month_end": month_end(first),
        "people": people,
        **_month_picker(first),
        "previous_month": month_shift(first, -1),
        "next_month": month_shift(first, 1),
        "this_month": month_start(dt.date.today()),
        "locked_people": sum(1 for row in people if row["is_locked"]),
        "waiting_total": sum(row["waiting"] for row in people),
        "awaiting_total": sum(row["awaiting"] for row in people),
        # One tick per division in the people filter, as on Who is off.
        "divisions": sorted(
            {row["employee"].division for row in people
             if row["employee"].division is not None},
            key=lambda division: division.name,
        ),
    })


@manager_required
@require_POST
def lock_month(request):
    """Lock — or unlock — a month for everybody who was ticked.

    **Refused while anything in the month is still waiting for a decision.**
    Approving a request afterwards would change the credited hours of a month
    that had already been signed off without them, which is the one thing a
    lock is supposed to make impossible. The message names who, so the fix is
    one click away on the requests page rather than a hunt.

    Unlocking has no such condition: it is the escape hatch, and a condition on
    an escape hatch is how somebody ends up with a month they cannot correct.
    """
    from apps.absences.models import RequestStatus

    first = _month_from(request)
    last = month_end(first)
    days = [first + dt.timedelta(days=offset) for offset in range((last - first).days + 1)]
    unlocking = bool(request.POST.get("unlock"))

    chosen = Employee.objects.filter(
        pk__in=request.POST.getlist("employee"), is_active=True,
    )
    if not chosen:
        messages.info(request, _("Nobody was ticked, so nothing was changed."))
        return redirect(f"{reverse('timesheets:month-end')}?month={first:%Y-%m}")

    if unlocking:
        # Per person rather than one query for all of them, so the audit trail
        # gets one entry per employee — "Ben reopened September for Anna" is the
        # sentence somebody needs, and a single entry covering eleven people is
        # not it. Eleven queries against a local SQLite file for an act somebody
        # performs a few times a year.
        removed = sum(DayLock.unlock(employee, days) for employee in chosen)
        messages.success(request, ngettext(
            "%(count)s day was unlocked.", "%(count)s days were unlocked.", removed,
        ) % {"count": removed})
        return redirect(f"{reverse('timesheets:month-end')}?month={first:%Y-%m}")

    blocked = [
        employee for employee in chosen
        if employee.absences.filter(
            status__in=UNDECIDED,
            start_date__lte=last, end_date__gte=first,
        ).exists()
    ]
    if blocked:
        messages.error(request, _(
            "%(names)s still have time off waiting for a decision in that month. "
            "Decide it first: approving it afterwards would change hours the month "
            "had already been signed off on."
        ) % {"names": ", ".join(person.full_name for person in blocked)})
        return redirect(f"{reverse('timesheets:month-end')}?month={first:%Y-%m}")

    locked = sum(
        DayLock.lock(employee, days, by=request.user) for employee in chosen
    )
    messages.success(request, ngettext(
        "%(count)s day was locked.", "%(count)s days were locked.", locked,
    ) % {"count": locked})
    return redirect(f"{reverse('timesheets:month-end')}?month={first:%Y-%m}")


@manager_required
@require_POST
def lock_day(request, pk, date):
    """One day, unlocked so it can be corrected — or locked again afterwards.

    The other half of "the default is to lock a whole month": a month is closed
    in one gesture and opened one day at a time, because the reason to open one
    is always a single day that was wrong.
    """
    employee = get_object_or_404(Employee, pk=pk)
    try:
        the_date = dt.date.fromisoformat(date)
    except ValueError as error:
        raise Http404 from error

    if request.POST.get("unlock"):
        DayLock.unlock(employee, [the_date])
        messages.success(request, _("%(date)s was unlocked and can be changed again.") % {
            "date": the_date.strftime("%d.%m.%Y"),
        })
    else:
        DayLock.lock(employee, [the_date], by=request.user)
        messages.success(request, _("%(date)s was locked.") % {
            "date": the_date.strftime("%d.%m.%Y"),
        })
    return redirect(_month_url(request, employee, the_date))


def _hours_label(minutes, user):
    """A duration inside a message — "10:12 recorded for 01.09.2026 so far".

    ``hhmm``, not the reader's own notation. These sentences are about the same
    figures the timesheet prints, and a Stop message saying 10,20 beside a
    timesheet saying 10:12 is one number written two ways in two places somebody
    looks at within a second of each other.

    ``user`` is kept in the signature although nothing reads it any more: both
    callers pass it, and taking it out would be churn on a thing that may well
    want a per-reader answer again.
    """
    from apps.timesheets.hours import hhmm

    return hhmm(minutes)


# --------------------------------------------------------------------------
# Handing the records over
# --------------------------------------------------------------------------
#
# `apps/timesheets/export.py` argues the reversal of the "no in-app export"
# standing decision at length. These are the doors onto it, and there are two
# shapes because there are two askers: an employee wanting their own copy — one
# button on their own month — and a manager answering an inspector, who needs
# several people and a range that is not a month.

def _export_range(request):
    """``(first, last)`` from ``?from=``/``?to=``, defaulting to ``?month=``.

    Falls back rather than refusing, because the month page's two buttons carry
    only the month they are showing — and a link that 400s because it did not
    spell the range out twice is a link somebody reports as broken.
    """
    try:
        first = dt.date.fromisoformat(request.GET.get("from", ""))
        last = dt.date.fromisoformat(request.GET.get("to", ""))
    except ValueError:
        month = _month_from(request)
        return month, month_end(month)
    if last < first:
        first, last = last, first
    return first, last


def _export_response(request, employee, kind):
    """One employee, one range, one file. Refuses anything else with a 404.

    The permission check is ``own_or_manager`` — the same door every other view
    of somebody's time goes through, so an export cannot become the one route
    that answers to anybody. It is also what records the read.
    """
    from apps.timesheets import export

    if not own_or_manager(request, employee):
        raise Http404

    first, last = _export_range(request)
    rows = export.rows_for(employee, first, last)
    span = _("%(start)s to %(end)s") % {
        "start": first.strftime("%d.%m.%Y"), "end": last.strftime("%d.%m.%Y"),
    }

    # **Recorded before the file is built, not after.** An export that fell over
    # half way through has still put the data in front of somebody, and a trail
    # that only records the successful ones is one that cannot answer the
    # question it exists for.
    record_export(request, employee=employee, note=f"{kind.upper()} {span}")

    if kind == "csv":
        body = export.BOM + export.to_csv(employee, first, last, rows)
        response = HttpResponse(body.encode("utf-8"), content_type="text/csv; charset=utf-8")
        name = export.csv_filename(employee, first, last)
    else:
        who = request.user.get_full_name() or request.user.get_username()
        body = export.to_pdf(employee, first, last, rows, requested_by=who)
        response = HttpResponse(body, content_type="application/pdf")
        name = export.pdf_filename(employee, first, last)

    # `attachment`, not `inline`, for both. A CSV opened in a browser tab is a
    # wall of semicolons, and a PDF the reader has to remember to save is one
    # that is gone when the tab closes — and the whole point of this is that
    # somebody ends up holding a file.
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


@login_required
def export_mine(request, kind):
    employee = Employee.for_user(request.user)
    if employee is None:
        raise Http404
    return _export_response(request, employee, kind)


@login_required
def export_employee(request, pk, kind):
    return _export_response(request, get_object_or_404(Employee, pk=pk), kind)


@manager_required
def export_page(request):
    """The manager's export: anybody, any range, either format.

    Its own page rather than more buttons on the month, because the question it
    answers is not "give me my September" — it is an inspector at a desk asking
    for four named people and a year, which is not a shape the month page has
    anywhere to put.

    **Everybody at once is offered for the CSV and not for the PDF**, and the
    page says so. A spreadsheet of eleven people is one table with a name column;
    a PDF of eleven people is eleven documents, and stapling them together makes
    a thing nobody can hand to one of them.
    """
    people = Employee.objects.filter(is_active=True).order_by("last_name", "first_name")
    today = dt.date.today()
    first, last = _export_range(request)
    if not request.GET:
        first, last = month_start(today), month_end(month_start(today))
    chosen = request.GET.get("employee") or ""
    return render(request, "timesheets/export.html", {
        "people": people,
        "chosen": int(chosen) if chosen.isdigit() else None,
        "default_from": first,
        "default_to": last,
        "today": today,
    })


@manager_required
def export_run(request):
    """Where the form's two buttons both land, and the reason there is no script.

    The alternative points each button at its own route with ``formaction`` and
    needs JavaScript to substitute the chosen employee's id into the path — for a
    page whose whole job is to produce a file for somebody who has turned up
    asking for one, which is the worst moment for a control that needs a script
    to have loaded. Reading the three fields here costs one small view and the
    page works with nothing running.

    A PDF for everybody is refused **with a sentence and the form still filled
    in**, rather than by a button that was disabled without saying why.
    """
    kind = "pdf" if request.GET.get("format") == "pdf" else "csv"
    who = request.GET.get("employee") or ""

    if not who:
        if kind == "pdf":
            # A printout is the copy somebody is handed, so it is one person.
            messages.error(request, _(
                "A PDF is one person at a time. Choose a person, or take the spreadsheet."
            ))
            return redirect(f"{reverse('timesheets:export-page')}?{request.GET.urlencode()}")
        return export_everybody(request)

    employee = get_object_or_404(Employee, pk=who) if who.isdigit() else None
    if employee is None:
        raise Http404
    return _export_response(request, employee, kind)


@manager_required
def export_everybody(request):
    """Every active employee's rows in one CSV, with a name column in front.

    One file rather than a zip of eleven: the auditor's next action is to sort it
    by person, and a zip makes that eleven files to open first. The name column
    is prepended rather than added at the end because it is the column the sort
    happens on, and a spreadsheet is read left to right.
    """
    from apps.timesheets import export

    first, last = _export_range(request)
    people = list(Employee.objects.filter(is_active=True).order_by("last_name", "first_name"))
    span = _("%(start)s to %(end)s") % {
        "start": first.strftime("%d.%m.%Y"), "end": last.strftime("%d.%m.%Y"),
    }
    record_export(request, note=_("everybody") + f" · CSV {span} ({len(people)})")

    out = io.StringIO()
    writer = csv.writer(out, delimiter=export.DELIMITER, lineterminator="\n")
    writer.writerow([_("Period"), span])
    writer.writerow([_("Exported"), timezone.localtime().strftime("%d.%m.%Y %H:%M")])
    writer.writerow([])
    writer.writerow([str(_("Employee"))] + [str(header) for _key, header in export.COLUMNS])
    for employee in people:
        for row in export.rows_for(employee, first, last):
            writer.writerow([employee.full_name] + [row[key] for key, _header in export.COLUMNS])

    response = HttpResponse(
        (export.BOM + out.getvalue()).encode("utf-8"),
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="timesheets_{first:%Y-%m-%d}_{last:%Y-%m-%d}.csv"'
    )
    return response
