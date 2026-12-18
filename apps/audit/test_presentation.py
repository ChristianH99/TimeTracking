"""How an entry is shown: the record by its own name, values as a person reads
them. The stored entry is untouched; only the page's copy changes."""

from django.apps import apps
from django.utils.text import capfirst

from apps.audit.models import AuditAction, AuditEntry
from apps.audit.views import _present


def _label(model, field):
    return capfirst(str(apps.get_model(model)._meta.get_field(field).verbose_name))


def _entry(**kwargs):
    return AuditEntry(action=AuditAction.CHANGED, actor_label="Ben", **kwargs)


def test_the_record_is_named_by_its_model_not_its_path():
    entry = _present(_entry(subject="employees.Employee"))
    assert entry.record_label == "Employee"


def test_an_unknown_model_falls_back_to_what_is_stored():
    entry = _present(_entry(subject="gone.Thing", changes={"x": ["1", "2"]}))
    assert entry.record_label == "gone.Thing"
    assert entry.rows == [("X", "1", "2")]


def test_booleans_and_dates_are_made_readable_but_text_is_left_alone():
    entry = _present(_entry(
        subject="employees.Employee",
        changes={
            "is_active": ["yes", "no"],
            "started_on": ["2026-03-01", ""],
            "first_name": ["yes", "no"],
        },
    ))
    rows = {label: (old, new) for label, old, new in entry.rows}
    assert rows[_label("employees.Employee", "is_active")] == ("yes", "no")
    assert rows[_label("employees.Employee", "started_on")] == ("01.03.2026", "")
    assert rows[_label("employees.Employee", "first_name")] == ("yes", "no")


def test_a_redacted_value_stays_redacted():
    entry = _present(_entry(subject="accounts.SSOConfig", changes={"client_secret": ["••••••", "••••••"]}))
    assert all(v == "••••••" for _l, o, n in entry.rows for v in (o, n))


def test_my_history_page_renders_with_and_without_entries(client, anna):
    from django.urls import reverse

    client.force_login(anna.user)
    assert client.get(reverse("audit:mine")).status_code == 200
    AuditEntry.objects.create(
        action=AuditAction.CHANGED, actor_label="Ben", employee=anna,
        employee_label="Anna", subject="employees.Employee",
        changes={"is_active": ["yes", "no"]},
    )
    body = client.get(reverse("audit:mine")).content.decode()
    assert "Ben" in body and "audit-change" in body


def test_a_stored_choice_is_shown_by_its_label():
    """"manual" and "roster" are codes; the page says what they mean. A code the
    field no longer offers is left exactly as it was written."""
    entry = _present(_entry(
        subject="timesheets.DayRecord",
        changes={"source": ["roster", "manual"], "note": ["roster", "x"]},
    ))
    rows = {label: (old, new) for label, old, new in entry.rows}
    assert rows[_label("timesheets.DayRecord", "source")] == ("confirmed as rostered", "entered by hand")
    assert rows[_label("timesheets.DayRecord", "note")] == ("roster", "x")


def test_a_stored_moment_is_shown_on_the_entry_s_clock(settings):
    """Values are written from the database, which holds UTC, and say nothing
    about a zone; the entry's own time is shown in local time. Shown raw, one
    line read 22:48 and the next 21:48 about the same moment. In winter
    Berlin is an hour ahead and in summer two."""
    from django.utils import timezone

    settings.TIME_ZONE = "Europe/Berlin"
    with timezone.override("Europe/Berlin"):
        entry = _present(_entry(
            subject="absences.Absence",
            changes={"requested_at": ["", "2026-12-16 21:48"],
                     "decided_at": ["2026-07-01 08:00", ""]},
        ))
    rows = {label: (old, new) for label, old, new in entry.rows}
    assert rows[_label("absences.Absence", "requested_at")] == ("", "16.12.2026 22:48")
    assert rows[_label("absences.Absence", "decided_at")] == ("01.07.2026 10:00", "")


def test_a_moment_is_written_with_its_zone_and_shown_on_the_local_clock(settings):
    """New entries say which clock a moment was read on; older ones without
    the marker are read as the UTC they always were."""
    import datetime as dt

    from django.utils import timezone

    from apps.audit.models import value_as_text

    moment = dt.datetime(2026, 12, 16, 22, 48, tzinfo=dt.timezone(dt.timedelta(hours=1)))
    assert value_as_text(moment) == "2026-12-16 21:48 UTC"
    settings.TIME_ZONE = "Europe/Berlin"
    with timezone.override("Europe/Berlin"):
        entry = _present(_entry(
            subject="absences.Absence",
            changes={"requested_at": ["2026-12-16 21:48", "2026-12-16 21:48 UTC"]},
        ))
    assert entry.rows[0][1:] == ("16.12.2026 22:48", "16.12.2026 22:48")
