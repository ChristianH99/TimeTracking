# CLAUDE.md

Guidance for Claude Code (claude.ai/code) when working in this repository.

## Project

Roster and time tracking for a small business that schedules its staff — a
kindergarten, a school, a practice. A manager plans the week, the people who
worked it confirm what they actually did, and the app keeps the leave and
sickness accounting behind that. Django 6 (Python 3.13, `uv`), server-rendered,
running as one container on a Synology NAS behind that NAS's reverse proxy and
authenticating over OIDC.

**The shell is a house style, not this app's invention.** The sidebar and topbar
markup, the closed design-token scales in `static/css/main.css`, the `nav.py`
registry, the shape of `apps/accounts` and the whole deployment pipeline are a
pattern reused deliberately, so that anything built to it is recognisable as the
same product. Treat them as settled: a change to any of them is a change to the
house style rather than a change to this app, and it wants a reason of that size.

**The topbar says where you are; the page head says what can be done to it.**
The bar carries the page's heading and its subtitle as one line ("Timesheet
September 2026", the two set apart by weight and space, never by a dash), plus
Help, clocking in and out (Kommen and Gehen), and the language menu. `{% block page_title %}` and `{% block page_subtitle %}` are what
fill it, and it is the page's `<h1>`: **the heading is not written anywhere
else.** It said "Time Tracking" until the day somebody noticed the brand in the
corner of the sidebar was already saying that two inches away, so the one strip
of chrome that is on screen at every moment was spending it repeating itself
rather than answering which page this is. The subtitle is a second span with
`:empty` on it, which is why base.html leaves no whitespace inside that tag.

The help button is rendered by `base.html` on *every* page and opens a panel
with the page's own section (`{% block help %}`, `{% block help_anchor %}`) and
a link to the whole Help page, which shows each role the sections it can use
(docs/design.md D8, D27).

`{% block page_actions %}` is what is left of `.page-head`: a right-aligned row
of buttons at the top of `<main>`, taken away entirely by `:empty` on the pages
that have none. A page's own *controls* — the month picker, the week
navigation — are not in the bar: they change what the page is showing, and the
bar is a statement about where you are standing.

The two figures up there tick on their own, from a timer in `shell.js` that adds
real elapsed time to what the server rendered. It ticks *forward from that
figure* rather than reading `new Date()`, because the browser's clock is the
wrong one for anybody whose `Employee.time_zone` is filled in — which is the
only case that field exists for. The bar is where clocking lives because it is a
fact about the person and not about the page: it used to be buried on the
timesheet, so answering "am I at work?" needed a navigation first.

German is the default language and the only one the staff are expected to read;
English is offered from the topbar globe.

**Read `docs/design.md` before any change to the interface or its wording, follow
it, and update it in the same change when you add or change a design decision.**
It holds the users and devices, the design principles, the decision log, what
each token and component is for, the text rules and the German/English
glossary, the banned patterns and a checklist for new UI. Where a rule below
describes the interface and the guide says otherwise, the guide is newer.

**Read `docs/COMPLIANCE.md` before changing anything about breaks, leave or the
recording of hours.** It lists the German statutes this app runs into, what it
does about each, and — the useful column — what it does not. Several rules below
are load-bearing for a legal reason rather than a design one, and that file is
where the reason is written down.

**`docs/AUDIT.md` is its companion and asks the other question**: not what the
law requires of the employer, but *who turns up, under what standard, and what
they want out of the software on the day*. The FKS, the DRV, the Finanzamt with
the GoBD, the Arbeitsschutzbehörde, the Datenschutzaufsicht, the Betriebsrat, a
labour court and — if a corporate customer asks for "the certificate" — an IDW
PS 880 audit. The two lists are not the same: a rule can be fully implemented
and still fail an audit, because nobody can *demonstrate* it was implemented on
the day the record was written. That file also holds the ordered list of what is
still missing, and the top of it is an audit trail.

## Stack

- Django 6.1, Python 3.13, `uv` (`pyproject.toml` / `uv.lock`)
- SQLite in WAL mode, one file under `DATA_DIR`
- `mozilla-django-oidc` for the Synology SSO handshake
- WhiteNoise (manifest storage), gunicorn
- No JS framework — vanilla JS, one file per page under `static/js/`
- `reportlab` for the printed timesheet. Pure Python with its own fonts, so the
  container needs no system libraries — which is why it is this and not
  WeasyPrint, whose Pango/Cairo stack would roughly double the image and add a
  class of "works here, not there" failure to a deployment nobody watches.
- **No dependency ships the German public holidays.** `apps/absences/bankholidays.py`
  computes them. See "Standing decisions".

## Getting a working checkout

```
uv sync
uv run python manage.py migrate
uv run python manage.py collectstatic --noinput   # prerequisite of pytest, see below
uv run python manage.py seed_demo                 # DEBUG only
uv run python manage.py runserver
```

`seed_demo` creates **`anna` / `ben` / `admin`, password `timetracking-dev-pass`**
and five contracts chosen to cover the cases that *differ* rather than to look
plausible. Read the docstring before replacing them: a seed where everybody
works Monday to Friday hides every rule this app has. In particular Dilan works
half of Anna's hours across the same five days and is entitled to **exactly the
same leave** — that is the pro-rata-by-days rule, and it is the thing that looks
like a bug until you know why.

To see the app working: open the roster, drag a card to another day, press Save,
then open that person's timesheet (the month) and press **Bestätigen** beside
the rostered times on that row. It copies the roster in as confirmed and the
break appears by itself. Any other day is entered in the day editor, which
opens from the row and saves times, break, correction and note together.

Since the contract became a history, a fixture or a seeder creates an employee
and then calls `employee.set_hours([...], valid_from=...)`. A period dated today
gives every past date no hours at all, which fails a whole suite for a reason
that has nothing to do with what it tests — `conftest.py` dates them well back.

**Never delete `db.sqlite3`.** It is gitignored, which means it is not a build
artefact — it is the only copy of whatever hours somebody has entered. To verify
a seeder or a migration, point `TIMETRACK_DATA_DIR` at a temporary directory or
let `pytest` build its own database.

## Commands

```
uv run pytest                                     # ~750 tests, ~10 min
uv run --with playwright pytest apps/roster/test_browser.py   # the planner, in Edge

uv run python manage.py close_leave_year 2025 --notice 2025-11-15
uv run python manage.py close_leave_year 2025 --expire

uv run python manage.py apply_retention           # says what is out of period
uv run python manage.py apply_retention --apply   # deletes it

uv run python manage.py makemessages -l de --no-obsolete --no-wrap
uv run python manage.py makemessages -d djangojs -l de --no-obsolete --no-wrap
uv run python tools/unwrap_references.py
uv run python tools/apply_translations.py
uv run python manage.py compilemessages -l de --ignore=.venv
```

There are **two** catalogues and the second is easy to forget: `djangojs.po`
holds the strings the browser says for itself, which are the ones people see
most often because they are what a typo produces. `apply_translations.py` writes
both, and `config/tests.py` checks they have not been written over each other —
which is not hypothetical, it happened.

**The German catalogue is generated from a table, not hand-edited.**
The `tools/translations_de*.py` tables (the original four, `_ui` for the
overhaul's shell, timesheet and Time off, `_export`, and `_p2_settings`,
`_p2_people`, `_p2_team` for the rest) hold
`msgid -> msgstr`; `tools/apply_translations.py` merges them and writes the
`.po`, refusing a msgid that appears in more than one — which would otherwise be
a translation that changes when somebody reorders two imports. It exists
because of two failures that hand-editing a `.po` on Windows reliably produces:
gettext emits a wrapped `#:` reference line that makes
`msgfmt` refuse the whole file and write **no `.mo` at all** — so the app carries
on serving the previous catalogue and a session's translations look compiled and
simply are not there — and a long `msgstr` broken across continuation lines is
valid `.po` that the completeness check reads as *empty*. Writing the file
programmatically means neither has anywhere to occur. A new string is added to
one of the two tables, not to the `.po`.

**`unwrap_references.py` is the step before it, and it is not optional.**
Writing the catalogue programmatically fixes the file `apply_translations`
*writes*; it cannot fix the one `makemessages` hands it. `--no-wrap` governs
`msgstr` and not the comment lines, so `xgettext` still wraps a long reference
list — and `makemessages` runs `msgattrib` itself to honour `--no-obsolete`,
which then refuses the file with `keyword "roster" unknown` pointing at a
template name rather than at the wrap. The merge is already written by then, so
nothing is lost; what happens instead is that `apply_translations` afterwards
reports every new string as "matched nothing in the catalogue", and the fault
looks like the table rather than like gettext.

