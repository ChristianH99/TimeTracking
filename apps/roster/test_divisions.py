"""Divisions: one roster each, a filter on the absence calendar, and a page.

The cases that matter are the ones where a division could leak into another:
saving one division's week must not see, overwrite or delete another's rows,
its list of people must be its own, and a new week must be drafted from its own
last week rather than from whichever division happened to plan most recently.
And the other direction: a house with no divisions must behave exactly as it
did before there were any.
"""

import datetime as dt

import pytest
from django.urls import reverse

from apps.employees.models import Division
from apps.roster.forms import cell_key
from apps.roster.models import PlannedWeek, Shift, TimeSlot
from apps.roster.tests import week_post

T = dt.time


@pytest.fixture
def creche(db):
    return Division.objects.create(name="Krippe")


@pytest.fixture
def club(db):
    return Division.objects.create(name="Hort")


def _plan(manager_client, monday, division=None):
    params = {"week": monday.isoformat()}
    if division is not None:
        params["division"] = division
    return manager_client.get(reverse("roster:plan"), params)


class TestAHouseWithoutDivisions:
    def test_there_is_one_grid_and_no_choice(self, manager_client, org, anna, monday):
        response = _plan(manager_client, monday)
        assert response.context["division"] is None
        assert response.context["division_choices"] == []
        names = {p["full"] for p in response.context["page_data"]["people"]}
        assert "Anna Test" in names


class TestEachDivisionHasItsOwnRoster:
    def test_the_first_division_is_shown_by_default(
        self, manager_client, org, anna, cem, monday, creche, club,
    ):
        anna.division = creche; anna.save()
        cem.division = club; cem.save()
        response = _plan(manager_client, monday)
        # Ordered by name: "Hort" before "Krippe".
        assert response.context["division"] == club
        keys = [choice["key"] for choice in response.context["division_choices"]]
        assert keys[:2] == [str(club.pk), str(creche.pk)]

    def test_the_list_offers_only_that_divisions_people(
        self, manager_client, org, anna, cem, monday, creche, club,
    ):
        anna.division = creche; anna.save()
        cem.division = club; cem.save()
        response = _plan(manager_client, monday, creche.pk)
        names = {p["full"] for p in response.context["page_data"]["people"]}
        assert "Anna Test" in names
        assert "Cem Test" not in names

    def test_saving_one_division_leaves_the_other_alone(
        self, manager_client, org, anna, cem, monday, creche, club,
    ):
        anna.division = creche; anna.save()
        cem.division = club; cem.save()
        other = TimeSlot.objects.create(week=monday, division=club, start=T(8), end=T(12))
        Shift.objects.create(employee=cem, date=monday, slot=other, start=T(8), end=T(12))

        data = week_post(
            monday,
            slots=[{"key": "new-1", "start": "07:00", "end": "13:00"}],
            places=[{"employee": anna.pk, "cell": cell_key("new-1", monday)}],
        )
        data["division"] = str(creche.pk)
        response = manager_client.post(reverse("roster:save"), data)
        assert response.status_code == 302
        assert f"division={creche.pk}" in response["Location"]

        assert TimeSlot.objects.filter(week=monday, division=creche).count() == 1
        assert TimeSlot.objects.filter(week=monday, division=club).count() == 1
        assert Shift.objects.filter(employee=cem, slot=other).exists()
        assert PlannedWeek.objects.filter(week=monday, division=creche).exists()
        assert not PlannedWeek.objects.filter(week=monday, division=club).exists()

    def test_a_new_week_is_drafted_from_its_own_division(
        self, manager_client, org, anna, monday, creche, club,
    ):
        anna.division = creche; anna.save()
        before = monday - dt.timedelta(days=14)
        TimeSlot.objects.create(week=before, division=creche, start=T(7), end=T(9))
        # The club planned more recently, and must not be what the creche copies.
        TimeSlot.objects.create(
            week=monday - dt.timedelta(days=7), division=club, start=T(14), end=T(17),
        )
        response = _plan(manager_client, monday, creche.pk)
        assert response.context["draft_source"] == before
        starts = [form.initial.get("start") for form in response.context["grid"].slots.forms]
        assert starts == [T(7)]

    def test_people_in_no_division_still_have_a_grid(
        self, manager_client, org, anna, cem, monday, creche,
    ):
        anna.division = creche; anna.save()
        response = _plan(manager_client, monday, "none")
        assert response.context["division"] is None
        names = {p["full"] for p in response.context["page_data"]["people"]}
        assert "Cem Test" in names
        assert "Anna Test" not in names


class TestTheDivisionsPage:
    def _post(self, manager_client, rows):
        data = {
            "division-TOTAL_FORMS": str(len(rows)),
            "division-INITIAL_FORMS": str(sum(1 for row in rows if row.get("id"))),
            "division-MIN_NUM_FORMS": "0", "division-MAX_NUM_FORMS": "1000",
        }
        for index, row in enumerate(rows):
            for name, value in row.items():
                data[f"division-{index}-{name}"] = str(value)
        return manager_client.post(reverse("employees:divisions"), data)

    def test_a_division_is_added(self, manager_client, org):
        self._post(manager_client, [{"name": "Krippe"}])
        assert list(Division.objects.values_list("name", flat=True)) == ["Krippe"]

    def test_removing_one_keeps_its_people(self, manager_client, org, anna, creche):
        anna.division = creche; anna.save()
        self._post(manager_client, [{"id": creche.pk, "name": "Krippe", "DELETE": "on"}])
        anna.refresh_from_db()
        assert anna.division is None
        assert not Division.objects.exists()

    def test_one_with_a_roster_is_refused(self, manager_client, org, monday, creche):
        TimeSlot.objects.create(week=monday, division=creche, start=T(8), end=T(9))
        self._post(manager_client, [{"id": creche.pk, "name": "Krippe", "DELETE": "on"}])
        assert Division.objects.filter(pk=creche.pk).exists()

    def test_an_ordinary_employee_is_turned_away(self, client, org, anna):
        assert client.get(reverse("employees:divisions")).status_code in (302, 403, 404)


class TestTheAbsenceCalendarOffersDivisions:
    def test_only_divisions_with_somebody_in_them(
        self, manager_client, org, anna, cem, creche, club,
    ):
        anna.division = creche; anna.save()
        response = manager_client.get(reverse("absences:calendar"))
        assert response.context["divisions"] == [creche]
        assert f'data-filter-division="{creche.pk}"' in response.content.decode()
