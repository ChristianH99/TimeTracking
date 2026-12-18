# Design guide

How this app looks, reads and behaves, and how to add to it so that the new part
looks like it was always there. **Read this before any change to a template,
stylesheet, script or user-facing string.** Update it in the same change when you
add or change a design decision.

The rule for new work: **existing components and tokens come first.** A new
pattern needs a reason that the existing ones cannot meet, an entry in the
decision log below, and a section under Components.

The code is the source of every value. This guide names tokens, classes and
files and says what they are for; it does not copy values, so it cannot drift
from them.

Contents: [Users and devices](#users-and-devices) ·
[Principles](#principles) · [Decision log](#decision-log) · [Tokens](#tokens) ·
[Components](#components) · [Layout and interaction](#layout-and-interaction) ·
[Text](#text) · [Banned patterns](#banned-patterns) ·
[Technical constraints](#technical-constraints) · [Checklist](#checklist-for-new-ui)

---

## Users and devices

**Employees**: kindergarten staff, mixed technical skill, some not native German
speakers. Laptops and tablets. In order of frequency they confirm rostered times,
enter different times, request time off. They rarely clock in and out.

**Managers**: laptops and desktop monitors. They plan the roster, decide
requests, close months and years.

**Staff and superusers**: administer the software (settings, accounts, sign-in).

| Use | Viewports designed and tested |
|---|---|
| Tablet, touch, both orientations | 768×1024, 1024×768, 820×1180, 1180×820 |
| Laptop and desktop | 1280×720, 1366×768, 1440×900, 1920×1080 |
| Phone (must work, not optimised) | 390 wide |

The intended look is **calm, warm and practical**: warm paper and ink, one deep
teal for everything you can press, and colour otherwise only where it carries a
meaning. Friendly but not childish. Light mode only.

## Principles

1. **Every control an employee touches is clear without training.** The two
   things a day needs are buttons with words on them, on the day.
2. **Frequent tasks are fast and hard to get wrong.** One press to confirm a
   rostered day; "Save and next day" for a run of days; nothing saved halfway.
3. **Short text.** Explain only what is not obvious; see [Explaining things](#explaining-things).
4. **Hierarchy from layout, spacing and type**, not from boxes and colour.
   A card is used only for a thing that really is a separate object.
5. **Colour has one meaning everywhere and is never the only signal.** Every
   coloured state also has a word or an icon or a shape.
6. **What must be known before acting is on the page**, never only in a
   tooltip: a missing reason, a working time limit, a locked day, a failed save,
   what withdrawing does.
7. **A failure never looks like a success.** A refused save leaves the dialog
   open with the reason beside the field; a note that did not save stays marked;
   a failure toast does not fade.

## Decision log

Newest last. A changed decision is marked *Replaced* and points at its
successor; it is not deleted.

**D1. The overhaul changes the house style, deliberately.** The shell, tokens
and nav were treated as a settled house style (CLAUDE.md). The brief for the UI
overhaul asked for a new design system, new navigation and a new top bar for a
first impression on a kindergarten team, which is a reason of the size the house
style asks for. Applies to: everything under `static/css/main.css` and
`templates/base.html`.

**D2. One typeface: Inter, self-hosted.** Inter has a tall x-height that reads
well on tablets at small sizes, clear German umlauts and ß, and true tabular
figures, which the timesheet's columns need. One family instead of two (Manrope
headings were dropped) keeps the page calm and removes a font download.
Rejected: Atkinson Hyperlegible (excellent legibility, but no tabular figures in
the hosted version, and it would add a second family for the figures); a system
stack (Segoe UI on Windows has tabular figures, but tablets would get a
different face and different widths, and the grid would not line up the same
everywhere). Licence: SIL OFL 1.1, `static/fonts/OFL.txt`.

**D3. Palette: warm neutrals, one teal for action, one terracotta accent for
today.** Teal is calm, reads as "press here" without the alarm of red or the
generic look of default blue, and keeps 7.6:1 on white. The accent marks *today*
and nothing else, so it is learnt once. Rejected: keeping the ember top bar (a
coloured bar competes with every state colour below it); a dark sidebar (heavier
than the content it frames). Values: the token block in `main.css`; every text
pair is checked at 4.5:1 or more and every control edge at 3:1.

**D4. Light sidebar, white top bar.** The page's own content carries the colour.
Applies to: `templates/base.html`, the SHELL and TOPBAR sections of `main.css`.

**D5. Navigation by group, with icons and words.** "My time" and "Team" are
plain group names, not links; every entry has an icon *and* its name. "Start"
appears only for an account with no timesheet, because for everybody else it is
the same page as Timesheet. Requests is first under Team because it is what
needs a manager's attention; its count is a badge with screen-reader text.
"People" (accounts) is renamed "Accounts", so it is no longer confused with
"Employees". "Absence calendar" is "Who is off".

**D6. The top bar says where you are; the page says what you can do.** The
`<h1>` is the page name and what it shows ("Timesheet November 2026"),
separated by weight and space, not a dash. Help, clocking in and out and the
language are in the bar because they are about the person, not the page.

**D7. Clocking in and out is quiet until it is running.** It is rarely used: a
small secondary "Clock in" when nothing runs; a green label with the start time
and the time so far, and "Clock out", while a shift runs. The words are the
timesheet's own: Kommen and Gehen in German.

**D8. Help: a "?" for one sentence, a Help panel per page, a Help page for
everything.** The "?" is a toggletip (click, tap, Enter; Escape or outside
closes; never hover only; never the native `title`). It sits at a column or
section heading, never once per row. The Help panel shows the current page's
section; the Help page (`/help/`) holds all sections the role needs, from the
same partials, so every sentence exists once. No onboarding tour.

**D9. The timesheet keeps its grid and gains the two obvious actions per day.**
A day with nothing entered and a roster shows the rostered times, **Confirm**
and **Change**. A day with nothing rostered shows **Enter times**. A day with
times shows them as pairs, and pressing them opens the day.
Rejected: a list of day cards on tablets (loses the column that is read down,
which is how people check a month); a separate "confirm the week" (needs a
decision, see Proposals).

**D10. One day editor replaces three pop-ups.** Times, break, correction and
note for one day, in one dialog, saved together. The three pop-ups each saved
part of a day that is read as one (the break depends on the times; the
correction comes after the break). "Save and next day" makes entering a run of
days fast by keyboard.

**D11. Times are entered as In/Out pairs, one line per stretch.** The server
still receives a sequence of comings and goings (`apps/timesheets/bookings.py`
is unchanged); the editor writes each line as an In and, if filled, an Out.
"Two comings in a row" cannot be typed at all. Rejected: the punch list with a
Coming/Going toggle per line (it asked people to think in punches, which is a
terminal's model, not a person's).

**D12. Cells the server redraws are rendered by the server.** After a save the
response carries each changed cell already rendered from the page's own
partials (`templates/timesheets/_*_cell.html`). The script puts them in place
and never builds a cell. So a cell looks the same after a save as after a
reload, by construction. Applies to any future page that repaints after a save.

**D13. The timesheet chooses columns by the room it has** (a container query on
`.month-wrap`), not by the window width, because the sidebar comes and goes. At
1200px of table every column has its own; from 900 to 1199px the note moves
into a second line of the Times cell; under 900px break and correction follow;
under 640px it scrolls sideways inside its frame. Nothing is dropped.

**D14. Absence states are told apart by shape, word and icon, never colour or
an edge alone.** Approved: filled. Waiting: outline with a dashed edge and an
hourglass in labels. Cancellation asked for (still in force): filled and
striped, with an undo arrow in labels. Half day: lower part filled. The colour
says the kind (holiday, sickness, time off in lieu, closure). The same rules on
every page that draws an absence.

**D15. Time off leads with what is left and what is waiting.** Entitlement,
approved, waiting and left as plain figures with one proportion bar; the
requests still with the manager next, each with what can be done about it; then
the calendar. "Request holiday" and "Enter sickness" are buttons at the top as
well as a tap on a day, because a first-time user does not know the calendar is
the control.

*Carry-over* is already one notice under the figures (`Balance.expiring_soon`,
eight weeks before a deadline); extend that notice rather than adding a second
one. *Request holiday* anywhere on the page is a
`<button data-book-open="holiday|sick">`: `absences_year.js` binds every such
button present when the page loads and opens the request dialog on today.

**D16. Special leave is a choice in the same dialog**, with its kind chosen
there. Rejected: a second dialog behind a second button (two places to look for
one task).

**D17. Saves announce themselves in a toast at the bottom of the screen.**
Success fades after five seconds; failure stays until dismissed. The region is
`role="status"`. Rejected: a status line at the top of the timesheet (out of
sight when the edited day is near the bottom).

**D18. German uses "du".** The staff of a kindergarten use "du" with each other
and the app is their tool, not a letter from the employer. The catalogue used
"Sie" before the overhaul; the whole catalogue is in "du" now.

**D19. Checkpoint feedback (26.11.2026).** Phase 1 approved. Decided by the
product owner:

- *Bestätigen confirms the day.* It posts to `confirm_day`, which goes through
  `DayRecord.from_shifts`: the roster times are copied in, the source is
  "confirmed as rostered", and when and by whom are recorded. A confirmed day
  shows a check beside its times. It is refused on a day that already has
  times, so it never replaces what somebody entered. Replaces the earlier
  behaviour, in which the button saved the roster as hand-entered times and
  nothing in the interface ever confirmed a day.
- *`/?month=` keeps the month* when it redirects to the timesheet.
- *Kommen / Gehen* stay as the clock-in and clock-out buttons.
- *German terms*: **Plus/Minus** (a day's difference), **Saldo** (the running
  hours balance; replaces "Stundenkonto" from D-glossary v1) and **Soll**.
  Superseded by D37: Ist, Saldo, Laufender Saldo.
- *The manager is "Vorgesetzter"* in German text: dein Vorgesetzter, deinen
  Vorgesetzten, deinem Vorgesetzten. English stays "your manager".
- *Say less.* Text the layout already says is removed (see "Say less" under
  Text). The first example was "Was ist es?" above the kinds in the request
  dialog.
- Proposal 2 (confirm all open days at once) was not taken up.

**D20. The roster says what state the week is in, in words.** Saved, draft
(copied from an earlier week and not saved yet) and unsaved changes are named
in the bar above the grid; a draft's frame is dashed as well, because a draft
that looks saved is the week nobody presses Save on. While a name is dragged,
every cell it can land in is marked and a cell it cannot is not. A refused save
names the problem at the cell or row it is about, not only at the top. Away is
still red on the roster (CLAUDE.md), and now carries a mark and the hourglass as
well, so red is never the only difference. A name's own times read "from 07:30"
/ "until 11:30" rather than a range with a dash. An open areas menu closes on
Escape or a click outside, but not when its own area dialog closes, because
that is where somebody goes on working.

**D21. Manager pages lead with what needs attention.** The team overview, month
end, who is off, requests and year end put first what is waiting, which days
have no times and which months are open. Every decision says its consequence
before the button: deciding a request says what it leaves of the person's
holiday; locking, closing, expiring and extending say what happens and to whom;
expiring says it cannot be undone. A cancellation is drawn striped here as on
Time off (D14).

**D22. Long forms are grouped, and every field says whether it is required.**
The contract form is in sections (person, employment, working week, holiday,
special leave, earlier balances); "required" or "optional" is in the label;
an error sits under its own field, which is marked `aria-invalid` and points at
its help and error with `aria-describedby` (`fieldui.control`); only an error
about the whole form is at the top. One partial, `templates/settings/_field.html`, draws a field
everywhere so the rule cannot be forgotten on one page. A person who cannot be
deleted is told why before any delete button is offered.

**D23. The audit trail is read in words.** `apps/audit/views.py` names records
and fields by their verbose names, shows a stored choice by its label and dates
the German way. Only the presentation changed: what is stored is untouched and
a secret is still only "changed" (`REDACTED_HINTS`).

**D24. Settings explain the legal options in one sentence each, and Retention
says it deletes nothing.** Working time settings are grouped; each option with
a legal or accounting meaning has one sentence beside it and the rest is in
Help. The Retention page says on the page that it only saves periods and
reports, and that deleting is a command (`apply_retention --apply`).

**D25. Error pages say what happened and the way back.** 404, 403, 500 and the
CSRF failure have their own templates. 404 and 403 render inside the shell, so
the way back is the menu. A permission failure answers 404 on purpose (the app
does not confirm that somebody else's page exists), so the 404 sentence covers
both: "This page does not exist, or you may not open it." The 500 page stands
alone (no shell, no database, no context processors), because whatever failed
may be what the shell needs. The CSRF page says nothing was saved and why that
happens (a page left open a long time, blocked cookies).

**D26. The printed sheet is the screen on paper.** `apps/timesheets/export.py`
`to_pdf`: a header with person, period, who exported it and when; the table
with the glossary's column names; weekends shaded; a header row repeated on
every page; totals kept together; "Seite 1 von 3". An empty cell means no
answer, `00:00` means nought, as on screen. There is no Bestätigt column on
paper; when and by whom a day was confirmed is in the CSV. The CSV's format is fixed
(separator, BOM, column order, decimal column) and only its header words follow
the glossary.

**D27. The Help page shows each role what that role can open.** Everybody:
timesheet, Time off, history, getting around. A manager adds the roster, the
team pages, employees and export; staff add the settings; a superuser adds
single sign-on. Tested per role in `apps/timesheets/test_ui.py`.

**D28. No dashes as punctuation, in English either.** Model labels, help texts,
choices and messages were reworded, with migrations that change labels only and
emit no SQL. A page `<title>` separates with a middle dot. New audit notes
write a range as "to"/"bis"; entries already stored are left as written,
because the trail cannot be edited.
One exception: between two clock times on the printed sheet the en dash is
the range sign, not punctuation (`08:00–16:30`). "08:00 bis 16:30" made the
Times column too wide to read down, and the user asked for the dash back.

**D29. Three balance figures, three names.** One word, Saldo, stood on three
numbers: the column, the figure above the table and the month's own figure. On
a past month the figure above the table is the balance at that month's end, not
today's, and a reader took the three for one number that disagreed with itself.
Now the column is **Saldo**; a single figure says which point of it it is
(**Saldo heute**, or **Saldo am 30.11.2026** on a finished month); and the
month's figure is **Plus/Minus im Monat**, because it is the Plus/Minus column
added up. A toggletip inside a `.fact` opens below or above the whole fact,
never over the figure it explains (`shell.js`). The German words changed in
D37; the three names stay three.

**D30. The printed totals stop at today** (`export.totals_for`), as the screen's
do; the whole range's Soll gets a line of its own when it differs.

**D31. "Lapse" is said only about days that will lapse.** The warning on Time off
and on the employee's leave page names the date the first days really go, and
says "the extra days" when only the employer's extra is at risk.

**D32. A warning, not a refusal, where the record may well be right.** An absence
set on a day with times gets a warning that names the dates; clocking in on a
confirmed day asks first. An overlap refusal names the booking it clashes with
and links to it on Time off.

**D33. Time off opens at now.** In the current year the months already gone are
folded into "Früher in diesem Jahr: Januar bis November"; the waiting list has
every undecided request, next year's included.

**D34. Change starts from the roster.** Ändern beside the rostered times opens
the day editor with them filled in; closing it untouched saves nothing.
Bestätigen stays the one-tap path.

**D35. A range is chosen like a date range picker.** On the Time off calendar
the first click marks a day and a bar stuck to the bottom of the screen says
"Tippe jetzt auf den letzten Tag" (with Nur dieser Tag and Abbrechen). Moving
the mouse bands the days up to the pointer; the second click fixes the range
and opens the dialog on it at once, with the range still drawn behind it.
Closing the dialog lets go of the range. The same day twice is one day. (A
first version kept the range on the calendar and asked for Weiter before the
dialog; the user wanted the dialog on the second click.)
The two ends are filled in `--c-primary`, which is not a kind's colour, and the
days between share one band in `--c-primary-soft` drawn on the cells, weekends
included, with the figures in bold.

**D36. No "Anders als geplant" label on the month.** A day whose times differ
from the roster is not labelled; the small green tick beside times copied from
the roster already says which days match it, and the label was a word on many
rows saying the opposite of a mark that was already there. `differs_from_roster`
is still computed for each row and is not drawn.

**D37. Ist, Soll, Saldo, Laufender Saldo.** The German column words follow the
team's: **Ist** for what was worked (was Gearbeitet), **Soll** unchanged,
**Saldo** for Ist minus Soll on a day and summed over a month (was Plus/Minus),
and **Laufender Saldo** for the running balance (was Saldo), written **Lfd.
Saldo** where it is a column head or table cell and in full in sentences and
above the table ("Laufender Saldo"). The English words are unchanged. A
sentence about time worked still says "gearbeitet" ("08:45 gearbeitet"), because
"Ist" is a label and not a verb. The CSV's header words follow, which its fixed
format allows.

**D38. One figure above the month, on the toolbar's line.** Only the running
balance (Laufender Saldo, or Laufender Saldo am … on a finished month) is shown above the
table, between the pickers and the actions; the month's Saldo and the rest are
at the foot of the table. The actions are one group that wraps whole and stays
at the right; on a phone the balance takes its own line. **A working time
warning can be accepted** (Akzeptieren, or Alle akzeptieren when there is more
than one): it leaves the list above the table and keeps its mark on the row.
Kept on the server per reader and per sentence (`LimitAcceptance`, audited,
in the working time retention class), so a figure that changes comes back and
an employee accepting theirs does not empty their manager's list.

**D39. One people filter, on every list of the team.** Who is off, Employees
and Month end carry the same Personen disclosure (`_people_filter.html`,
`people_filter.js`): Everybody, a tick per division, a tick per person, "3/6"
beside the name while anybody is hidden, nothing saved. It sits on the
toolbar's line before the page's buttons, and on Employees the search shares
that line, so the page head above it is gone there. The filter only ever hides
rows; a page that hides more (the Employees search, who left) combines both.
**On Month end a hidden person is unticked**, and the header tick speaks only
for the people on show, because a hidden checkbox is still posted and "lock
everybody" on a filtered list must not lock the people filtered away.

**D40. An untouched roster draft does not ask before you leave.** The bar
still says "Entwurf, noch nicht gespeichert" and the frame is still dashed
(D20), but leaving loses nothing: the same week is copied again on the next
visit. Asking was a question about nothing every time a manager looked ahead.
The first change to a draft makes it dirty like any other page; a refused save
still asks, because what was typed exists only in that page.

## Tokens

All in the token block at the top of `static/css/main.css`. Names only here.

**Ground**: `--c-canvas` (page), `--c-surface` (tables, dialogs, inputs, top bar),
`--c-sunken` (weekend rows, quiet areas), `--c-sidebar`, `--c-hover` (row or quiet
control under the pointer), `--c-line` (between surfaces), `--c-line-soft`
(between rows), `--c-line-strong` (the edge of a control; meets 3:1).

**Text**: `--c-ink` (body, headings), `--c-ink-2` (secondary), `--c-ink-3`
(quiet text, placeholders; still 4.5:1 on canvas and sunken), `--c-ink-faint`
(decoration only, never text that must be read).

**Action**: `--c-primary` (buttons, links, focus ring, current item),
`--c-primary-hover`, `--c-primary-soft` (ground of a selected thing),
`--c-on-primary`.

**Today**: `--c-accent`, `--c-accent-soft`. Only for "where you are in time".

**Meaning**: `--c-ok` / `--c-ok-soft` (approved, saved, positive balance),
`--c-wait` / `--c-wait-soft` / `--c-wait-line` (waiting for a decision),
`--c-danger` / `--c-danger-soft` (errors, refusals, destroying actions),
`--c-neg` (a negative balance: same value as danger, separate name because
being behind is not an error), `--c-breach` / `--c-caution` and their soft
steps (working time limits, flagged never refused), `--c-info-soft` (a neutral
notice).

**Absence kinds**: `--c-holiday` (holiday and special leave), `--c-sick`,
`--c-lieu` (time off in lieu), `--c-closure`, each with `-soft`. Components set
`--kind` / `--kind-soft` from these and draw states from the pair.

**Translucent, on purpose**: `--fillable-bg`, `--fillable-line` (an empty cell
that can be filled, over three different row grounds), `--c-scrim`,
`--c-on-dark-hover`, `--c-stripe`.

**Scales** (closed; a missing step is added to the scale, never written raw):
`--space-1…10`, `--text-2xs…4xl` (body is `--text-md`, tables `--text-base`;
`--text-2xs` never for text that must be read), `--radius-xs…lg` and
`--radius-pill` (count badges only), `--shadow-sm/md/lg` (row highlight,
menus, dialogs; nothing on the page itself floats), `--dur-1…5`, `--z-*`
(named layers; never a raw z-index).

**Controls**: `--control-h`, `--control-h-sm`, `--tap`. They grow to 44px under
`(pointer: coarse)`, so every control is a comfortable touch target on a tablet
without making the laptop layout loose.

`config/tests.py::TestTheScalesAreClosed` fails on a raw colour, font size,
spacing, duration or z-index outside the block.

## Components

Each: purpose, when to use and not, markup, script hooks, states, touch,
keyboard and accessibility, and where it is used.

### Buttons
Purpose: an action. **Primary** `.button`: the one thing this view is for, at
most one per view or dialog. **Secondary** `.button button--secondary`: other
actions. **Quiet** `.button button--quiet`: actions beside content (PDF, CSV,
"Add a correction"). **Danger** `.button--danger`, `.button--danger-quiet`:
removes something. **Small** `.button--small`: inside tables and dense rows.
Label: a verb that names the action ("Request holiday", never "OK"), with an
icon before it when the icon helps recognition. Busy: the script sets
`disabled`, `aria-busy="true"` and `.is-busy` and says "Saving". Touch: height
from `--control-h`. Example: `templates/timesheets/_times_cell.html`.

### Icon button
`.icon-button` (`--quiet` without an edge). Only for an icon whose meaning is
unmistakable (chevrons, close ×) and always with `aria-label`. A disabled
arrow is a `<span class="icon-button" aria-disabled="true">`. Example:
`templates/_month_picker.html`.

### Icons
`{% icon "name" %}` in templates (builtin, no load), `window.ttIcon(name)` in
scripts. Lucide line icons from `static/icons/ui.svg`, `currentColor`, sized in
em. Decorative by default; pass `label="…"` only for an icon that stands alone
outside a labelled control. To add one see [Technical constraints](#technical-constraints).

### Fields
A `.field` holds a `<label>`, the control (`.input` or any form control), an
optional `.field-help` and a `.field-error` (empty until there is an error,
`role="alert"`). Required fields say "(required)" in the label; optional ones
"(optional)". Errors set `aria-invalid="true"` on the control and say what is
wrong and what to do. Times use `data-time-input="clock"` (normalised on blur
by `timeinput.js`); durations `data-duration-input`. Never `type="time"` or
`type="number"` (CLAUDE.md says why). On touch, inputs are 16px so iOS does not
zoom. Example: `templates/timesheets/_day_editor.html`.

### Choice set
A few mutually exclusive options as buttons: `<fieldset class="choice-set">`
with `<label class="choice"><input type="radio"><span>{% icon "check" cls="choice-mark" %}Word</span></label>`.
The check shows the chosen one by shape as well as colour. Example: the kind
choice in `templates/absences/_book_dialog.html`.

### Status labels
`.pill` plus one modifier per meaning, small radius, word always present:
kinds `pill--holiday` / `--special` / `--sick` / `--overtime` / `--closure`,
public holiday `pill--public` with the sun icon, `pill--muted` for a neutral
fact. Waiting: add `is-pending` and the hourglass icon. Cancellation asked for:
`is-pending` and the undo icon. Request states as words with icons:
`templates/absences/_absence_state.html` (`.state--ok`, `--wait`, `--no`,
`--off`). Use these partials; do not invent a new label for an existing state.

### Notices
`<div class="notice notice--{info|success|warning|error|wait}">{% icon … %}<span class="notice-text">…</span></div>`.
A sentence the page needs read: what happened, or what is wrong and what to do.
Django messages render this way automatically (`base.html`), with a dismiss
button from `shell.js`. No coloured edge stripe.

- **Icon per variant**: info `info`, success `circle-check`, warning
  `triangle-alert`, error `circle-alert`, wait `hourglass`. (The carry-over
  notice on Time off is info that turns warning when a deadline is near and
  keeps its `info` icon; that is the one exception.)
- **Text**: a `<span class="notice-text">` for one sentence; a
  `<div class="notice-text">` with `<p>`s for more.
- **Role**: an error that answers something the person just did has
  `role="alert"`; a notice drawn with the page has no role.
- **No buttons inside a notice** so far. If one is ever needed, put a single
  secondary small button after the text, check it at 390px, and add the pattern
  here.
- **Warning uses the caution colours** (`--c-caution`, `--c-caution-soft`):
  caution means "look at this before it is too late", which covers working
  time limits and deadlines alike.

### Toasts
`window.ttToast(text)` and `window.ttToast(text, {error: true})`. The result of
a save done in place (no reload). Failure toasts stay until dismissed. Not for
anything that must be read before acting: that is a notice.

### Dialogs
Markup: `.modal-overlay` > `.modal[role=dialog][aria-modal][aria-labelledby]` >
`.modal-head` (title, close icon button) + `.modal-body` or a `.modal-form`
holding `.modal-scroll` and `.modal-actions`. Always opened through
`window.modalController(overlay, {beforeClose, onClose, backdropCloses})`,
which traps focus, returns it, and closes on Escape. `beforeClose` may refuse
and ask first (the day editor does when something typed would be lost). A
dialog with input sets `backdropCloses: false`, so a stray tap does not lose
it. Confirmations: `window.appConfirm({title, body, accept, danger})` or a form
with `data-confirm`, `data-confirm-title`, `data-confirm-accept`. On touch the
dialog sits at the top and is capped at the visible height (`--vvh`), so the
on-screen keyboard never covers the field or the buttons.

### The "?" toggletip
`{% include "_tip.html" with label=_("Word") text=_("One or two sentences.") %}`.
Behaviour in `shell.js`, delegated, so it works in redrawn cells and in
dialogs. One per heading, never per row.

### Data table
`<div class="data-table-wrap"><table class="data-table">`. Column headings in
sentence case. Figures in `td.numeric` (right-aligned, tabular). Row headers
`th[scope=row]`. Dense views (timesheet, calendars, roster) have their own
sections in `main.css` and follow the same rules.

### Facts
`<dl class="facts"><div class="fact"><dt class="fact-label">…</dt><dd class="fact-value">…</dd></div></dl>`.
A few labelled figures in a line at the size of a heading, not a dashboard
tile. Example: the top of the timesheet.

### Pickers
`templates/_month_picker.html`, `templates/_employee_picker.html`. Arrows
either side of a `<details class="picker-pop">` holding links; works without
script. Disabled arrows at the ends of a list, never wrapping.

### Empty state
`<div class="empty-state"><h3>What will be here</h3><p>One sentence.</p><button class="button">The first step</button></div>`.
Every empty list says what it will hold and offers the first step.

### Save state on a cell
A note box being saved has `.is-saving`; one that failed has `.is-failed` and
`aria-invalid`, keeps what was typed, and a failure toast says why.

## Layout and interaction

**Page**: top bar (`<h1>`), then `.page-head` (the page's buttons, right), then
`.toolbar` (pickers left, page links right), then facts, notices, content.
`.content--wide` for grids; prose and forms keep the reading measure.

**Navigation**: the sidebar is fixed at 1200px and wider, off-canvas behind the
menu button below. The current entry has `aria-current="page"`.

**Dense views**: compact rows of fixed height, figures in tabular digits read
down a column, weekends on `--c-sunken`, today in the accent with the word
"Today". On touch, rows and controls grow to 44px.

**Forms**: labels above fields; required and optional said in the label; help
under the field; errors under the field and on the field; the primary button
first in the footer.

**Saving**: either a form post with a message after the reload (absences,
settings), or a save in place with a toast (the timesheet). A save in place
never leaves something looking saved that was not.

**Confirmations**: only for actions with wide or lasting effects. Say what will
happen and to whom, in the title and body; the button names the action
("Lock month"); never suggest something can be undone if it cannot.

**Responsive**: tablets get the full layout with touch-sized controls; the
timesheet folds columns into a second line rather than dropping them; dialogs
sit at the top on touch screens.

**PDF**: see D26. Built with reportlab from `rows_for`, so the sheet cannot
disagree with the screen; test the figures, not the drawing.

## Text

**Voice**: German uses **du**. Plain everyday words, short sentences, no
filler, no exclamation marks, no "Oops".

**No dashes as punctuation** in either language: no em dash, no en dash, no
spaced hyphen, no dash as an empty value. Ranges are "bis" / "to", or separated
by layout (the Times cell uses an arrow icon with "bis" for screen readers).
The printed sheet joins two clock times with an en dash (D28).
Hyphens in words (E-Mail) and minus signs on numbers are fine. An empty value is
an empty cell.

### Say less

Remove text that the layout, a label or the control already says. Concretely:

- No question as a heading over a choice that answers itself ("Was ist es?"
  above Urlaub, Krank, ...). Keep a visually hidden `<legend>` for screen
  readers instead.
- No hint under a choice unless the choice does something people would not
  guess (sickness credits nothing until approved: yes; holiday comes out of
  holiday: no).
- No sentence that repeats a button ("Click Save to save").
- Labels are nouns, not instructions ("Notiz", not "Notiz für deinen
  Vorgesetzten").
- A "?" holds one sentence, two at most. Anything longer belongs in Help.
- Examples beat rules: "z. B. 0:30 oder -0:15" instead of a sentence about
  signs.
- Keep what must be known before acting with consequences, however obvious it
  seems to the writer: what withdrawing does, that a lock blocks changes, that
  limits never block.

**Buttons** name their action. **Errors** say what is wrong and what to do,
next to where it happened.

**Every string is translated**, in templates (`{% translate %}`,
`{% blocktranslate %}`, `_("…")` in tag arguments), Python (`gettext`, bound
to a name before use in an f-string) and JavaScript (`gettext`, one line). New
German goes in a table under `tools/`, never in the `.po`: the table of the
page's area (`translations_de_p2_team.py` for manager pages,
`_p2_people.py` for employees and contracts, `_p2_settings.py` for settings,
`_export.py` for the printed sheet), and `translations_de_ui.py` for the
shell, timesheet, Time off and anything else. A msgid may be in one table only.
The commands are in CLAUDE.md. `apply_translations.py` lists table entries
that match nothing; they are leftovers from reworded strings and harmless, so
judge a run by its first line ("0 still missing").

**Counts of days** are `Decimal` (half days). Write the singular and the plural
as two msgids chosen with `{% if n == 1 %}`, as Time off does; `blocktranslate
count` needs an integer.

**Dates** are `d.m.Y` (or `d.m.` in a dense table) in both languages; a range
is "01.12.2026 to 31.12.2026" / "bis", never a dash.

### Glossary

One term per concept, everywhere: screens, help, errors, PDFs and CSV headers.

| Concept (what the code means) | Was (EN / DE) | Now (EN / DE) | Why |
|---|---|---|---|
| The month page of one person's hours | Timesheet / Stundenzettel | Timesheet / Stundenzettel | Known word, kept |
| A day's comings and goings (`DayRecord.bookings`, stored as `WorkSegment` pairs) | Bookings / Buchungen | Times / Zeiten | People think "my times", not "bookings" |
| One stretch's start and end | Coming, Going / Kommen, Gehen | In, Out / Kommen, Gehen | The German pair is the everyday stamping vocabulary; English "In/Out" is shorter than Coming/Going |
| Clocking a start or stop now | Start, Stop / Start, Beenden | Clock in, Clock out / Kommen, Gehen | Same act as an In or an Out |
| Break deducted (`break_minutes`) | Break / Pause | Break / Pause | Kept |
| Break typed over the rules | (amber figure) | Break, marked with a pencil, "entered by hand" | Pencil says "typed", colour not needed. Whether it differs from the rules is shown in the day editor ("By the rules: 0:30") and deliberately not on the month: `break_differs_from_rules` is computed and not drawn |
| `correction_minutes` + reason, after the break | Correction / Korrektur | Correction / Korrektur | Kept; the "?" says what it is |
| `counted_minutes`: worked after break, with correction | Actual / Ist | Worked / Ist | The team's word, beside Soll (D37) |
| `contracted_minutes`: the contract's hours for the day less what an approved absence credits | Supposed / Soll | Target / Soll | The team's own word (D19); "Planned" was rejected because it reads as the roster |
| Day saldo: worked minus target | Saldo / Saldo | Difference / Saldo | The team's own word (D37) |
| Running saldo / `hours_balance`, the column | Running / Laufend; Hours balance / Stundensaldo | Balance / Lfd. Saldo (Laufender Saldo in prose) | The team's own word (D37; replaces "Stundenkonto") |
| The balance as one figure (timesheet top, team, people, employee page) | Hours balance / Saldo | Running balance / Laufender Saldo; on a finished month Balance on 30.11.2026 / Laufender Saldo am 30.11.2026 | It is one point of the column, so it says which (D29) |
| The month's figure: the Saldo column added up | This month / Dieser Monat | Difference this month (so far) / Saldo im Monat (bisher) | Named after the column it sums (D29) |
| Note on a day | Comment / Bemerkung | Note / Notiz | Shorter, everyday |
| The status cell (absence of the day) | Status / Status | Absence / Abwesenheit | Says what is chosen there |
| `AbsenceKind.OVERTIME` | Time off in lieu / Überstundenausgleich | unchanged | Precise and understood |
| `Balance.entitlement` | Off days / Urlaubstage | Entitlement / Anspruch | It is the entitlement including carry-over |
| `Balance.taken` (approved, including future days) | Taken / Genommen | Approved / Genehmigt | Future approved days are not "taken" yet |
| `Balance.pending` | Waiting for approval | Waiting / Wartet | Short; the state word stays "Waiting for approval" |
| `Balance.remaining` | Unused off days / Resturlaub | Left / Übrig | Everyday |
| Special leave entitlement | Extra off days / Sonderurlaubstage | Special leave / Sonderurlaub | The legal and everyday word |
| `RequestStatus.CANCELLING` | Cancellation requested / Rücknahme beantragt | unchanged | |
| Withdraw (undecided) / Ask to cancel (approved) | unchanged | Withdraw request / Ask to cancel | Two different acts, two different words |
| The Time off page | My time off / Meine Abwesenheiten | Time off / Abwesenheit | |
| Audit trail of my records | My history / Meine Historie | My history / Mein Verlauf | "Verlauf" is everyday |
| Accounts (settings) | People / Personen | Accounts / Benutzerkonten | Was confused with Employees |
| Absence calendar (team) | Absence calendar | Who is off / Wer ist abwesend | Names the question it answers |
| Locked day | locked / gesperrt | unchanged | |
| The manager, in sentences | your manager / Ihre Leitung | your manager / dein Vorgesetzter (deinen, deinem Vorgesetzten) | D19 |
| Confirming a rostered day | (✓) | Confirm / Bestätigen; toast "Confirmed" / "Bestätigt" | Records a confirmation (D19) |
| Rostered times | roster / Dienstplan | unchanged | |
| Holiday, a day of it | holiday / Urlaub, Urlaubstag | unchanged | |
| `LeaveCarryOver`: days taken into the next year | carried over / übertragen | unchanged | |
| A carry-over deadline | deadline / Frist | unchanged | |
| Days that expire unused | lapse / verfallen | unchanged | Say it only where the app will actually let them lapse: statutory days lapse only after a recorded reminder (`expires_statutory`) |

### Explaining things

In order of preference: (1) a self-explanatory label or layout; (2) a "?" with
one or two sentences at the heading; (3) a section in Help. What must be known
before an action with consequences is on the page, not in a "?".

**Help** lives in `templates/help/_<topic>.html`. A page sets
`{% block help %}{% include "help/_<topic>.html" %}{% endblock %}` and
`{% block help_anchor %}#<topic>{% endblock %}`; `templates/help/index.html`
includes the same partial, shown only to roles that can open the page. Each
help partial lists, in a comment, the code its statements were checked against.

## Banned patterns

From the overhaul brief, plus what this app adds:

- Purple, indigo or blue-to-purple gradients; gradient text; framework default colours.
- Glass or blur effects, glows, decorative blobs, large soft shadows.
- Emoji or sparkle icons; symbol characters as icons (✓, 🔒, ×, →): use `{% icon %}`.
- Icons in tinted circles or squares as decoration.
- Everything boxed in cards; cards in cards. A card only for a separate object.
- Coloured stripes on card or notice edges.
- Oversized headline numbers; dashboard stat rows with no practical use; hero
  sections; rows of three identical feature cards.
- Pill shapes on everything; tiny letter-spaced uppercase labels above headings;
  decorative italic serif accents.
- Very large corner radii; bouncing or elastic motion; decorative motion.
- Filler text, subtitles that repeat the heading, cheerful or vague phrases,
  exclamation marks, "Oops".
- **Dashes as punctuation** in user-facing text, in either language.
- Added here: the native `title` attribute as the only carrier of information;
  hover-only controls; colour as the only difference between two states; a
  disabled control with no word saying why nearby.

## Technical constraints

- **CSP**: `script-src 'self'`, `style-src 'self'`, no nonce (`config/csp.py`).
  No inline `<script>`, no `style="…"`, no `on…=` attributes. A script may set
  `element.style.x` (CSSOM is allowed); a template may not. Page data crosses
  over via `json_script`. Proportions can be drawn as SVG attributes (the Time
  off bar does).
- **No framework, no build step.** One script per page in `static/js/`,
  `shell.js` on every page. CSS is the single `main.css`; re-run
  `collectstatic` after editing it or any script.
- **Fonts and icons are local**, with licences in `static/fonts/OFL.txt` and
  `static/icons/LICENSE-lucide.txt`. To add an icon: add its Lucide name to
  `ICONS` in `tools/build_icons.py`, run it against an unpacked
  `lucide-static` package, commit `static/icons/ui.svg`.
- **Markup a script redraws is rendered by the server** from the same partial
  as the page (D12). A script may show, hide and move server-rendered elements
  and set numbers and attributes; it does not compose sentences (see
  `absences_year.js`).
- **Templates**: `{# #}` is single-line only; `_("…")` inside an f-string is
  never extracted; a JS `gettext()` string is on one line.

## Checklist for new UI

1. Read this guide and the relevant CLAUDE.md rules.
2. Use existing components and tokens. If none fits, write down why, add the
   component here and an entry in the decision log.
3. Write text by the rules above; use glossary terms; add German to a table in
   `tools/`; run the catalogue commands; no missing or fuzzy entries.
4. Check every state: empty and first use, loading or saving, saved, failed,
   validation error, locked, read only, waiting, no permission, long names,
   many rows.
5. Check the viewports in the table above, with touch emulation on tablets, in
   German and English, at 200% zoom, keyboard only.
6. Check the CSP: no console errors or violations.
7. Run an automated accessibility check and check by hand what it misses
   (focus order, focus return, names of icon buttons, announced results).
8. Update the Help partial and this guide in the same change.
9. Run `uv run pytest`.

## Proposals awaiting a decision

See the checkpoint report; accepted ones are moved to the decision log.