GNU gettext on the development machine is mlocati's build (`winget install
mlocati.GetText`, the one Django's docs recommend), installed per user at
`%LOCALAPPDATA%\Programs\gettext-iconv\bin` and on the *user* PATH. A shell or
editor started before it was installed does not see it — `makemessages` then
fails with "Can't find msguniq" — and Git for Windows does not ship it either.
For such a session:
`$env:PATH = "$env:LOCALAPPDATA\Programs\gettext-iconv\bin;$env:PATH"`.

`collectstatic` is a **prerequisite of the test suite**, not only of a
deployment: `STORAGES` uses WhiteNoise's manifest storage in every mode, so
`{% static %}` resolves through the gitignored `staticfiles/staticfiles.json`
and a checkout that has never run it fails most of the suite with "Missing
staticfiles manifest entry".

## Verifying a change

```
uv run python manage.py runserver 8100 --noreload
```

**`--noreload` means templates are cached for the life of the process.** A
template edit changes nothing until the server is restarted, and the symptom is
a page rendering the old markup while the file on disk is plainly correct —
which reads as a browser cache problem and is not one. Restart after every
template edit, or drop `--noreload` when catalogues are not what you are working
on (translations are loaded once per process, which is what `--noreload` is for).

Static files are served through the *manifest* storage even in development, so
`main.css` and every `.js` file must be re-`collectstatic`ed after an edit.

## The rules that are load-bearing

Each of these is here because breaking it produces a page that still renders.

### Inherited from the family, and still true here

- **Nothing on a page may be inline.** No inline `<script>`, no `style="…"`, no
  `onclick=`. The CSP is `script-src 'self'` with no nonce (`config/csp.py`),
  because a nonce fails *open* the moment somebody forgets one. Page data
  crosses over through `json_script` (`window.pageData(id)`).
- **Everything visual comes from the token block** at the top of
  `static/css/main.css`. No raw colour, spacing, font size, transition duration
  or z-index outside it; the scales are closed sets. A component needing a step
  that is not there means the *scale* is missing a step. The subnav's rule line
  is an inset shadow rather than a border for exactly this reason — the obvious
  implementation needs `margin-bottom: -1px`, which is not a step on any scale
  because it is cancelling a border width.
- **A focus ring is never removed, only quietened.** Scope any suppression with
  `:focus:not(:focus-visible)`.
- **Every dialog is the app's own** and goes through `modalController`. Nothing
  calls `window.confirm`/`alert`/`prompt`.
- **`form.submit()` is never what you want** — it skips HTML5 validation *and*
  every submit listener. Use `requestSubmit()`.
- **A formset row is never taken out of the DOM.** A formset is an index range,
  not a list. Removal ticks `DELETE` and hides (or dims) the row; a form missing
  from the POST is a hole in the range, and Django reads the absent fields
  against that form's own defaults, decides it changed, and validates it — which
  is how a removed row comes back wearing "This field is required".
- **A hidden container makes its inputs unfocusable**, and a validation error
  inside one makes Save do nothing at all with an unfocusable-control warning in
  the console as the only clue. The roster's row holder is moved off-screen by
  CSS rather than given `hidden`, and a removed placement goes back into it with
  its DELETE ticked rather than being hidden or dropped, for this reason.
- **Django's `{# #}` is single-line only** — its lexer matches without DOTALL,
  so a comment that wraps is rendered onto the page. Use `{% comment %}`.
- **`_("…")` inside an f-string is never extracted.** Bind it to a name first.
- **A `gettext()` string in JavaScript goes on one line, however long.**
- **A grid or flex column that can hold something wide says `min-width: 0`.**
  The default is `min-width: auto`, "never shrink below my content" — a column
  holding the roster then keeps its full width and *the page* scrolls sideways,
  taking the topbar and sidebar with it.
- **Everything written at runtime goes under `DATA_DIR`**, never `BASE_DIR`.

### This app's own

- **Hours cannot be entered in advance; a status can.** A booking is a record of
  when somebody was demonstrably at work (§16 ArbZG) and nobody has been at work
  tomorrow, so `save_day`, the day form and `confirm_day` all refuse a date
  after today — the correction and the comment with them, because they sit on
  the row and go through the same door. `_day_row.can_edit_hours` is that and
  the lock together, and it is what the three cells key off; the status cell
  keys off the lock alone, because booking leave in advance is exactly what a
  future row is for. `confirm_week` already skipped the future.
- **The future rule is *not* on `DayRecord.save`, where the lock's backstop is.**
  A lock is a promise that a signed-off month cannot be altered, so it is worth
  catching a forgotten view from the model. This is a rule about what a *person
  may type*: `seed_demo` writes the current week — including tomorrow, when
  today is a Monday — and a fixture dated relative to today is not somebody
  entering hours in advance. Guarding the model would make the seeder fail one
  day in seven.
- **A month is locked, and a day is unlocked.** `DayLock` is one row per closed
  date — not one per month, although a month is what a manager closes. Every
  question the app asks is *"may this day be changed"* and never *"is this month
  locked"*, so a month row with a table of per-day exceptions beside it would be
  two representations of one answer, and the day they disagree is the day
  somebody edits a day they should not have. A month is thirty-one rows written
  at once; unlocking is deleting one.
- **The lock is enforced at the model as well as at every door.**
  `assert_unlocked` is called by `save_day`, `set_status`, the day form, both
  confirm routes, Start/Stop and both absence forms — and `DayRecord.save`/
  `delete` call it again, because a view that forgot would otherwise save in
  silence and a lock one forgotten line can be walked past is not a lock.
  `apps/timesheets/test_locks.py` sweeps the doors rather than naming three of
  them.
- **A month with an undecided request in it cannot be locked.** Approving one
  afterwards would change the credited hours of a month that had already been
  signed off without them, which is the one thing a lock is for. Unlocking
  carries no such condition — a condition on an escape hatch is how somebody
  ends up with a month they cannot correct.
- **A status is set from the status cell, and the cell *is* the control.** Sick,
  a day off, time in lieu — without opening the Time off page and without a
  dialog. The cell is drawn as a field (`.status-field`): a face showing the
  current absence as a label and a caret, with the native `<select>` laid over
  it at zero opacity, so what is read is the label and what is pressed is the
  dropdown. Opacity does not affect hit testing, and the option list is drawn by
  the browser regardless of the opacity of the control it belongs to. **The
  focus ring is drawn on the field** (`:focus-within`), because the app's own
  `:focus-visible` outline would land on something transparent.
- **Every status in the list has its half day directly under it, and each
  granted special leave type is its own option.** That pair of decisions is what
  let the dialog go: special leave cannot be saved without naming which
  entitlement it comes from, so a single "Sonderurlaub" entry would be the one
  choice the form always refuses, and "half a day" was a checkbox that needed a
  dialog to hold it. Both are entries now — thirteen for a house with three
  special types, which is a long list and still shorter than the dialog. The
  halves sit *beside* the wholes rather than in a section of their own, so a
  half day is found where the whole day is.
- **What is posted comes off the option, never out of its value.** Each carries
  `data-kind`, `data-special` and `data-half` — the three fields `set_status`
  already read. `views.status_value` writes the option's value *and* the row's
  `status_value`, and it is an opaque key: it exists so the template can mark
  the current entry and so `data-saved` can tell "changed" from "arrowed away
  and back". One function writes both ends of that comparison, because the day
  they are spelled differently is the day the dropdown opens on the wrong entry
  with nothing on the page to show it. **A note is still not offered from the
  cell** and is written on the Time off page.
- **`views.set_status` fills in the one date and hands the rest to
  `AbsenceRequestForm` / `SickForm`.** Every rule about who may ask for what,
  which special types are theirs and whether the dates are working days at all
  stays in the absences app, because a second answer to "may this person book
  this day" would disagree with the first the day either changed. It is a form
  POST and a reload where the rest of the page saves through fetch — a status
  changes what the whole month is worth, and it is something somebody does a few
  times a month rather than a few times an hour. **One form for the table**, not
  one per row: the dropdown points its action at the day and posts it.
  A closure and a multi-day absence are read-only from a cell and say so in a
  `title` — they are rendered with no dropdown at all, so there is no control
  that could refuse. One belongs to everybody at once, and the other would have
  to be split. A locked day is the same shape; `can_set_status` is
  `status_editable` and the lock together, the way `can_edit_hours` is.
- **An absence on a day with times is warned about, never refused**, and so is
  clocking in on a confirmed day. `warn_about_times` adds a warning after the
  success message in `book` and in `set_status`; the clock button asks first
  through `appConfirm`. Somebody sent home sick at eleven has a day with both,
  and refusing either would leave the record wrong in the other direction. The
  same holds for the overlap refusal, which *is* a refusal: it names the booking
  it clashes with and links to it (`with_clash_link`), because "overlaps
  something" sent people looking through a year for it.
- **An undecided absence is marked on its own label, not by a second label
  beside it.** Since the overhaul the mark is a dashed outline *and* an
  hourglass (docs/design.md D14), so the state is never carried by an edge
  alone; what follows is why it is on the label at all. "waiting" was a word costing most of a column nine and a half
  rems wide, and it pushed the thing it qualified out of sight — a state belongs
  to the thing it is a state of. `.pill.is-pending` draws it as an *inset
  outline* rather than a border, so the pill is not two pixels taller than a
  settled one on a grid whose rows are a fixed height, and in `currentColor` so
  it comes out in each kind's own colour. The `title` still distinguishes the
  two, because they are not the same statement: sickness is waiting to be
  *acknowledged* and counts already, where a day off is waiting to be allowed.
  **`status_pending_note` is built in `_day_row`, not in the template** —
  `{% translate … as x %}` does not unset itself between rows of a loop, so the
  first undecided day would make every day after it look undecided too.
- **The timesheet is a month, edited a day at a time.** Columns for day,
  absence, times, break, correction, worked, target (Soll), plus/minus, saldo
  and note, and a row per date. The day editor (`_day_editor.html`,
  `timesheet_day.js`) holds one day's times, break, correction and note and
  saves them together; **Bestätigen** confirms a rostered day through
  `confirm_day`. Each save is one POST to `save_day`, which **answers with the
  whole month recomputed**, the changed cells already rendered from the page's
  own partials (docs/design.md D12) — editing the
  third moves the running total on every row below it and all six figures in the
  footer, so a reply carrying only the edited row would leave the column stale,
  and the alternative is repeating the prefix sum, the break rules and the
  credited-hours branches in JavaScript. `build_month` and `day_rows` are two
  windows onto one `_day_row`, so the timesheet, the team overview and anything
  else that reads a day cannot say different things about one Tuesday.
- **At a given width, every row is the same shape.** `table-layout: fixed`
  with a width on every column, a height on every cell, and **two pairs of
  times shown per day** with the rest behind "+n more", which opens the day
  editor (`PAIRS_SHOWN` is `BOOKINGS_SHOWN // 2`, read from the context). The
  table chooses its columns by the room it has, with a container query
  (docs/design.md D13): on a narrower frame the note, then break and
  correction, move into a second line of every row alike. A day that gained a
  third pair would be a taller row, and this is a grid read
  *down* a column — a row that grows pushes every figure below it out of the
  place the eye last found it. Saturday and Sunday have a ground of their own,
  `--weekend-bg`, and not `--snow`: snow is the page's own background, which
  against a white table is a difference of two or three values, so the weekends
  were marked in the markup and could not actually be seen. They are the pair
  the eye uses to find its place down thirty-one rows.
- **Every duration in the app is `hh:mm`, and there is no setting.**
  `hours.hhmm`, the `hhmm` / `hhmm_signed` filters, and `window.ttHours.hhmm`
  for the pop-up's running summary — `test_month.py` runs the two against each
  other. Ten columns read down only line up when every figure is the same width,
  and 7,5 above 12,25 above 0,25 is a column somebody has to read twice.
  **This removed a per-person preference** (decimal `7,5 h` versus clock
  `7:30 h`) rather than leaving it dormant: once the grid ignored it, a Stop
  message reading "10,20 recorded" sat beside a timesheet reading 10:12, and a
  control that changes nothing is one people press, see no effect from, and
  report as broken. `Preferences` was its only field and "My settings" its only
  section, so the model, the page and its sidebar entry went with it — and the
  Settings disclosure is staff-only now, because that entry was the one reason
  anybody else opened it.
- **A figure is set in `--font-numeric` with `tabular-nums`, never in
  `--font-mono`.** The two tokens are for different things and the mono one is
  for *machine text* — a version string, a callback URL, an endpoint: strings
  that are copied rather than read, where a character mistaken for another one
  is a support call. What a column of durations needs is not a typewriter, it is
  digits of one fixed width, and Inter has them; using the mono stack for them
  put a terminal transcript in the middle of a typeset page, which on Windows
  meant Consolas. Both halves of the pair are load-bearing: the family alone
  gives proportional digits and 7:30 stops lining up over 12:15, and
  `tabular-nums` on the mono family is a terminal with aligned digits.
- **An empty cell says it can be filled.** *Partly reversed by the overhaul:*
  an empty Times cell now says **Enter times** (or offers Bestätigen and Change
  when the day was rostered), because a first-time user did not know the cell
  was a control (docs/design.md D9). The reasoning below still holds for the
  quieter cells. The
  status and bookings cells printed "set" and "add" in every empty row, which is
  thirty-one words saying what an empty cell already says, in German wider than
  the column, in a grid whose columns cannot move. `is-empty` draws the wash and
  the dashed edge instead — **on all three cells that can be filled**, the
  correction with them, because it was the one clickable cell on the row with
  nothing to show that it was one. `:not(:disabled)` in the stylesheet is what
  keeps it honest — a locked day and a day that has not happened cannot be
  filled in, and inviting somebody to press a control that refuses is worse than
  an empty cell. `--fillable-bg` is the one translucent
  value in the token block: the rows under it are three different grounds, and a
  flat tint pale enough for white is *lighter* than a weekend row, so the same
  marking read as a shaded box on a Tuesday and a white one on a Saturday.
- **The running column has no opening row.** It carries the balance into the
  month for itself — the first of the month is last month's total plus that day
  — and a "Brought forward" row above it announced the same figure a second
  time while costing a line of a grid that is read down. The figure has not
  gone: it is what the column starts from, and the last row of it is still
  `hours_balance`.
- **The month is chosen from a year and a grid, not from a list.** Twelve links
  in three columns with a year above them (`templates/_month_picker.html`,
  `static/js/monthpicker.js`), used by the timesheet and by month end. It
  replaced a `<select>` of a bounded window of months, and the bound was the
  fault: the month being looked at had to be forced into the list, because a
  select whose selected option is missing silently shows the first entry
  instead. **Everything in the picker is a link and the panel is a
  `<details>`**, so the whole control works before any script has run; the year
  arrows point at the same month in the adjacent year for that reason, and the
  script only stops them navigating and redraws the twelve hrefs in place. It
  writes no text, which is what keeps month names out of the JavaScript
  catalogue.
- **A day is entered as a column of comings and goings; the database keeps
  pairs.** `apps/timesheets/bookings.py` is the one door between the two and
  `DayRecord.bookings` is the other direction. The punch list is what somebody
  standing at a terminal does; the pairs are what every rule in this app is
  built on — the break thresholds, the overlap check, the comparison against the
  roster, `elapsed_minutes` across a clock change. A flat punch table would make
  each of those re-derive the pairing first. Two comings in a row is refused
  rather than guessed at, and a *trailing* coming is not a special case at all:
  it is the segment with a null `end`, which is what a running shift always was.
- **The saldo is actual minus supposed, and the running column carries
  forward.** Positive is green, negative red, nought black. The other sign would
  disagree with `hours_balance` and with the team overview's figure — one page
  saying +0:30 while another says −0:30 about
  the same Tuesday is not a presentation choice. The running column starts from
  what the person carried *into* the month, so its last row is their balance to
  date and the same number `hours_balance` gives.
- **The month's totals cover the days that have happened, and the whole month's
  contracted hours are reported separately.** Summing the future's contracted
  hours in is what made an ordinary employee read as 176 hours short on the
  first of the month; it also stops the table adding up, because the saldo column
  would total one number while the running column reached another. A day in the
  future therefore has no saldo either — the same clamp `hours_balance` makes.
- **A correction is not a booking and is stored apart from one.**
  `DayRecord.correction_minutes` is signed and `correction_reason` is required
  for any non-zero value, in `clean` and in both forms. The bookings are a record
  of when somebody was demonstrably here (§16 ArbZG) and a stretch nobody stood
  through is not that; a correction that could only add would leave a doctored
  booking as the only way to take time off a day. **It is applied after the
  break**, never before: a day of 5h50 plus a ten-minute correction is not a
  six-hour day, and adding it first deducts a break the person never took.
- **A record carrying only a comment is not an answer about hours.** The month
  lets a note be written against any date, so `_day_row` reports `None` rather
  than nought for such a row. "They worked none of it" and "nobody has answered
  yet" are different statements and the page has always drawn them differently.
- **The manager's timesheet has a second axis, and it is built out of the
  month picker's parts.** A month is read *down* for one person and then across
  the team, so `templates/_employee_picker.html` is the same disclosure with the
  same arrows holding a list of names — and every link in it carries the month,
  because a picker that dropped back to today would make reading September
  across eleven people eleven navigations instead of ten. Not a `<select>`, for
  the reason the month grid is not one: a select whose selected option is
  missing shows the first entry instead and says nothing, which here would be
  one person's name over another person's hours. At the ends of the list the
  arrow is drawn dead rather than wrapping — an arrow that lands somewhere its
  direction did not promise is a control that lies — and a leaver stays in
  *their own* list and is in nobody else's.
- **The day a contract changed gets a line of its own in the month, above the
  day it changed on.** The `Soll` column is read straight down and the one thing
  it cannot say for itself is why it steps: a row of 4:00 under a run of 8:00 is
  indistinguishable from a mistake, and the answer is on a page nobody opening a
  timesheet has a reason to visit. It names *both* figures, because a change is
  two numbers and the row below carries one of them. Decided in `_day_row` — it
  is a fact about a date — so the week window gets it for nothing; the earliest
  period is excluded because everybody has one and it is their contract rather
  than a change to it. It is the one row in that table with no `data-day`, which
  is what makes the script that rewrites rows after a save walk straight past
  it.
- **The team page is an overview and deliberately not a week.** It was a grid of
  seven day-cells a person — the timesheet in miniature, eleven times over — and
  it was too small to read the detail out of and too detailed to read the summary
  out of. What is on it now is the pair of figures that are genuinely about
  everybody at once and cannot be had by looking at a week: what is left of each
  person's leave, which is a year, and where their hours stand, which is
  everything since they started. Both come from the same `Balance` and
  `hours_balance` the employee sees on their own pages.
- **Who is off is a month with a row per person; a year with a grid per person
  is the other question.** `absences:calendar`. The employee's own Time off page
  is twelve blocks because it asks "what does my year look like"; this asks about
  a *date* — is anybody in on Thursday — so the days go across the top and the
  count of who is away goes under each column. `_coverage_cell` is deliberately
  not `_day_cell`: that one carries a label, a span and the four states a
  *booking control* needs, and three hundred squares that are not controls must
  not each carry one. What is not undecided is drawn as settled and what is
  undecided is dotted, in the same colours the year grid and the status pill
  use — a manager reading for cover has to tell what is agreed from what is a
  request, and a page that painted them alike would be showing cover that does
  not exist. The tick boxes are a filter and nothing else: nothing is saved, and
  the page always arrives with everybody showing.
- **Requests are a person at a time, and the tile is the unit.** A manager does
  not decide requests, they decide about people: Anna's three are one
  conversation and one balance, and in the flat list they used to sit wherever
  their start dates put them with other people's cards between. Opening a tile
  gives the whole of that person's case — **their calendar with the waiting days
  lit on it**, cut to the months the requests fall in and the one either side —
  and the cards under it. The calendar is the half a list cannot do: "14.–18.
  September, five working days" has to be converted in somebody's head before
  they can answer the question they actually have, which is whether that week is
  already thin. `?person=` is read out of the *waiting* list rather than looked
  up by key, so naming somebody with nothing outstanding falls back to the tiles
  instead of rendering an empty case; and a decision lands back on that person
  while anything of theirs is left, and on the pile once it is not.
- **The People page says which username is which.** `Employee.username` is the
  directory name a token is matched against and `user.get_username()` is the
  account that signed in; for almost everybody they are the same string, so the
  page printed it twice five columns apart with nothing to say why. It reads as
  a mistake, and on the one row where they genuinely differ it was the thing
  nobody would notice. The sign-in name has a column of its own in `--font-mono`
  — it is machine text, copied and compared character by character, which is
  what that face is for and what the timesheet's *durations* are not — and the
  account column says "linked" where they agree and prints the account's name in
  `--amber` where they do not.
- **Regenerationstage are a preset, not a special case.** The button writes an
  ordinary `SpecialLeaveType` in the threshold mode with two rows, `2 → 1` and
  `4 → 2`, and nothing in the code knows the type afterwards. Those rows are the
  TVöD SuE table (Anlage D.12 Nr. 1a): two days a calendar year on a five-day
  week, reduced for fewer days with the agreement's *own* rounding — half a day
  up, less than half dropped. The threshold mode is what makes that right; pro
  rata gives 1.2 for a three-day week and then rounds it by the house's
  `leave_rounding`, which is a different rule that agrees only by accident.
  **Three things it does not model** — the four-month reduction, the 31 December
  deadline, and days taken at a previous employer — and they are in the type's
  `note`, which the contract page prints under the grants table. That is where
  somebody decides whether to type over the figure.
- **A figure typed over a leave rule has to say why.** `days_override` is
  refused without `override_reason`, in the form and again in
  `SpecialLeaveGrant.clean` — the same rule `correction_reason` makes and for
  the same reason: a number the rules produced and a number somebody typed are
  the same number and mean entirely different things to whoever explains the
  entitlement a year later. An override of *nought* is the one somebody gets
  wrong, because it is falsy and is also the most consequential override there
  is.
- **`hhmm` and `hhmm_signed` write nothing for the empty string as well as for
  `None`.** `None` is the app's own "nobody has answered yet"; the empty string
  is what a *missing template variable* resolves to, and they arrive looking
  identical. The filter used to take the first and raise on the second, so one
  view forgetting one context key answered 500 for the whole contract page —
  every employee, on the page a manager opens to fix anything at all. Writing
  nothing for both is what a bare `{{ x }}` already does. A real nought is still
  `00:00`: "they worked none of it" is an answer and is not "nobody has said".
- **The roster and the timesheet are separate tables, and the roster is copied
  *from*, never *into*.** A `Shift` is what the manager arranged; a `DayRecord`
  is what happened. The tempting version makes them one row — the roster writes
  it, the employee ticks it, done — and it is wrong in a way that only shows up
  in an argument: confirming would *overwrite the plan*, a manager editing a
  shift afterwards would silently rewrite what somebody agreed to, and the
  question "what were you actually asked to work?" would have no answer. Keeping
  them apart is what lets the timesheet print *"you were rostered 08:00–14:00 and
  you have entered 08:00–15:30"*, which is the sentence the whole app exists for.
- **Everything that is evidence is audited, and the audit table cannot be
  touched.** `apps/audit/`. One append-only entry per create, change and delete,
  carrying **the value before as well as after** — which is the whole point: the
  current value is on the record itself, and the only reason to open the trail is
  the other half. `AuditEntry.save` refuses an update and `delete` raises, at the
  model rather than by permission, because a log a forgotten line can edit is not
  a log. The GoBD does not forbid changing a record; it forbids changing one *so
  that the original content is no longer ascertainable*.
- **One table, not four.** "Who changed this record", "who signed in", "who
  looked at whose hours" and "who exported what" read as four features and are
  one question asked about different objects. Four tables would be four retention
  stories, four pages, and four chances for one of them to be forgotten when the
  retention policy finally lands. `action` is what tells them apart.
- **Captured by signals against a registry, never by calls in the views.** The
  exposure is never a check somebody removed, it is a check somebody forgot on a
  path added last Tuesday — the same argument `assert_unlocked` makes one level
  out, and the reason a management command, a data migration and the admin are
  all covered without ever having called an audit function.
  `apps/audit/registry.py` names every model in the project in one of three sets
  and `apps/audit/tests.py` fails on a model in none of them.
- **`bulk_create` fires no `post_save`, and a queryset `delete` fires every
  `post_delete`.** Left alone that asymmetry would have recorded each bookings
  edit as the day being *emptied* and never as it being filled in again, which is
  worse than recording nothing because it reads as somebody having cleared the
  day. So `set_bookings` and `from_shifts` save their segments one at a time —
  one to four rows, and the batching bought a single round trip against a local
  file — and `DayLock`/`BankHoliday` write **one** entry per act instead, because
  the unit somebody locks is a month and thirty-one rows about consecutive dates
  would bury the one sentence that matters.
- **The actor is a thread-local set by middleware, directly below
  `AuthenticationMiddleware`.** A signal handler gets a model instance and no
  request, and a trail without a "who" is half a trail. Above that middleware
  every entry in the app would read `system`. It is cleared in a `finally`, so a
  view that raises cannot leave the worker carrying the last actor into the next
  request — naming the wrong person is worse than naming nobody. **A write with
  no request records as `system` rather than blank**, because "we do not know
  who" and "nobody was signed in" are different statements and a seeder is
  genuinely the second.
- **The actor's and the employee's names are frozen as text beside the foreign
  keys.** Both are `SET_NULL`, because deleting an account must not take a
  timesheet with it — which means the day it happens, every entry pointing at
  that account would say *nobody did this*. The key is for filtering; the text is
  the record, and when they disagree the text is right.
- **A field whose name looks like a secret records that it changed and never the
  values.** `REDACTED_HINTS`. The one table nothing can delete must not
  accumulate every OIDC client secret the installation has ever had.
- **A moment in an entry says its zone.** `value_as_text` writes a datetime
  as UTC with " UTC" after it; entries written before that carry the same UTC
  value without the marker. The history page shows both on the local clock the
  entry's own time is shown in, because one line reading 22:48 and the next
  21:48 about the same moment read as the trail contradicting itself.
- **A save that changes nothing writes nothing.** Load-bearing rather than tidy:
  the roster posts the whole week on every drag, so without it one card moved
  would write fifty rows each saying that nothing about those fifty shifts is
  different — and a log of nothing is a log nobody opens.
- **The read log covers somebody else's records, on safe methods only, and does
  not collapse.** Recorded inside `own_or_manager`, which is the app's one door
  for "may this account see this person's time" — so the place that decides is
  the place that records, and a view added next month is covered by having gone
  through the door. A POST already writes an entry carrying its actor; reading
  your own timesheet is not processing anybody else's data. The tempting
  optimisation is one row per manager per employee per day, and it destroys the
  answer to the question the log exists for, which is not "did my manager look at
  my hours" but *how often*.
- **A sign-in failure is recorded by username and by nothing else.** Django's
  `user_login_failed` hands over the credentials, password included. No IP
  address either, and that is a decision: this app deliberately holds no location
  data about its staff, an address is personal data, and "who was refused" is
  answerable without one for eleven people in one building.
- **An employee can read their own trail.** `audit:mine`, in the sidebar under
  "My time". An audit trail only the employer can read is one that protects only
  the employer, and the person most likely to notice a figure they did not type
  is the person whose figure it is.
- **Failing to write an entry never fails the thing being audited.** It sounds
  like the wrong way round for a compliance feature and it is not: a bug in
  `apps/audit/recording.py` would otherwise make the timesheet unusable, and an
  employer who cannot record hours at all is in deeper trouble under §16 ArbZG
  than one whose trail has a hole. The writer logs and swallows; the hole is
  visible in the log file and in the gap between the entries either side.
- **`hours_entered_at` is stamped once and never updated.** When a day *first*
  gained hours, which `created_at` cannot answer — the month lets a note be
  written against any date, so a row created in March for a comment can gain
  January's hours in April. A day corrected in June was still recorded on the 3rd,
  and the correction is a separate fact the trail already holds; overwriting this
  would turn the one field that answers "was it timely" into a second
  `updated_at`. Stamped with a queryset `update`, which fires no signal and so
  writes no audit entry — the one place in the app that reaches past the model on
  an audited table, because a timestamp the system stamps is part of the record
  being made rather than somebody changing it.
- **A retention policy has two halves and everybody builds one.** "Delete once
  the period is up" is DSGVO Art. 5(1)(e); "keep until it is up" is the AO and
  the ArbZG, and an app with only the first destroys evidence its employer is
  required to produce. This app had neither — it kept everything forever, which
  is the wrong answer to both at once and looks like the right answer to one.
  `apps/audit/retention.py`.
- **Five classes, not one number.** A single figure would have to be the longest
  of them, which is over-retention by construction. Working time (2 years,
  §16 ArbZG / §17 MiLoG), absences (3, §195 BGB), the roster (0 — a plan is not
  a statutory record), the audit trail, and the sign-in log. The last two are one
  table and two policies, which is what `AuditEntry.is_security_event` was for: a
  sign-in log kept ten years is what a data protection officer objects to first,
  and it is the only class with no tax-law argument on the other side.
- **Each class is a configurable ceiling over a statutory floor**, and the floor
  is enforced twice. The form *refuses* a figure below it — a settings page that
  takes a number and then ignores it is the control that does nothing — and
  `years_for` clamps as well, because a row written by a data migration must not
  be able to shorten a statutory period just by being loaded.
- **The audit trail's floor is derived, not written down.** It is the longest of
  the record classes, because a trail that expires before what it explains leaves
  a timesheet nobody can account for and the gap reads like an answer. Computed,
  so it moves by itself when one of the others is lengthened. `RECORD_CLASSES`
  names the three deliberately rather than saying "everything but the trail",
  which would have let the one-year sign-in log drag the floor down with it.
- **The period runs from the end of the calendar year, not from the record's own
  date.** §147(4) AO. A record from 15 March 2024 with a two-year period is kept
  through 31 December 2026 — the version that subtracts two years from today
  deletes it in March, eleven months early, in the direction that loses evidence
  rather than the one that loses an argument. `cutoff_for` is the only place that
  rule is written and `TestTheCalendarYearRule` is why.
- **The sweep does not audit itself row by row.** `signals.suppressed()`, one
  caller. A `post_delete` entry per row is a sweep that *grows* the table it is
  shrinking, filling it with rows describing records that no longer exist — and
  on a first run over ten years that is hundreds of thousands of them. One entry
  per class instead, which is also the sentence somebody needs: everything before
  this date went, and here is how much of it.
- **A person is erased last.** Their name is frozen into `AuditEntry.employee_label`
  — it has to be, or a deleted account makes every entry say *nobody did this* —
  and that table cannot be edited. So the only lawful order is records, then
  trail, then person: an `Employee` row goes when nothing about them is left, and
  the longest period is what decides when. A `ContractPeriod` is not a class of
  its own, because it is not an independent record with a statute behind it; it
  *is* the person, and it cascades.
- **Nothing is deleted from the Retention page.** It saves periods and reports
  what is out of one; the sweep is `manage.py apply_retention`, and it is a dry
  run unless `--apply` is typed. A button that removes ten years of somebody's
  timesheet does not belong beside a Save, and a default that deleted would make
  an accidental import the worst bug in the app.
- **The export is two formats because they answer two questions.** The CSV is for
  a machine — an auditor sorts and filters it, and a PDF cannot be sorted. The PDF
  is for a person: the employee's copy, and the sheet handed across a desk. Both
  are built from `build_month`, so a printed sheet cannot disagree with the screen
  it came from — that is the document somebody takes to a lawyer. `rows_for` is
  the data and is what the tests hold to the figures; `to_csv` and `to_pdf` are
  rendering. **Its totals stop at today, as the screen's do**: `totals_for` sums
  Soll only over rows that have a saldo, and the PDF names the whole range's
  Soll on a line of its own when the two differ. Summing the future in printed
  a Plus/Minus of minus eighty hours beside a Saldo of plus three.
- **The CSV is `;`-delimited with a byte order mark**, which is the less standard
  CSV and the one that opens correctly. A German Windows splits on `;` and reads a
  file without a BOM as the legacy code page, turning every umlaut in every name
  into mojibake — so a comma and no BOM is the more correct file and the one that
  arrives looking broken. Durations stay `hh:mm` for the reason they are `hh:mm`
  everywhere, with decimal hours offered as a **column of its own** rather than
  instead: reconciling 7:30 against 7.5 is exactly what the auditor is doing.
- **The export page has no JavaScript and two submit buttons that differ only in
  the value they send.** The obvious version points each button at its own route
  with `formaction` and needs a script to put the chosen employee's id into the
  path — on the one page somebody opens with an inspector standing at the desk.
  One small dispatching view instead, and the page works before anything has
  loaded. A PDF for everybody is refused **with a sentence and the form still
  filled in**, not by a disabled button: a control that refuses without saying why
  is worse than one that explains.
- **§3 and §5 ArbZG are flagged and never refused, and that direction is the
  whole design.** `apps/timesheets/limits.py`. The tempting implementation
  refuses to save an eleven-hour day, and it is wrong in the way that costs the
  most: §16 requires a record of the time *actually worked*, so refusing the
  entry does not prevent the eleventh hour — somebody worked it either way — it
  destroys the only evidence that it happened and leaves the employer with a tidy
  timesheet and no answer. The unlawful day has to be recordable; what the app
  owes is that nobody can say afterwards it went unnoticed, which is a mark on
  the row and a count under the table. It is also what the June 2026 ArbZG draft
  asks for in as many words: measures that **detect** breaches of the maximum
  hours and the rest period. `test_limits.py` keeps a class of its own for it.
- **Two levels, because §3 makes two statements about one thing.** Over ten hours
  is a *breach* — the ceiling, with no averaging behind it. Over eight is a
  *caution*, and not a lesser breach: §3 s.2 permits ten provided the average
  across 24 weeks comes back to eight, so a nine-hour day is unlawful *unless* a
  shorter one pays it back, and the app cannot yet say whether one did. Drawing
  it as a breach would cry wolf on every busy Tuesday in Germany. **The 24-week
  average is the missing half** and it belongs beside `balance.py`, because it
  needs a window that crosses months and contract changes.
- **A warning can be accepted, and that is recorded per reader.**
  `LimitAcceptance`, one row per person, date and reader, holding the sentence
  the server said for that day (never one the browser sent). It only decides
  what the list above the month shows: the mark on the row stays, and no
  figure reads it. Per reader, because an employee reading their own warnings
  must not empty their manager's list; per sentence, because a day whose
  figure changes says something new. Audited by signal and kept with the
  working time class, since "this was seen, by whom and when" is the half of
  §3/§5 nothing else on the record shows.
- **The length of a day is judged on its bookings after the break, never on a
  correction.** `_day_row` hands `limits.for_day` the worked minutes less the
  correction. A correction is not a booking: nobody knows whether its minutes
  were worked on that day, in one stretch, or at all, so 8:00 of bookings plus
  a 0:45 correction must not read as a day over eight hours. It cuts both ways:
  a negative correction does not hide a ten-hour day. This reverses the earlier
  rule in `docs/COMPLIANCE.md`, which counted the correction in; the gap it
  leaves is written down there.
- **The rest period is measured between the two *instants* a day's work stopped
  and the next day's started**, not between two clock readings — the same rule
  `zones.elapsed_minutes` exists for, and the case where it bites hardest: on the
  October night the clocks go back, somebody who finished at 22:00 and started at
  08:00 rested eleven real hours and the wall clock says ten, which is a breach
  the app would report and that did not happen. Both nights are named in
  `test_limits.py`. The day's *end* is the last stretch's, carried forward across
  midnight the way `shape` carries its gaps — a two-stretch night (22:00–02:00,
  03:00–06:00) has nothing in the second stretch's own readings to say it is on
  the next date, and reading it per-segment puts the clock-out twenty hours before
  the clock-in.
- **`_facts_for` fetches one day earlier than the window it is asked for**, and
  that row is never drawn. §5 is a question about the gap *between* two days, so
  the first of a month cannot be answered from inside that month; asking per row
  would be a query the month does not otherwise need, and the same query one date
  wider is free.
- **The flag is marked on the *Actual* cell**, with `data-limit` and the sentence
  in a `title` on the `<td>` (set again by the script after every save, so
  hovering the mark always says what is wrong) rather than on a span inside it — the script rewrites
  that cell's contents after every save, and an attribute on the cell survives it.
  The colour is `--breach` / `--breach-soft`, two steps of one hue and neither
  `--amber` (a figure somebody typed over a computed one) nor `--danger` (an
  action that destroys something); both of those already mean something else and
  a third meaning on either would dilute a documented one. Drawn as an *inset
  shadow*, because a border would add two pixels to a cell in a grid with a
  height written on every one.
- **The break is not resolved the obvious way, and the obvious way underpays it.**
  Reading the tiers as "worked over six hours, so take thirty minutes" against
  the clock-in-to-clock-out span gives a day of 6h05 a full thirty-minute break —
  but the rule is about *working* time, and 6h05 minus thirty is 5h35, which is
  not over six hours at all. Applying them to the net time instead is circular.
  Read each tier as the constraint it is — *either the working time is inside
  the tier, or the total break reaches it* — and take the largest answer.
- **The break needs the *shape* of the day, not its totals.** §4 ArbZG has two
  sentences: a day over six hours needs thirty minutes altogether, **and** nobody
  may work "länger als sechs Stunden hintereinander ohne Ruhepause". So
  `OrgSettings.required_break` takes `(blocks, gaps)` — each unbroken stretch and
  the time between them, from `DayRecord.shape` — and answers

      inside  = Σ over stretches of max over rules of min(break, max(0, stretch - over))
      overall = max over rules of  min(max(0, gross - over), max(0, break - taken))
      D       = max(inside, overall)

  Both are "D must be at least this", so the larger is the least that satisfies
  both. It is repeated in `static/js/hours.js` so the pop-up can answer while
  somebody types, and `apps/timesheets/tests.py` runs the two against each other
  over a table of shapes.
- **A break only counts if it broke the work up, and only if it is long enough.**
  09:30–15:30 and 16:00–18:00 is eight hours with thirty minutes off in the
  middle and owes nothing further. 08:30–15:00 and then 16:00–17:00 has the same
  hour off and still owes thirty, because the first stretch is six and a half
  hours worked straight through and a break taken *afterwards* cannot pay for one
  that was never taken — that was a real bug, and it made the deduction vanish
  the moment an evening hour was added. And a gap under `MIN_BREAK_CHUNK` (15
  minutes, §4 s.2) is not a Ruhepause at all: it counts towards nothing and the
  stretches either side of it are one stretch.
- **The gaps are walked in `position` order, not clock order.** A night shift's
  second stretch starts earlier on the clock than its first, and sorting by time
  reads the gap as nineteen hours.
- **`apps/organisation/tests.py` pins the deduction from three sides.** The
  working time left is never over a tier whose break was not granted; no stretch
  is worked through without the break its own length owes; and one minute less
  would always have broken one of those. The first alone is satisfied by "always
  deduct 30", and the first two together were satisfied by the version that let
  a late break pay for an early one.
- **An empty break table means the defaults, not "no breaks".** The one place
  this app overrides what the database literally says. The direction is the
  point: a break not deducted *overstates* hours worked, which is the side an
  employer is answerable for. The cost is that "no breaks at all" cannot be
  expressed, and in Germany that is not a configuration anybody needs.
- **An overridden break is never recomputed, and always marked.**
  A break of 30 the rules produced and a break of 30 somebody typed are the same
  number and mean entirely different things to whoever signs the timesheet off.
  `break_is_override` is what stops the recomputation, and since the overhaul it
  is also what draws the mark: a pencil labelled "entered by hand" beside the
  figure, replacing the amber colour (colour alone was the only difference
  between the two states). `break_differs_from_rules` is still computed and is
  not drawn on the month.
- **A break typed over from its cell has to say why**, the way a correction
  does. `DayRecord.break_reason`, asked for by the day editor when the break is typed over, and
  required by `save_day` on every new override. **It is not refused in
  `clean`**, which is the one place this differs from `correction_reason`:
  overrides made before the reason was asked for have no reason and must stay saveable.
  Handing the break back to the rules clears the reason with the flag, and the
  CSV writes it only beside "by hand", because a reason left over from an
  override that has gone would explain a computed figure as somebody's choice.
  A break field *absent* from a POST means "unchanged" and an *empty* one means
  "use the rules" — saving the comment must not quietly undo a typed break.
- **Leave is pro rata by days, never by hours.** A day of leave buys a day off;
  how long that day is does not change how many of them a year holds. Somebody
  on three ten-hour days has the same number of days off as somebody on three
  six-hour days, and scaling by hours would quietly give the second person
  fewer — which is the discrimination case every works agreement on part-time
  leave exists to avoid. `apps/organisation/tests.py` pins it with two employees
  whose hours differ by half and whose entitlement must be identical.
- **A day is only spent if it was a working day.** `Absence.working_days` walks
  the range one date at a time and subtracts three things: a date the contract
  gives no hours, a public holiday, and a date outside the employment. A version
  that subtracted two dates would be right for a full-timer taking a whole week
  and wrong for everybody else.
- **Pending is not subtracted from the balance.** A request that has not been
  decided has not been spent — showing it as spent means somebody whose request
  is declined watches their days come back, which reads as the app having lost
  them. `Balance.remaining` and `Balance.remaining_if_all_approved` are both on
  the page, side by side.
- **Time off is a year, and the square is the control.** Twelve month blocks, a
  week to a line, and clicking a day is how time off is asked for — the same
  argument the timesheet's status cell makes. A form with two date boxes cannot
  answer the question somebody actually has when they open the page, which is
  never "what is 14 March" but always "what does this fortnight look like and
  what have I already got". `_year_calendar` builds it and `_day_cell` decides
  each square, in Python for the reason `_day_row` is: a cell has to know six
  things at once — working day, public holiday, locked, what is booked on it,
  whether that is settled, whether it is half — and six nested `{% if %}`s is
  logic no test can reach. `apps/absences/tests.py::TestTheYearAsAGrid` asserts
  on the cell dictionary and never on the markup.
- **A range is chosen on the calendar the way a date range picker does it.**
  The first click on a free square marks it and a bar stuck to the bottom of
  the screen says "Now tap the last day" (This day only, Cancel). While the
  mouse or the keyboard focus moves, the days from the first to it are banded;
  the second click, in either direction, fixes the range and opens the dialog
  on it straight away, with the band still drawn behind it; closing the dialog
  lets go of the range. The same day twice is that one day; a booked square
  still opens at once. Touch has no hover, so there the band appears on
  the second tap. The band is drawn on the `td[data-cell]` cells, not the
  squares, so it runs through weekends and days off as one stretch, which is
  what a range is. The dialog used to open on the first tap and cover the
  calendar, so a week was booked by typing an end date beside the very days it
  named. The user asked for this from a screen recording of a range picker.
- **The year opens at this month, and every waiting request is listed.** In the
  current year the months already gone are a `<details>` above the rest, inside
  the same `[data-year-calendar]`; "Waiting for a decision" lists every
  undecided absence of the person's, whatever year it is in, so a December
  request for January is not on a page nobody has opened yet.
- **Three figures at the top and the middle one is not part of the first.** Off
  days, extra off days, unused off days. `special_entitled` is a total across
  the granted types rather than one stat per type, because a house with three
  of them would push the figure people came for off the end of the row.
- **A day that costs nothing is drawn as costing nothing, whatever covers it.**
  A weekend, a public holiday and a date the contract gives no hours are the
  three subtractions `Absence.working_days` makes, so a fortnight booked over
  Christmas comes out as blocks of colour with the holidays and the Sundays
  pale between them — which is exactly what was spent. Painting the whole
  stretch one colour would be the grid claiming days the balance never took,
  and the page would then be arguing with itself.
- **Extra off days are a button and not a fourth radio.** Sonderurlaub is not
  chosen by looking at a year — the date is whatever the funeral or the move
  forces — and it asks a question none of the other three does: *which*
  entitlement it comes out of, without which it cannot be saved at all. A
  fourth radio would be the one choice the form always refused until a second
  control had been answered. No grant, no button: a form whose only possible
  outcome is a refusal is worse than nothing at all.
- **Special leave cannot be asked for beyond what is left of that type.**
  `AbsenceRequestForm._refuse_beyond_special`, so the dialog and the
  timesheet's status cell refuse it alike, naming what is left and what was
  asked. What is left is the year's entitlement less what is approved **and**
  what is still waiting, so two small requests cannot together ask for more
  than there is; a request across New Year is checked per year. **Holiday is
  refused the same way** (`_refuse_beyond_holiday`, against
  `Balance.remaining_if_all_approved`, the figure the page shows), and the
  message tells the person to ask their manager in person: more days than are
  left is a conversation, not a request that can only be declined.
- **`views.book` is one door and the forms are still two.** `kind` decides
  which of `AbsenceRequestForm` and `SickForm` answers, exactly as
  `timesheets.views.set_status` decides it, and nothing else is added. It
  replaced `request` and `sick`, which differed only in the form they built:
  the calendar's pop-up offers holiday, time in lieu and sickness from one set
  of radio buttons, and a dialog posting to a different URL depending on which
  was ticked is a dialog with two ways to be wrong. A refusal is a message and
  a reload — rebuilding a year through a POST to say one sentence is a lot of
  machinery for a sentence.
- **A blank end date is refused, never defaulted to the start.** An absence
  with no end is what "off sick from Tuesday, I will say when it stops" used to
  write, and it was the one row nothing else in the app could count. Both dates
  are `required` in the pop-up and both arrive filled in, so a blank one
  reaching `book` means something is wrong rather than something is unknown.
- **`static/js/absences_year.js` writes no text.** Every sentence the dialogs
  say is rendered by the template and shown or hidden from the script — the
  same choice `monthpicker.js` makes about month names — so the German stays in
  one catalogue and reads as prose rather than as fragments glued together. The
  squares are also the *only* representation of the year: no array, no JSON
  beside the grid, because two representations is the bug where the picture and
  the booking disagree.
- **Days booked together are drawn together and can only be taken back
  together.** An absence is one row, one decision and one thing to withdraw, so
  its days are joined into a bar with two rounded ends rather than drawn as a
  line of separate tiles saying the opposite. `_join_runs` marks the middles
  per week row and compares on *identity* — the run is "the same `Absence`",
  which is exactly the unit that can be withdrawn, so two consecutive holidays
  stay two bars because they are two decisions. A run breaks at a weekend or a
  public holiday inside it, which is not a gap in the booking but the booking
  not having been charged for those days — the same thing `working_days` says.
  The pop-up follows: it is titled by the *span* rather than by the date that
  was clicked, and it says out loud that the whole booking is what goes.
  Somebody who clicked the Wednesday of a week off and pressed Withdraw
  expecting to lose a Wednesday has lost a week.
- **A run's inner edge is made transparent, never removed.** Every square
  reserves a 2px border — three things want an edge (waiting, today, the ends
  of a run) and a square that grows one only when it needs it is a square that
  moves two pixels when it does. Taking the *width* away at a join would shift
  the content box and wobble the number inside every middle day; taking the
  colour away costs nothing and does the same job. It is the opposite of
  `.pill.is-pending`'s choice for a reason: a pill's height comes from its
  padding, and a square's is written down.
- **Holiday and special leave share the green.** They are asked for through
  different controls and counted against different entitlements, but neither of
  those is something a square can say — what a square says is "you were off" —
  and a second green claiming to be a distinction is a colour somebody has to
  look up in order to learn it means nothing they can act on. For the same
  reason neither Sonderurlaub nor "a day you were not due to work" is in the
  key: one would be a duplicate swatch, and the other explains the page's own
  background to somebody who has just seen three hundred of them.
- **On the year grid, exactly one square may be positioned, and it is the
  focused one.** A ring drawn *outside* an adjacent table cell has to escape
  its own box to be seen, and escaping means depending on paint order against
  the neighbour it spills into — cells paint in document order, so the ring's
  right-hand two pixels were painted over by the next day and the focus ring
  came out with three sides. `position: relative` on `:focus-visible` lifts it
  above every sibling's background and the ring closes. Positioning the
  *hovered* square as well, which has the same geometry and had the same bug,
  fixed it standing still and broke it moving: among positioned siblings
  document order decides again, and because `box-shadow` is transitioned the
  square the pointer was resting on stayed positioned and kept clipping for
  `--dur-3` after focus had left it. So the hover ring is `inset` instead and
  never leaves its own cell. The answer to a clipped ring is one element
  allowed to escape, not two fighting about it — and never a z-index, which
  would claim a relationship to the sidebar and the modals this has nothing to
  do with.
- **Today is drawn on the border every square already has, never with an
  `outline`.** `outline` is what the focus ring uses, so a rule for today would
  have taken the ring off exactly one square of the year — the one somebody is
  most likely to be standing on. Colour only, so a day that is both today and
  still waiting keeps its dotted line and gets it in ember.
- **The contract is seven columns, not a weekly total.** A weekly total cannot
  answer either question the app is built on: whether a given date is a working
  day for this person, and how long that day is. "20 hours a week" is 8/8/4 for
  one person and 4×5 for another; they are different contracts, and the person
  who books the Wednesday off loses eight hours in one and four in the other.
- **Those seven columns live on `ContractPeriod`, one row per change, and every
  question is asked *as at a date*.** `employee.hours_on_weekday(weekday, on=day)`,
  `contract_on(day)`, `contract_spans(first, last)`. Editing seven columns in
  place would rewrite the whole year the moment somebody's hours changed:
  January's Wednesday becomes a day they never worked, March's entitlement
  becomes what a three-day week buys, and a timesheet printed in February no
  longer reproduces — with every page still rendering. `Employee` has no
  `hours_*` fields any more; anything that reads them without a date is asking
  about *today*.
- **A page that walks dates calls `employee.load_contracts()` first.** Each
  `contract_on` was a query and `works_on` asks it twice per date, so a month
  for somebody sixteen months in ran nine hundred of them and a reload took
  seconds on the NAS. The periods are prefetched once and walked in memory;
  `set_hours` and an edited range call `forget_contracts()`, because an
  instance that cached its periods and then added one would otherwise not see
  its own change.
- **`annual_leave_days` and `leave_days_in_year` are different questions and
  both are on the page.** The first is what a full year of the current contract
  is worth — the figure on the contract page. The second is what this person is
  actually entitled to *in that year*, weighted across every contract that was
  in force during it and clipped to their employment. `Balance` uses the second.
  Applying today's contract to a whole year overpays somebody who went up and
  short-changes somebody who went down; showing an October joiner a full year's
  leave is not generosity, it is a wrong number on the page they use to decide
  whether they can afford Christmas. The rounding happens **once at the end** —
  rounding each slice would hand out a day per contract change.
- **Changing hours is a separate page from correcting them.** `EmployeeForm`
  moves the *first* period (a correction); `ContractChangeForm` writes a new one
  with a date (a change). A manager who opens the contract page to fix a
  spelling must not be able to rewrite somebody's working week as a side effect,
  and a manager who means to change the hours has to answer the one question the
  contract page cannot ask: from when.
- **A change that ends is two ordinary ranges, and nothing links them.**
  `ContractChangeForm.revert_on` — "back to the previous hours from" — is asked
  only when a range is made, and writes a second range holding a *copy* of the
  hours in force the day before the first began. Not a reference and not an end
  date on the first: a correction to either must not reach into the other, and
  the date it would show on an existing range is simply the next range's own
  `valid_from`, so the field is not offered on an edit. An edited range is saved
  in place, date included, and refused if it would land on another range's
  start — `set_hours` is keyed on the date, so moving a range through it would
  leave the old row behind and add a second.
- **An employee is not an account.** `Employee.user` is nullable, because on day
  one a manager rosters eleven people and not one of them has signed in yet —
  identities arrive from the provider at the moment of a first token and not a
  second earlier. `Employee.link_by_username` makes the link at every sign-in.
  It matches `Employee.username` case-insensitively against the directory name
  the provider sent (`preferred_username`), falling back to the local username,
  and refuses to guess: the name must be non-empty, that employee must not be
  linked to another account, and that account must not be linked to another
  employee. A directory name is unique, so there is no "exactly one" condition
  to check. Anything else and nothing happens, which is visible and fixable
  (a manager links by hand on the employee page) rather than silent and wrong.
- **`SET_NULL`, never `CASCADE`, from an account to an employee.** Deleting an
  account must not take a timesheet with it: somebody who has left still worked
  the hours and payroll may need them for years.
- **Manager and staff are different rights.** `employees.is_manager` plans the
  roster and decides requests; `user.is_staff` administers the software. In a
  kindergarten those are reliably different people — the deputy head has no
  business creating logins, and whoever looks after the NAS may never have met
  the staff. `apps/employees/permissions.py` is the roster door;
  `apps/accounts/permissions.py` is the software one.
- **`own_or_manager` checks `user_id is not None` before comparing.** With both
  sides null a bare `==` is True, which would hand every not-yet-signed-in
  employee's timesheet to anybody with an account.
- **The roster is a grid, and a name in a cell is a `Shift`.** Rows are the
  week's `TimeSlot`s (time ranges, edited per week, optionally split into
  `Area`s), columns Monday to Friday. Each person placed in a cell is one
  `Shift` carrying `slot` and `area`, with `start`/`end` always the times they
  are expected — the slot's, unless the manager set their own. There is no
  separate placements table generating shifts: two stored representations of
  the plan is two chances to disagree, and the wrong one would be the one the
  timesheet reads.
