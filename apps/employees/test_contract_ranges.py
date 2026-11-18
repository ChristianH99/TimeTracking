"""Contract ranges: a new range from a date, an optional way back, and editing.

The rule these hold: **two ranges made together are not linked**. "Back to the
previous hours from …" is asked once, when the new range is made, and what it
writes is an ordinary range holding a copy of the hours in force before. Editing
or removing either afterwards must leave the other exactly as it was.
"""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.employees.models import ContractPeriod

D = Decimal


def _post(manager_client, employee, valid_from, hours, period=None, **extra):
    url = (
        reverse("employees:contract-edit", args=[employee.pk, period.pk]) if period
        else reverse("employees:contract-change", args=[employee.pk])
    )
    data = {"valid_from": valid_from.isoformat(), "note": extra.pop("note", "")}
    for name, value in zip(
        ("hours_mon", "hours_tue", "hours_wed", "hours_thu", "hours_fri", "hours_sat", "hours_sun"),
        hours,
    ):
        data[name] = str(value)
    data.update({name: value.isoformat() if hasattr(value, "isoformat") else value
                 for name, value in extra.items()})
    return manager_client.post(url, data)


def _ranges(employee):
    return [
        (period.valid_from, period.weekly_hours)
        for period in ContractPeriod.objects.filter(employee=employee).order_by("valid_from")
    ]


class TestANewRangeWithAWayBack:
    def test_it_writes_two_ranges_and_the_second_is_the_old_hours(
        self, manager_client, org, anna,
    ):
        before = _ranges(anna)
        old_week = before[-1][1]
        start, back = dt.date(2027, 3, 1), dt.date(2027, 9, 1)
        response = _post(manager_client, anna, start, [4, 4, 4, 4, 4, 0, 0], revert_on=back)
        assert response.status_code == 302, response.context["form"].errors
        after = _ranges(anna)
        assert after[-2:] == [(start, D("20")), (back, old_week)]
        anna.forget_contracts()
        assert anna.hours_on_weekday(0, on=dt.date(2027, 6, 1)) == D("4")
        assert anna.hours_on_weekday(0, on=dt.date(2027, 9, 1)) == old_week / 5

    def test_without_a_way_back_there_is_one_range(self, manager_client, org, anna):
        count = len(_ranges(anna))
        _post(manager_client, anna, dt.date(2027, 3, 1), [4, 4, 4, 4, 4, 0, 0])
        assert len(_ranges(anna)) == count + 1

    def test_going_back_has_to_come_after(self, manager_client, org, anna):
        count = len(_ranges(anna))
        response = _post(manager_client, anna, dt.date(2027, 3, 1), [4, 4, 4, 4, 4, 0, 0],
                         revert_on=dt.date(2027, 3, 1))
        assert response.status_code == 200
        assert "revert_on" in response.context["form"].errors
        assert len(_ranges(anna)) == count

    def test_it_will_not_write_over_a_range_that_already_begins_then(
        self, manager_client, org, anna,
    ):
        anna.set_hours([6, 6, 6, 6, 6, 0, 0], valid_from=dt.date(2027, 9, 1))
        response = _post(manager_client, anna, dt.date(2027, 3, 1), [4, 4, 4, 4, 4, 0, 0],
                         revert_on=dt.date(2027, 9, 1))
        assert "revert_on" in response.context["form"].errors
        assert ContractPeriod.objects.get(employee=anna, valid_from=dt.date(2027, 9, 1)).weekly_hours == D("30")


