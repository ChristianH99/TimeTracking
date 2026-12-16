"""The German for the UI overhaul: the shell, the timesheet, Time off and Help.

A fifth table beside the other four, for the strings the overhaul wrote. It
uses **du**, as the whole app does from the overhaul on (docs/design.md,
"Text"), and the terms of the glossary there:

    Zeiten          the In/Out pairs of a day (was "Buchungen")
    Kommen / Gehen  one In and one Out; also the topbar buttons
    Ist             worked, after the break and with a correction (was "Gearbeitet")
    Soll            what the contract asks for that day, less approved absence
    Saldo           Ist minus Soll for one day, or summed over a month (was "Plus/Minus")
    Laufender Saldo the running balance since the start; "Lfd. Saldo" where
                    the room is a table column (was "Saldo")
    Notiz           the note on a day ("Bemerkung")
    Vorgesetzter    the manager, in every case: dein Vorgesetzter, deinen
                    Vorgesetzten, deinem Vorgesetzten (the brief's word)
    Abwesenheit     holiday, sickness, time off in lieu, special leave
    Übrig           holiday left ("Resturlaub")

No dashes as punctuation, in either language: ranges are written "bis".

``tools/apply_translations.py`` merges the tables and refuses a msgid that is
in more than one.
"""

UI = {
    # -- the shell -----------------------------------------------------------
    "Navigation": "Navigation",
    "waiting:": "wartend:",
    "Accounts": "Benutzerkonten",
    "Django admin": "Django-Verwaltung",
    "Menu": "Menü",
    "Help": "Hilfe",
    "Save your changes?": "Änderungen speichern?",
    "You have changed something on this page and not saved it yet.":
        "Du hast auf dieser Seite etwas geändert und noch nicht gespeichert.",
    "Leave without saving": "Ohne Speichern verlassen",
    "Stay on this page": "Auf der Seite bleiben",
    "All help topics": "Alle Hilfethemen",
    "What does “%(label)s” mean?": "Was bedeutet „%(label)s“?",
    "In since %(date)s %(time)s": "Da seit %(date)s %(time)s",
    "In since %(time)s": "Da seit %(time)s",
    "Time so far": "Bisherige Zeit",
    "Clock out": "Gehen",
    "Clock in": "Kommen",
    "The time that Clock in would record": "Diese Uhrzeit würde Kommen speichern",
    "Time zone %(zone)s": "Zeitzone %(zone)s",
    "Previous person: %(name)s": "Vorherige Person: %(name)s",
    "Next person: %(name)s": "Nächste Person: %(name)s",
    "has left": "ausgeschieden",
    "Previous month": "Vorheriger Monat",
    "Next month": "Nächster Monat",
    "Previous year": "Vorheriges Jahr",
    "Next year": "Nächstes Jahr",
    "Previous year, %(year)s": "Vorheriges Jahr, %(year)s",
    "Next year, %(year)s": "Nächstes Jahr, %(year)s",
    "Topics": "Themen",

    # -- help: general ---------------------------------------------------------
    "Getting around": "Zurechtfinden",
    "The menu on the left leads to your timesheet, your time off and your history. On a tablet it opens with the menu button at the top left.":
        "Das Menü links führt zu deinem Stundenzettel, deinen Abwesenheiten und deinem Verlauf. Auf dem Tablet öffnest du es mit dem Menüknopf oben links.",
    "A question mark beside a word explains it in one or two sentences. Tap it again or press Escape to close it.":
        "Ein Fragezeichen neben einem Wort erklärt es in ein bis zwei Sätzen. Tippe noch einmal darauf oder drücke Esc, um es zu schließen.",
    "The language can be changed with the globe at the top right.":
        "Die Sprache wechselst du mit der Weltkugel oben rechts.",

    # -- help: timesheet ---------------------------------------------------------
    "Entering a day": "Einen Tag eintragen",
    "If you worked as rostered, press Confirm on that day. The times from the roster are saved for you.":
        "Hast du wie im Dienstplan gearbeitet, tippe an dem Tag auf Bestätigen. Die Zeiten aus dem Dienstplan werden dann für dich gespeichert.",
    "If you worked other times, press Change, or Enter times on a day with no roster. Enter when you came (In) and when you went (Out). For a split day, add another line.":
        "Hast du andere Zeiten gearbeitet, tippe auf Ändern, oder auf Zeiten eintragen an einem Tag ohne Dienstplan. Trag ein, wann du gekommen und wann du gegangen bist. Für einen geteilten Tag fügst du eine weitere Zeile hinzu.",
    "Save and next day saves and opens the next day straight away, so several days are quick to enter.":
        "„Speichern und nächster Tag“ speichert und öffnet gleich den nächsten Tag. So trägst du mehrere Tage schnell nacheinander ein.",
    "Times can only be entered for today and past days. An absence can also be entered in advance.":
        "Zeiten kannst du nur für heute und vergangene Tage eintragen. Eine Abwesenheit kannst du auch im Voraus eintragen.",
    "There is no Save button for the whole page. Each day is saved on its own: when you press Confirm, when you save the day, or when you leave the note box.":
        "Es gibt keinen Speichern-Knopf für die ganze Seite. Jeder Tag wird einzeln gespeichert: wenn du auf Bestätigen tippst, wenn du den Tag speicherst oder wenn du das Notizfeld verlässt.",
    "After every save the totals and the balance below that day are worked out again.":
        "Nach jedem Speichern werden die Summen und der laufende Saldo ab diesem Tag neu berechnet.",
    "If something cannot be saved, a red message says why and the day stays as it was. Nothing is saved halfway.":
        "Kann etwas nicht gespeichert werden, sagt dir eine rote Meldung warum, und der Tag bleibt, wie er war. Es wird nie nur die Hälfte gespeichert.",
    "Times, break and correction": "Zeiten, Pause und Korrektur",
    "Leave Out empty while you are still at work. That time counts as nothing until it has an Out time. Only the last line can be left open.":
        "Lass Gehen leer, solange du noch arbeitest. Diese Zeit zählt erst, wenn sie eine Gehen-Zeit hat. Nur die letzte Zeile darf offen bleiben.",
    "Times that overlap cannot be saved, because the overlap would count twice.":
        "Zeiten, die sich überschneiden, lassen sich nicht speichern, weil die Überschneidung doppelt zählen würde.",
    "The break is worked out from the break rules. If you took a different break, enter it yourself with a reason. It is then marked with a pencil and is not worked out again.":
        "Die Pause wird nach den Pausenregeln berechnet. Hast du eine andere Pause gemacht, trag sie selbst mit einem Grund ein. Sie ist dann mit einem Stift markiert und wird nicht mehr neu berechnet.",
    "A correction is time that belongs to the day but was not recorded as a time. A minus takes time off. It needs a reason and is added after the break.":
        "Eine Korrektur ist Zeit, die zum Tag gehört, aber nicht als Uhrzeit eingetragen wurde. Ein Minus zieht Zeit ab. Sie braucht einen Grund und wird nach der Pause verrechnet.",
    "Absences": "Abwesenheiten",
    "Choose holiday, sickness, time off in lieu or special leave in the Absence column. Every absence, sickness too, waits for your manager to approve it. Until then it is marked with an hourglass and no hours are credited.":
        "In der Spalte Abwesenheit wählst du Urlaub, Krankheit, Überstundenausgleich oder Sonderurlaub. Jede Abwesenheit, auch Krankheit, muss dein Vorgesetzter genehmigen. Bis dahin ist sie mit einer Sanduhr markiert und es werden keine Stunden gutgeschrieben.",
    "Once approved, an absence lowers the target by your contract hours for that day. Time off in lieu is the exception: it lowers nothing, because the hours come out of your overtime.":
        "Ist sie genehmigt, senkt eine Abwesenheit das Soll um deine Vertragsstunden für diesen Tag. Überstundenausgleich ist die Ausnahme: Er senkt nichts, weil die Stunden von deinen Überstunden abgehen.",
    "To remove an absence that is still waiting, choose No absence. An approved absence cannot simply be removed: you ask for it to be cancelled, and it stays in place until your manager decides.":
        "Eine Abwesenheit, die noch wartet, entfernst du mit „Keine Abwesenheit“. Eine genehmigte Abwesenheit lässt sich nicht einfach entfernen: Du beantragst die Rücknahme, und sie bleibt bestehen, bis dein Vorgesetzter entscheidet.",
    "Absences of several days are changed on the Time off page.":
        "Abwesenheiten über mehrere Tage änderst du auf der Seite Abwesenheit.",
    "Reading the figures": "Die Zahlen lesen",
    "Worked is the time you were at work, minus the break, plus or minus a correction.":
        "Ist ist die Zeit, die du da warst, ohne die Pause und mit einer Korrektur verrechnet.",
    "Target is what your contract asks for that day. Difference is worked minus target.":
        "Soll ist, was dein Vertrag an diesem Tag vorsieht. Saldo ist Ist weniger Soll.",
    "Balance is your hours balance at the end of each day: everything you worked minus everything your contract asked for, since you started.":
        "Der laufende Saldo ist dein Stand am Ende jedes Tages: alles, was du seit deinem ersten Arbeitstag gearbeitet hast, weniger allem, was dein Vertrag vorsah.",
    "Working time limits": "Arbeitszeitgrenzen",
    "A warning sign appears on days over 8 or 10 hours, or with less than 11 hours rest before them. It is only a note and blocks nothing. Always enter the times you really worked.":
        "Ein Warnzeichen erscheint an Tagen mit mehr als 8 oder 10 Stunden oder mit weniger als 11 Stunden Ruhe davor. Es ist nur ein Hinweis und sperrt nichts. Trag immer die Zeiten ein, die du wirklich gearbeitet hast.",
    "Locked days and your history": "Gesperrte Tage und dein Verlauf",
    "When a month is finished, your manager locks it. A locked day shows a lock and cannot be changed. Ask your manager if something has to be corrected.":
        "Ist ein Monat abgeschlossen, sperrt ihn dein Vorgesetzter. Ein gesperrter Tag zeigt ein Schloss und lässt sich nicht ändern. Frag deinen Vorgesetzten, wenn etwas korrigiert werden muss.",
    "My history shows every change to your records and who made it, and when a manager looked at your hours.":
        "Mein Verlauf zeigt jede Änderung an deinen Daten und wer sie gemacht hat, und wann ein Vorgesetzter deine Stunden angesehen hat.",

    # -- the timesheet -------------------------------------------------------------
    "Unlock %(month)s for %(name)s?": "%(month)s für %(name)s entsperren?",
    "Lock %(month)s for %(name)s?": "%(month)s für %(name)s sperren?",
    "All days of the month can be changed again, by them and by you. You can lock the month again at any time.":
        "Alle Tage des Monats lassen sich dann wieder ändern, von der Person und von dir. Du kannst den Monat jederzeit wieder sperren.",
    "Nobody can change any day of this month afterwards: not the times, an absence, a correction or a note. You can unlock single days or the whole month again later.":
        "Danach kann niemand mehr einen Tag dieses Monats ändern: keine Zeiten, keine Abwesenheit, keine Korrektur und keine Notiz. Du kannst einzelne Tage oder den ganzen Monat später wieder entsperren.",
    "Unlock month": "Monat entsperren",
    "Lock month": "Monat sperren",
    "All hours you worked since you started, minus all hours your contract asked for. Plus means overtime, minus means hours you still owe. Days that have not happened yet do not count.":
        "Alle Stunden, die du seit deinem ersten Arbeitstag gearbeitet hast, weniger allen Stunden, die dein Vertrag vorsah. Plus sind Überstunden, Minus sind Stunden, die noch fehlen. Kommende Tage zählen noch nicht.",
    # The three balance figures, named apart (proposal 7): "Laufender Saldo
    # heute" or "… am <date>" at the top is one point of the Lfd. Saldo column,
    # and the month's figure is the Saldo column added up, so it carries that name.
    "Running balance": "Laufender Saldo",
    "Balance on %(date)s": "Laufender Saldo am %(date)s",
    "Difference this month": "Saldo im Monat",
    "Difference this month so far": "Saldo im Monat bisher",
    "All hours worked since you started, minus all hours your contract asked for, up to this day. It is the last figure of the Balance column. Plus is overtime, minus is hours still owed.":
        "Alle seit deinem ersten Arbeitstag gearbeiteten Stunden weniger allen Stunden laut Vertrag, bis zu diesem Tag. Es ist die letzte Zahl der Spalte Lfd. Saldo. Plus sind Überstunden, Minus sind fehlende Stunden.",
    "The Difference column added up: hours worked this month minus the target of the days so far. It is the part of the balance this month added.":
        "Die Spalte Saldo zusammengezählt: in diesem Monat gearbeitete Stunden weniger dem Soll der bisherigen Tage. So viel hat dieser Monat zum laufenden Saldo beigetragen.",
    "Hours worked this month minus the target hours of the days so far. It is part of the hours balance.":
        "Diesen Monat gearbeitete Stunden weniger dem Soll der bisherigen Tage. Er ist ein Teil des laufenden Saldos.",
    "Days without times": "Tage ohne Zeiten",
    "The balance includes %(amount)s carried over on %(date)s.":
        "Der laufende Saldo enthält %(amount)s, die am %(date)s übernommen wurden.",
    "This month is locked. Ask your manager if something has to be changed.":
        "Dieser Monat ist gesperrt. Frag deinen Vorgesetzten, wenn etwas geändert werden muss.",
    "This month is locked. Unlock a single day with the lock on its row, or the whole month above.":
        "Dieser Monat ist gesperrt. Einen einzelnen Tag entsperrst du mit dem Schloss in seiner Zeile, den ganzen Monat oben.",
    "Some days of this month are locked. Ask your manager if one of them has to be changed.":
        "Einige Tage dieses Monats sind gesperrt. Frag deinen Vorgesetzten, wenn einer davon geändert werden muss.",
    "Some days of this month are locked.": "Einige Tage dieses Monats sind gesperrt.",
    "Always enter the times you really worked. These notes do not block anything; they make sure nobody can say it went unnoticed.":
        "Trag immer die Zeiten ein, die du wirklich gearbeitet hast. Diese Hinweise sperren nichts. Sie sorgen nur dafür, dass es nicht unbemerkt bleibt.",
    "Timesheet for %(month)s": "Stundenzettel für %(month)s",
    "Absence": "Abwesenheit",
    "Choose holiday, sickness, time off in lieu or special leave for a day. It is sent to your manager. Hours are only credited once it is approved.":
        "Wähle Urlaub, Krankheit, Überstundenausgleich oder Sonderurlaub für einen Tag. Das geht an deinen Vorgesetzten. Stunden werden erst gutgeschrieben, wenn es genehmigt ist.",
    "Times": "Zeiten",
    "When you came and when you went. Confirm takes the times from the roster; Change lets you enter others. Each day is saved on its own.":
        "Wann du gekommen und wann du gegangen bist. Bestätigen übernimmt die Zeiten aus dem Dienstplan, mit Ändern trägst du andere ein. Jeder Tag wird einzeln gespeichert.",
    "Worked out from the break rules. A break entered by hand is marked with a pencil and needs a reason.":
        "Nach den Pausenregeln berechnet. Eine selbst eingetragene Pause ist mit einem Stift markiert und braucht einen Grund.",
    "Time that belongs to the day but was not recorded as a time, for example a meeting in the evening. A minus takes time off. It always needs a reason and is added after the break.":
        "Zeit, die zum Tag gehört, aber nicht als Uhrzeit eingetragen ist, zum Beispiel ein Termin am Abend. Ein Minus zieht Zeit ab. Sie braucht immer einen Grund und wird nach der Pause verrechnet.",
    "Target": "Soll",
    "The hours your contract asks for on this day. An approved absence and a public holiday lower it, because you do not owe those hours.":
        "Die Stunden, die dein Vertrag an diesem Tag vorsieht. Eine genehmigte Abwesenheit und ein Feiertag senken es, weil du diese Stunden nicht schuldest.",
    "Difference": "Saldo",
    "Worked minus target for the day. Plus in green is more than the target, minus in red is less.":
        "Ist weniger Soll an diesem Tag. Plus in Grün ist mehr als das Soll, Minus in Rot ist weniger.",
    "Balance": "Lfd. Saldo",
    "Your hours balance at the end of each day. The last day shows where you stand now.":
        "Dein laufender Saldo am Ende jedes Tages. Der letzte Tag zeigt, wo du jetzt stehst.",
    "New contract from %(date)s: %(after)s hours on %(after_days)s days a week (before: %(before)s hours on %(before_days)s days).":
        "Neuer Vertrag ab %(date)s: %(after)s Stunden an %(after_days)s Tagen pro Woche (vorher %(before)s Stunden an %(before_days)s Tagen).",
    "New contract from %(date)s: %(after)s hours on %(after_days)s days a week.":
        "Neuer Vertrag ab %(date)s: %(after)s Stunden an %(after_days)s Tagen pro Woche.",
    "Your holiday entitlement changes with the number of working days.":
        "Dein Urlaubsanspruch ändert sich mit der Zahl der Arbeitstage.",
    "The holiday entitlement changes with the number of working days.":
        "Der Urlaubsanspruch ändert sich mit der Zahl der Arbeitstage.",
    "Today": "Heute",
    "Locked. Unlock %(date)s": "Gesperrt. %(date)s entsperren",
    "Not locked. Lock %(date)s again": "Nicht gesperrt. %(date)s wieder sperren",
    "Absence on %(date)s": "Abwesenheit am %(date)s",
    "Change on the Time off page": "Auf der Seite Abwesenheit ändern",
    "Note on %(date)s": "Notiz am %(date)s",
    "Month total": "Summe des Monats",
    "Total so far": "Summe bis heute",
    "Target for the whole month": "Soll im ganzen Monat",
    "No absence": "Keine Abwesenheit",
    "%(status)s, half day": "%(status)s, halber Tag",
    "Break on %(date)s": "Pause am %(date)s",
    "Correction on %(date)s": "Korrektur am %(date)s",
    "Change times on %(date)s": "Zeiten am %(date)s ändern",
    "running": "läuft",
    "%(status)s on %(date)s is requested and waits for a decision.": "%(status)s am %(date)s ist beantragt und wartet auf eine Entscheidung.",
    "Rostered:": "Dienstplan:",
    "Confirm the rostered times for %(date)s": "Dienstplanzeiten am %(date)s bestätigen",
    "Confirm": "Bestätigen",
    "Enter other times for %(date)s": "Andere Zeiten am %(date)s eintragen",
    "Enter times for %(date)s": "Zeiten am %(date)s eintragen",
    "Enter times": "Zeiten eintragen",
    "%(worked)s worked. That is more than the 10 hours a day the Working Hours Act allows (§3 ArbZG).":
        "%(worked)s gearbeitet. Das ist mehr als die 10 Stunden am Tag, die das Arbeitszeitgesetz erlaubt (§3 ArbZG).",
    "%(worked)s worked. That is more than 8 hours (§3 ArbZG).": "%(worked)s gearbeitet. Das ist mehr als 8 Stunden (§3 ArbZG).",
    "Only %(rest)s rest since work ended the day before. The Working Hours Act requires 11 hours (§5 ArbZG).":
        "Nur %(rest)s Ruhezeit seit dem Arbeitsende am Vortag. Das Arbeitszeitgesetz verlangt 11 Stunden (§5 ArbZG).",
    "+%(n)s more": "+%(n)s weitere",
    "%(date)s is locked, so it cannot be changed. Ask your manager to unlock the day.":
        "Der %(date)s ist gesperrt und lässt sich nicht ändern. Bitte deinen Vorgesetzten, den Tag zu entsperren.",
    "%(date)s is still to come. You can enter times from that day on. An absence can be entered in advance.":
        "Der %(date)s liegt noch in der Zukunft. Zeiten kannst du ab diesem Tag eintragen. Eine Abwesenheit kannst du schon vorher eintragen.",

    # -- the day editor --------------------------------------------------------------
    "Close without saving": "Schließen ohne Speichern",
    "Use these times": "Diese Zeiten übernehmen",
    "In": "Kommen",
    "Out": "Gehen",
    "Add another time": "Weitere Zeit hinzufügen",
    "Type a time however you like: 8:30, 830 or 8,5. Leave Out empty while you are still at work.":
        "Tipp die Uhrzeit, wie du willst: 8:30, 830 oder 8,5. Lass Gehen leer, solange du noch arbeitest.",
    "Present": "Anwesend",
    "Break between the times": "Pause zwischen den Zeiten",
    "Break deducted": "Abgezogene Pause",
    "Deducted by the break rules:": "Nach den Pausenregeln abgezogen:",
    "The time between your lines already counts as a break, so less or nothing is deducted.":
        "Die Zeit zwischen deinen Zeilen zählt schon als Pause, darum wird weniger oder nichts abgezogen.",
    "Enter the break myself": "Pause selbst eintragen",
    "(required)": "(Pflicht)",
    "(optional)": "(freiwillig)",
    "The rules would give": "Nach den Regeln wären es",
    "A break entered by hand is marked with a pencil.": "Eine selbst eingetragene Pause wird mit einem Stift markiert.",
    "Use the break rules again": "Wieder nach den Regeln berechnen",
    "Add a correction": "Korrektur hinzufügen",
    "For example 0:30 to add half an hour, or -0:15 to take a quarter of an hour off.":
        "Zum Beispiel 0:30 für eine halbe Stunde mehr, oder -0:15 für eine Viertelstunde weniger.",
    "Save and next day": "Speichern und nächster Tag",

    # -- time off ----------------------------------------------------------------------
    "You work %(days)s days a week. A full week here is %(full)s days with %(entitlement)s days of holiday a year, and you get your share of it. This year is worth %(this_year)s days, counted from every contract in force this year. Days carried over are included. Weekends, public holidays and days you do not work never cost holiday.":
        "Du arbeitest %(days)s Tage pro Woche. Eine volle Woche hat hier %(full)s Tage mit %(entitlement)s Urlaubstagen im Jahr, und du bekommst deinen Anteil davon. Dieses Jahr sind es %(this_year)s Tage, berechnet aus allen Verträgen, die in diesem Jahr galten. Übertragene Tage sind enthalten. Wochenenden, Feiertage und Tage, an denen du nicht arbeitest, kosten nie Urlaub.",
    "%(start)s to %(end)s": "%(start)s bis %(end)s",
    "Not sent: %(why)s": "Nicht gesendet: %(why)s",
    "Your sickness was sent to your manager. Until it is approved, no hours are credited for it. Sickness never costs holiday.":
        "Deine Krankmeldung ist bei deinem Vorgesetzten. Bis sie genehmigt ist, werden dafür keine Stunden gutgeschrieben. Krankheit kostet nie Urlaub.",
    "Your request was sent to your manager. The days only count once it is approved.":
        "Dein Antrag ist bei deinem Vorgesetzten. Die Tage zählen erst, wenn er genehmigt ist.",
    "Your manager has been asked to cancel it. Until they decide, it stays approved: the days stay booked and the hours stay credited.":
        "Dein Vorgesetzter wurde um die Rücknahme gebeten. Bis er entscheidet, bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "What": "Was",
    "These days were requested together and can only be taken back together. The whole booking goes, not just the day you tapped.":
        "Diese Tage wurden zusammen beantragt und lassen sich nur zusammen zurücknehmen. Es geht die ganze Buchung, nicht nur der Tag, den du angetippt hast.",
    "Your manager has not decided yet. If you withdraw it, the request is removed and stays in your list as withdrawn.":
        "Dein Vorgesetzter hat noch nicht entschieden. Ziehst du ihn zurück, ist der Antrag weg und steht in deiner Liste als zurückgezogen.",
    "This is approved, so your manager decides whether it can be cancelled. Until then it stays approved: the days stay booked and the hours stay credited.":
        "Das ist genehmigt, darum entscheidet dein Vorgesetzter über die Rücknahme. Bis dahin bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "You have asked to cancel this. It stays approved until your manager decides. There is nothing more to do.":
        "Du hast die Rücknahme beantragt. Es bleibt genehmigt, bis dein Vorgesetzter entscheidet. Du musst nichts weiter tun.",
    "Withdraw request": "Antrag zurückziehen",
    "What is it?": "Was ist es?",
    "Comes out of your holiday once it is approved.": "Geht von deinem Urlaub ab, sobald es genehmigt ist.",
    "Never costs holiday. Your manager approves it like any absence, and the hours for those days are only credited once it is approved. Only the dates are recorded, never a reason.":
        "Kostet nie Urlaub. Dein Vorgesetzter genehmigt sie wie jede Abwesenheit, und die Stunden für diese Tage werden erst danach gutgeschrieben. Gespeichert werden nur die Daten, nie ein Grund.",
    "Costs no holiday. No hours are credited: the day is paid for with your overtime.":
        "Kostet keinen Urlaub. Es werden keine Stunden gutgeschrieben: Der Tag geht von deinen Überstunden ab.",
    "Comes out of the kind of special leave you choose, not out of your holiday.":
        "Geht von der gewählten Art Sonderurlaub ab, nicht von deinem Urlaub.",
    "Kind of special leave": "Art des Sonderurlaubs",
    "%(name)s (%(left)s left)": "%(name)s (%(left)s übrig)",
    "To (inclusive)": "Bis (einschließlich)",
    "Only possible when From and To are the same day.": "Nur möglich, wenn Von und Bis derselbe Tag sind.",
    "Note for your manager": "Notiz für deinen Vorgesetzten",
    "Request holiday": "Urlaub beantragen",
    "Enter sickness": "Krankheit eintragen",
    "Request time off in lieu": "Überstundenausgleich beantragen",
    "Request special leave": "Sonderurlaub beantragen",
    "Holiday %(year)s": "Urlaub %(year)s",
    "Entitlement": "Anspruch",
    "If everything waiting is approved, %(left)s days are left.":
        "Wird alles Beantragte genehmigt, bleiben %(left)s Tage übrig.",
    "Sick this year: %(days)s days.": "Krank in diesem Jahr: %(days)s Tage.",
    "Time off in lieu: %(days)s days.": "Überstundenausgleich: %(days)s Tage.",
    "Neither costs holiday.": "Beides kostet keinen Urlaub.",
    "Sick this year: 1 day.": "Krank in diesem Jahr: 1 Tag.",
    "Time off in lieu: 1 day.": "Überstundenausgleich: 1 Tag.",
    "This costs no holiday.": "Das kostet keinen Urlaub.",
    "%(days)s days are carried over from %(year)s.": "%(days)s Tage sind aus %(year)s übertragen.",
    "Use them by %(date)s, or they lapse.": "Nimm sie bis zum %(date)s, sonst verfallen sie.",
    "Today is already confirmed": "Heute ist schon bestätigt",
    "Earlier this year: %(first)s to %(last)s": "Früher in diesem Jahr: %(first)s bis %(last)s",
    "Clocking in adds a new stretch to today, and today is then no longer marked as confirmed.": "Kommen fügt heute eine neue Zeit hinzu, und der Tag gilt dann nicht mehr als bestätigt.",
    "There are worked times on %(dates)s. If you were not at work, remove them on the timesheet.": "Am %(dates)s sind gearbeitete Zeiten eingetragen. Wenn du nicht bei der Arbeit warst, entferne sie im Stundenzettel.",
    "Use the extra days by %(date)s, or they lapse.": "Nimm die zusätzlichen Tage bis zum %(date)s, sonst verfallen sie.",
    "The extra days lapse on %(date)s.": "Die zusätzlichen Tage verfallen am %(date)s.",
    "The extra days lapse after %(date)s.": "Die zusätzlichen Tage verfallen nach dem %(date)s.",
    "They lapse after %(date)s.": "Sie verfallen nach dem %(date)s.",
    "They do not lapse.": "Sie verfallen nicht.",
    "%(lost)s days lapsed on %(date)s.": "%(lost)s Tage sind am %(date)s verfallen.",
    "Waiting for your manager": "Wartet auf deinen Vorgesetzten",
    "Withdraw this request?": "Antrag zurückziehen?",
    "The request is removed. Your manager no longer sees it. It stays in your list as withdrawn.":
        "Der Antrag wird entfernt. Dein Vorgesetzter sieht ihn nicht mehr. In deiner Liste steht er als zurückgezogen.",
    "Stays approved until your manager decides.": "Bleibt genehmigt, bis dein Vorgesetzter entscheidet.",
    "Calendar": "Kalender",
    "Tap a day to request it off or to report sickness. Tap a booked day to see it or take it back.":
        "Tippe auf einen Tag, um ihn freizunehmen oder Krankheit einzutragen. Tippe auf einen gebuchten Tag, um ihn anzusehen oder zurückzunehmen.",
    "Key": "Legende",
    "Half day": "Halber Tag",
    "Days off for particular occasions, such as a birthday or a training course, granted on top of your holiday. Each kind is counted on its own.":
        "Freie Tage für bestimmte Anlässe, etwa Geburtstag oder Fortbildung, zusätzlich zu deinem Urlaub. Jede Art wird für sich gezählt.",
    "Kind": "Art",
    "All requests in %(year)s": "Alle Anträge %(year)s",
    "Action": "Aktion",
    "Ask to cancel?": "Rücknahme beantragen?",
    "Your manager decides. Until then it stays approved: the days stay booked and the hours stay credited.":
        "Dein Vorgesetzter entscheidet. Bis dahin bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "No requests yet": "Noch keine Anträge",
    "When you request holiday or report sickness, it appears here with its state.":
        "Wenn du Urlaub beantragst oder Krankheit einträgst, steht es hier mit seinem Stand.",
    # -- after the checkpoint: Bestätigen confirms, and shorter wording --------------
    "%(date)s already has times. Open the day to change them.":
        "Am %(date)s stehen schon Zeiten. Öffne den Tag, um sie zu ändern.",
    "There is nothing rostered on %(date)s. Enter the times instead.":
        "Am %(date)s steht nichts im Dienstplan. Trag die Zeiten selbst ein.",
    "These days were requested together and can only be taken back together.":
        "Diese Tage wurden zusammen beantragt und lassen sich nur zusammen zurücknehmen.",
    "Not decided yet. Withdrawing removes the request.":
        "Noch nicht entschieden. Zurückziehen entfernt den Antrag.",
    "Approved. Your manager decides about cancelling it, and until then it stays booked.":
        "Genehmigt. Über die Rücknahme entscheidet dein Vorgesetzter, bis dahin bleibt es gebucht.",
    "Cancellation requested. It stays booked until your manager decides.":
        "Rücknahme beantragt. Es bleibt gebucht, bis dein Vorgesetzter entscheidet.",
    "Kind of absence": "Art der Abwesenheit",
    "Costs no holiday. The hours count once it is approved.":
        "Kostet keinen Urlaub. Die Stunden zählen, sobald sie genehmigt ist.",
    "Costs no holiday. The hours come off your overtime.":
        "Kostet keinen Urlaub. Die Stunden gehen von deinen Überstunden ab.",
    "Only for a single day.": "Nur für einen einzelnen Tag.",
    "The request is removed and shown as withdrawn.":
        "Der Antrag wird entfernt und als zurückgezogen angezeigt.",
    "Stays booked until decided.": "Bleibt bis zur Entscheidung gebucht.",
    "Tap the first and the last day to request them, or a booked day to see it.":
        "Tippe auf den ersten und den letzten Tag, um sie zu beantragen, oder auf einen gebuchten Tag, um ihn anzusehen.",
    "Now tap the last day.": "Tippe jetzt auf den letzten Tag.",
    "You have %(left)s days of holiday left in %(year)s, and this asks for %(asked)s. Requests still waiting are already taken off. If you need more days off, ask your manager in person.":
        "Du hast %(year)s noch %(left)s Urlaubstage übrig, beantragt sind %(asked)s. Offene Anträge sind schon abgezogen. Wenn du mehr freie Tage brauchst, sprich deinen Vorgesetzten persönlich an.",
    "warning": "Warnung",
    "accepted by": "akzeptiert von",
    "accepted on": "akzeptiert am",
    "accepted warning": "akzeptierte Warnung",
    "accepted warnings": "akzeptierte Warnungen",
    "requested on": "beantragt am",
    "Accept": "Akzeptieren",
    "Accept all": "Alle akzeptieren",
    "decided on": "entschieden am",
    "decided by": "entschieden von",
    "The clock in at %(time)s was deleted.": "Das Kommen um %(time)s wurde gelöscht.",
    "Delete this clock in?": "Kommen löschen?",
    "You clocked in less than a minute ago, so there is nothing to clock out. Delete the time you clocked in?":
        "Du hast vor weniger als einer Minute Kommen gedrückt, es gibt also noch nichts zum Gehen. Soll das Kommen gelöscht werden?",
    "You have %(left)s days of %(what)s left in %(year)s, and this asks for %(asked)s. Requests still waiting are already taken off.":
        "Von %(what)s hast du %(year)s noch %(left)s Tage übrig, beantragt sind %(asked)s. Offene Anträge sind schon abgezogen.",
    "This day only": "Nur dieser Tag",
    "Your manager decides. Until then it stays booked.":
        "Dein Vorgesetzter entscheidet. Bis dahin bleibt es gebucht.",
    "Your requests and their state appear here.": "Hier stehen deine Anträge und ihr Stand.",
    "For example 8:30, 830 or 8,5. Leave Out empty while you are still at work.":
        "Zum Beispiel 8:30, 830 oder 8,5. Lass Gehen leer, solange du noch arbeitest.",
    "By the rules:": "Nach den Regeln:",
    "Time not recorded as In and Out, such as an evening meeting. A minus takes time off. Added after the break.":
        "Zeit, die nicht als Kommen und Gehen eingetragen ist, etwa ein Termin am Abend. Ein Minus zieht Zeit ab. Wird nach der Pause verrechnet.",
    "For example 0:30 or -0:15.": "Zum Beispiel 0:30 oder -0:15.",
    "Always enter the times you really worked. These notes block nothing.":
        "Trag immer die Zeiten ein, die du wirklich gearbeitet hast. Diese Hinweise sperren nichts.",
    "Holiday, sickness and other absences for one day. Hours count once your manager approves.":
        "Urlaub, Krankheit und andere Abwesenheiten für einen Tag. Die Stunden zählen, sobald dein Vorgesetzter genehmigt.",
    "When you came and went. Confirm takes the rostered times; Change lets you enter others.":
        "Wann du gekommen und gegangen bist. Bestätigen übernimmt den Dienstplan, mit Ändern trägst du andere Zeiten ein.",
    "Worked out by the break rules. A pencil marks a break entered by hand.":
        "Nach den Pausenregeln berechnet. Ein Stift markiert eine selbst eingetragene Pause.",
    "Your contract hours for the day, less an approved absence or a public holiday.":
        "Deine Vertragsstunden für den Tag, abzüglich einer genehmigten Abwesenheit oder eines Feiertags.",
    "Worked minus target for the day.": "Ist weniger Soll für den Tag.",
    "Your hours balance at the end of each day.": "Dein laufender Saldo am Ende jedes Tages.",
    # -- help: time off ---------------------------------------------------------------
    "Requesting time off": "Abwesenheit beantragen",
    "Tap the first and then the last day in the calendar (the same day twice for one day). Or press Request holiday and type the dates. Choose the kind and send.":
        "Tippe im Kalender auf den ersten und dann auf den letzten Tag (für einen einzelnen Tag zweimal auf denselben). Oder tippe auf Urlaub beantragen und gib die Daten ein. Wähle die Art und sende den Antrag ab.",
    "Every request waits for your manager, sickness too. Until it is approved it is drawn with a dashed edge and no hours are credited.":
        "Jeder Antrag wartet auf deinen Vorgesetzten, auch Krankheit. Bis zur Genehmigung hat er einen gestrichelten Rand, und es werden keine Stunden gutgeschrieben.",
    "Weekends, public holidays and days you do not work never cost holiday.":
        "Wochenenden, Feiertage und Tage, an denen du nicht arbeitest, kosten nie Urlaub.",
    "A request not yet decided can be withdrawn. It is then removed.":
        "Einen noch nicht entschiedenen Antrag kannst du zurückziehen. Er wird dann entfernt.",
    "An approved absence cannot simply be removed. You ask to cancel it, and it stays booked, with its hours credited, until your manager decides. It is drawn striped meanwhile.":
        "Eine genehmigte Abwesenheit lässt sich nicht einfach entfernen. Du beantragst die Rücknahme, und sie bleibt mit ihren Stunden gebucht, bis dein Vorgesetzter entscheidet. So lange ist sie gestreift.",
    "Days requested together are taken back together.": "Zusammen beantragte Tage werden zusammen zurückgenommen.",
    "The figures": "Die Zahlen",
    "Entitlement is this year's holiday, with days carried over. Approved days are taken off it; days still waiting are not, until they are approved.":
        "Anspruch ist dein Urlaub in diesem Jahr, mit übertragenen Tagen. Genehmigte Tage gehen davon ab, wartende erst nach der Genehmigung.",
    "Sickness and special leave do not cost holiday. Time off in lieu costs no holiday either, and credits no hours: it comes off your overtime.":
        "Krankheit und Sonderurlaub kosten keinen Urlaub. Überstundenausgleich kostet ebenfalls keinen Urlaub und schreibt keine Stunden gut: Er geht von deinen Überstunden ab.",
}

