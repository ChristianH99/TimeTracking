"""A small kindergarten, so the app can be looked at rather than described.

Refuses to run with ``DEBUG`` off, and never touches a row it did not create.

The five contracts are chosen to cover the cases that *differ*, not to look
plausible — a seed where everybody works Monday to Friday hides every rule this
app has:

* **Anna** — five days, full time. The denominator everything else is measured
  against.
* **Ben** — four days, no Wednesday. His leave is four fifths of Anna's, and a
  Wednesday off costs him nothing. He is the manager.
* **Cem** — three days of unequal length (8, 8, 4). The case a "20 hours a week"
  field cannot express, and the reason the contract is seven columns.
* **Dilan** — five short days. Same working *days* as Anna and half the hours,
  so her leave is the same as Anna's — which is the pro-rata-by-days rule, and
  the thing that looks wrong until you know why.
* **Eva** — two days, and no account. She is what a roster looks like before
  somebody has ever signed in: the contract carries her directory name and the
  link is made the first time a token arrives with it.

The seeded week deliberately contains a day whose entered hours differ from the
roster, an overridden break, an approved holiday, a pending request and a sick
day. Every one of those is a state with its own rendering, and a seed without
them is a seed that makes the app look simpler than it is.
"""

import datetime as dt
from decimal import Decimal

from django.conf import settings as django_settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from apps.absences.models import Absence, AbsenceKind, BankHoliday, RequestStatus
from apps.employees.models import Employee, SpecialLeaveGrant
from apps.organisation.models import (
    DEFAULT_BREAK_RULES, AssignmentMode, BreakRule, Land, OrgSettings,
    SpecialLeaveThreshold, SpecialLeaveType,
)
from apps.roster.models import (
    Area, AreaIcon, CellNote, PlannedWeek, Shift, TimeSlot, planned_spans,
)
from apps.timesheets.models import DayRecord, EntrySource, WorkSegment, week_monday

PASSWORD = "timetracking-dev-pass"

# How many weeks before this one are rostered. Enough to cover the whole of the
# previous month, which is where the history starts (`_went_live`), so the
# timesheet opens on a month with a history and a locked month exists to look at.
HISTORY_WEEKS = 9


def _went_live():
    """The first of the previous month: the day the demo app "went live"."""
    first_of_this = dt.date.today().replace(day=1)
    return (first_of_this - dt.timedelta(days=1)).replace(day=1)