class TestTheTwoAreNotLinked:
    def _made_together(self, manager_client, anna):
        _post(manager_client, anna, dt.date(2027, 3, 1), [4, 4, 4, 4, 4, 0, 0],
              revert_on=dt.date(2027, 9, 1))
        first = ContractPeriod.objects.get(employee=anna, valid_from=dt.date(2027, 3, 1))
        second = ContractPeriod.objects.get(employee=anna, valid_from=dt.date(2027, 9, 1))
        return first, second

    def test_editing_the_first_leaves_the_second(self, manager_client, org, anna):
        first, second = self._made_together(manager_client, anna)
        hours_before = second.weekly_hours
        response = _post(manager_client, anna, dt.date(2027, 4, 1), [5, 5, 5, 5, 5, 0, 0], period=first)
        assert response.status_code == 302
        first.refresh_from_db(); second.refresh_from_db()
        assert (first.valid_from, first.weekly_hours) == (dt.date(2027, 4, 1), D("25"))
        assert (second.valid_from, second.weekly_hours) == (dt.date(2027, 9, 1), hours_before)
        # Moved, not copied: there is no range left on the old date.
        assert not ContractPeriod.objects.filter(employee=anna, valid_from=dt.date(2027, 3, 1)).exists()

    def test_editing_the_second_leaves_the_first(self, manager_client, org, anna):
        first, second = self._made_together(manager_client, anna)
        _post(manager_client, anna, dt.date(2027, 10, 1), [3, 3, 3, 3, 3, 0, 0], period=second)
        first.refresh_from_db()
        assert (first.valid_from, first.weekly_hours) == (dt.date(2027, 3, 1), D("20"))

    def test_removing_one_leaves_the_other(self, manager_client, org, anna):
        first, second = self._made_together(manager_client, anna)
        manager_client.post(reverse("employees:contract-delete", args=[anna.pk, first.pk]))
        assert ContractPeriod.objects.filter(pk=second.pk).exists()

    def test_an_edit_cannot_land_on_another_ranges_date(self, manager_client, org, anna):
        first, second = self._made_together(manager_client, anna)
        response = _post(manager_client, anna, second.valid_from, [5, 5, 5, 5, 5, 0, 0], period=first)
        assert "valid_from" in response.context["form"].errors

    def test_the_edit_page_does_not_offer_a_way_back(self, manager_client, org, anna):
        first, _second = self._made_together(manager_client, anna)
        response = manager_client.get(reverse("employees:contract-edit", args=[anna.pk, first.pk]))
        assert "revert_on" not in response.context["form"].fields
        new = manager_client.get(reverse("employees:contract-change", args=[anna.pk]))
        assert "revert_on" in new.context["form"].fields

    def test_another_employees_range_is_not_reachable(self, manager_client, org, anna, cem):
        theirs = ContractPeriod.objects.filter(employee=cem).first()
        response = manager_client.get(reverse("employees:contract-edit", args=[anna.pk, theirs.pk]))
        assert response.status_code == 404


class TestDateBoxesKeepTheirValue:
    """The employee form posted back exactly as it rendered, in German, must
    not lose a date. It did: the date boxes were written in ``dd.mm.yyyy``,
    which ``<input type="date">`` cannot read, so they arrived empty."""

    def _rendered_value(self, html, name):
        import re

        match = re.search(rf'<input type="date" name="{name}"[^>]*>', html)
        assert match, f"no date box named {name}"
        value = re.search(r'value="([^"]*)"', match.group(0))
        return value.group(1) if value else ""

    def test_the_boxes_carry_iso_dates_in_german(self, manager_client, org, anna, settings):
        from django.utils import translation

        anna.started_on = dt.date(2025, 7, 15)
        anna.save()
        settings.LANGUAGE_CODE = "de"
        with translation.override("de"):
            html = manager_client.get(
                reverse("employees:edit", args=[anna.pk]), HTTP_ACCEPT_LANGUAGE="de",
            ).content.decode()
        assert self._rendered_value(html, "started_on") == "2025-07-15"

    def test_a_contract_range_opens_on_its_own_date(self, manager_client, org, anna):
        period = ContractPeriod.objects.filter(employee=anna).first()
        html = manager_client.get(
            reverse("employees:contract-edit", args=[anna.pk, period.pk]),
        ).content.decode()
        assert self._rendered_value(html, "valid_from") == period.valid_from.isoformat()
