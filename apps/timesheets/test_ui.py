"""The backend half of the UI overhaul (docs/design.md, D9 to D17).

Small changes the interface needed, held here so they cannot drift:

* the Times cell reads a day as In/Out pairs (`_pairs`), and the save answer
  carries each changed cell **rendered by the page's own partials**, so a cell
  looks the same after a save as after a reload (D12);
* the save answer says which days still wait for times, which the count above
  the table follows;
* the Time off page leads with the open requests and a proportion bar, and its
  ranges are written "to", never with a dash;
* Help exists, behind the login, for everybody;
* `OrgSettings.day_start` is no longer offered on the settings form.
"""

import datetime as dt

import pytest

from apps.absences.models import Absence, AbsenceKind, RequestStatus
from apps.timesheets.views import _pairs


def _booking(kind, text):
    return {"kind": kind, "time": dt.time(*map(int, text.split(":")))}


class TestPairs:
    def test_comings_and_goings_become_lines(self):
        bookings = [_booking("in", "08:00"), _booking("out", "12:30"),
                    _booking("in", "13:00"), _booking("out", "16:30")]
        assert _pairs(bookings) == [
            {"start": "08:00", "end": "12:30"}, {"start": "13:00", "end": "16:30"},
        ]

    def test_a_trailing_coming_is_a_line_still_running(self):
        assert _pairs([_booking("in", "22:00")]) == [{"start": "22:00", "end": None}]

    def test_nothing_is_nothing(self):
        assert _pairs([]) == []


@pytest.fixture
def september():
    return dt.date(2025, 9, 1)


def _save(client, day, times, kinds):
    key = day.isoformat()
    return client.post(f"/timesheet/save/{key}/", {
        "month": day.strftime("%Y-%m"),
        f"time-{key}": times, f"kind-{key}": kinds,
        f"correction-{key}": "", f"why-{key}": "", f"note-{key}": "",
    })


class TestTheSaveAnswerCarriesRenderedCells:
    def test_every_row_has_its_cells(self, org, anna, september, client):
        response = _save(client, september, ["08:00", "16:30"], ["in", "out"])
        assert response.status_code == 200
        rows = response.json()["month"]["rows"]
        assert len(rows) == 30
        for row in rows:
            assert set(row["cells"]) == {
                "times", "extra", "break", "correction", "worked", "diff", "balance",
            }

    def test_the_saved_day_is_drawn_as_its_pair(self, org, anna, september, client):
        rows = _save(client, september, ["08:00", "16:30"], ["in", "out"]).json()["month"]["rows"]
        day = next(row for row in rows if row["date"] == september.isoformat())
        assert "08:00" in day["cells"]["times"] and "16:30" in day["cells"]["times"]
        assert "data-edit-day" in day["cells"]["times"]
        assert day["has_record"] is True
        assert day["awaiting"] is False

    def test_the_cells_are_the_partials_the_page_renders(self, org, anna, september, client):
        """The month page and the save answer draw one day the same way."""
        rows = _save(client, september, ["08:00", "16:30"], ["in", "out"]).json()["month"]["rows"]
        cell = next(row for row in rows if row["date"] == september.isoformat())["cells"]["times"]
        page = client.get(f"/timesheet/?month={september:%Y-%m}").content.decode()
        assert cell.strip() in page

    def test_a_running_line_says_so(self, org, anna, september, client):
        rows = _save(client, september, ["22:00"], ["in"]).json()["month"]["rows"]
        day = next(row for row in rows if row["date"] == september.isoformat())
        assert "running" in day["cells"]["times"]

    def test_text_in_a_cell_is_escaped(self, org, anna, september, client):
        key = september.isoformat()
        response = client.post(f"/timesheet/save/{key}/", {
            "month": september.strftime("%Y-%m"),
            f"time-{key}": ["08:00", "12:00"], f"kind-{key}": ["in", "out"],
            f"correction-{key}": "", f"why-{key}": "",
            f"note-{key}": "<script>x</script>",
        })
        day = next(r for r in response.json()["month"]["rows"] if r["date"] == key)
        assert "<script>" not in day["cells"]["extra"]
        assert "&lt;script&gt;" in day["cells"]["extra"]


class TestTimeOff:
    def test_open_requests_come_first_and_ranges_say_to(self, org, anna, client):
        year = dt.date.today().year + 1
        Absence.objects.create(
            employee=anna, kind=AbsenceKind.HOLIDAY, status=RequestStatus.REQUESTED,
            start_date=dt.date(year, 3, 2), end_date=dt.date(year, 3, 4),
        )
        response = client.get(f"/absences/?year={year}")
        assert response.status_code == 200
        assert [a.pk for a in response.context["open_requests"]]
        page = response.content.decode()
        assert "02.03. to 04.03." in page
        assert " – " not in page

    def test_the_bar_is_proportional_and_never_over_full(self, org, anna, client):
        bar = client.get("/absences/").context["leave_bar"]
        assert bar is not None
        assert 0 <= bar["approved"] <= 100
        assert bar["approved"] + bar["waiting"] <= 100.0001


class TestHelp:
    def test_everybody_signed_in_can_read_it(self, org, anna, client):
        response = client.get("/help/")
        assert response.status_code == 200
        assert 'id="timesheet"' in response.content.decode()

    def test_it_needs_a_login(self, anon, db):
        response = anon.get("/help/")
        assert response.status_code == 302


def test_the_settings_form_no_longer_offers_day_start():
    from apps.organisation.forms import OrgSettingsForm
    assert "day_start" not in OrgSettingsForm.base_fields
