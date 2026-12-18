"""Asking for time off, and saying you were ill."""

import datetime as dt
from decimal import Decimal

from django import forms
from django.utils.formats import get_format
from django.utils.translation import gettext_lazy as _

from apps.timesheets.fields import IsoDateInput
from apps.absences.models import Absence, AbsenceKind, Balance, BankHoliday, RequestStatus
from apps.organisation.models import OrgSettings, SpecialLeaveType


def _day_figure(value):
    """A number of days as people write it: 2, 0,5, 20. No trailing zeros."""
    text = format(Decimal(value).normalize(), "f")
    return text.replace(".", get_format("DECIMAL_SEPARATOR"))


def _in_year(absence, year):
    """What a stored absence spends in one calendar year, as the balance counts it."""
    if absence.status not in (
        RequestStatus.REQUESTED, RequestStatus.APPROVED, RequestStatus.CANCELLING,
    ):
        return Decimal("0")
    first = max(absence.start_date, dt.date(year, 1, 1))
    last = min(absence.end_date, dt.date(year, 12, 31))
    if first > last:
        return Decimal("0")
    clipped = Absence(
        employee=absence.employee, kind=absence.kind, start_date=first,
        end_date=last, is_half_day=absence.is_half_day,
    )
    return clipped.working_days(BankHoliday.dates_between(first, last))


