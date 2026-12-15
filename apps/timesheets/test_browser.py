"""The day editor in a real browser.

The server's half of saving a day is pinned in ``test_month.py`` with the POST
a browser would send. This file checks the editor actually sends it, for the
cases where what is *left out* of the POST is the point.

Optional, like ``apps/roster/test_browser.py``, whose harness notes apply:

    uv run --with playwright pytest apps/timesheets/test_browser.py
"""

import datetime as dt
import os

import pytest
from django.test import Client

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

playwright_api = pytest.importorskip(
    "playwright.sync_api", reason="Playwright is not installed (uv run --with playwright ...)")

from apps.timesheets.models import DayRecord  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

DAY = dt.date(2025, 9, 1)  # past, no holiday, no clock change (test_month's september)


@pytest.fixture(scope="module")
def browser():
    channel = os.environ.get("ROSTER_BROWSER_CHANNEL", "msedge")
    with playwright_api.sync_playwright() as p:
        try:
            instance = p.chromium.launch(channel=channel, headless=True)
        except Exception as error:  # noqa: BLE001 - any launch failure means "no browser here"
            pytest.skip(f"no {channel} browser to drive: {error}")
        yield instance
        instance.close()


@pytest.fixture(autouse=True)
def unhashed_static(settings):
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture
def page(browser, live_server, anna):
    client = Client()
    client.force_login(anna.user)
    context = browser.new_context(locale="en-GB", viewport={"width": 1440, "height": 900})
    context.add_cookies([{
        "name": "sessionid", "value": client.cookies["sessionid"].value, "url": live_server.url,
    }])
    tab = context.new_page()
    problems = []
    tab.on("pageerror", lambda error: problems.append(str(error)))
    tab.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
    tab.live_server = live_server
    yield tab
    context.close()
    assert not problems, f"the page logged errors: {problems}"


class TestATypedBreakFromBeforeReasons:
    """Overrides made before the editor asked for a reason have none, and must
    stay saveable (CLAUDE.md). The editor once posted the break on every save,
    and the server rightly refused a typed break without a reason, so changing
    only the note of such a day was impossible."""

    @pytest.fixture
    def old_override(self, org, anna):
        record = DayRecord.objects.create(employee=anna, date=DAY)
        record.set_bookings([(dt.time(8), dt.time(17))])
        DayRecord.objects.filter(pk=record.pk).update(
            break_is_override=True, break_minutes=60, break_reason="")
        return record

    def test_changing_only_the_note_saves(self, page, old_override):
        page.goto(f"{page.live_server.url}/timesheet/?month={DAY:%Y-%m}")
        page.locator(f'tr[data-day="{DAY.isoformat()}"] [data-edit-day]').first.click()
        page.fill("[data-day-note]", "Elternabend")
        with page.expect_response(lambda r: "/timesheet/save/" in r.url) as answer:
            page.click("[data-day-save]")
        assert answer.value.status == 200
        record = DayRecord.objects.get(pk=old_override.pk)
        assert record.note == "Elternabend"
        assert record.break_is_override is True
        assert record.break_minutes == 60
        assert record.break_reason == ""

    def test_changing_the_break_still_asks_why(self, page, old_override):
        page.goto(f"{page.live_server.url}/timesheet/?month={DAY:%Y-%m}")
        page.locator(f'tr[data-day="{DAY.isoformat()}"] [data-edit-day]').first.click()
        page.fill("[data-break-amount]", "0:45")
        page.click("[data-day-save]")
        page.wait_for_timeout(300)
        assert page.locator("[data-break-why]").get_attribute("aria-invalid") == "true"
        assert DayRecord.objects.get(pk=old_override.pk).break_minutes == 60
