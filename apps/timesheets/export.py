"""Handing the records over: a spreadsheet, and something to print.

**This reverses the "no in-app export" standing decision, and the reversal is
not a preference.** That decision said the database is one SQLite file Hyper
Backup already covers and a payroll format is a question nobody has asked. Both
halves are still true. What changed is that five separate duties turn out to be
the same feature, and four of them are not about payroll at all:

* **GoBD Datenzugriff Z3** — a tax auditor may demand the data on a medium in an
  evaluable format, and Z3 is the form they most often choose. A screen is not
  one.
* **§9 BVV** — the *Entgeltunterlagen* a DRV auditor reconciles the payroll
  against must be *maschinell auswertbar*. A stack of screenshots is not.
* **§17 MiLoG** — the FKS turns up unannounced and asks for the records of four
  named people for last year, on the premises, in German. Reading them a month
  at a time off a laptop is not a good afternoon.
* **DSGVO Art. 15(3)** — a copy of the data, on request.
* **The June 2026 ArbZG draft** — employees may request information about their
  recorded hours *and obtain copies*. A right to a copy is not a feature request.

``docs/AUDIT.md`` argues it at length.

----

**Two formats, because they answer two different questions and neither
substitutes.** The CSV is for a machine: an auditor sorts and filters it, and a
PDF cannot be sorted. The PDF is for a person: it is the employee's copy and the
sheet handed across a desk, and a CSV is not something anybody signs.

**Split in two here as well.** ``rows_for`` is the data and is what the tests
hold to the figures; ``to_csv`` and ``to_pdf`` are rendering. The alternative —
one function per format, each walking the month itself — is two implementations
of the same arithmetic, which is the bug this codebase spends most of its
docstrings avoiding.

**Every figure comes from ``build_month``**, not from a second pass over the
records. A printed timesheet that disagreed with the screen it was printed from
would be worse than no export at all: it is the document somebody takes to a
lawyer.

**Durations are written ``hh:mm``, the same as everywhere else** — including in
the CSV, where a decimal would be friendlier to a spreadsheet. It is the wrong
trade: a figure that reads 7:30 on the screen and 7.5 in the file is one number
written two ways in two places somebody compares side by side, and reconciling
them is exactly what the auditor is doing. The decimal is offered as its own
extra column instead, so nobody has to choose.
"""

import csv
import datetime as dt
import io
from decimal import Decimal

from django.utils import timezone
# **Lazy, and it has to be.** ``COLUMNS`` below is built at import time, and
# ``gettext`` would freeze whichever language happened to be active when the
# module was first imported — which on a server is the language of the first
# request after a restart, so the whole house would get somebody else's headers
# until it was restarted again. The bug is invisible in a test suite that pins
# one language.
from django.utils.translation import gettext_lazy as _

from django.utils.formats import date_format

from apps.timesheets.hours import hhmm


def _weekday(date):
    """The short weekday name **in the reader's language**.

    ``strftime("%a")`` would be the obvious call and it is wrong: it reads the C
    locale, not Django's, so a sheet whose every heading is German came out with
    "Tue" and "Wed" down the day column. Invisible in a test that pins one
    language, and the first thing a German reader notices on a printed document.
    """
    return date_format(date, "D")


# **Semicolon, and a byte order mark.** Both are concessions to the program the
# file is actually opened in, which in a German office is Excel: it splits on
# the list separator of the system locale (`;` on a German Windows) and it reads
# a file without a BOM as the legacy code page, which turns every umlaut in
# every name into mojibake. A comma and no BOM is the more standard CSV and is
# the one that arrives looking broken.
DELIMITER = ";"
BOM = "﻿"


def _bookings_text(row):
    """A day's punches as ``08:00-12:00, 13:00-17:00``.

    Pairs rather than the punch list, because a spreadsheet column is read
    across and "coming 08:00, going 12:00" is twice the width for the same
    fact. A stretch still running is written with its end left open, which is
    what it is.
    """
    parts = []
    pending = None
    for booking in row["bookings"]:
        if booking["kind"] == "in":
            pending = booking["time"].strftime("%H:%M")
        elif pending is not None:
            parts.append(f"{pending}-{booking['time']:%H:%M}")
            pending = None
    if pending is not None:
        parts.append(f"{pending}-")
    return ", ".join(parts)