class AbsenceRequestForm(forms.ModelForm):
    """Holiday, time off in lieu or special leave, asked for by the person themselves.

    ``kind`` is limited to the three an employee may *ask* for. Sickness is not a
    request and has its own form; a closure is the employer's to declare. A
    single form offering all five would let somebody submit "the workplace was
    closed" for approval, which is not a sentence anybody can act on.
    """

    class Meta:
        model = Absence
        fields = ["kind", "special_type", "start_date", "end_date", "is_half_day", "reason"]
        widgets = {
            "start_date": IsoDateInput(),
            "end_date": IsoDateInput(),
            "reason": forms.TextInput(attrs={"maxlength": 200}),
        }

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee
        self.clash = None  # the absence these dates overlap, when refused for it
        # The three an employee may *ask* for. Sickness is not a request and has
        # its own form; a closure is the employer's to declare.
        self.fields["kind"].choices = [
            (AbsenceKind.HOLIDAY, AbsenceKind.HOLIDAY.label),
            (AbsenceKind.OVERTIME, AbsenceKind.OVERTIME.label),
            (AbsenceKind.SPECIAL, AbsenceKind.SPECIAL.label),
        ]
        self.fields["reason"].required = False
        self.fields["is_half_day"].required = False
        # Only the types this person has actually been granted. Offering every
        # type in the organisation would let somebody request leave against a
        # balance of zero and have it look like an ordinary request all the way
        # to the manager, who then has to explain why they are declining it.
        granted = SpecialLeaveType.objects.filter(
            grants__employee=employee, is_active=True,
        ) if employee else SpecialLeaveType.objects.none()
        self.fields["special_type"].queryset = granted
        self.fields["special_type"].required = False
        self.fields["special_type"].empty_label = _("Choose a kind")

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        kind = data.get("kind")

        if start and end and end < start:
            self.add_error("end_date", _("The end is before the start."))
            return data

        if kind == AbsenceKind.SPECIAL and not data.get("special_type"):
            self.add_error("special_type", _("Say which special leave this is."))
        if kind != AbsenceKind.SPECIAL:
            data["special_type"] = None

        if data.get("is_half_day") and start and end and start != end:
            self.add_error("is_half_day", _(
                "A half day is one date. Ask for the whole days as one request and the "
                "half day as another."
            ))
            return data

        if start and end and self.employee:
            self._refuse_locked_dates(start, end)
            if self._days(start, end) == 0:
                # Not a formality: a request worth nothing is one a manager has
                # to read, decide and explain. Refusing it here says the useful
                # thing instead — those are days you were not due in anyway.
                self.add_error(None, _(
                    "You are not due to work on any of those days, so there is nothing "
                    "to book off. Public holidays and days your contract gives no hours "
                    "are not counted."
                ))
            if kind == AbsenceKind.SPECIAL and data.get("special_type"):
                self._refuse_beyond_special(start, end, data)
            if kind == AbsenceKind.HOLIDAY:
                self._refuse_beyond_holiday(start, end, data)
            clash = self._overlaps(start, end)
            if clash:
                # Named, because "something overlaps" sent somebody looking
                # through two years for it. The views add a link to it.
                self.clash = clash
                if clash.start_date == clash.end_date:
                    when = clash.start_date.strftime("%d.%m.%Y")
                else:
                    when = _("%(start)s to %(end)s") % {
                        "start": clash.start_date.strftime("%d.%m.%Y"),
                        "end": clash.end_date.strftime("%d.%m.%Y"),
                    }
                self.add_error(None, _(
                    "These dates overlap an absence you already have: %(what)s, "
                    "%(when)s, %(state)s."
                ) % {
                    "what": clash.special_type.name if clash.special_type_id
                    else clash.get_kind_display(),
                    "when": when,
                    "state": clash.get_status_display(),
                })
        return data

    def _refuse_locked_dates(self, start, end):
        """No absence may be written across a day somebody has closed.

        Here rather than in each view, because a status is an absence whichever
        door it came through — the timesheet's status cell, this page's own
        form, or a sick report — and a lock only one of them honoured would be a
        lock anybody could walk round by using another.

        The dates are named. "Part of that is locked" sends somebody hunting
        through a fortnight for the day that is.
        """
        from apps.timesheets.models import DayLock

        locked = sorted(DayLock.dates_between(self.employee, start, end))
        if locked:
            self.add_error(None, _(
                "%(dates)s is locked, so nothing can be booked across it. Ask a "
                "manager to unlock it."
            ) % {"dates": ", ".join(day.strftime("%d.%m.%Y") for day in locked[:5])})

    def _refuse_beyond_special(self, start, end, data):
        """Special leave may not be asked for beyond what is left of that kind.

        Unlike holiday, a special leave type is a fixed number of days for a
        particular occasion, and a request for more than is left can only be
        declined; refusing it here says why before a manager has to. What is
        left is the type's entitlement for the year less what is approved
        **and** what is still waiting, so that two small requests cannot
        together ask for more than there is. A request across New Year is
        checked against each year's own figure for the days in that year.
        """
        leave_type = data["special_type"]
        settings = OrgSettings.current()
        for year in range(start.year, end.year + 1):
            first = max(start, dt.date(year, 1, 1))
            last = min(end, dt.date(year, 12, 31))
            holidays = BankHoliday.dates_between(first, last)
            asked = Absence(
                employee=self.employee, kind=AbsenceKind.SPECIAL, start_date=first,
                end_date=last, is_half_day=bool(data.get("is_half_day")),
            ).working_days(holidays)
            if not asked:
                continue
            balance = Balance(self.employee, year, settings)
            left = next(
                (row[3] for row in balance.special() if row[0].leave_type_id == leave_type.pk),
                Decimal("0"),
            )
            waiting = self.employee.absences.filter(
                kind=AbsenceKind.SPECIAL, special_type=leave_type,
                status=RequestStatus.REQUESTED,
                start_date__lte=dt.date(year, 12, 31), end_date__gte=dt.date(year, 1, 1),
            )
            if self.instance.pk:
                waiting = waiting.exclude(pk=self.instance.pk)
            year_holidays = BankHoliday.dates_between(dt.date(year, 1, 1), dt.date(year, 12, 31))
            for other in waiting:
                other.start_date = max(other.start_date, dt.date(year, 1, 1))
                other.end_date = min(other.end_date, dt.date(year, 12, 31))
                left -= other.working_days(year_holidays)
            left = max(left, Decimal("0"))
            if asked > left:
                self.add_error(None, _(
                    "You have %(left)s days of %(what)s left in %(year)s, and this "
                    "asks for %(asked)s. Requests still waiting are already taken off."
                ) % {
                    "left": _day_figure(left), "what": leave_type.name,
                    "year": year, "asked": _day_figure(asked),
                })
                return

    def _refuse_beyond_holiday(self, start, end, data):
        """Holiday may not be asked for beyond what is left of the year.

        What is left is ``Balance.remaining_if_all_approved``, the figure the
        Time off page shows: the year's entitlement with whatever carried in
        and is still spendable, less what is approved **and** what is waiting.
        More than that is a conversation, not a request, so the refusal sends
        the person to their manager rather than leaving a request on the pile
        that can only be declined. A request across New Year is checked
        against each year for the days that fall in it.
        """
        settings = OrgSettings.current()
        for year in range(start.year, end.year + 1):
            first = max(start, dt.date(year, 1, 1))
            last = min(end, dt.date(year, 12, 31))
            asked = Absence(
                employee=self.employee, kind=AbsenceKind.HOLIDAY, start_date=first,
                end_date=last, is_half_day=bool(data.get("is_half_day")),
            ).working_days(BankHoliday.dates_between(first, last))
            if not asked:
                continue
            balance = Balance(self.employee, year, settings)
            left = balance.remaining_if_all_approved
            if self.instance.pk and self.instance.kind == AbsenceKind.HOLIDAY:
                # Editing a request: its own days are in the figure already.
                left += _in_year(self.instance, year)
            left = max(left, Decimal("0"))
            if asked > left:
                self.add_error(None, _(
                    "You have %(left)s days of holiday left in %(year)s, and this asks "
                    "for %(asked)s. Requests still waiting are already taken off. If you "
                    "need more days off, ask your manager in person."
                ) % {"left": _day_figure(left), "year": year, "asked": _day_figure(asked)})
                return

    def _days(self, start, end):
        """Working days in the range — the count, not the entitlement cost.

        A half day is still one working day here. What this answers is "is there
        anything to book off at all", and half of a day somebody works is
        something; half of a day they do not is still nothing.
        """
        holidays = BankHoliday.dates_between(start, end)
        span = (end - start).days
        return sum(
            1 for offset in range(span + 1)
            if (day := start + dt.timedelta(days=offset)) not in holidays
            and self.employee.works_on(day)
        )

    def _overlaps(self, start, end):
        """Whether this person already has something recorded across these dates.

        Excludes declined and withdrawn rows — those are history, not a claim on
        the calendar — and excludes this row when editing, or every save of an
        unchanged request would report it as overlapping itself.
        """
        existing = self.employee.absences.exclude(
            status__in=(RequestStatus.REJECTED, RequestStatus.WITHDRAWN),
        ).filter(start_date__lte=end, end_date__gte=start)
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        return existing.select_related("special_type").order_by("start_date").first()