- **The timesheet reads joined stretches, never raw shifts.** Somebody in the
  07:00–07:15, 07:15–08:00 and 08:00–12:00 slots was asked to work 07:00–12:00;
  comparing their single honest entry against three shifts would mark every
  such day "different from the roster". `roster.models.planned_spans` is the one
  door, and joins only where one shift ends exactly where the next begins — a
  gap stays a gap.
- **A placement is a form row, and dragging it moves the row.** Slots,
  placements and cell texts are rendered once into an off-screen holder;
  `roster_plan.js` builds the grid from the slot rows and *moves* each placement
  and text into the cell its hidden `cell` input (`<slot>|<date>|<area>`) names.
  A drop rewrites that one input. There is never a second representation of the
  week — no array, no JSON payload. The list of people "not placed yet" under
  the grid is derived from the rows on every change and stored nowhere.
- **A new slot is referred to by a browser key until it is saved.** `new-N`, so
  a range can be added and filled before the first Save; `WeekGrid.save` swaps
  the key for the row. `SlotForm.slot_key` is a `cached_property` for a reason:
  read again after the save it would answer with the new pk, and every placement
  pointing at `new-1` would miss — which is a test, because it happened.
- **The cell key is validated server-side against the week being edited.** It is
  whatever the browser sent: the slot must be on the page, the date one of the
  five shown, the area one the slot is split into. A page that trusted it would
  let a bug in the drag handler write a shift into next March from a form that
  says it is editing this week. Somebody in two places at once (overlapping
  spans on one date — touching slots are fine) is refused too.
