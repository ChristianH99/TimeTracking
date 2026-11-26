"""The German for the UI overhaul: the shell, the timesheet, Time off and Help.

A fifth table beside the other four, for the strings the overhaul wrote. It
uses **du**, as the whole app does from the overhaul on (docs/design.md,
"Text"), and the terms of the glossary there:

    Zeiten          the In/Out pairs of a day (was "Buchungen")
    Kommen / Gehen  one In and one Out; also the topbar buttons
    Gearbeitet      worked, after the break and with a correction ("Ist")
    Soll            what the contract asks for that day, less approved absence
    Plus/Minus      worked minus Soll for one day ("Saldo")
    Stundenkonto    the running balance since the start ("Laufend")
    Notiz           the note on a day ("Bemerkung")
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
    "In since %(date)s %(time)s": "Gekommen am %(date)s um %(time)s",
    "In since %(time)s": "Gekommen um %(time)s",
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
        "Nach jedem Speichern werden die Summen und das Stundenkonto ab diesem Tag neu berechnet.",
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
        "In der Spalte Abwesenheit wählst du Urlaub, Krankheit, Überstundenausgleich oder Sonderurlaub. Jede Abwesenheit, auch Krankheit, muss deine Leitung genehmigen. Bis dahin ist sie mit einer Sanduhr markiert und es werden keine Stunden gutgeschrieben.",
    "Once approved, an absence lowers the target by your contract hours for that day. Time off in lieu is the exception: it lowers nothing, because the hours come out of your overtime.":
        "Ist sie genehmigt, senkt eine Abwesenheit das Soll um deine Vertragsstunden für diesen Tag. Überstundenausgleich ist die Ausnahme: Er senkt nichts, weil die Stunden von deinen Überstunden abgehen.",
    "To remove an absence that is still waiting, choose No absence. An approved absence cannot simply be removed: you ask for it to be cancelled, and it stays in place until your manager decides.":
        "Eine Abwesenheit, die noch wartet, entfernst du mit „Keine Abwesenheit“. Eine genehmigte Abwesenheit lässt sich nicht einfach entfernen: Du beantragst die Rücknahme, und sie bleibt bestehen, bis deine Leitung entscheidet.",
    "Absences of several days are changed on the Time off page.":
        "Abwesenheiten über mehrere Tage änderst du auf der Seite Abwesenheit.",
    "Reading the figures": "Die Zahlen lesen",
    "Worked is the time you were at work, minus the break, plus or minus a correction.":
        "Gearbeitet ist die Zeit, die du da warst, ohne die Pause und mit einer Korrektur verrechnet.",
    "Target is what your contract asks for that day. Difference is worked minus target.":
        "Soll ist, was dein Vertrag an diesem Tag vorsieht. Plus/Minus ist Gearbeitet weniger Soll.",
    "Balance is your hours balance at the end of each day: everything you worked minus everything your contract asked for, since you started.":
        "Stundenkonto ist dein Stand am Ende jedes Tages: alles, was du seit Beginn gearbeitet hast, weniger allem, was dein Vertrag vorsah.",
    "Working time limits": "Arbeitszeitgrenzen",
    "A warning sign appears on days over 8 or 10 hours, or with less than 11 hours rest before them. It is only a note and blocks nothing. Always enter the times you really worked.":
        "Ein Warnzeichen erscheint an Tagen mit mehr als 8 oder 10 Stunden oder mit weniger als 11 Stunden Ruhe davor. Es ist nur ein Hinweis und sperrt nichts. Trag immer die Zeiten ein, die du wirklich gearbeitet hast.",
    "Locked days and your history": "Gesperrte Tage und dein Verlauf",
    "When a month is finished, your manager locks it. A locked day shows a lock and cannot be changed. Ask your manager if something has to be corrected.":
        "Ist ein Monat abgeschlossen, sperrt ihn deine Leitung. Ein gesperrter Tag zeigt ein Schloss und lässt sich nicht ändern. Frag deine Leitung, wenn etwas korrigiert werden muss.",
    "My history shows every change to your records and who made it, and when a manager looked at your hours.":
        "Mein Verlauf zeigt jede Änderung an deinen Daten und wer sie gemacht hat, und wann eine Leitung deine Stunden angesehen hat.",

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
        "Alle Stunden, die du seit Beginn gearbeitet hast, weniger allen Stunden, die dein Vertrag vorsah. Plus sind Überstunden, Minus sind Stunden, die noch fehlen. Kommende Tage zählen noch nicht.",
    "This month so far": "Dieser Monat bisher",
    "Hours worked this month minus the target hours of the days so far. It is part of the hours balance.":
        "Diesen Monat gearbeitete Stunden weniger dem Soll der bisherigen Tage. Es ist ein Teil des Stundenkontos.",
    "Days without times": "Tage ohne Zeiten",
    "Show the first": "Zum ersten",
    "The hours balance includes %(amount)s carried over on %(date)s.":
        "Das Stundenkonto enthält %(amount)s, die am %(date)s übernommen wurden.",
    "This month is locked. Ask your manager if something has to be changed.":
        "Dieser Monat ist gesperrt. Frag deine Leitung, wenn etwas geändert werden muss.",
    "This month is locked. Unlock a single day with the lock on its row, or the whole month above.":
        "Dieser Monat ist gesperrt. Einen einzelnen Tag entsperrst du mit dem Schloss in seiner Zeile, den ganzen Monat oben.",
    "Some days of this month are locked. Ask your manager if one of them has to be changed.":
        "Einige Tage dieses Monats sind gesperrt. Frag deine Leitung, wenn einer davon geändert werden muss.",
    "Some days of this month are locked.": "Einige Tage dieses Monats sind gesperrt.",
    "Always enter the times you really worked. These notes do not block anything; they make sure nobody can say it went unnoticed.":
        "Trag immer die Zeiten ein, die du wirklich gearbeitet hast. Diese Hinweise sperren nichts. Sie sorgen nur dafür, dass es nicht unbemerkt bleibt.",
    "Timesheet for %(month)s": "Stundenzettel für %(month)s",
    "Absence": "Abwesenheit",
    "Choose holiday, sickness, time off in lieu or special leave for a day. It is sent to your manager. Hours are only credited once it is approved.":
        "Wähle Urlaub, Krankheit, Überstundenausgleich oder Sonderurlaub für einen Tag. Das geht an deine Leitung. Stunden werden erst gutgeschrieben, wenn es genehmigt ist.",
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
    "Difference": "Plus/Minus",
    "Worked minus target for the day. Plus in green is more than the target, minus in red is less.":
        "Gearbeitet weniger Soll an diesem Tag. Plus in Grün ist mehr als das Soll, Minus in Rot ist weniger.",
    "Balance": "Stundenkonto",
    "Your hours balance at the end of each day. The last day shows where you stand now.":
        "Dein Stundenkonto am Ende jedes Tages. Der letzte Tag zeigt, wo du jetzt stehst.",
    "New contract from %(date)s: %(after)s hours on %(after_days)s days a week (before: %(before)s hours on %(before_days)s days).":
        "Neuer Vertrag ab %(date)s: %(after)s Stunden an %(after_days)s Tagen pro Woche (vorher %(before)s Stunden an %(before_days)s Tagen).",
    "New contract from %(date)s: %(after)s hours on %(after_days)s days a week.":
        "Neuer Vertrag ab %(date)s: %(after)s Stunden an %(after_days)s Tagen pro Woche.",
    "Your holiday entitlement changes with the number of working days.":
        "Dein Urlaubsanspruch ändert sich mit der Zahl der Arbeitstage.",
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
    "Not as rostered": "Abweichend",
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
        "Der %(date)s ist gesperrt und lässt sich nicht ändern. Bitte deine Leitung, den Tag zu entsperren.",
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
        "Deine Krankmeldung ist bei deiner Leitung. Bis sie genehmigt ist, werden dafür keine Stunden gutgeschrieben. Krankheit kostet nie Urlaub.",
    "Your request was sent to your manager. The days only count once it is approved.":
        "Dein Antrag ist bei deiner Leitung. Die Tage zählen erst, wenn er genehmigt ist.",
    "Your manager has been asked to cancel it. Until they decide, it stays approved: the days stay booked and the hours stay credited.":
        "Deine Leitung wurde um die Rücknahme gebeten. Bis sie entscheidet, bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "What": "Was",
    "These days were requested together and can only be taken back together. The whole booking goes, not just the day you tapped.":
        "Diese Tage wurden zusammen beantragt und lassen sich nur zusammen zurücknehmen. Es geht die ganze Buchung, nicht nur der Tag, den du angetippt hast.",
    "Your manager has not decided yet. If you withdraw it, the request is removed and stays in your list as withdrawn.":
        "Deine Leitung hat noch nicht entschieden. Ziehst du ihn zurück, ist der Antrag weg und steht in deiner Liste als zurückgezogen.",
    "This is approved, so your manager decides whether it can be cancelled. Until then it stays approved: the days stay booked and the hours stay credited.":
        "Das ist genehmigt, darum entscheidet deine Leitung über die Rücknahme. Bis dahin bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "You have asked to cancel this. It stays approved until your manager decides. There is nothing more to do.":
        "Du hast die Rücknahme beantragt. Es bleibt genehmigt, bis deine Leitung entscheidet. Du musst nichts weiter tun.",
    "Withdraw request": "Antrag zurückziehen",
    "What is it?": "Was ist es?",
    "Comes out of your holiday once it is approved.": "Geht von deinem Urlaub ab, sobald es genehmigt ist.",
    "Never costs holiday. Your manager approves it like any absence, and the hours for those days are only credited once it is approved. Only the dates are recorded, never a reason.":
        "Kostet nie Urlaub. Deine Leitung genehmigt sie wie jede Abwesenheit, und die Stunden für diese Tage werden erst danach gutgeschrieben. Gespeichert werden nur die Daten, nie ein Grund.",
    "Costs no holiday. No hours are credited: the day is paid for with your overtime.":
        "Kostet keinen Urlaub. Es werden keine Stunden gutgeschrieben: Der Tag geht von deinen Überstunden ab.",
    "Comes out of the kind of special leave you choose, not out of your holiday.":
        "Geht von der gewählten Art Sonderurlaub ab, nicht von deinem Urlaub.",
    "Kind of special leave": "Art des Sonderurlaubs",
    "%(name)s (%(left)s left)": "%(name)s (%(left)s übrig)",
    "To (inclusive)": "Bis (einschließlich)",
    "Only possible when From and To are the same day.": "Nur möglich, wenn Von und Bis derselbe Tag sind.",
    "Note for your manager": "Notiz für deine Leitung",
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
    "%(days)s days are carried over from %(year)s.": "%(days)s Tage sind aus %(year)s übertragen.",
    "Use them by %(date)s, or they lapse.": "Nimm sie bis zum %(date)s, sonst verfallen sie.",
    "They lapse after %(date)s.": "Sie verfallen nach dem %(date)s.",
    "They do not lapse.": "Sie verfallen nicht.",
    "%(lost)s days lapsed on %(date)s.": "%(lost)s Tage sind am %(date)s verfallen.",
    "Waiting for your manager": "Wartet auf deine Leitung",
    "Withdraw this request?": "Antrag zurückziehen?",
    "The request is removed. Your manager no longer sees it. It stays in your list as withdrawn.":
        "Der Antrag wird entfernt. Deine Leitung sieht ihn nicht mehr. In deiner Liste steht er als zurückgezogen.",
    "Stays approved until your manager decides.": "Bleibt genehmigt, bis deine Leitung entscheidet.",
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
        "Deine Leitung entscheidet. Bis dahin bleibt es genehmigt: Die Tage bleiben gebucht und die Stunden gutgeschrieben.",
    "No requests yet": "Noch keine Anträge",
    "When you request holiday or report sickness, it appears here with its state.":
        "Wenn du Urlaub beantragst oder Krankheit einträgst, steht es hier mit seinem Stand.",
}

UI_JAVASCRIPT = {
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
