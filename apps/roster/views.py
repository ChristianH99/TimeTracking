"""The week planner, and the areas it is drawn with.

The planner is a grid — the week's time slots down the side, Monday to Friday
across the top — and the people placed in its cells. ``apps/roster/forms.py``
says how the page is put together and ``apps/roster/models.py`` why a placement
*is* a shift.

Below the grid is everybody who could still be placed that day, and it is a
*reading* of the placements rather than a list of its own: the browser works it
out from the rows in the grid every time something moves, so it cannot say
somebody is free who has just been dragged in.

Who is away is part of that list, in red, rather than a band of its own. The
one mistake this page invites is rostering somebody who has an approved
holiday, which nobody notices until the morning they do not arrive.
"""

import datetime as dt

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.absences.models import Absence, AbsenceKind, BankHoliday, RequestStatus
from apps.employees.models import Division, Employee
from apps.employees.permissions import manager_required
from apps.roster.forms import AreaForm, WeekGrid, draft_from, employed_on
from apps.roster.models import (
    GRID_DAYS, Area, AreaIcon, PlannedWeek, Shift, TimeSlot,
)
from apps.timesheets.models import week_monday


def _monday_from(request):
    """The week a page is showing, defaulting to this one.

    Anything unparseable falls back to the current week rather than raising:
    this arrives in a query string, and a 500 on ``?week=banana`` is a page
    somebody can break from the address bar. Normalised to a Monday, so a link
    that names any day of a week lands on that week.
    """
    raw = request.GET.get("week") or request.POST.get("week")
    try:
        day = dt.date.fromisoformat(raw)
    except (TypeError, ValueError):
        day = dt.date.today()
    return week_monday(day)


NO_DIVISION = "none"


def _division_key(division):
    return str(division.pk) if division is not None else NO_DIVISION


def _divisions(request, monday):
    """``(division, choices)``: whose grid is on the page, and the others.

    **Each division plans its own week**, so the page is always one division's
    grid and the choice is carried in ``?division=`` — through the week arrows,
    the form and the redirect after a save, because a Save that landed on a
    different division's week would look exactly like the save had been lost.

    A house with no divisions has one grid, ``None``, and no choice to make:
    the page is exactly what it was before divisions existed. Once there are
    some, ``None`` is still offered while anybody employed belongs to none, or
    while the week already has rows on that grid — otherwise those people, or
    that plan, would be on no page at all.
    """
    divisions = list(Division.objects.all())
    if not divisions:
        return None, []
    unassigned = (
        Employee.objects.filter(is_active=True, division__isnull=True).exists()
        or TimeSlot.objects.filter(week=monday, division__isnull=True).exists()
    )
    raw = request.GET.get("division") or request.POST.get("division") or ""
    by_key = {_division_key(division): division for division in divisions}
    if raw == NO_DIVISION and unassigned:
        current = None
    else:
        current = by_key.get(raw, divisions[0])
    choices = [
        {"key": key, "label": division.name, "is_current": division == current}
        for key, division in by_key.items()
    ]
    if unassigned:
        choices.append({
            "key": NO_DIVISION, "label": _("Without a division"),
            "is_current": current is None,
        })
    return current, choices


def _plan_url(monday, division=None, has_divisions=False):
    url = f"{reverse('roster:plan')}?week={monday.isoformat()}"
    if has_divisions:
        url += f"&division={_division_key(division)}"
    return url


def _absences(days):
    """``{(employee_id, date): absence}`` for the days shown.

    Everything not declined or withdrawn — a pending request is exactly the
    thing a manager wants to see *while* rostering, because deciding it and
    planning around it are the same act. Drawn differently on the page, so the
    two are never confused.
    """
    found = {}
    rows = (
        Absence.objects
        .filter(start_date__lte=days[-1], end_date__gte=days[0])
        .exclude(status__in=(RequestStatus.REJECTED, RequestStatus.WITHDRAWN))
        .select_related("special_type")
    )
    for absence in rows:
        for day in days:
            if absence.start_date <= day <= absence.end_date:
                found.setdefault((absence.employee_id, day), absence)
    return found