- **A copied week is rendered, never written, until Save.** An unplanned week
  opens pre-filled from the last planned one (`draft_from`) as *initial* data on
  a GET. The POST is built from the posted rows alone and never with `initial`:
  an extra row posted back equal to its initial is read by Django as empty and
  skipped, so a draft validated against its own initial saves nothing.
  `PlannedWeek` records that a week was saved, so a week cleared on purpose is
  not filled in again. Absent, non-employed and holiday placements are left out
  of the copy.
- **A division is a roster, and nothing else knows about it.**
  `employees.Division` is a name; an employee is in one or none. `TimeSlot` and
  `PlannedWeek` carry it, so each division plans its own week, is offered only
  its own people, and drafts a new week from *its own* last one. The planner
  carries `?division=` through the week arrows and Save, because landing on
  another division's week after a save looks exactly like the save was lost.
  People in no division keep a grid of their own; **a house with no divisions
  sees the app exactly as it was before there were any**. It does not touch a
  contract, a balance or an entitlement, and the absence calendar's tick per
  division is a filter like the others. `TimeSlot.division` is `PROTECT` — a
  division with a roster behind it cannot be deleted, because the plan is half
  of "what were you asked to work" — and the page says to rename it instead.
  `PlannedWeek` is unique per week *and division* by `update_or_create` rather
  than by a constraint, because SQLite treats every null as distinct.