class Command(BaseCommand):
    help = "Create a demo organisation. DEBUG only."

    def handle(self, *args, **options):
        if not django_settings.DEBUG:
            raise CommandError(
                "seed_demo refuses to run with DEBUG off. It creates accounts with a "
                "known password."
            )

        # Worked out first, because the contracts need it: the opening balances
        # are dated at this week's Monday, which is the week the seed records.
        monday = week_monday(dt.date.today())

        settings = self._settings()
        types = self._leave_types()
        people = self._people(types, monday)
        self._holidays(settings)
        for weeks_back in range(HISTORY_WEEKS, -1, -1):
            self._roster(people, monday - dt.timedelta(weeks=weeks_back))
        self._timesheets(people, monday, settings)
        self._absences(people, types, monday)
        self._history(people, types, monday, settings)

        self.stdout.write(self.style.SUCCESS(
            f"Seeded. Sign in as anna / {PASSWORD} (employee, full time), "
            f"ben / {PASSWORD} (manager), or admin / {PASSWORD} (superuser)."
        ))

    # -- the rules -------------------------------------------------------

    def _settings(self):
        settings = OrgSettings.current()
        settings.full_time_days_per_week = 5
        settings.full_time_leave_days = Decimal("30.0")
        settings.land = Land.BW
        settings.day_start = dt.time(7, 30)
        settings.save()
        if not settings.break_rules.exists():
            BreakRule.objects.bulk_create([
                BreakRule(settings=settings, over_minutes=over, break_minutes=length)
                for over, length in DEFAULT_BREAK_RULES
            ])
        return settings

    def _leave_types(self):
        """One of each assignment mode, because the three give different answers
        and a seed with only the obvious one shows nothing."""
        birthday, _ = SpecialLeaveType.objects.get_or_create(
            name="Geburtstag",
            defaults={"mode": AssignmentMode.FIXED, "days": Decimal("1.0")},
        )
        long_service, _ = SpecialLeaveType.objects.get_or_create(
            name="Jubiläumstage",
            defaults={"mode": AssignmentMode.PRO_RATA, "days": Decimal("3.0")},
        )
        training, created = SpecialLeaveType.objects.get_or_create(
            name="Fortbildung",
            defaults={"mode": AssignmentMode.THRESHOLD, "days": Decimal("0")},
        )
        if created:
            # "Five days a week gets two, three days gets one" — and by
            # implication two days a week gets none, which is exactly what a
            # step table is for and what a pro-rata rule could not express.
            SpecialLeaveThreshold.objects.bulk_create([
                SpecialLeaveThreshold(leave_type=training, min_days_per_week=3, days=Decimal("1.0")),
                SpecialLeaveThreshold(leave_type=training, min_days_per_week=5, days=Decimal("2.0")),
            ])
        return {"birthday": birthday, "long_service": long_service, "training": training}

    # -- the people ------------------------------------------------------

    def _people(self, types, monday):
        self._account("admin", "Admin", superuser=True)

        people = {}
        # The local account name and the *directory* name are deliberately
        # different here — `anna` signs in locally, `anna.berger` is what LDAP
        # calls her — because that is the shape in the real deployment and a
        # seed where the two are equal would hide every place the app has to
        # know which is which.
        # The last two columns are what somebody *arrived* with: minutes of
        # hours, and days of leave. Two of the five carry a figure and in
        # opposite directions, because a seed where everybody starts at nought
        # hides the feature entirely and one where everybody starts in credit
        # hides the sign.
        contracts = [
            # local account, first, last, directory name, manager, the seven
            # days, opening minutes, opening leave days
            ("anna", "Anna", "Berger", "anna.berger", False, [8, 8, 8, 8, 8, 0, 0], 0, "0"),
            ("ben", "Ben", "Kraus", "ben.kraus", True, [8, 8, 0, 8, 8, 0, 0], 0, "0"),
            # Came across from another branch with hours in hand and leave not
            # yet taken — the ordinary case this exists for.
            ("cem", "Cem", "Yilmaz", "cem.yilmaz", False, [8, 8, 4, 0, 0, 0, 0], 14 * 60, "6.0"),
            # And the other direction: started in debit, which a field that only
            # took a positive number could not express.
            ("dilan", "Dilan", "Roth", "dilan.roth", False, [4, 4, 4, 4, 4, 0, 0], -3 * 60 - 30, "0"),
            # No account at all: what a roster looks like before somebody has
            # ever signed in, which is the state the whole nullable
            # Employee.user exists for.
            (None, "Eva", "Lang", "eva.lang", False, [0, 0, 6, 6, 0, 0, 0], 0, "0"),
        ]

        for (username, first, last, directory_name, manager, hours,
             opening_minutes, opening_leave) in contracts:
            user = self._account(username, first) if username else None
            employee, _created = Employee.objects.get_or_create(
                username=directory_name,
                defaults={
                    "first_name": first, "last_name": last,
                    "is_manager": manager, "user": user,
                    "started_on": dt.date.today() - dt.timedelta(days=400),
                },
            )
            employee.first_name, employee.last_name = first, last
            employee.is_manager, employee.user = manager, user
            employee.opening_balance_minutes = opening_minutes
            employee.opening_leave_days = Decimal(opening_leave)
            # **This week's Monday, not the day they started.** That is not a
            # fudge to make the demo look tidy — it is the real deployment
            # story, and the one the field exists for: these people have been
            # employed for over a year, and the app has been recording since
            # Monday. Dating the opening figure at their start date would ask
            # the running balance to account for four hundred days nobody
            # entered, and report everybody as two thousand hours short.
            #
            # An opening balance *is* the summary of everything before the app,
            # agreed with them. This is what that looks like. The app "went
            # live" HISTORY_WEEKS before this week, which is where the seeded
            # history starts.
            employee.opening_balance_on = _went_live()
            employee.save()
            # The hours are a `ContractPeriod`, not seven columns on Employee.
            # setattr-ing `hours_mon` here used to work and now silently sets a
            # Python attribute that `save` ignores — which seeded everybody with
            # no contract at all and rendered as a demo full of zeros.
            employee.set_hours(
                [Decimal(str(value)) for value in hours],
                valid_from=employee.started_on,
            )
            people[first.lower()] = employee

        # Everybody gets the birthday; the three-day and five-day people get the
        # threshold type, so the list shows 2, 1 and 0 side by side.
        for employee in people.values():
            SpecialLeaveGrant.objects.get_or_create(
                employee=employee, leave_type=types["birthday"])
        for name in ("anna", "ben", "cem"):
            SpecialLeaveGrant.objects.get_or_create(
                employee=people[name], leave_type=types["training"])
        SpecialLeaveGrant.objects.get_or_create(
            employee=people["anna"], leave_type=types["long_service"])

        return people

    def _account(self, username, first, superuser=False):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"first_name": first,
                      "is_staff": superuser, "is_superuser": superuser},
        )
        if created:
            user.set_password(PASSWORD)
            user.save()
        return user

    def _holidays(self, settings):
        year = dt.date.today().year
        for target in (year, year + 1):
            if not BankHoliday.objects.filter(date__year=target).exists():
                BankHoliday.generate(target, settings.land)

    # -- the week --------------------------------------------------------

    def _roster(self, people, monday):
        """The week as a grid: an early slot, the morning in two groups, lunch,
        the afternoon in three areas, and a late slot.

        Deliberately not tidy. Cem works a split day on the Monday (morning,
        then the late slot) because that is a kindergarten's commonest shape;
        Dilan starts at 07:30 inside the 07:00 slot, which is the case the
        "(07:30)" on a name exists for; and Eva is on the grid only on her two
        days. A seed where everybody fills every slot hides the list of people
        not yet placed, which is half the page.
        """
        if TimeSlot.objects.filter(week=monday).exists() or PlannedWeek.objects.filter(week=monday).exists():
            return
        sun, _ = Area.objects.get_or_create(name="Sonnengruppe", defaults={"icon": AreaIcon.SUN, "position": 1})
        moon, _ = Area.objects.get_or_create(name="Mondgruppe", defaults={"icon": AreaIcon.MOON, "position": 2})
        garden, _ = Area.objects.get_or_create(name="Garten", defaults={"icon": AreaIcon.TREE, "position": 3})

        def slot(start, end, *areas):
            row = TimeSlot.objects.create(week=monday, start=start, end=end)
            row.areas.set(areas)
            return row

        early = slot(dt.time(7, 0), dt.time(8, 0))
        morning = slot(dt.time(8, 0), dt.time(12, 0), sun, moon)
        lunch = slot(dt.time(12, 0), dt.time(12, 30))
        afternoon = slot(dt.time(12, 30), dt.time(15, 0), sun, moon, garden)
        late = slot(dt.time(15, 0), dt.time(17, 0))

        shifts = []
        notes = []
        for offset in range(5):
            day = monday + dt.timedelta(days=offset)
            notes.append(CellNote(slot=lunch, date=day, text="Mittagspause"))

            def put(name, row, area=None, start=None, end=None):
                employee = people[name]
                if not employee.works_on(day):
                    return
                shifts.append(Shift(
                    employee=employee, date=day, slot=row, area=area,
                    start=start or row.start, end=end or row.end,
                ))

            if offset == 0:
                # Cem's split day: in for the morning, back for the late slot.
                put("cem", early)
                put("cem", morning, sun)
                put("cem", late)
            else:
                put("cem", early)
                put("cem", morning, sun)
                put("cem", lunch)
                put("cem", afternoon, garden)
            put("anna", morning, moon)
            put("anna", lunch)
            put("anna", afternoon, moon)
            put("anna", late, end=dt.time(16, 30))
            put("ben", morning, sun)
            put("ben", lunch)
            put("ben", afternoon, sun)
            put("dilan", early, start=dt.time(7, 30))
            put("dilan", morning, moon, end=dt.time(11, 30))
            put("eva", afternoon, garden)
            put("eva", late)
        Shift.objects.bulk_create(shifts)
        CellNote.objects.bulk_create(notes)
        PlannedWeek.objects.get_or_create(week=monday)

    def _timesheets(self, people, monday, settings):
        """Three states on purpose: confirmed as rostered, entered and
        different, and an overridden break."""
        rules = list(settings.break_rules.all())
        anna = people["anna"]
        for offset in (0, 1):
            day = monday + dt.timedelta(days=offset)
            if DayRecord.objects.filter(employee=anna, date=day).exists():
                continue
            DayRecord.from_shifts(
                anna, day, planned_spans(anna, day, day).get(day, []),
                by=anna.user, settings=settings, rules=rules,
            )

        # Ben stayed 90 minutes late on the Monday, so his day differs from the
        # roster — the one line a manager reads first on the team page.
        ben = people["ben"]
        day = monday
        if not DayRecord.objects.filter(employee=ben, date=day).exists():
            record = DayRecord.objects.create(
                employee=ben, date=day, source=EntrySource.MANUAL,
                note="Elterngespräch danach",
            )
            WorkSegment.objects.create(day=record, position=0,
                                       start=dt.time(7, 30), end=dt.time(17, 30))
            record.refresh_from_db()
            record.apply_break_rules(settings=settings, rules=rules)
            record.save()

        # Cem took an hour rather than the 45 minutes the rules give. Amber on
        # every page that shows it, which is the whole point of the column.
        cem = people["cem"]
        if not DayRecord.objects.filter(employee=cem, date=monday).exists():
            record = DayRecord.objects.create(
                employee=cem, date=monday, source=EntrySource.MANUAL,
                break_minutes=60, break_is_override=True,
            )
            WorkSegment.objects.create(day=record, position=0,
                                       start=dt.time(7, 30), end=dt.time(11, 30))
            WorkSegment.objects.create(day=record, position=1,
                                       start=dt.time(14, 0), end=dt.time(18, 0))

    def _absences(self, people, types, monday):
        if Absence.objects.exists():
            return
        # Approved holiday, next week.
        Absence.objects.create(
            employee=people["dilan"], kind=AbsenceKind.HOLIDAY,
            start_date=monday + dt.timedelta(days=7),
            end_date=monday + dt.timedelta(days=11),
            status=RequestStatus.APPROVED, reason="Kurzurlaub",
        )
        # Waiting for a decision, so the manager's page has something on it.
        Absence.objects.create(
            employee=people["cem"], kind=AbsenceKind.HOLIDAY,
            start_date=monday + dt.timedelta(days=14),
            end_date=monday + dt.timedelta(days=18),
            status=RequestStatus.REQUESTED, reason="Familienbesuch",
        )
        # Special leave against a named entitlement.
        Absence.objects.create(
            employee=people["anna"], kind=AbsenceKind.SPECIAL,
            special_type=types["training"],
            start_date=monday + dt.timedelta(days=21),
            end_date=monday + dt.timedelta(days=22),
            status=RequestStatus.REQUESTED, reason="Sprachförderung",
        )
        # Sickness, approved. It was requested and decided like any absence;
        # it costs no leave.
        Absence.objects.create(
            employee=people["eva"], kind=AbsenceKind.SICK,
            start_date=monday + dt.timedelta(days=2),
            end_date=monday + dt.timedelta(days=3),
            status=RequestStatus.APPROVED,
        )

    # -- the weeks before this one -----------------------------------------

    def _history(self, people, types, monday, settings):
        """Five weeks of an app in use, with one of every state the timesheet
        and the Time off page can draw.

        Most days were confirmed as rostered, which is what a real month looks
        like and what makes the exceptions findable. Then, on purpose:

        * two days last week nobody has answered yet (the "missing" marker),
        * a day entered longer than rostered, with a note,
        * a correction with its reason,
        * a break typed by hand, with its reason,
        * a day over ten hours, and a night with less than eleven hours' rest
          after it (§3, §5 ArbZG: flagged, never refused),
        * an approved holiday, a half day, a sick day waiting for a decision,
          and an approved holiday somebody has asked to cancel,
        * the month before the history began, locked,
        * and Ben's shift running now, so the topbar shows clocking.

        Idempotent like the rest: it does nothing once Anna has any record
        before this week.
        """
        from apps.timesheets.models import DayLock

        anna, ben, cem, dilan = (people[n] for n in ("anna", "ben", "cem", "dilan"))
        start = _went_live()
        if DayRecord.objects.filter(employee=anna, date__lt=monday).exists():
            return
        rules = list(settings.break_rules.all())
        today = dt.date.today()

        # The absences first, so a day somebody was away is not also filled in.
        week = lambda n: monday - dt.timedelta(weeks=n)  # noqa: E731
        Absence.objects.create(
            employee=anna, kind=AbsenceKind.HOLIDAY,
            start_date=week(4) + dt.timedelta(days=1), end_date=week(4) + dt.timedelta(days=3),
            status=RequestStatus.APPROVED, reason="Herbstferien",
        )
        Absence.objects.create(
            employee=anna, kind=AbsenceKind.HOLIDAY, is_half_day=True,
            start_date=week(3) + dt.timedelta(days=4), end_date=week(3) + dt.timedelta(days=4),
            status=RequestStatus.APPROVED,
        )
        Absence.objects.create(
            employee=anna, kind=AbsenceKind.SICK,
            start_date=week(1) + dt.timedelta(days=3), end_date=week(1) + dt.timedelta(days=3),
            status=RequestStatus.REQUESTED,
        )
        Absence.objects.create(
            employee=anna, kind=AbsenceKind.HOLIDAY,
            start_date=monday + dt.timedelta(weeks=4), end_date=monday + dt.timedelta(weeks=4, days=2),
            status=RequestStatus.CANCELLING, reason="Umzug",
        )
        Absence.objects.create(
            employee=dilan, kind=AbsenceKind.SICK,
            start_date=week(2), end_date=week(2) + dt.timedelta(days=1),
            status=RequestStatus.APPROVED,
        )
        Absence.objects.create(
            employee=cem, kind=AbsenceKind.OVERTIME,
            start_date=week(2) + dt.timedelta(days=1), end_date=week(2) + dt.timedelta(days=1),
            status=RequestStatus.APPROVED,
        )

        away = {
            (absence.employee_id, day)
            for absence in Absence.objects.filter(start_date__lte=monday)
            for day in absence.dates()
        }
        missing = {week(1) + dt.timedelta(days=1), week(1) + dt.timedelta(days=2)}

        day = start
        while day < monday:
            for person in (anna, ben, cem, dilan):
                if (person.pk, day) in away or (person is anna and day in missing):
                    continue
                shifts = planned_spans(person, day, day).get(day, [])
                if shifts and not DayRecord.objects.filter(employee=person, date=day).exists():
                    DayRecord.from_shifts(person, day, shifts, by=person.user,
                                          settings=settings, rules=rules)
            day += dt.timedelta(days=1)

        def entered(person, date, segments, note="", **fields):
            DayRecord.objects.filter(employee=person, date=date).delete()
            record = DayRecord.objects.create(
                employee=person, date=date, source=EntrySource.MANUAL, note=note, **fields,
            )
            for position, (begin, end) in enumerate(segments):
                WorkSegment.objects.create(day=record, position=position, start=begin, end=end)
            record.refresh_from_db()
            if not record.break_is_override:
                record.apply_break_rules(settings=settings, rules=rules)
            record.save()
            return record

        t = dt.time
        # Longer than rostered, and said why.
        entered(anna, week(1), [(t(8, 0), t(17, 15))], note="Elternabend vorbereitet")
        # A correction: an hour that was worked and never clocked.
        entered(anna, week(2) + dt.timedelta(days=2), [(t(8, 0), t(16, 30))],
                correction_minutes=45, correction_reason="Fortbildung online am Abend")
        # A break typed by hand, with the reason the month's pop-up asks for.
        entered(anna, week(2) + dt.timedelta(days=3), [(t(8, 0), t(16, 30))],
                break_minutes=45, break_is_override=True,
                break_reason="Arzttermin in der Mittagspause")
        # Over ten hours, and then too little rest before the next morning.
        entered(anna, week(3) + dt.timedelta(days=1), [(t(7, 0), t(13, 0)), (t(14, 0), t(22, 0))],
                note="Sommerfest aufgebaut")
        entered(anna, week(3) + dt.timedelta(days=2), [(t(7, 0), t(15, 30))])

        # The month the history started in, locked as a manager would at month
        # end.
        first_of_this = today.replace(day=1)
        last_of_previous = first_of_this - dt.timedelta(days=1)
        first_of_previous = last_of_previous.replace(day=1)
        if start <= last_of_previous:
            days = [first_of_previous + dt.timedelta(days=n)
                    for n in range((last_of_previous - first_of_previous).days + 1)]
            for person in (anna, ben, cem, dilan, people["eva"]):
                DayLock.lock(person, days, by=ben.user)

        # Ben is at work right now: the topbar shows a running shift for him.
        if ben.works_on(today) and not DayRecord.objects.filter(employee=ben, date=today).exists():
            record = DayRecord.objects.create(employee=ben, date=today, source=EntrySource.MANUAL)
            WorkSegment.objects.create(day=record, position=0, start=t(7, 45), end=None)
