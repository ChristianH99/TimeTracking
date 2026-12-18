"""The Time off calendar in a real browser: picking a range by tapping its
first and last day. Optional, with the harness of
``apps/timesheets/test_browser.py``:

    uv run --with playwright pytest apps/absences/test_browser.py
"""

import datetime as dt
import os

import pytest
from django.test import Client

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

playwright_api = pytest.importorskip(
    "playwright.sync_api", reason="Playwright is not installed (uv run --with playwright ...)")

pytestmark = pytest.mark.django_db(transaction=True)

YEAR = dt.date.today().year + 1  # a whole year ahead, so nothing is folded away
# The second Monday of September and that Friday: working days in every year
# and every Land, clear of any public holiday.
MON = dt.date(YEAR, 9, 8) + dt.timedelta(days=(7 - dt.date(YEAR, 9, 8).weekday()) % 7)
FRI = MON + dt.timedelta(days=4)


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
def page(browser, live_server, org, anna):
    client = Client()
    client.force_login(anna.user)
    context = browser.new_context(locale="en-GB", viewport={"width": 820, "height": 1180})
    context.add_cookies([{
        "name": "sessionid", "value": client.cookies["sessionid"].value, "url": live_server.url,
    }])
    tab = context.new_page()
    problems = []
    tab.on("pageerror", lambda error: problems.append(str(error)))
    tab.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
    tab.goto(f"{live_server.url}/absences/?year={YEAR}")
    yield tab
    context.close()
    assert not problems, f"the page logged errors: {problems}"


def _day(page, date):
    return page.locator(f'button[data-date="{date.isoformat()}"]')


class TestChoosingARangeOnTheCalendar:
    """The first click marks a day, the pointer previews the range, and the
    second click opens the dialog on it with the range still drawn behind.
    The dialog used to open on the first tap and cover the calendar, so a week
    was booked by typing its end into a box beside the very days it named."""

    def _banded(self, page):
        return page.locator("td.in-range").count()

    def test_the_first_tap_opens_nothing_and_says_what_comes_next(self, page):
        _day(page, MON).click()
        assert page.locator("[data-book-modal]").is_hidden()
        assert page.locator("[data-pick-bar]").is_visible()
        assert "is-picked" in _day(page, MON).get_attribute("class")

    def test_the_pointer_previews_the_range(self, page):
        _day(page, MON).click()
        _day(page, FRI).hover()
        assert self._banded(page) == 5
        page.mouse.move(1, 1)
        assert self._banded(page) == 0, "leaving the calendar takes the preview away"

    @pytest.mark.parametrize("backwards", [False, True])
    def test_the_second_tap_opens_the_dialog_on_the_range(self, page, backwards):
        for day in ((FRI, MON) if backwards else (MON, FRI)):
            _day(page, day).click()
        assert page.locator("[data-book-modal]").is_visible()
        assert page.locator("[data-pick-bar]").is_hidden()
        assert self._banded(page) == 5, "the range is still drawn behind the dialog"
        assert page.locator("[data-book-start]").input_value() == MON.isoformat()
        assert page.locator("[data-book-end]").input_value() == FRI.isoformat()
        assert page.locator("[data-book-title]").inner_text() == f"{MON:%d.%m.%Y} to {FRI:%d.%m.%Y}"
        assert page.locator("[data-book-halfday]").is_disabled()

    def test_closing_the_dialog_lets_go_of_the_range(self, page):
        _day(page, MON).click()
        _day(page, FRI).click()
        page.keyboard.press("Escape")
        assert page.locator("[data-book-modal]").is_hidden()
        assert self._banded(page) == 0
        assert page.locator(".is-picked").count() == 0
        _day(page, MON + dt.timedelta(days=7)).click()
        assert page.locator("[data-book-modal]").is_hidden(), "the next tap starts a new range"
        assert page.locator(".is-picked").count() == 1

    @pytest.mark.parametrize("how", ["twice", "button"])
    def test_one_day(self, page, how):
        _day(page, MON).click()
        if how == "twice":
            _day(page, MON).click()
        else:
            page.click("[data-pick-one]")
        assert page.locator("[data-book-modal]").is_visible()
        assert page.locator("[data-book-start]").input_value() == MON.isoformat()
        assert page.locator("[data-book-end]").input_value() == MON.isoformat()
        assert page.locator("[data-book-halfday]").is_enabled()

    def test_escape_lets_go_of_the_first_day(self, page):
        first = _day(page, MON)
        first.click()
        page.keyboard.press("Escape")
        assert page.locator("[data-pick-bar]").is_hidden()
        assert "is-picked" not in first.get_attribute("class")
        assert page.evaluate("document.activeElement.dataset.date") == MON.isoformat()