- **Editing a day's hours withdraws its confirmation.** Otherwise the record
  says somebody agreed to figures they have never seen, which is exactly the
  claim a timesheet exists to be able to make honestly.
- **The month is the main view, and nothing shows a week of anybody's hours.**
  `/` sends anybody with a timesheet straight to their month; what is left of
  the start page is for an account with no contract (an administrator, a
  superuser), which still needs telling so and, if it may manage, what is
  waiting. The week table, its totals and "confirm the week" went with the old
  start page: a week of the same hours beside the month was a second reading of
  one thing, and the month already takes a rostered day in one tap
  (Bestätigen beside its rostered times). **The roster is the one page that is a week**,
  because a plan is made a week at a time. Saving the month does not confirm —
  it withdraws confirmation on any day whose hours changed, and a comment is
  not hours.
- **`DayRecord.from_shifts` calls `refresh_from_db()` before applying the break
  rules.** `apply_break_rules` reads the segments through a cached relation, and
  on a record whose segments were just `bulk_create`d that cache is empty —
  without the refresh every confirmed day gets a break of nought, which is a
  timesheet that overstates everybody's hours and looks completely normal.
- **`OrgSettings.is_stored`, never `self.pk`.** The primary key is pinned to 1
  with a *default*, so an unsaved instance already has `pk == 1` and every
  `if self.pk` guard reads as True — then follows relations on a row that was
  never saved, which does not raise and quietly returns whatever is stored under
  id 1.