def _is_pending(absence):
    """A request nobody has decided. Sickness is never that: it is stated, not
    asked for (``Absence.credits_hours`` says why), so a reported sick day is
    away from the moment it is reported."""
    return absence.status == RequestStatus.REQUESTED and absence.kind != AbsenceKind.SICK


def _absence_label(absence):
    if absence.kind == AbsenceKind.SPECIAL and absence.special_type:
        label = absence.special_type.name
    else:
        label = absence.get_kind_display()
    if absence.is_half_day:
        label = _("%(kind)s, half day") % {"kind": label}
    if _is_pending(absence):
        label = _("%(kind)s, asked for") % {"kind": label}
    return label


def _display_names(people):
    """What a name chip says: the first name, unless two people share it.

    A cell is narrow and is read across a room, so "Anna" rather than "Anna
    Berger" — but two Annas on one grid is a grid nobody can read, so those
    two get an initial each.
    """
    counts = {}
    for person in people:
        counts[person.first_name] = counts.get(person.first_name, 0) + 1
    names = {}
    for person in people:
        if counts[person.first_name] > 1 and person.last_name:
            names[person.pk] = f"{person.first_name} {person.last_name[0]}."
        else:
            names[person.pk] = person.first_name or person.full_name
    return names


def _people_data(days, grid, division=None):
    """Everybody the grid may show, and what each day is for them.

    Anybody employed on at least one of the days, plus anybody already placed
    in the week (who may have left since) so that every chip on the page has a
    name to show. Per day: ``on`` (the contract gives hours), ``off`` (it does
    not — shown lighter, still placeable), ``away`` (an absence, in red) or
    absent from the entry altogether when they are not employed that day.
    """
    placed = {
        form.instance.employee_id for form in grid.places.forms if form.instance.pk
    }
    # Only this division's people are offered — the grid is theirs. Anybody
    # already placed stays, whichever division they are in now, so a chip
    # always has a name to show.
    division_id = division.pk if division is not None else None
    people = [
        person for person in Employee.objects.order_by("first_name", "last_name")
        if person.pk in placed
        or (person.is_active and person.division_id == division_id
            and any(employed_on(person, day) for day in days))
    ]
    names = _display_names(people)
    away = _absences(days)
    data = []
    for person in people:
        states = {}
        for day in days:
            if not (person.is_active and employed_on(person, day)):
                continue
            absence = away.get((person.pk, day))
            if absence is not None:
                states[day.isoformat()] = {
                    "state": "away", "label": _absence_label(absence),
                    "pending": _is_pending(absence),
                }
            elif person.works_on(day):
                states[day.isoformat()] = {"state": "on"}
            else:
                states[day.isoformat()] = {"state": "off"}
        data.append({
            "id": person.pk, "name": names[person.pk], "full": person.full_name,
            "days": states,
        })
    return data


def _unavailable(days):
    """The test ``draft_from`` uses to leave a copied placement out.

    Not employed, away (decided or reported — not merely asked for, since a
    request may yet be declined), or a public holiday.
    """
    away = _absences(days)
    holidays = BankHoliday.dates_between(days[0], days[-1])

    def unavailable(employee, day):
        if day in holidays:
            return True
        if not (employee.is_active and employed_on(employee, day)):
            return True
        absence = away.get((employee.pk, day))
        return absence is not None and not _is_pending(absence)

    return unavailable


