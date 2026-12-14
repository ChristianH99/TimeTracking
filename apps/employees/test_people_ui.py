"""The context the reworked People pages read: hours history, delete state,
the disclosure that opens by itself, and the accessible state of a refused form."""

import datetime as dt

from django.urls import reverse

from apps.employees.forms import EmployeeForm
from apps.employees.views import contract_history


class TestHoursHistory:
    def test_each_range_knows_the_day_it_ends(self, org, anna):
        anna.set_hours([4, 4, 4, 0, 0, 0, 0], valid_from=dt.date(2026, 3, 16))
        rows = contract_history(anna, today=dt.date(2026, 6, 1))
        assert [r["period"].valid_from for r in rows][0] == dt.date(2026, 3, 16)  # newest first
        newest, oldest = rows[0], rows[-1]
        assert newest["until"] is None and newest["is_current"]
        assert oldest["until"] == dt.date(2026, 3, 15) and not oldest["is_current"]

    def test_a_range_still_ahead_is_not_the_current_one(self, org, anna):
        anna.set_hours([4, 4, 4, 0, 0, 0, 0], valid_from=dt.date(2026, 3, 16))
        rows = contract_history(anna, today=dt.date(2026, 3, 1))
        assert rows[0]["is_future"] and not rows[0]["is_current"]
        assert rows[1]["is_current"]

    def test_days_carry_minutes_not_decimals(self, org, anna):
        anna.set_hours([7.5, 0, 0, 0, 0, 0, 0], valid_from=dt.date(2026, 3, 16))
        rows = contract_history(anna, today=dt.date(2026, 6, 1))
        assert rows[0]["minutes"] == 450
        assert rows[0]["days"][0][1] == 450


class TestTheContractPage:
    def test_delete_is_not_offered_once_something_is_recorded(self, manager_client, org, anna):
        from apps.timesheets.models import DayRecord

        DayRecord.objects.create(employee=anna, date=dt.date(2026, 3, 2))
        response = manager_client.get(reverse("employees:edit", args=[anna.pk]))
        assert response.context["has_records"] is True
        assert reverse("employees:delete", args=[anna.pk]) not in response.content.decode()

    def test_delete_is_offered_for_a_fresh_row(self, manager_client, org, cem):
        cem.days.all().delete()
        cem.absences.all().delete()
        cem.shifts.all().delete()
        response = manager_client.get(reverse("employees:edit", args=[cem.pk]))
        assert response.context["has_records"] is False
        assert reverse("employees:delete", args=[cem.pk]) in response.content.decode()

    def test_the_arrival_figures_open_when_they_hold_something(self, manager_client, org, anna):
        anna.opening_balance_minutes = 90
        anna.save()
        response = manager_client.get(reverse("employees:edit", args=[anna.pk]))
        assert response.context["opening_open"] is True

    def test_the_list_carries_each_weeks_hours_as_minutes(self, manager_client, org, anna):
        response = manager_client.get(reverse("employees:list"))
        row = next(r for r in response.context["rows"] if r["employee"].pk == anna.pk)
        assert row["weekly_minutes"] == int(anna.weekly_hours * 60)


class TestARefusedFormSaysWhichFieldAndWhere:
    def test_the_control_is_marked_and_pointed_at_its_error(self, org):
        form = EmployeeForm({"first_name": "", "username": ""})
        assert not form.is_valid()
        attrs = form.fields["first_name"].widget.attrs
        assert attrs["aria-invalid"] == "true"
        assert attrs["aria-describedby"].endswith("-error")
        assert "aria-invalid" not in form.fields["last_name"].widget.attrs