- **Nobody starts at nought, and the two opening figures are shaped
  differently.** `Employee.opening_balance_minutes` is signed and feeds the
  *running* hours balance from `opening_balance_on` onwards;
  `opening_leave_days` is added to exactly one year's entitlement — the year
  that date falls in — and never again, after which whatever is left carries
  forward through `LeaveCarryOver` like anybody else's remainder. Adding the
  leave every year hands somebody their joining figure again each January;
  adding it to no year loses it, which is what happens when the date is null, so
  `opening_date` falls back to the start date and the form fills it in.
- **`apps/timesheets/balance.py` and `_day_row` must agree.** The running
  balance and the rows are two readings of one thing computed by two functions,
  and the day they drift is the day a timesheet says one number at the top of
  the page and another in the middle. `test_opening.py` holds them to it across
  a credited absence, a half day, a public holiday and a contract change — the
  branches most likely to be added to one and not the other — and
  `test_month.py` adds the month's own version: the last row of the running
  column must equal `hours_balance` for that date.
- **A duration is written by `hhmm`, a time of day by `timeparse.clock`.** The
  two are wrong for each other in opposite directions and both silently:
  `clock` wraps at 24 and drops the sign, so used on a duration it renders 25
  hours as `01:00` and fourteen hours *owed* as `10:00`; `hhmm` pads and keeps
  the sign, which on a time of day would print `-00:30`. `static/js/hours.js`
  makes the same split and calls its halves `clockOfDay` and `hhmm`.
- **Everything is whole minutes, as an integer**, from the roster to the balance.
  The one exception is the contracted hours on `Employee`, which are a `Decimal`
  of hours because that is how a contract is written;
  `apps/timesheets/hours.contracted_minutes` is the only door between the two.
  No template divides by 60 — `{{ x|hhmm }}` is the one way a duration is
  written.
- **A duration can be negative and must format as `-1:15`, not `-1:-15`.** The
  balance column is worked minus contracted, and somebody who left early is
  legitimately below zero.
- **A span whose end is at or before its start crosses midnight.** The rule
  lives in `apps/timesheets/zones.py:elapsed_minutes`; a subtraction written
  inline gives a night shift minus sixteen hours, which makes a week's total
  smaller than the days in it.
- **A span is measured between two *instants*, never between two clock
  readings.** `elapsed_minutes(date, start, end, tz)`. On 363 days a year it
  returns exactly what the wall-clock subtraction returns, and on the two nights
  the clocks move it does not: 23:00–07:00 is seven hours in March and nine in
  October. Nobody notices, which is the point — the October case is the one that
  ends up in front of a labour court, because the employee was demonstrably at
  work for nine hours and the timesheet says eight.
- **Convert to UTC before subtracting two aware datetimes.** Python subtracts
  two datetimes that share a `tzinfo` by ignoring the offset entirely. It is
  documented behaviour and it silently gives back exactly the wall-clock answer
  the zone handling exists to avoid — the code reads as timezone-aware, the
  objects *are* timezone-aware, and the number is wrong twice a year. This was
  a real bug in the first version and a test caught it.
- **The zone is the workplace's, or the employee's own.** `OrgSettings.time_zone`
  is the house clock and is distinct from Django's `TIME_ZONE`, which is the
  *server's* — the NAS may be set to anything. `Employee.time_zone` is blank for
  everybody in an ordinary business and filled in for the colleague who works
  elsewhere: they clock in at nine *their* time, and a button writing the
  office's nine would record a lie about when they were at work. The house zone
  is cached for a minute and `OrgSettings.save` clears it.
- **A stored time is a wall clock reading plus the zone it was read in, not a
  UTC instant.** Storing UTC makes `08:00` render as `07:00` for half the year
  unless every single read converts back, and the read that forgets is silent.
- **A clocked start belongs to the date it is *there*.** `local_today(tz)`.
  Somebody clocking off at 00:30 in Lisbon is clocking off on a date Berlin has
  already left, and the server's date puts the end of a night shift on the wrong
  row — where it reads as a second, unexplained half-hour of work.
- **A `WorkSegment` with no `end` is a shift in progress, and it is worth zero
  minutes.** The tempting answer is "up to now", and it is wrong for the one job
  `minutes` has: it is summed into the day's gross, which the break rules and
  the balance are computed from, and a number that changes on every page refresh
  is not something anybody can sign off. `minutes_so_far` is what a page prints
  beside it and is never stored or summed.
- **At most one stretch may be open at a time**, checked in `_SegmentFormSet`
  and again in `clocking.start`. Two open stretches is a state with no reading —
  Stop would have to guess which of them it ended.
- **A running day cannot be confirmed.** `DayRecord.confirm` raises. Confirming
  means "this is what I worked", and a day with an open stretch has no such
  figure yet.
- **Start and Stop are one route, and the page offers exactly one of them.**
  The buttons in the top bar read Kommen and Gehen (clock in and clock out in
  English); the code still says start and stop.
  `apps/timesheets/clocking.py`. Which one it is is decided from the database
  and not from what the form said, so a tab left open overnight cannot start a
  second shift by being the older of the two. There is no second representation
  of "at work" — the button, the week row and the day form all read the same
  open stretch.
- **Clock out inside the same minute offers to delete the clock in.** A
  stretch of no length is refused, and the press was a mistake, so the bar
  asks (shell.js, through `appConfirm`) and posts `discard`, which
  `clocking.discard` answers by deleting the running stretch through the
  model, so the trail records it. Every save on the timesheet answers with the
  bar as it now stands (`_clock_html`), because the day editor can delete a
  running stretch or leave an In open, and a bar drawn at page load went on
  ticking a shift that was gone. Its `next` is the month, not the save route.
- **Clocking does not round.** 07:58 is stored as 07:58. Rounding always in the
  same direction is how a minute a day becomes four hours a year, and §16 ArbZG
  expects a record of the time actually worked.
- **A time is read however it was typed, and there is no format setting.**
  `8:30`, `8,5`, `8.5`, `0830`, `830` and `8` are all half past eight.
  `apps/timesheets/timeparse.py` is the one implementation and
  `static/js/hours.js` repeats it so a box can normalise itself on blur. Asking
  somebody which notation they are about to use is asking them to do the
  computer's job, and the answer is wrong the first time a colleague borrows the
  terminal.
- **Two digits after a separator are genuinely ambiguous, and the context
  settles it.** `8,30` is decimal hours to a payroll clerk and half past eight
  to everybody else — both are ordinary German. A *time of day* prefers the
  clock, a *duration* prefers decimal. One digit is decimal in both, and the two
  readings converge for the common cases. `8,50` is the one that does not
  converge (08:50 as a clock, 8 h 30 as a duration) and it is pinned by a test.
  What makes the guess safe is that **every box normalises what it read as soon
  as you leave it**, so the interpretation is on the screen before anything is
  saved.
- **`type="text"`, never `type="time"` or `type="number"`, for a time.** The
  native widgets look like the stricter choice and are the opposite: `type="time"`
  rejects `830` by *emptying itself*, so the page cannot say what was typed —
  which is the one thing a validation message needs. `type="number"` is the same
  trap wearing a different name. A test walks every `forms.py` for it.
- **A date box is `IsoDateInput`, never a bare `DateInput`.** `<input
  type="date">` reads exactly one notation, `YYYY-MM-DD`, whatever the page's
  language, and Django writes the value in the active locale — `15.07.2025` in
  German — so the box showed *empty*. Saving the employee form then wiped the
  start date of whoever was edited, and a required date silently stopped its
  form submitting at all. `config/tests.py` refuses the bare widget.
- **A break in minutes is the one field where bare digits are not hours.** The
  label says minutes, and nobody has ever meant forty-five hours by typing 45
  into a box marked "break". Anything with a separator is still read as a
  duration, so `0:45` works too.
- **Two work segments may not cover the same minute.** Checked in the browser as
  it is typed *and* in `_SegmentFormSet.clean`, and compared as minutes on a
  timeline rather than as clock values — the naive version reports every night
  shift as an overlap and lets the one real overlap through whenever a night
  shift is on the day. A segment ticked for deletion cannot clash: it is still
  in the DOM and in the POST, because a formset is an index range.