@manager_required
def plan(request):
    monday = _monday_from(request)
    division, division_choices = _divisions(request, monday)
    days = [monday + dt.timedelta(days=offset) for offset in range(GRID_DAYS)]
    draft_source = None
    left_out = 0
    # Whether this division's week has been saved before. The page's state
    # says "Saved" or "Not planned yet" from it, and a GET drafts a copy only
    # when it is not.
    is_planned = (
        PlannedWeek.objects.filter(week=monday, division=division).exists()
        or TimeSlot.objects.filter(week=monday, division=division).exists()
    )

    if request.method == "POST":
        grid = WeekGrid(monday, data=request.POST, division=division)
        if grid.is_valid():
            grid.save()
            messages.success(request, _("The roster was saved."))
            return redirect(_plan_url(monday, division, bool(division_choices)))
        # No message here: the page draws the refusal itself, once at the top
        # and again at every cell and row it is about (roster/plan.html).
    else:
        draft = None
        if not is_planned and not request.GET.get("empty"):
            draft_source = TimeSlot.last_planned_before(monday, division)
            if draft_source:
                draft, left_out = draft_from(
                    draft_source, monday, _unavailable(days), division,
                )
        grid = WeekGrid(monday, draft=draft, division=division)

    holidays = {
        row.date: row.name
        for row in BankHoliday.objects.filter(date__gte=days[0], date__lte=days[-1])
    }
    # Shifts the grid cannot draw: on a weekend, or written before the grid
    # existed and never given a slot. They are still shifts and the timesheet
    # still reads them, so the page says they are there.
    outside = Shift.objects.filter(
        date__gte=monday, date__lte=monday + dt.timedelta(days=6),
        employee__division=division,
    ).exclude(slot__week=monday, date__in=days).select_related("employee")

    areas = list(Area.objects.all())
    page_data = {
        "days": [day.isoformat() for day in days],
        "holidays": [day.isoformat() for day in holidays],
        "people": _people_data(days, grid, division),
        "areas": {
            str(area.pk): {"name": area.name, "icon": area.icon, "active": area.is_active}
            for area in areas
        },
        "sprite": static("icons/areas.svg"),
        "placementErrors": grid.placement_errors,
    }

    return render(request, "roster/plan.html", {
        "grid": grid,
        "monday": monday,
        "days": [
            {"date": day, "holiday": holidays.get(day), "is_today": day == dt.date.today()}
            for day in days
        ],
        "last_day": days[-1],
        "areas": areas,
        "icons": AreaIcon.choices,
        "sprite": static("icons/areas.svg"),
        "outside": list(outside),
        "draft_source": draft_source,
        "is_planned": is_planned,
        "left_out": left_out,
        "page_data": page_data,
        "previous_week": monday - dt.timedelta(days=7),
        "next_week": monday + dt.timedelta(days=7),
        "this_week": week_monday(dt.date.today()),
        "division": division,
        "division_choices": division_choices,
        # Appended to every link that moves the week, so the arrows stay on
        # this division's grid. Empty for a house with no divisions.
        "division_query": (
            f"&division={_division_key(division)}" if division_choices else ""
        ),
    })


def _area_data(area):
    """What the planner knows about an area: the same shape as ``page_data``."""
    return {"id": area.pk, "name": area.name, "icon": area.icon, "active": area.is_active}


@manager_required
@require_POST
def area_save(request, pk=None):
    """Create or change an area, from the dialog in a time range's area menu.

    Answers JSON rather than redirecting, and that is the reason it is a route
    of its own rather than part of the roster's Save: somebody adding a room
    half-way through planning a week must not have to save — or lose — the
    week to do it. An area is not part of one week anyway; it is a name and an
    icon every week shares, so it is written the moment the dialog says so.
    """
    area = get_object_or_404(Area, pk=pk) if pk else Area()
    form = AreaForm(request.POST, instance=area)
    if not form.is_valid():
        return JsonResponse(
            {"errors": {name: [str(e) for e in errors] for name, errors in form.errors.items()}},
            status=400,
        )
    area = form.save(commit=False)
    if not area.pk:
        last = Area.objects.order_by("-position").values_list("position", flat=True).first()
        area.position = (last or 0) + 1
    area.save()
    return JsonResponse(_area_data(area))


@manager_required
@require_POST
def area_delete(request, pk):
    """Delete an area nobody has used; refuse, and name the alternative, if
    anybody has.

    The same rule as for employees and leave types: the destructive version
    exists for the area created by a typo ten seconds ago and nothing else. An
    area any week has used is part of what that week says, so it is switched
    off instead — which stops it being offered and keeps every week it was in.
    """
    area = get_object_or_404(Area, pk=pk)
    if area.is_used:
        return JsonResponse({"error": _(
            "%(name)s has been used in the roster and cannot be deleted. Untick “in use” "
            "instead: that stops it being offered and keeps every week it was used in."
        ) % {"name": area.name}}, status=409)
    area.delete()
    return JsonResponse({"deleted": pk})