def _status_text(row):
    """What the status cell says, in words rather than in colour."""
    absence = row["absence"]
    if row["holiday"]:
        return str(row["holiday"])
    if absence is None:
        return ""
    if absence.kind == "special" and absence.special_type_id:
        name = absence.special_type.name
    else:
        name = str(absence.get_kind_display())
    if absence.is_half_day:
        name = f"{name} ({_('half day')})"
    # The status alone is half the fact: an approved day and one still waiting
    # are worth different numbers of hours, and a column that did not say which
    # would make the arithmetic below unexplainable.
    return f"{name} – {absence.get_status_display()}"


def _decimal_hours(minutes):
    """Minutes as decimal hours, to two places, with a comma.

    The second of the two duration columns. German decimal notation, because the
    file is opened by a German spreadsheet and 7.50 in a `;`-delimited file on a
    German locale is read as text, not as a number — which defeats the whole
    point of offering a decimal at all.
    """
    if minutes is None:
        return ""
    return f"{Decimal(minutes) / 60:.2f}".replace(".", ",")


# The columns, in the order they are written, as ``(key, header)``. One list, so
# the header row and the body cannot disagree about what is in column nine —
# which is a bug that looks like the data being wrong.
COLUMNS = [
    ("date", _("Date")),
    ("weekday", _("Day")),
    ("status", _("Absence")),
    ("bookings", _("Times")),
    ("gross", _("Time here")),
    ("break", _("Break")),
    ("break_source", _("Break from")),
    ("break_reason", _("Why the break was entered")),
    ("correction", _("Correction")),
    ("correction_reason", _("Why corrected")),
    ("worked", _("Worked after break")),
    ("credited", _("Credited")),
    ("counted", _("Worked")),
    ("counted_decimal", _("Worked (hours)")),
    ("contracted", _("Target")),
    ("saldo", _("Difference")),
    ("running", _("Balance")),
    ("limits", _("Working time note")),
    ("recorded_at", _("Recorded on")),
    ("days_to_record", _("Days to record")),
    ("confirmed_at", _("Confirmed on")),
    ("confirmed_by", _("Confirmed by")),
    ("locked", _("Locked")),
    ("note", _("Note")),
]


def rows_for(employee, first, last):
    """One dictionary per date in the range, keyed by ``COLUMNS``.

    Whole months at a time, because ``build_month`` is where every figure in
    this app comes from and the running balance is only correct when the month
    is built from its own start. A range that begins mid-month is clipped
    *after* building, so the running column still carries the right figure into
    the first row shown.
    """
    # Imported here rather than at the top: the export *views* live in
    # `views.py` and import this module, so a top-level import back would be a
    # cycle. One import inside a function that is called once per file is a
    # cheaper answer than a third module holding two functions.
    from apps.timesheets.views import build_month, month_end, month_start

    rows = []
    month = month_start(first)
    while month <= last:
        built = build_month(employee, month)
        for row in built["rows"]:
            if not (first <= row["date"] <= last):
                continue
            record = row["record"]
            rows.append({
                "date": row["date"].strftime("%d.%m.%Y"),
                "weekday": _weekday(row["date"]),
                "status": _status_text(row),
                "bookings": _bookings_text(row),
                "gross": hhmm(row["gross_minutes"]) if row["gross_minutes"] is not None else "",
                "break": hhmm(row["break_minutes"]) if row["break_minutes"] is not None else "",
                # **Which of the two thirty-minute breaks this is.** A break the
                # rules produced and one somebody typed are the same number and
                # mean entirely different things to whoever signs the sheet off,
                # which is why the screen draws the second in amber — and a
                # printout that lost the distinction would lose the one thing
                # the colour was carrying.
                "break_source": (
                    str(_("by hand")) if row["break_is_override"]
                    else (str(_("rules")) if record else "")
                ),
                # **And why, when it was typed.** The month's pop-up asks for a
                # reason exactly as it does for a correction, and a reason that
                # stayed on the screen would explain the figure to everybody but
                # the auditor the file is written for. Blank on overrides made
                # before the pop-up asked; those still say "by hand" beside it.
                "break_reason": row["break_reason"] if row["break_is_override"] else "",
                "correction": hhmm(row["correction_minutes"]) if row["correction_minutes"] else "",
                "correction_reason": row["correction_reason"],
                "worked": hhmm(row["worked_minutes"]) if row["worked_minutes"] is not None else "",
                "credited": hhmm(row["credited_minutes"]) if row["credited_minutes"] else "",
                "counted": (
                    hhmm(row["counted_minutes"]) if row["worked_minutes"] is not None else ""
                ),
                "counted_decimal": (
                    _decimal_hours(row["counted_minutes"])
                    if row["worked_minutes"] is not None else ""
                ),
                "contracted": hhmm(row["contracted_minutes"]),
                "saldo": hhmm(row["saldo"]) if row["saldo"] is not None else "",
                "running": hhmm(row["running_saldo"]) if row["running_saldo"] is not None else "",
                # Not a column: whether the day has happened, which is what the
                # screen's totals are clamped to (a future day has no saldo).
                "_to_date": row["saldo"] is not None,
                "limits": row["limit_note"],
                "recorded_at": (
                    timezone.localtime(record.hours_entered_at).strftime("%d.%m.%Y %H:%M")
                    if record and record.hours_entered_at else ""
                ),
                "days_to_record": (
                    str(record.days_to_record)
                    if record and record.days_to_record is not None else ""
                ),
                "confirmed_at": (
                    timezone.localtime(record.confirmed_at).strftime("%d.%m.%Y %H:%M")
                    if record and record.confirmed_at else ""
                ),
                "confirmed_by": (
                    (record.confirmed_by.get_full_name() or record.confirmed_by.get_username())
                    if record and record.confirmed_by else ""
                ),
                "locked": str(_("yes")) if row["is_locked"] else "",
                "note": row["note"],
            })
        month = month_start(month_end(month) + dt.timedelta(days=1))
    return rows


