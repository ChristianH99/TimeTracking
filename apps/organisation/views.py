"""The working time rules: breaks, entitlement, public holidays, closures.

Every page here is ``@staff_required``. That is the software-administration
right rather than the manager right, and the split is deliberate: a deputy head
plans the roster and decides holiday requests (``manager_required``) but must
not be able to change what a day of leave is worth to everybody at once.
"""

import datetime as dt

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _, gettext_lazy
from django.views.decorators.http import require_POST

from apps.timesheets.fields import IsoDateInput
from apps.absences.models import BankHoliday, CompanyClosure
from apps.accounts.permissions import staff_required
from apps.organisation.forms import (
    BreakRuleFormSet, OrgSettingsForm, RetentionForm, SpecialLeaveTypeForm,
    ThresholdFormSet,
)
from apps.organisation.models import (
    DEFAULT_BREAK_RULES, REGENERATION_NAME, REGENERATION_NOTE,
    REGENERATION_THRESHOLDS, AssignmentMode, BreakRule, OrgSettings,
    SpecialLeaveThreshold, SpecialLeaveType,
)


@staff_required
def settings_view(request):
    """The singleton and its break table, on one page.

    One form and one formset saved together, because they are one decision: a
    page where the thresholds could be saved without the rounding would let
    somebody leave halfway through changing a policy, and the half-applied state
    is what everybody's timesheet computes against until they come back.
    """
    current = OrgSettings.current()

    if request.method == "POST":
        form = OrgSettingsForm(request.POST, instance=current)
        # The formset needs a saved parent for its foreign key, and `current` is
        # unsaved on a database that has never had this page opened. So the
        # settings are saved first and the formset is bound to the result.
        if form.is_valid():
            saved = form.save()
            formset = BreakRuleFormSet(request.POST, instance=saved)
            if formset.is_valid():
                formset.save()
                messages.success(request, _("The working time rules were saved."))
                return redirect("organisation:settings")
        else:
            formset = BreakRuleFormSet(request.POST, instance=current if current.is_stored else None)
    else:
        form = OrgSettingsForm(instance=current)
        formset = BreakRuleFormSet(instance=current if current.is_stored else None)

    return render(request, "organisation/settings.html", {
        "form": form,
        "formset": formset,
        # Offered when the table is empty, so that a fresh installation is one
        # click from the rules it computes against by default anyway — rather
        # than a page of empty boxes that hides what the app is already doing.
        "offer_defaults": not current.is_stored or not current.break_rules.exists(),
        "default_rules": [(over // 60, length) for over, length in DEFAULT_BREAK_RULES],
        # Worked examples, rendered from the live rules. The resolution in
        # `required_break` is not the obvious one and a table of three days is
        # the only way to show that it is doing what somebody expects.
        "examples": _break_examples(current),
    })


def _break_examples(settings):
    """``[(shape, at work, taken, deducted, counted), …]`` for six real days.

    Chosen to show the things somebody gets wrong reading the table on its own:
    a day under every tier; one just over the first, which needs *part* of a
    break and not all of it; a long one that reaches the second; **a day where
    the break was already taken**, which has nothing further deducted; and — the
    last row — **a day where it was taken too late**, which does. That last pair
    is what people write in about, and the two of them together are the only way
    to show that the app is looking at the shape of the day rather than at its
    total.

    Written as real clock times rather than as lengths, because "6 h 30 then an
    hour off then 1 h" is a day somebody recognises and "390, 60, 60" is not.
    """
    from apps.timesheets.hours import clock

    rules = list(settings.break_rules.all()) if settings.is_stored else None
    days = (
        ([("08:00", "13:00")], [300], []),
        ([("08:00", "14:05")], [365], []),
        ([("08:00", "18:00")], [600], []),
        ([("09:30", "15:30"), ("16:00", "18:00")], [360, 120], [30]),
        ([("08:00", "12:00"), ("12:05", "14:35")], [240, 150], [5]),
        ([("08:30", "15:00"), ("16:00", "17:00")], [390, 60], [60]),
    )
    range_text = _("%(start)s to %(end)s")
    rows = []
    for spans, blocks, gaps in days:
        # No dash between the times: the guide bans one as punctuation, in
        # either language, so a range is said with the word.
        label = ", ".join(range_text % {"start": a, "end": b} for a, b in spans)
        gross = sum(blocks)
        taken = sum(gaps)
        length = settings.required_break(blocks, gaps, rules=rules)
        rows.append((label, clock(gross), taken, length, clock(gross - length)))
    return rows


@staff_required
@require_POST
def install_default_break_rules(request):
    """Write the two default tiers. Only ever onto an empty table.

    Guarded rather than trusted to the button being hidden: a POST that arrived
    twice would otherwise double the rules, and two rows at one threshold make
    the smaller break unreachable.
    """
    current = OrgSettings.current()
    if not current.is_stored:
        current.save()
    if current.break_rules.exists():
        messages.info(request, _("There are already break rules; nothing was changed."))
        return redirect("organisation:settings")
    BreakRule.objects.bulk_create([
        BreakRule(settings=current, over_minutes=over, break_minutes=length)
        for over, length in DEFAULT_BREAK_RULES
    ])
    messages.success(request, _("The usual break rules were added."))
    return redirect("organisation:settings")


# --------------------------------------------------------------------------
# Special leave types
# --------------------------------------------------------------------------

@staff_required
def leave_types(request):
    types = SpecialLeaveType.objects.prefetch_related("thresholds", "grants")
    settings = OrgSettings.current()
    rows = []
    for leave_type in types:
        rows.append({
            "type": leave_type,
            "granted_to": leave_type.grants.count(),
            # What a full-week employee would get, so the list says what the
            # rule *means* rather than only what mode it is in.
            "full_time_days": leave_type.days_for(
                settings.full_time_days_per_week, settings=settings,
            ),
        })
    return render(request, "organisation/leave_types.html", {
        "rows": rows, "settings": settings,
        # No button once it is there. An offer that can only be refused is worse
        # than no offer, and this is the one type the page knows the name of.
        "regeneration_name": REGENERATION_NAME,
        "has_regeneration": any(
            row["type"].name.lower() == REGENERATION_NAME.lower() for row in rows
        ),
    })


@staff_required
@require_POST
def install_regeneration_days(request):
    """Create the Regenerationstage type with the TVöD table already in it.

    **A preset, not a special case.** What this writes is an ordinary
    ``SpecialLeaveType`` in the threshold mode with two rows — exactly what
    somebody could type by hand — and the moment it exists the app knows nothing
    special about it: it is edited, granted, switched off and taken like any
    other type. What the button buys is that a kindergarten does not have to
    derive `2 → 1, 4 → 2` from a collective agreement with a form open, and does
    not silently get it wrong by reaching for the pro-rata mode, which is the
    obvious choice and produces different numbers.

    Guarded on the name rather than trusted to the button being hidden, and the
    refusal is a message rather than a second type: two rows called
    Regenerationstage is a grant list where nobody can tell which one is theirs,
    and it is the state a double-submitted POST would otherwise leave behind.

    ``apps/organisation/models.py`` holds the rule and the two things it does not
    model; the note this writes onto the type is what carries those to the
    manager doing the granting.
    """
    from decimal import Decimal

    if SpecialLeaveType.objects.filter(name__iexact=REGENERATION_NAME).exists():
        messages.info(request, _(
            "“%(name)s” already exists, so nothing was changed. Edit it if the "
            "days are not what your agreement says."
        ) % {"name": REGENERATION_NAME})
        return redirect("organisation:leave-types")

    leave_type = SpecialLeaveType.objects.create(
        name=REGENERATION_NAME,
        mode=AssignmentMode.THRESHOLD,
        # Never read in the threshold mode — the table answers instead — and
        # written here as the full-week figure all the same, so that a house
        # switching the type to another mode later starts from the right number
        # rather than from the field's default of one day.
        days=Decimal("2.0"),
        note=REGENERATION_NOTE,
    )
    for min_days, days in REGENERATION_THRESHOLDS:
        SpecialLeaveThreshold.objects.create(
            leave_type=leave_type, min_days_per_week=min_days, days=Decimal(days),
        )

    settings = OrgSettings.current()
    if settings.full_time_days_per_week != 5:
        # The table is written against the five-day week the agreement assumes.
        # Said rather than silently adjusted: what a house on a different full
        # week is entitled to is a question about their agreement, not one this
        # app may answer by scaling somebody's statutory days.
        messages.warning(request, _(
            "“%(name)s” was added with the table the agreement gives for a "
            "five-day week. A full week here is %(days)s days, so check the "
            "steps against what your own agreement says before granting it."
        ) % {"name": REGENERATION_NAME, "days": settings.full_time_days_per_week})
    else:
        messages.success(request, _(
            "“%(name)s” was added: two days for a four- or five-day week, one for "
            "two or three days, none for one. Grant it to the people it applies "
            "to on their contract."
        ) % {"name": REGENERATION_NAME})
    return redirect("organisation:leave-types")


@staff_required
def leave_type_form(request, pk=None):
    """Add or edit a type, with its threshold table underneath.

    One view for both, because the two pages differ by a heading. The formset is
    only meaningful for the threshold mode and the page hides it otherwise —
    but it is always bound, since somebody switching a type *to* that mode in
    the same save has to be able to fill the table in at the same time.
    """
    instance = get_object_or_404(SpecialLeaveType, pk=pk) if pk else SpecialLeaveType()

    if request.method == "POST":
        form = SpecialLeaveTypeForm(request.POST, instance=instance)
        if form.is_valid():
            saved = form.save()
            formset = ThresholdFormSet(request.POST, instance=saved)
            if formset.is_valid():
                formset.save()
                messages.success(request, _("“%(name)s” was saved.") % {"name": saved.name})
                return redirect("organisation:leave-types")
            # The type is saved and the table is not, which is recoverable and
            # visible: the page comes back with the errors on the rows. Rolling
            # the type back would throw away the rest of what they typed.
        else:
            formset = ThresholdFormSet(request.POST, instance=instance if instance.pk else None)
    else:
        form = SpecialLeaveTypeForm(instance=instance)
        formset = ThresholdFormSet(instance=instance if instance.pk else None)

    return render(request, "organisation/leave_type_form.html", {
        "form": form, "formset": formset, "leave_type": instance if instance.pk else None,
        "threshold_mode": AssignmentMode.THRESHOLD,
    })


@staff_required
@require_POST
def leave_type_delete(request, pk):
    """Delete a type, or refuse when leave has been taken against it.

    ``Absence.special_type`` is ``PROTECT``, so the database would refuse this
    anyway — with a 500. Asking first turns that into a sentence explaining what
    to do instead, which is to switch the type off: that keeps the days already
    taken attributable and stops anybody being granted it.
    """
    leave_type = get_object_or_404(SpecialLeaveType, pk=pk)
    if leave_type.absences.exists():
        messages.error(request, _(
            "“%(name)s” cannot be deleted: leave has been taken against it and the "
            "record of it would lose its name. Switch it off instead: nobody new "
            "gets it and the days already taken keep their meaning."
        ) % {"name": leave_type.name})
        return redirect("organisation:leave-types")
    name = leave_type.name
    leave_type.delete()
    messages.success(request, _("“%(name)s” was deleted.") % {"name": name})
    return redirect("organisation:leave-types")


# --------------------------------------------------------------------------
# Public holidays
# --------------------------------------------------------------------------

@staff_required
def holidays(request):
    year = _year_from(request)
    first, last = dt.date(year, 1, 1), dt.date(year, 12, 31)
    settings = OrgSettings.current()
    return render(request, "organisation/holidays.html", {
        "year": year,
        "years": range(year - 2, year + 3),
        "settings": settings,
        "land_label": settings.get_land_display(),
        "holidays": BankHoliday.objects.filter(date__gte=first, date__lte=last),
    })


@staff_required
@require_POST
def holidays_generate(request):
    year = _year_from(request)
    settings = OrgSettings.current()
    added, removed = BankHoliday.generate(year, settings.land)
    messages.success(request, _(
        "%(added)s public holidays for %(year)s in %(land)s. "
        "%(removed)s previously generated ones were replaced; anything added by "
        "hand was left alone."
    ) % {"added": added, "year": year, "land": settings.get_land_display(),
         "removed": removed})
    return redirect(f"{reverse('organisation:holidays')}?year={year}")


def _year_from(request):
    """The year a page is showing, defaulting to this one.

    Anything unparseable falls back rather than raising: this arrives in a query
    string, and a 500 on ``?year=banana`` is a page somebody can break with a
    typo in the address bar.
    """
    raw = request.GET.get("year") or request.POST.get("year")
    try:
        year = int(raw)
    except (TypeError, ValueError):
        return dt.date.today().year
    return year if 1970 <= year <= 2200 else dt.date.today().year


# --------------------------------------------------------------------------
# Closures
# --------------------------------------------------------------------------

from django import forms as django_forms  # noqa: E402  (used only below)


class ClosureForm(django_forms.ModelForm):
    class Meta:
        model = CompanyClosure
        fields = ["name", "start_date", "end_date", "deducts_leave"]
        widgets = {
            "start_date": IsoDateInput(),
            "end_date": IsoDateInput(),
        }
        labels = {
            "name": gettext_lazy("Name"),
            "start_date": gettext_lazy("From"),
            "end_date": gettext_lazy("To"),
            "deducts_leave": gettext_lazy("Comes out of everybody’s leave"),
        }
        help_texts = {
            "deducts_leave": gettext_lazy("Usual for Betriebsferien. Switched off, the days are paid and not deducted."),
        }


@staff_required
def closures(request):
    rows = CompanyClosure.objects.prefetch_related("absences")
    return render(request, "organisation/closures.html", {"closures": rows})


@staff_required
def closure_form(request, pk=None):
    instance = get_object_or_404(CompanyClosure, pk=pk) if pk else None
    if request.method == "POST":
        form = ClosureForm(request.POST, instance=instance)
        if form.is_valid():
            closure = form.save()
            # Materialised now rather than consulted at read time — see the
            # model. Re-applying on every save is what makes moving the dates
            # move everybody's absence rather than leaving the old one behind.
            closure.apply()
            messages.success(request, _(
                "“%(name)s” was saved and applied to everybody currently employed."
            ) % {"name": closure.name})
            return redirect("organisation:closures")
    else:
        form = ClosureForm(instance=instance)
    return render(request, "organisation/closure_form.html", {
        "form": form, "closure": instance,
    })


@staff_required
@require_POST
def closure_delete(request, pk):
    closure = get_object_or_404(CompanyClosure, pk=pk)
    name = closure.name
    # CASCADE takes the absences with it, which is right: the closure is the
    # only reason those rows exist, and leaving them behind would charge
    # everybody leave for a shutdown that is not happening.
    closure.delete()
    messages.success(request, _(
        "“%(name)s” was deleted and the days it took off everybody were given back."
    ) % {"name": name})
    return redirect("organisation:closures")


@staff_required
def retention_view(request):
    """How long each kind of record is kept, and what is out of period today.

    A report and a form on one page, because the two questions are asked in one
    breath: somebody opens this either because a data protection request has
    arrived — "what do you still hold about me" — or because an auditor asked
    what the policy is. Both want the numbers and the consequence side by side.

    **Nothing is deleted from here.** The page says what is due and names the
    command; the button that removes ten years of somebody's timesheet is not one
    to have on a settings page next to a save. `apps/audit/retention.py` and
    `manage.py apply_retention` are the whole of that path, and it is a dry run
    unless the word is typed.
    """
    from apps.audit import retention

    current = OrgSettings.current()
    if request.method == "POST":
        form = RetentionForm(request.POST, instance=current)
        if form.is_valid():
            form.save()
            messages.success(request, _("The retention periods were saved."))
            return redirect("organisation:retention")
    else:
        form = RetentionForm(instance=current)

    rows = retention.survey(current)
    # Each period is typed in the row of the record it governs, so the figure
    # sits beside the statute and the count of what is out of period. The
    # "people who have left" row has no period of its own and no box.
    for row in rows:
        entry = row.get("entry")
        row["field"] = form[entry.setting] if entry is not None else None
    return render(request, "organisation/retention.html", {
        "form": form,
        "rows": rows,
        "total_due": sum(row["due"] for row in rows),
    })