UI_JAVASCRIPT = {
    "Accept": "Akzeptieren",
    "Confirmed: %s": "Bestätigt: %s",
    "That could not be saved. Please try again.": "Das ließ sich nicht speichern. Versuch es bitte noch einmal.",
    "The connection failed, so nothing was saved. Check the network and try again.":
        "Die Verbindung ist fehlgeschlagen, es wurde nichts gespeichert. Prüf das Netz und versuch es noch einmal.",
    "Saved: %s": "Gespeichert: %s",
    "%(day)s not saved: %(why)s": "%(day)s nicht gespeichert: %(why)s",
    "Discard your changes?": "Änderungen verwerfen?",
    "What you entered for this day has not been saved.": "Was du für diesen Tag eingetragen hast, ist noch nicht gespeichert.",
    "Discard": "Verwerfen",
    "In, line %s": "Kommen, Zeile %s",
    "Out, line %s": "Gehen, Zeile %s",
    "Remove line %s": "Zeile %s entfernen",
    "Line %s has an Out time but no In time.": "In Zeile %s steht eine Gehen-Zeit, aber keine Kommen-Zeit.",
    "“%s” is not a time. Try 8:30, 830 or 8,5.": "„%s“ ist keine Uhrzeit. Versuch 8:30, 830 oder 8,5.",
    "Line %s has no Out time. Only the last line can be left open, for a shift that is still running.":
        "In Zeile %s fehlt die Gehen-Zeit. Nur die letzte Zeile darf offen bleiben, für eine Schicht, die noch läuft.",
    "In and Out on line %s are the same time.": "Kommen und Gehen in Zeile %s sind dieselbe Uhrzeit.",
    "Two of the times overlap, so that time would count twice. Change one of them.":
        "Zwei Zeiten überschneiden sich, die Zeit würde also doppelt zählen. Ändere eine davon.",
    "%(start)s to %(end)s": "%(start)s bis %(end)s",
    "The break is not a length. Try 45 or 0:45.": "Die Pause ist keine Dauer. Versuch 45 oder 0:45.",
    "Enter a reason for the break you typed.": "Gib einen Grund für die eingetragene Pause an.",
    "The correction is not a length. Try 0:30 or -0:15.": "Die Korrektur ist keine Dauer. Versuch 0:30 oder -0:15.",
    "Enter a reason for the correction.": "Gib einen Grund für die Korrektur an.",
    "Saving": "Wird gespeichert",
}