def totals_for(rows_source):
    """What the range comes to: worked, credited, contracted, and the difference.

    Summed from the same dictionaries the file is written from rather than asked
    of the month again, so the last line of a printed sheet cannot disagree with
    the column above it — which is the one arithmetic error nobody would spot
    and everybody would act on.
    """
    def minutes(text):
        if not text:
            return 0
        sign = -1 if text.startswith("-") else 1
        hours, _sep, rest = text.lstrip("-").partition(":")
        return sign * (int(hours) * 60 + int(rest or 0))

    worked = sum(minutes(row["worked"]) for row in rows_source)
    credited = sum(minutes(row["credited"]) for row in rows_source)
    # **Target up to today, as on the screen.** A range reaching into the
    # future used to sum the Soll of days nobody could have worked yet, so the
    # sheet's difference contradicted the Saldo printed beside it. The whole
    # range's target is reported separately, as the month's footer does.
    contracted = sum(minutes(row["contracted"]) for row in rows_source
                     if row.get("_to_date", True))
    contracted_range = sum(minutes(row["contracted"]) for row in rows_source)
    counted = sum(minutes(row["counted"]) for row in rows_source)
    return {
        "worked": worked,
        "credited": credited,
        "contracted": contracted,
        "contracted_range": contracted_range,
        "counted": counted,
        "difference": counted - contracted,
    }


# --------------------------------------------------------------------------
# CSV
# --------------------------------------------------------------------------

def to_csv(employee, first, last, rows_source=None):
    """The range as a spreadsheet, returned as text.

    Text rather than bytes, and the caller encodes: the BOM belongs to the file
    and the encoding belongs to the response, and a function that decided both
    would be one nobody could test without decoding its output again.

    ``lineterminator`` is pinned because ``csv`` defaults to ``\\r\\n`` and
    Python then translates it again on Windows, which produces a blank line
    between every row — a file that opens with three hundred rows where there
    should be a hundred and fifty.
    """
    rows_source = rows_source if rows_source is not None else rows_for(employee, first, last)
    out = io.StringIO()
    writer = csv.writer(out, delimiter=DELIMITER, lineterminator="\n",
                        quoting=csv.QUOTE_MINIMAL)

    # Three lines of provenance before the table. A file with no header is one
    # that cannot be identified once it has been renamed and mailed on, and
    # "whose hours are these, for when, and who asked for them" is exactly what
    # an auditor writes on the top of a printout by hand.
    writer.writerow([str(_("Employee")), employee.full_name])
    writer.writerow([str(_("Period")), f"{first:%d.%m.%Y} – {last:%d.%m.%Y}"])
    writer.writerow([str(_("Exported")), timezone.localtime().strftime("%d.%m.%Y %H:%M")])
    writer.writerow([])

    writer.writerow([str(header) for _key, header in COLUMNS])
    for row in rows_source:
        writer.writerow([row[key] for key, _header in COLUMNS])

    totals = totals_for(rows_source)
    writer.writerow([])
    writer.writerow([str(_("Total")), "", "", "", "", "", "", "", "",
                     hhmm(totals["worked"]), hhmm(totals["credited"]),
                     hhmm(totals["counted"]), _decimal_hours(totals["counted"]),
                     hhmm(totals["contracted"]), hhmm(totals["difference"])])
    return out.getvalue()