- **An employee is matched by their directory name, never by e-mail.** Synology
  SSO reads its accounts from LDAP and what LDAP carries is a username. The
  provider sends it as `preferred_username`; `SSOIdentity.provider_username`
  stores it and `Employee.link_by_username` matches on it. `Employee.username`
  is unique case-insensitively, which is what removed the "two people share an
  address, refuse to guess" branch the e-mail version needed.
- **`suggest_username` is a suggestion and stops the moment somebody types.**
  The directory is the authority on what an account is called; a house whose
  convention is `aberger` has to be able to say so. Umlauts transliterate the
  way German directories do (ä → ae), because `mller` is nobody's account name.
- **Time off in lieu costs no leave and keeps no account.** A day with no hours
  entered already reads as a shortfall against the contracted hours, which *is*
  the arithmetic of using up overtime. Recording the kind only names what the
  shortfall was for, so a manager sees a day that was agreed rather than a day
  somebody failed to answer for. Building an overtime balance on top would be
  inventing a second set of figures to disagree with the first. It is the one
  absence that credits no hours, and that is what makes the mechanism work —
  see the next rule.
- **Every other absence credits the contracted hours; time off in lieu does
  not.** `Absence.credits_hours` and `Absence.credited_minutes`, read by
  `_day_row`. A sick day is paid as though it had been worked (§3 EFZG) and so
  is a day of leave (§11 BUrlG), so both hand back the contracted minutes and
  the week comes out level with the reason named on the row. **This reverses the
  original "absence is not added back" decision**, and the reversal is not a
  preference: the first version showed a fortnight's flu as eighty hours of
  shortfall, which is a debt German law says outright the employee does not owe.
  A half day credits half, through the same `portion_of` the balance uses, so
  the hours and the days cannot disagree. **An absence credits nothing until it
  is approved** — that is `IN_FORCE` and it is one rule for every kind.
  **The credit lowers the Supposed column; it is never drawn as Actual.**
  `_day_row`'s `contracted_minutes` is the contract less what was credited
  (`contract_minutes` keeps the contract's own figure) and `counted_minutes` is
  what was worked. The saldo is identical either way, so `hours_balance` did
  not change — what changed is that Actual no longer shows eight hours on a
  day nobody was there.
- **Sickness is asked for and decided like every other absence, and the only
  thing left that is different about it is that it costs no leave.** This
  **reverses** the rule that used to sit here, under which a sick day was
  *reported* rather than requested, credited its hours the moment it was
  entered, and was stopped only by a positive refusal — the manager's button
  being a receipt rather than a permission. One absence type behaving unlike
  every other cost more than it bought: the timesheet had to say two different
  things about what a waiting day was worth, and a report against the wrong
  dates credited hours until somebody noticed.
  So `SickForm` saves `REQUESTED`, `credits_hours` is `status in IN_FORCE` for
  every kind but time off in lieu, `end_date` is required, and there is no
  open-ended sickness and no "say when it ended" route. **The cost is real and
  is written down in `docs/COMPLIANCE.md` rather than hidden**: between an
  illness being reported and a manager answering, the month shows a shortfall,
  and under §3 EFZG that figure is not a debt the employee owes.
- **What is not yet decided is the employee's; what has been approved is
  asked about.** `request_cancel` withdraws a `REQUESTED` absence outright and
  turns an `APPROVED` one into `CANCELLING`, which is a fifth status and not a
  flag: it is **still in force** — crediting its hours, still costing the leave
  — until a manager answers, because a cancellation that took effect on the
  press would move the balance before anybody had responded. `IN_FORCE` is
  `{APPROVED, CANCELLING}` and `UNDECIDED` is `{REQUESTED, CANCELLING}`; both
  are written once because the places that ask are places to forget the second
  half. Refusing a cancellation returns it to `APPROVED` rather than inventing
  "approved, but somebody once asked" — a state nothing else could read.
  `decide_cancellation` is a separate method from `decide` for the reason the
  buttons are relabelled on that card: on a cancellation, yes means the absence
  *stops* happening, and answering it with `decide` would approve the very thing
  somebody asked to remove.
- **From the timesheet cell the same line is drawn, and who is pressing decides
  which side of it they are on.** An employee clearing an approved day asks for
  a cancellation; a manager on somebody else's row takes it off outright through
  `Absence.cancel`, which still records who. On their own row a manager is the
  employee — a self-approving shortcut is exactly the audit trail this app
  keeps. An approved day cannot be *swapped* for another status from the cell at
  all: silently withdrawing it to make room is the version that loses somebody's
  holiday without ever saying so.
- **A half day is one date, and only one date.** `Absence.is_half_day` is
  refused on a range, by `clean` and by both forms. The general version — half at
  the start of a range, half at the end — is four more states and every one has
  to be right in `working_days`, in the credited hours and in the closure
  materialiser. "Wednesday afternoon, then Thursday and Friday" is two rows,
  which is one more click and no ambiguity at all about what was booked.
- **`Absence.working_days` returns a `Decimal`, never an `int`.** 0.5 has to
  survive being added to 2 and compared against an entitlement, and doing that
  in floats is how a balance page ends up reading 17.499999999999996.

## Security

- **A login is not authorisation.** `LoginRequiredMiddleware` gates on an
  enumerated open list (`apps/accounts/pages.py`) rather than per-view
  decorators, because a forgotten decorator leaves a page that answers to
  anybody and looks completely normal. Who may see *whose* time is a second
  question, answered by `apps/employees/permissions.py`; who may change the
  *rules* is a third, answered by `@staff_required`. Those two are per-view —
  and the exposure a forgotten one would create is covered from the other side,
  by tests that walk the URLconf for the `employees`, `roster` and `organisation`
  namespaces and refuse to let any route answer an account without the right.
- **One door removes anything from the audit trail, and it is
  `AuditQuerySet.purge`.** `AuditEntry.delete` raises and so does the queryset's
  own `delete` — that second half was the gap, because a queryset delete never
  calls the model's, so `AuditEntry.objects.all().delete()` would have emptied
  the table with the guard three lines away looking like it was doing something.
  `purge` is named so that using it has to be a decision: there is exactly one
  caller, the retention sweep, and a second would be obvious in a grep.
- **This app stores no files, deliberately.** There is no `MEDIA_ROOT` and no
  upload path. A timesheet is rows; a sick note is a piece of paper that belongs
  in a personnel file under somebody else's retention policy, not in a
  container's bind mount — and once one is stored here the app is holding health
  data it has no lawful basis to keep. `config/tests.py` walks every model and
  fails on a `FileField`.
- **A sick absence records that somebody was ill and never why.** There is no
  diagnosis field and no note on the sickness form, and adding one would turn an
  ordinary attendance record into a health record.
- **A sick absence is still only dates.** It is requested and decided like
  anything else now, but nothing about that added a field: no diagnosis, no
  note on the sickness form, no certificate, and a refusal's written reason is
  the manager's sentence rather than the employee's.
- **The OIDC client secret is in the database**, encrypted at rest with a key
  derived from `DJANGO_SECRET_KEY`, never rendered back to a browser, and behind
  a superuser-only page. `apps/accounts/models.py` states the trade at length;
  it was a deliberate reversal and should not be quietly undone in either
  direction.
- **Identity is the OIDC `sub`, never e-mail.** The one exception, attaching a
  token to an existing *local account* by address, is hedged about with four
  conditions in `SynologyOIDCBackend._account_to_link`: the token carries an
  address the provider has not marked unverified; exactly one active account
  has that address; that account has a local password; and it is not already
  linked to another identity. Otherwise the login creates its own account.
  Employees are never matched by e-mail: `Employee.link_by_username` matches
  the directory name (see "An employee is not an account").
- **The SSO settings page must never be able to lock everybody out.** The local
  password form stays reachable at `?local=1` whatever is configured.

## Tests

~750 cases. The value is concentrated in the ones that **discover their own
targets**, so a page added next month is covered the day it lands:

- `config/tests.py` walks the URLconf (the sidebar registry and the open list
  must both name routes that exist), every template (inline script/style,
  `onclick=`, multi-line `{# #}`, remote fonts), every `.js` file, every `.po`,
  and `main.css` (the closed scales).
- `apps/organisation/tests.py` holds the break resolution — ten lengths of day
  chosen because the naive implementation gets each one wrong — plus an
  invariant checked across every five-minute step: the working time left after
  the break must not exceed any tier whose break was not fully granted. A
  reimplementation that satisfies that cannot be wrong in the direction that
  costs somebody a break.
- `apps/absences/tests.py` pins the three subtractions in `working_days`, and
  Easter for five known years — four of the thirteen holidays are offsets from
  it, so getting it wrong moves a quarter of the year at once, and "returns a
  Sunday" is something every wrong answer also does.
- `apps/timesheets/tests.py` holds the confirm/override core, and the check that
  `static/js/hours.js` still computes the break the way Python does.
- `apps/timesheets/test_month.py` holds the month: the pairing of comings and
  goings and each shape it refuses, the correction landing *after* the break,
  the saldo's sign, and the invariant that the last row of the running column
  equals `hours_balance` for that date. Saving is per day and answers with the
  whole month, so a refusal is checked to leave that day — and only that day —
  exactly as it was.
- `apps/timesheets/test_zones.py` names the two real nights the clocks move and
  asserts seven hours in March and nine in October — plus the invariant that on
  an ordinary day the zone-aware answer equals the plain subtraction, without
  which every existing night-shift test would be quietly wrong.
- `apps/audit/tests.py` holds the trail. Two cases matter more than the rest:
  `TestNothingCanTouchIt` — an entry cannot be updated or deleted, including by
  assigning an existing pk, which is an overwrite wearing an insert's clothes —
  and `test_every_model_has_been_decided_about`, which walks every model in the
  project against the registry and fails on one that is in none of the three
  sets. The `bulk_create` blind spot is pinned by its own case, because it is the
  one that would have failed silently and in the most misleading direction.
- `apps/audit/test_retention.py` holds the retention policy, and four of its
  classes carry the weight. `TestTheCalendarYearRule` pins §147(4) AO with a case
  that shows the naive subtraction deleting a record eleven months early;
  `TestTheFloorCannotBeCrossed` is the half nobody builds, where the setting that
  destroys evidence looks like tidying up; `TestTheSweepDoesNotAuditItself` is the
  bug that would have made the first real run unusable; and
  `TestAPersonIsErasedLast` is the DSGVO answer to a problem this codebase made
  for itself by freezing a name into a table that cannot be edited.
- `apps/timesheets/test_export.py` holds the figures rather than the layout. The
  Actual column is read *out of* `build_month` rather than written down, so the
  test cannot pass by both being wrong the same way; the PDF is checked for being
  a PDF, since asserting on reportlab's bytes is testing reportlab and a golden
  image fails on a font update. `test_the_running_column_carries_into_a_partial_range`
  is the one that catches the tempting implementation: a range starting on the
  15th built from the 15th restarts the running total at nought.
- `apps/timesheets/test_limits.py` holds §3 and §5: both boundaries in both
  directions (eight hours exactly is not over eight, ten exactly is not over
  ten), the night shift whose end is on the following date, the two-stretch night
  a per-segment test gets wrong by twenty hours, and the two clock-change nights
  again — one where the wall clock would report a breach that did not happen and
  one where it would miss a real one. **The class that matters most is the last
  one**, `TestAnUnlawfulDayIsStillRecorded`: every case in it would still pass if
  the flags were deleted, and none would pass if a flag ever became a refusal.
- `apps/timesheets/test_clocking.py` holds Start and Stop, the open-ended day,
  and the four refusals (already running, nothing running, no length, inside an
  existing stretch).
- `apps/absences/test_leave_year.py` holds half days, credited hours, the
  contract history and the whole of carry-over and expiry — including the case
  that matters most: **without a recorded reminder, nothing lapses.**
- `apps/timesheets/test_locks.py` walks the write paths against a locked day —
  both pop-ups, the comment, the old day form, both confirm routes, Start, and
  every way an absence can be written. A lock is worth as much as its
  least-guarded door, and a test naming three of them passes for exactly as long
  as it takes somebody to add a fourth.
- `apps/employees/test_privacy.py` walks the *whole* URLconf and refuses to let
  any route answer somebody who is not signed in, then checks each of the
  cross-employee doors by hand. Its route-reverser fails loudly on a route it
  cannot reverse rather than skipping it, because a skipped route is an
  unchecked route.
- `apps/employees/tests.py` holds the conditions on `link_by_username`
  (`TestLinkingAnAccountToAnEmployee`), the
  manager/staff split, and a sweep that renders *every* page of somebody's
  contract. That sweep is there because of a real crash: the contract page named
  a figure its view never supplied, `hhmm_signed` was handed the empty string,
  and the page answered 500 for every employee with nothing in the suite
  noticing — because nothing had ever asked those three routes to render.
- `apps/absences/test_coverage.py` holds the coverage grid and the request
  tiles, asserting on the context dictionaries and never on the markup. The
  cases that matter are the ones about *what is drawn differently*: an approved
  day and a waiting one, a cancellation (which is both in force and undecided),
  a declined day (which is history and not on the grid at all), and the days a
  booking was never charged for.
- `apps/timesheets/test_contract_note.py` holds the note the month draws on the
  day a contract changed — including that the `Soll` column really does step
  across it, without which the note would be explaining something that did not
  happen — and the manager's person picker, whose arrows must not wrap.
- `apps/roster/test_divisions.py` holds the divisions: one grid each, a draft
  copied only from the same division, the people offered, and the delete that
  is refused once a roster exists. `apps/employees/test_contract_ranges.py`
  holds the range that goes back to the previous hours, that the two are not
  linked in either direction, the edit that may not land on another range's
  date, and the date boxes that must arrive filled in under German.
- `apps/organisation/test_regeneration.py` holds the TVöD table, every step of
  it, and the one that matters most: the steps must not move when the house's
  `leave_rounding` changes, which is what says the type is a step function and
  not a proportion.

Two harness notes carried over from the family: the `english` fixture in
`conftest.py` sets **both** `LANGUAGE_CODE` and `translation.override`, because
`LocaleMiddleware` resolves the language again per request; and the `monday`
fixture is a fixed date well clear of any real public holiday, so a test that
counts working days is not quietly changed by the calendar it runs on.

## Standing decisions

Things that look like gaps, have an answer, and are listed so the next pass
recognises them as decided rather than missed.

- **The public holidays are computed, not a dependency.** A holiday table
  somebody else maintains goes stale silently: it is right for the years it
  shipped with, and the first January nobody upgrades, every Karfreitag in the
  app is missing. Ninety lines of arithmetic have no release cadence to track and
  are pinned by a test naming real dates.
- **Land level, not municipality.** Fronleichnam in parts of Saxony and
  Thuringia and Mariä Himmelfahrt in Catholic Bavaria are decided by the town
  hall. This app answers at Land level and says so on the page — which is the
  whole reason `BankHoliday` is a *table* rather than a function: the calculation
  is a first draft, `is_generated` marks its own rows, and regenerating a year
  leaves anything added by hand alone.
- **Leave carries over, and the two halves of it expire on different terms.**
  `apps/absences/carryover.py`. `OrgSettings.statutory_leave_days` splits the
  entitlement; the statutory part carries to a deadline (31 March by default,
  §7(3) BUrlG) and the employer's extra to its own (31 December by default).
  This replaces an earlier standing decision that said carry-over was not
  modelled — the reason it changed is that not modelling it was not neutral: an
  app that silently dropped everything at midnight on 31 December was asserting
  a policy, and the wrong one.
- **`LeaveCarryOver` is the one thing in the leave accounting that is stored
  rather than derived**, and the exception is deliberate. Expiry is an *event*:
  it has a date, somebody may have extended it for one person for a reason, and
  under German law it may not have happened at all. Re-deriving it in June would
  answer with June's settings, June's contract and June's deadline — so a
  deadline extended afterwards would un-expire days that were already gone.
- **Statutory days do not lapse unless the employee was told.** Since the
  Bundesarbeitsgericht's *Hinweispflicht* decisions the employer must
  demonstrably have said what was left and that it was about to expire.
  `notice_given_on` is that record and `expires_statutory` is gated on it; a
  deadline with no notice against it is reported on the year-end page and does
  not bite. Expiring the days anyway would destroy an entitlement that legally
  still exists, along with the only record that it did. **The page says
  "lapse" only about days that will**: `Balance.lapse_date` counts the statutory
  deadline only once it bites (`_biting_deadlines`), and `only_extra_lapses`
  lets the warning name the employer's extra days alone when they are all that
  is at risk. A warning that statutory days would lapse when they could not was
  the app asserting a policy the law forbids.
- **The perishable pot is spent first.** `close_year` splits what is left by
  drawing the statutory days down before the employer's extra, and
  `statutory_remaining` reads it the same way. The other order would let
  protected days lapse while contractual extra sat safe, which is the opposite
  of what the protection is for.
- **Closing a year and expiring its days are two separate acts.** Closing
  records what was left on 31 December; expiry happens on 31 March to whatever
  of it is still there. Expiring early is refused — the days are the employee's
  until the morning after, and there is no undo.
- **Each pot lapses on its own date, measured by what was taken by its own
  deadline.** `forfeited_statutory_on` and `forfeited_employer_on`, and
  `LeaveCarryOver.lapse_due`. One date per row used to mark the row done after
  the statutory lapse in March, so `expire_due` never touched it again and the
  employer's extra never lapsed, while the page said it would not. And it
  subtracted every day taken in the year, so a November holiday counted as
  having saved statutory days that had gone in March. Now the pot whose
  deadline bites first absorbs what was taken up to that deadline, the other
  absorbs what was taken up to its own; a statutory pot nobody was told about
  never bites, so the extra is spent first. Rows written before the fix keep
  the figures they recorded: a lapse is history, and is not recomputed.
- **After a deadline only the unused part of a pot leaves the entitlement.**
  `statutory_available_on` and `employer_available_on` read the same
  `pot_usage` as the expiry, so the balance and the lapse cannot disagree. The
  pot used to drop out whole, and the days spent from it before the deadline,
  which `Balance.taken` still counts, came off a second time. Once a lapse is
  recorded its figure decides, so the balance matches the row even where an
  old run recorded something different from what `lapse_due` would say now.

- **The week starts on Monday and it is not a setting.** Germany's week starts on
  Monday and `date.weekday()` numbers it that way, so a weekday index never needs
  converting. A configurable first day would mean every seven-long list in the
  codebase knowing which rotation it is in, for a business that will never change
  the answer.
- **The roster's five columns never reflow to one.** At a narrow width the grid
  scrolls sideways inside `.rgrid-scroll` instead. A week that is not its days
  side by side is not a week, and the comparison across days is the whole reason
  anybody opens the page. The
  contract's seven hour boxes *do* reflow, because they are seven independent
  numbers and nothing is compared across them.
- **A week is copied only into a week nobody has planned.** There is no "copy
  that week here" over an existing grid and no "fill from contracts" any more:
  the grid replaced both, and a copy on top of a planned week is exactly the
  duplicate the old "adds rather than replaces" rule existed to make survivable.
- **On the grid an area is its icon; it is made and changed from a range's
  areas menu, and saved on its own.** The name is the header's tooltip and
  screen-reader text — five names down the side made the grid too wide to see
  a week at once. The pencil and "+ New area" in the menu open a dialog that
  posts to `roster:area-new` / `area-save` / `area-delete` and gets JSON back,
  so adding a room half-way through planning neither saves nor loses the week:
  an area is shared by every week, not part of this one. The script then puts
  the answer into every menu on the page, including the blank slot template.
  An area some week has used answers 409 to a delete and is switched off
  instead; switched off, it stays in the menu (that is where it comes back on)
  but cannot be ticked on a range that does not already have it.
- **Removing an area from a slot moves its people, it does not drop them.** They
  go to the slot's first remaining cell that day — a visible name in the wrong
  room takes one drag to fix; a name that silently vanished is noticed the
  morning nobody is in the room. Text in a removed area is dropped, because it
  is already off the page.
- **Away is red on the roster, and only there.** `--away` (currently `--danger`'s
  value) is a token of its own because the people planning the week asked for
  red, and "away" and "destroys something" must be able to part company.
  Sickness stays `--plum` everywhere else.
- **A closure materialises absence rows rather than being consulted at read
  time.** So the balance page shows it beside the days somebody chose, in one
  list with no second code path — and somebody who joins in September does not
  retroactively acquire the August closure.
- **`Balance` is derived, never stored.** A stored balance has to be kept in step
  with every absence written, withdrawn, approved and declined, and with every
  contract change that moves the entitlement underneath it. Each of those is a
  chance for the figure and the absences to disagree, and when they do the number
  on the page is wrong with nothing on the page to show it.
- **One `_day_row`, one `Balance`, used by both the employee's page and the
  manager's.** A figure that reads differently depending on who is looking at it
  is the single most damaging bug this app could have, and two implementations is
  how it happens.
- **The day and confirm routes are duplicated under two prefixes.** `day` and
  `employee-day` resolve to one view and differ only in their path, because
  `apps/nav.py` keys the sidebar on the resolved `(app, url_name)` pair and a
  single shared route would light "My time" while a manager was looking at
  somebody else's Tuesday. The prefix is presentation; `own_or_manager` in the
  view is the check.
- **Three assignment modes for special leave, not one.** Fixed, pro rata and a
  threshold table all exist in real agreements and give genuinely different
  numbers. A single pro-rata mode would be tidier and would silently turn
  "everybody gets their birthday off" into "everybody gets three fifths of their
  birthday off". The threshold mode's *gap* is the point: "five days a week gets
  two, three days gets one" says by implication that two days gets none.
- **Having a leave type does not grant it.** `SpecialLeaveGrant` is the row that
  says a particular person has one, which is what makes it possible to offer a
  type to some employees and not others without inventing a second type for the
  people who do not get it. A type not listed on somebody's contract is not
  theirs — it is not "zero days of it".
- **Deleting is refused once anything is recorded**, for employees and for leave
  types alike, and the message names the reversible operation instead. The
  destructive version exists for the row created by a mistyped name ten seconds
  ago and nothing else.
- **`tzdata` is an unconditional dependency, not a Windows-only one.**
  `zoneinfo` reads the operating system's IANA database and falls back to the
  wheel when there is none — and `python:3.13-slim`, which is what the container
  runs, is not guaranteed to carry one. Without it `ZoneInfo("Europe/Berlin")`
  raises, `zones.py` falls back to UTC exactly as designed, and every clocked
  time is an hour or two out all summer in a way that looks almost right.
  `test_zones.py` asserts four real zones resolve, so dropping it is a red
  build rather than a silent hour.
- ~~**No in-app export.**~~ **Reversed**, and the reason is written out in
  `apps/timesheets/export.py`. The old argument — the database is one SQLite file
  Hyper Backup already covers, and a payroll format is a question nobody has
  asked — is still true in both halves. What changed is that five separate duties
  turn out to be one feature and four of them have nothing to do with payroll:
  GoBD Datenzugriff Z3, §9 BVV machine-evaluability for a DRV auditor, an FKS
  inspector at a desk, DSGVO Art. 15(3), and the employee's right to obtain a
  copy in the June 2026 ArbZG draft.
- **The break rules default to the statute exactly**: 30 minutes over six hours
  and 45 over nine (§4 ArbZG). **This reverses an earlier decision** that made
  the second tier eight hours, on the argument that a default about a legal
  minimum may only err towards the employee. It reads as a wrong figure to
  anybody who has looked the law up, and a default that has to be explained is
  not a safe default; a house that wants 45 minutes at eight hours says so in
  one edit on the settings page. An administrator can still edit the table
  looser than the law and nothing stops them, which `docs/COMPLIANCE.md` lists
  as a gap.
- **The app holds no health data and must not start.** Sickness is a date range
  and nothing else — no diagnosis, no note on the form, no certificate. The eAU
  flow keeps that between the doctor, the insurer and payroll, which is where it
  belongs. The same argument applies to SGB IX disability leave: naming a leave
  type after it makes the grant list a record of somebody's disability status.
- **Everything a drag does on the roster can be done from the keyboard.** Typing
  a name in a cell places that person (the suggestions are a listbox with arrows
  and Enter); Delete on a focused name takes it out; Enter on it, or the
  context-menu key, opens its own times. A drag cannot be offered to a screen
  reader at all, so these are not a courtesy.
- **The roster drags with pointer events, not HTML drag-and-drop.** The tablet in
  the staff room is the case: HTML drag-and-drop does not start from a touch on
  most of them, and where it does it starts from a long press — the gesture the
  page needs for somebody's own times. Names carry `touch-action: none` so a
  finger drags them; everywhere else a finger still scrolls.