class SickForm(forms.ModelForm):
    """Reporting illness — asked for, and decided, like every other absence.

    **This form used to be the odd one out and deliberately is not any more.**
    It saved a row that counted immediately, on the argument that an employer
    does not *grant* illness; the manager's button was a receipt rather than a
    permission, and only a positive refusal stopped the hours being credited.
    One absence type behaving unlike every other cost more than it bought: the
    timesheet had to say two different things about what a waiting day meant,
    and a report against the wrong dates credited hours until somebody noticed.

    So a sick day is now ``REQUESTED``, credits nothing until it is approved,
    and is refused with a written reason like anything else. What stays
    different is the only thing that is actually different about it: **it costs
    no leave**, ever.

    ``end_date`` is required, the same as on a request. It used to be optional
    — blank meant "today, and I will say later" — which is the honest state on
    the morning somebody rings in, and it is the state that made an open-ended
    absence possible. Somebody who does not yet know books the days they know
    about.

    **There is still no diagnosis field and there must never be one.** A sick
    absence records that somebody was ill and never why; adding a note here
    would turn an ordinary attendance record into a health record with no lawful
    basis for holding it.
    """

    class Meta:
        model = Absence
        fields = ["start_date", "end_date", "is_half_day"]
        widgets = {
            "start_date": IsoDateInput(),
            "end_date": IsoDateInput(),
        }

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee
        self.clash = None  # the absence these dates overlap, when refused for it
        self.fields["is_half_day"].required = False

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", _("The end is before the start."))
            return data
        if data.get("is_half_day") and start and end and start != end:
            self.add_error("is_half_day", _("A half day is one date."))
            return data
        if start and end and self.employee:
            self._refuse_locked_dates(start, end)
        return data

    # The same rule as the request form's, and deliberately the same words: a
    # sick day written into a closed month changes the hours that month was
    # signed off on, whichever form it arrived through.
    _refuse_locked_dates = AbsenceRequestForm._refuse_locked_dates

    def save(self, commit=True):
        absence = super().save(commit=False)
        absence.employee = self.employee
        absence.kind = AbsenceKind.SICK
        absence.special_type = None
        # Waiting to be decided, the same as anything else. Nothing is credited
        # and nothing is counted until a manager answers.
        absence.status = RequestStatus.REQUESTED
        if commit:
            absence.save()
        return absence


class DecisionForm(forms.Form):
    """A manager's answer, with room for a sentence.

    Answers a request and a cancellation alike, because both are the same shape:
    yes or no, and a sentence that is compulsory when the answer is no. Somebody
    whose holiday is declined with no reason has to go and ask, and the answer
    exists already in the head of the person who pressed the button.
    """

    approve = forms.BooleanField(required=False)
    note = forms.CharField(
        label=_("reply"), max_length=200, required=False,
        widget=forms.TextInput(attrs={"maxlength": 200}),
    )

    def clean(self):
        data = super().clean()
        if not data.get("approve") and not (data.get("note") or "").strip():
            self.add_error("note", _(
                "Say why. Somebody whose time off is declined without a reason has "
                "to come and ask for one."
            ))
        return data