def csv_filename(employee, first, last):
    """A name that says whose and when, with nothing in it a filesystem dislikes."""
    stem = f"{employee.last_name}_{employee.first_name}".strip("_") or "timesheet"
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in stem)
    return f"{safe}_{first:%Y-%m-%d}_{last:%Y-%m-%d}.csv"


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------
#
# **A different document from the CSV, not the same one in another wrapper.**
# The spreadsheet is for a machine and carries twenty-four columns because an
# auditor filters on them. A sheet of A4 does not have twenty-four columns, and
# a table squeezed to fit is one nobody can read, so this prints what the
# timesheet itself shows plus the day a figure was confirmed. Anything dropped
# here is in the CSV.
#
# Landscape, because a dozen columns of figures on portrait A4 leaves the note
# column two centimetres wide. Helvetica, because reportlab cannot read the
# app's woff2 Inter and a bundled TTF would be a second copy of a font for one
# document; its digits are all one width, which is what a column of durations
# needs. Greys only (and one ink for the title), so a black and white printer
# loses nothing.

PDF_COLUMNS = [
    ("date", _("Date"), 74),
    ("status", _("Absence"), 112),
    ("bookings", _("Times"), 122),
    ("break", _("Break"), 36),
    ("correction", _("Correction"), 54),
    ("counted", _("Worked"), 54),
    ("contracted", _("Target"), 38),
    ("saldo", _("Difference"), 52),
    ("running", _("Balance"), 52),
    ("confirmed", _("Confirmed"), 50),
    ("note", _("Note"), 0),  # takes what is left
]
_PDF_NUMERIC = ("break", "correction", "counted", "contracted", "saldo", "running")

_INK = "#211F1C"
_INK_2 = "#58524A"
_ACCENT = "#1F5D58"
_RULE = "#BDB7AE"
_HAIRLINE = "#E3DFD8"
_WEEKEND = "#F1EFEB"
_HEADER_GROUND = "#E7E4DE"


def _stretches(text):
    """``08:00-12:00, 13:00-`` as ``08:00–12:00, 13:00–``: the CSV's hyphen as
    an en dash. Between two times the dash is the range sign, not punctuation,
    and it is what keeps a column of times narrow enough to read down; the
    user asked for it back after "08:00 bis 16:30" on paper (docs/design.md
    D28 makes the exception)."""
    parts = []
    for piece in text.split(", ") if text else []:
        start, _sep, end = piece.partition("-")
        parts.append(f"{start}\u2013{end}")
    return ", ".join(parts)


def _pdf_cell(key, row):
    if key == "date":
        return f"{row['weekday']} {row['date']}"
    if key == "status":
        # "Leave – Approved" in the CSV; a comma on paper, where a dash would be
        # read as a minus sign beside the figures.
        return row["status"].replace(" – ", ", ")
    if key == "bookings":
        return _stretches(row["bookings"])
    if key == "confirmed":
        return row["confirmed_at"][:10] if row["confirmed_at"] else ""
    if key in _PDF_NUMERIC:
        # **Exactly what the row says, as the screen shows it.** Empty where
        # there is no answer (a weekend nobody worked), 00:00 where the answer
        # is nought (a day that came out level). "They worked none of it" and
        # "nobody has said" are different statements, and the printed sheet must
        # not disagree with the screen it came from (CLAUDE.md).
        return row[key]
    return row[key]


