# Checking the app on a real tablet and phone

About 15 minutes on the staff-room tablet, then 5 on a phone. Every check so far
was made in a desktop browser pretending to be a tablet. This is the part only a
real device can answer: fingers, the on-screen keyboard, the native date and
dropdown pickers.

## Before you start

- Use the **demo data only** (`manage.py seed_demo` on a test copy), never the
  live installation. Do not photograph or screenshot real people's hours.
- Accounts: **anna** (employee) and **ben** (manager), password
  `timetracking-dev-pass`. Sign in at `/accounts/login/?local=1`.
- Write down: device, operating system version, browser and version.
- Do each section in **landscape**, then repeat the starred (★) checks in
  **portrait**.

Mark each line ✔ (works), ✘ (broken) or ~ (works but awkward), with a few words.
"Awkward" is worth writing down: it is most of what this check is for.

## 1. Around the app (anna), 2 minutes

| | Do this | It should |
|---|---|---|
| ☐ | Tap the menu button (top left) ★ | Open the sidebar; tapping outside it closes it |
| ☐ | Tap **?** in the top bar | Open the help panel for this page; it closes again |
| ☐ | Tap the globe, choose English, then Deutsch | Switch language and stay on the same page |
| ☐ | Look at the top bar ★ | Page name, **Kommen** and the globe all fit on one line |

## 2. Timesheet (anna), 5 minutes

| | Do this | It should |
|---|---|---|
| ☐ | Scroll down the month ★ | The table scrolls; the top bar and sidebar never slide sideways |
| ☐ | On a day showing rostered times, tap **Bestätigen** | Times appear with a tick, the figures update, a short message appears |
| ☐ | On another rostered day, tap **Ändern** | The editor opens with the rostered times already filled in |
| ☐ | Tap the second time box and type `1530` | The on-screen keyboard does not cover the box or the **Speichern** button |
| ☐ | Tap the next box | `1530` turns into `15:30` |
| ☐ | Tap **Speichern** | The editor closes and the day's figures change |
| ☐ | Tap the absence cell of a future working day ★ | The device's own list opens, readable and scrollable |
| ☐ | Choose **Urlaub, halber Tag** | The page reloads and the day shows "½ Urlaub" with an hourglass |
| ☐ | Tap the **?** beside **Saldo heute** | The bubble opens above or below, not over the figure; tapping elsewhere closes it |

## 3. Time off (anna), 4 minutes

| | Do this | It should |
|---|---|---|
| ☐ | Open **Abwesenheit** ★ | The calendar starts at this month; earlier months are folded under "Früher in diesem Jahr" |
| ☐ | Tap a free working day | The day turns dark; a bar at the bottom says "Tippe jetzt auf den letzten Tag" |
| ☐ | Scroll a little | The bar stays at the bottom and does not hide the day you need |
| ☐ | Tap a day four days later | The dialog opens with both dates filled in |
| ☐ | Tap a date box in the dialog ★ | The device's date picker opens; the dialog's buttons are still reachable afterwards |
| ☐ | Close the dialog, tap a day, then **Nur dieser Tag** | The dialog opens for that one day, with "halber Tag" available |
| ☐ | Tap a day, then **Abbrechen** | The mark and the bar go away |
| ☐ | Tap a booked (coloured) day | Its details open at once |

## 4. Roster (ben), 4 minutes

| | Do this | It should |
|---|---|---|
| ☐ | Open **Dienstplan** ★ | The week is five columns side by side; it scrolls sideways if it does not fit |
| ☐ | Drag a name with one finger to another day | The name follows the finger; the page does not scroll while dragging |
| ☐ | Swipe on an empty part of the grid | The page scrolls normally |
| ☐ | Press and hold a name | Its own times open |
| ☐ | Tap **Speichern** | The page reloads with the name where you dropped it |

## 5. Clocking (anna), 1 minute and a short wait

| | Do this | It should |
|---|---|---|
| ☐ | Tap **Kommen** | It turns into **Gehen** with a running time beside it |
| ☐ | Wait a minute | The running time goes up by itself |
| ☐ | Tap **Gehen** | A message says what was recorded |

## 6. Phone, 5 minutes, portrait

Repeat these on one phone:

| | Do this | It should |
|---|---|---|
| ☐ | Timesheet | The table scrolls sideways inside its frame; the rest of the page does not |
| ☐ | **Ändern** on a day | The editor fits; the keyboard does not hide **Speichern** |
| ☐ | Time off: tap a first and a last day | The bar is readable and its buttons can be tapped |
| ☐ | Any dialog | It can be closed, and nothing in it is cut off |

## Afterwards

Pass on the device line and every ✘ and ~, with the step it happened on.