def _escape(text):
    """A note somebody typed may hold ``<`` or ``&`` and a Paragraph reads markup."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def to_pdf(employee, first, last, rows_source=None, requested_by=""):
    """The range as a printable sheet. Returns bytes.

    Built with ``platypus`` rather than drawn on a canvas, because a month is
    between twenty-eight and thirty-one rows and a range can be a year: the
    flowable table paginates itself and repeats its header, and the canvas
    version would be a page-break calculation written by hand and wrong on
    exactly the ranges nobody tests.
    """
    from reportlab.lib import colors
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfgen import canvas as pdfcanvas
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    def hex_(value):
        return colors.HexColor(value)

    rows_source = rows_source if rows_source is not None else rows_for(employee, first, last)
    totals = totals_for(rows_source)

    page_width, _page_height = landscape(A4)
    margin = 12 * mm
    usable = page_width - 2 * margin

    # **Bound to names before any f-string.** `_("…")` written inside an
    # f-string is never extracted by `makemessages`, so the string ships
    # untranslated and the only symptom is one English phrase on an otherwise
    # German page, see CLAUDE.md.
    to_word = str(_("to"))
    title = str(_("Working time record"))
    period = f"{first:%d.%m.%Y} {to_word} {last:%d.%m.%Y}"
    exported_word, by_word = str(_("Exported")), str(_("by"))
    exported = f"{timezone.localtime():%d.%m.%Y %H:%M}"
    if requested_by:
        exported = f"{exported}, {by_word} {requested_by}"

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=landscape(A4),
        leftMargin=margin, rightMargin=margin,
        # Room above for the running header of later pages and below for the
        # note and the page number, both drawn on the canvas rather than
        # flowed: nothing reserves room for them, so the margins do.
        topMargin=14 * mm, bottomMargin=18 * mm,
        title=f"{employee.full_name}, {period}",
        author="Time Tracking",
    )

    name_style = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=17,
                                leading=21, textColor=hex_(_INK))
    kind_style = ParagraphStyle("kind", fontName="Helvetica", fontSize=9.5,
                                leading=12, textColor=hex_(_ACCENT))
    label_style = ParagraphStyle("label", fontName="Helvetica", fontSize=7.6,
                                 leading=10, textColor=hex_(_INK_2))
    value_style = ParagraphStyle("value", fontName="Helvetica", fontSize=9,
                                 leading=11.5, textColor=hex_(_INK))
    cell = ParagraphStyle("cell", fontName="Helvetica", fontSize=7.6, leading=9,
                          textColor=hex_(_INK))
    right = ParagraphStyle("right", parent=cell, alignment=2, splitLongWords=0)
    header_left = ParagraphStyle("hl", parent=cell, fontName="Helvetica-Bold")
    header_right = ParagraphStyle("hr", parent=header_left, alignment=2)

    # Who, what, when, in one block above the table, so the first page says what
    # it is before it says anything else.
    facts = Table(
        [[Paragraph(_escape(_("Period")), label_style), Paragraph(period, value_style)],
         [Paragraph(_escape(exported_word), label_style),
          Paragraph(_escape(exported), value_style)]],
        colWidths=[56, 190], hAlign="RIGHT",
    )
    facts.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 0.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    head = Table(
        [[[Paragraph(_escape(employee.full_name), name_style),
           Paragraph(_escape(title), kind_style)], facts]],
        colWidths=[usable - 250, 250],
    )
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, hex_(_RULE)),
    ]))
    story = [head, Spacer(1, 9)]

    fixed = sum(width for _key, _label, width in PDF_COLUMNS)
    widths = [width or usable - fixed for _key, _label, width in PDF_COLUMNS]
    keys = [key for key, _label, _width in PDF_COLUMNS]

    body = [[
        Paragraph(_escape(label), header_right if key in _PDF_NUMERIC else header_left)
        for key, label, _width in PDF_COLUMNS
    ]]
    for row in rows_source:
        line = []
        for key in keys:
            text = _pdf_cell(key, row)
            line.append(
                Paragraph(_escape(text), right if key in _PDF_NUMERIC else cell)
                if text else ""
            )
        body.append(line)

    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        # An empty cell is a bare string, which the table sets in its own default
        # 10 on 12 and which then decides the height of the whole row.
        ("FONTSIZE", (0, 0), (-1, -1), 7.6),
        ("LEADING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 1.7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.7),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("BACKGROUND", (0, 0), (-1, 0), hex_(_HEADER_GROUND)),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, hex_(_INK)),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, hex_(_HAIRLINE)),
    ]
    # Weekends shaded, the same pair of rows the screen shades and for the same
    # reason: on a sheet of thirty-one lines read downwards they are what the eye
    # uses to find its place. A new month in a long range gets a rule above it.
    weekend = _weekend_names()
    for index, row in enumerate(rows_source, start=1):
        if row["weekday"] in weekend:
            style.append(("BACKGROUND", (0, index), (-1, index), hex_(_WEEKEND)))
        if index > 1 and row["date"].startswith("01."):
            style.append(("LINEABOVE", (0, index), (-1, index), 0.7, hex_(_RULE)))
    table = Table(body, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle(style))
    story.append(table)

    # **The totals are a block of their own, kept in one piece.** A row at the
    # bottom of the table could be left alone on a page, or read as one more
    # day; here it is set apart by space and a heavier rule, and each figure is
    # named instead of depending on sitting under the right column.
    total_style = ParagraphStyle("t", parent=cell, fontName="Helvetica-Bold",
                                 fontSize=9, leading=11)
    figure_style = ParagraphStyle("f", parent=cell, fontSize=9, leading=11)
    # The balance at the end of the range: the last row that carries one, since a
    # weekend row has no running figure of its own, and a nought is written out
    # here, where somebody looks for the figure rather than reads down a column.
    balance = next((row["running"] for row in reversed(rows_source) if row["running"]),
                   "00:00")
    figures = [
        (_("Worked"), hhmm(totals["counted"])),
        (_("Target"), hhmm(totals["contracted"])),
        (_("Difference"), hhmm(totals["difference"])),
        (_("Balance"), balance),
    ]
    summary = Table(
        [[Paragraph(_escape(_("Total")), total_style)] + [
            Paragraph(f"<font color='{_INK_2}'>{_escape(label)}</font>&nbsp;&nbsp;"
                      f"<b>{_escape(value)}</b>", figure_style)
            for label, value in figures
        ]],
        colWidths=[60] + [(usable - 60) / 4] * 4,
    )
    summary.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.1, hex_(_INK)),
        ("BACKGROUND", (0, 0), (-1, 0), hex_(_WEEKEND)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
    ]))
    block = [Spacer(1, 10), summary]
    if totals["contracted_range"] != totals["contracted"]:
        block.append(Paragraph(
            f"<font color='{_INK_2}'>{_escape(_('Totals up to today. Target for the whole period'))}"
            f"</font>&nbsp;&nbsp;<b>{_escape(hhmm(totals['contracted_range']))}</b>",
            figure_style))
    story.append(KeepTogether(block))

    # **The note is a page footer, not the end of the story.** As a flowable it
    # sat after the table, and a month that fills its page pushed it onto a
    # second one containing nothing else, and a document that ends on an almost
    # blank page reads as having gone wrong. On every page is also where it
    # belongs: a sheet handed over one page at a time should carry the statute
    # it was computed under and a page number saying whether it is all of it.
    note = str(_(
        "Every duration is hh:mm. “Target” is the contracted time less hours "
        "credited for an approved absence, which are paid as though worked "
        "(§3 EFZG, §11 BUrlG); time off in lieu credits nothing, and that "
        "shortfall is the overtime being taken back. Breaks are deducted under "
        "§4 ArbZG."
    ))
    counter = _("Page %(page)s of %(total)s")
    running_head = f"{employee.full_name}, {period}"

    # **"Page 1 of 2" needs the total, and the total is not known until the
    # document has been laid out.** So the pages are held back and stamped on the
    # way out, the standard reportlab two-pass shape.
    class _Stamped(pdfcanvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._pages = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._pages)
            for state in self._pages:
                self.__dict__.update(state)
                self._stamp(total)
                super().showPage()
            super().save()

        def _stamp(self, total):
            self.saveState()
            height = landscape(A4)[1]
            self.setFillColor(hex_(_INK_2))
            if self._pageNumber > 1:
                self.setFont("Helvetica-Bold", 8)
                self.drawString(margin, height - 10 * mm, running_head)
            self.setStrokeColor(hex_(_HAIRLINE))
            self.setLineWidth(0.5)
            self.line(margin, 14.5 * mm, page_width - margin, 14.5 * mm)
            self.setFont("Helvetica", 6.8)
            # **Wrapped rather than trusted to fit.** `drawString` does not wrap
            # and does not complain: a long German note simply stopped mid-word.
            # `simpleSplit` measures against the real font. The width leaves
            # room for the page number at the right.
            lines = simpleSplit(note, "Helvetica", 6.8, usable - 90)
            for index, line in enumerate(lines):
                self.drawString(margin, (11.0 - index * 2.9) * mm, line)
            self.setFont("Helvetica", 8)
            self.drawRightString(
                page_width - margin, 11.0 * mm,
                str(counter % {"page": self._pageNumber, "total": total}),
            )
            self.restoreState()

    document.build(story, canvasmaker=_Stamped)
    return buffer.getvalue()


def _weekend_names():
    """Saturday and Sunday as ``%a`` renders them in the active language.

    Derived from two real dates rather than written out, because the rows carry
    ``%a`` and a hard-coded {"Sa", "So"} would shade nothing at all the moment
    somebody read the sheet in English — and shading that silently stops is worse
    than none, since the reader trusts it.
    """
    saturday = dt.date(2026, 1, 3)
    return {_weekday(saturday), _weekday(saturday + dt.timedelta(days=1))}


def pdf_filename(employee, first, last):
    return csv_filename(employee, first, last).replace(".csv", ".pdf")
