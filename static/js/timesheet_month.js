/* The monthly timesheet: Confirm, the day editor, the absence dropdown and the
 * note boxes. There is no Save button for the page.
 *
 * **Every change is saved for one day, the moment it is made.** Confirm saves
 * the rostered times; the day editor saves when its Save is pressed; a note
 * when its box is left; an absence when one is chosen. Nothing on this page is
 * ever unsaved, and a failure is said where it happened and stays on screen:
 * a refused editor stays open with the message inside it, a note that did not
 * save is marked and keeps what was typed, and every failure leaves a toast
 * that does not fade.
 *
 * **The server does the arithmetic and hands back the month.** A save posts
 * one day to save_day, which answers with every row: its figures, and its
 * changed cells *already rendered* by the page's own partials
 * (templates/timesheets/_*_cell.html). This file puts them in place and never
 * builds a cell itself, so a cell looks the same after a save as after a
 * reload by construction.
 *
 * The one calculation repeated here is the break, and only inside the editor,
 * so it can answer while somebody types. apps/timesheets/tests.py holds
 * hours.js to the same answers as OrgSettings.required_break.
 *
 * Reads window.ttHours (static/js/hours.js), which must be loaded first.
 */
(function () {
  const table = document.querySelector("[data-month-table]");
  if (!table || !window.ttHours) return;

  const H = window.ttHours;
  const rules = window.pageData ? window.pageData("break-rules") : null;
  const IN = "in";
  const OUT = "out";
  const DAY = 24 * 60;

  /* ---- reading a row --------------------------------------------------- */

  const rows = () => Array.from(table.querySelectorAll("tr[data-day]"));
  const rowFor = (date) => table.querySelector('tr[data-day="' + date + '"]');
  const canEnter = (row) => !row.classList.contains("no-hours");

  /* The day's bookings, "in 08:30,out 12:00", off the Times cell. The one
     representation of the day that the editor reads. */
  function readBookings(row) {
    const cell = row.querySelector("[data-bookings]");
    return (cell.dataset.bookings || "")
      .split(",")
      .filter((part) => part.trim())
      .map((part) => {
        const bits = part.trim().split(/\s+/);
        return { kind: bits[0], time: bits[1] };
      });
  }

  /* Bookings as In/Out pairs. A stored day always alternates, so an "in" opens
     a pair and the next "out" closes it; a trailing "in" is still running. */
  function toPairs(bookings) {
    const pairs = [];
    bookings.forEach((booking) => {
      if (booking.kind === IN) pairs.push({ start: booking.time, end: "" });
      else if (pairs.length && !pairs[pairs.length - 1].end) pairs[pairs.length - 1].end = booking.time;
    });
    return pairs;
  }

  function fromPairs(pairs) {
    const out = [];
    pairs.forEach((pair) => {
      out.push({ kind: IN, time: pair.start });
      if (pair.end) out.push({ kind: OUT, time: pair.end });
    });
    return out;
  }

  function roster(row) {
    return (row.dataset.roster || "")
      .split(";")
      .filter((pair) => pair.indexOf(",") > 0)
      .map((pair) => {
        const parts = pair.split(",");
        return { start: parts[0], end: parts[1] };
      });
  }

  /* ---- saving one day -------------------------------------------------- */

  /* Everything save_day needs for one day, from the row as it stands, with the
     caller's changes laid over it. The whole day goes every time: the endpoint
     writes a day, so a correction left out would read as one cleared. The
     break goes only when it is what changed, because an absent break means
     "leave it" and an empty one means "back to the rules". */
  function payload(row, changes) {
    const date = row.dataset.day;
    const correctionCell = row.querySelector("[data-correction]");
    const bookings = changes.bookings || readBookings(row);
    const fields = {
      ["correction-" + date]: correctionCell.dataset.correction || "",
      ["why-" + date]: correctionCell.dataset.reason || "",
      ["note-" + date]: row.querySelector("[data-note]").value,
      ["time-" + date]: bookings.map((booking) => booking.time),
      ["kind-" + date]: bookings.map((booking) => booking.kind),
    };
    if (changes.correction !== undefined) {
      fields["correction-" + date] = changes.correction;
      fields["why-" + date] = changes.why;
    }
    if (changes.note !== undefined) fields["note-" + date] = changes.note;
    if (changes.breakMinutes !== undefined) {
      fields["break-" + date] = changes.breakMinutes;
      fields["break-why-" + date] = changes.breakWhy;
    }
    return fields;
  }

  /* Post one day and repaint the month from the answer. Resolves to {ok} or
     {error}; the caller decides where an error is shown. A refusal and a
     network failure read differently: one is "fix what you entered", the other
     is "nothing was saved and it was not something you did". */
  function save(row, changes) {
    const date = row.dataset.day;
    const fields = payload(row, changes || {});
    const body = new URLSearchParams();
    body.set("month", date.slice(0, 7));
    Object.keys(fields).forEach((name) => {
      const value = fields[name];
      if (Array.isArray(value)) value.forEach((item) => body.append(name, item));
      else body.set(name, value);
    });
    return post(table.dataset.saveUrl.replace("0000-00-00", date), body);
  }

  /* One POST that answers with the month: save_day, and confirm_day when asked
     with X-Requested-With. Repaints on success. */
  function post(url, body) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-CSRFToken": window.csrfToken(),
        "X-Requested-With": "XMLHttpRequest",
      },
      body: body.toString(),
      credentials: "same-origin",
    })
      .then((response) => response.json().then((data) => ({ response, data })))
      .then((answer) => {
        if (!answer.response.ok || !answer.data.ok) {
          return { error: answer.data.error || gettext("That could not be saved. Please try again.") };
        }
        if (answer.data.accepted_limits) acceptedLimits = answer.data.accepted_limits;
        paint(answer.data.month);
        if (answer.data.clock && window.ttClockReplace) window.ttClockReplace(answer.data.clock);
        return { ok: true };
      })
      .catch(() => ({
        error: gettext("The connection failed, so nothing was saved. Check the network and try again."),
      }));
  }

  function savedToast(row) {
    window.ttToast(interpolate(gettext("Saved: %s"), [row.dataset.short || row.dataset.day]));
  }

  function failedToast(row, message) {
    window.ttToast(interpolate(gettext("%(day)s not saved: %(why)s"),
      { day: row.dataset.short || row.dataset.day, why: message }, true), { error: true });
  }

  /* A button while its request is under way: disabled, and saying so. */
  function busy(button, on) {
    if (!button) return;
    if (on) {
      button.dataset.idle = button.innerHTML;
      button.disabled = true;
      button.classList.add("is-busy");
      button.setAttribute("aria-busy", "true");
    } else {
      button.disabled = false;
      button.classList.remove("is-busy");
      button.removeAttribute("aria-busy");
      if (button.dataset.idle !== undefined) {
        button.innerHTML = button.dataset.idle;
        delete button.dataset.idle;
      }
    }
  }

  /* ---- repainting ------------------------------------------------------ */

  function setSaldo(node, text, minutes) {
    if (!node) return;
    node.textContent = text;
    node.classList.toggle("saldo--short", minutes < 0);
    node.classList.toggle("saldo--over", minutes > 0);
  }

  function paintRow(row, data) {
    const cells = data.cells;
    const timesCell = row.querySelector("[data-bookings]");
    timesCell.dataset.bookings = data.bookings.map((b) => b.kind + " " + b.time).join(",");
    row.querySelector("[data-times]").innerHTML = cells.times;
    row.querySelector("[data-times-extra]").innerHTML = cells.extra;

    const breakCell = row.querySelector("[data-break]");
    breakCell.dataset.break = data.break_is_override ? String(data.break_minutes) : "";
    breakCell.dataset.breakReason = data.break_reason || "";
    breakCell.dataset.required = data.required_break || "";
    breakCell.dataset.breakNow = data.break_display || "";
    breakCell.innerHTML = cells.break;

    const correctionCell = row.querySelector("[data-correction]");
    correctionCell.dataset.correction = data.correction_minutes ? String(data.correction_minutes) : "";
    correctionCell.dataset.reason = data.correction_reason || "";
    correctionCell.innerHTML = cells.correction;

    /* §3 and §5 for every row, not only the edited one: a day's hours decide
       the next day's rest period. */
    const actual = row.querySelector("[data-actual]");
    actual.dataset.limit = data.limit_level;
    // The sentence on the cell itself, so hovering the mark always says what
    // is wrong; on the <td> because the contents are rewritten just below.
    if (data.limit_note) actual.title = data.limit_note;
    else actual.removeAttribute("title");
    actual.innerHTML = cells.worked;
    row.dataset.limitNote = data.limit_note || "";

    row.querySelector("[data-saldo-cell]").innerHTML = cells.diff;
    row.querySelector("[data-running-cell]").innerHTML = cells.balance;
    row.classList.toggle("is-awaiting", Boolean(data.awaiting));

    /* Never over what somebody is typing. */
    const note = row.querySelector("[data-note]");
    if (note && document.activeElement !== note) {
      note.value = data.note;
      note.dataset.saved = data.note;
    }
  }

  function paint(month) {
    month.rows.forEach((data) => {
      const row = rowFor(data.date);
      if (row) paintRow(row, data);
    });

    const totals = month.totals;
    const set = (selector, text) => {
      const node = document.querySelector(selector);
      if (node) node.textContent = text;
    };
    set("[data-total-break]", totals.break_display);
    set("[data-total-correction]", totals.correction);
    set("[data-total-counted]", totals.counted);
    set("[data-total-due]", totals.contracted);
    ["[data-total-saldo]", "[data-total-saldo-foot]"].forEach((selector) =>
      setSaldo(document.querySelector(selector), totals.difference, totals.difference_minutes));
    ["[data-total-running]", "[data-total-running-foot]"].forEach((selector) =>
      setSaldo(document.querySelector(selector), totals.balance, totals.balance_minutes));

    const waiting = month.rows.filter((data) => data.awaiting).length;
    set("[data-awaiting-count]", String(waiting));
    const fact = document.querySelector("[data-awaiting-fact]");
    if (fact) fact.hidden = waiting === 0;

    paintLimits(month.rows);
  }

  /* The list of flagged days above the table. The sentences come from the
     server already written; this only arranges them, and leaves out the ones
     already accepted.

     **Accepting is kept on the server, per reader and per sentence**
     (LimitAcceptance). The mark on the row stays; only the list item goes, so
     the box stops taking the top of the month once somebody has read it. The
     sentence is part of the key, so a day whose figure changes after a save
     says something new and comes back. */
  const limitSummary = document.querySelector("[data-limit-summary]");
  let acceptedLimits = window.pageData("accepted-limits") || {};

  function acceptLimits(items) {
    if (!items.length) return;
    const body = new URLSearchParams();
    items.forEach((item) => body.append("date", item.dataset.limitDate));
    fetch(limitSummary.dataset.acceptUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-CSRFToken": window.csrfToken(),
        "X-Requested-With": "XMLHttpRequest",
      },
      body: body.toString(),
      credentials: "same-origin",
    })
      .then((response) => response.json().then((data) => ({ response, data })))
      .then((answer) => {
        if (!answer.response.ok || !answer.data.ok) throw new Error("refused");
        acceptedLimits = answer.data.accepted_limits || {};
        showLimits();
      })
      .catch(() => {
        window.ttToast(gettext("That could not be saved. Please try again."), { error: true });
      });
  }

  /* Hides what is accepted, the box when nothing is left, and offers Accept
     all only when there is more than one. */
  function showLimits() {
    if (!limitSummary) return;
    const items = Array.from(limitSummary.querySelectorAll("[data-limit-date]"));
    items.forEach((item) => {
      item.hidden = acceptedLimits[item.dataset.limitDate] === item.dataset.limitNote;
    });
    const open = items.filter((item) => !item.hidden);
    limitSummary.hidden = open.length === 0;
    const all = limitSummary.querySelector("[data-limit-accept-all]");
    if (all) all.hidden = open.length < 2;
  }

  function paintLimits(data) {
    const list = document.querySelector("[data-limit-list]");
    if (!limitSummary || !list) return;
    list.textContent = "";
    data.filter((day) => day.limit_level).forEach((day) => {
      const row = rowFor(day.date);
      const item = document.createElement("li");
      item.className = "limit-item limit-item--" + day.limit_level;
      item.dataset.limitDate = day.date;
      item.dataset.limitNote = day.limit_note;
      const link = document.createElement("a");
      link.href = "#day-" + day.date;
      link.textContent = row ? row.dataset.short : day.date;
      const text = document.createElement("span");
      text.className = "limit-text";
      text.textContent = day.limit_note;
      const accept = document.createElement("button");
      accept.type = "button";
      accept.className = "button button--quiet button--small";
      accept.dataset.limitAccept = "";
      accept.textContent = gettext("Accept");
      item.appendChild(link);
      item.appendChild(document.createTextNode(" "));
      item.appendChild(text);
      item.appendChild(accept);
      list.appendChild(item);
    });
    showLimits();
  }

  if (limitSummary) {
    limitSummary.addEventListener("click", (event) => {
      if (event.target.closest("[data-limit-accept-all]")) {
        acceptLimits(Array.from(limitSummary.querySelectorAll("[data-limit-date]:not([hidden])")));
        return;
      }
      const one = event.target.closest("[data-limit-accept]");
      if (one) acceptLimits([one.closest("[data-limit-date]")]);
    });
    showLimits();
  }

  /* After a repaint the button that was pressed may have gone (Confirm becomes
     the times). Keep the keyboard on the same row. */
  function refocus(row) {
    const target = row.querySelector("[data-times] button, [data-times] [tabindex]");
    if (target) target.focus();
  }

  /* ---- Bestätigen: the rostered times, confirmed in one press ----------- *
   *
   * Posts to confirm_day, which copies the roster in and records that the day
   * was confirmed as rostered, by whom and when (DayRecord.from_shifts). That
   * record is evidence and is in the export's "confirmed on" column. */

  table.addEventListener("click", (event) => {
    const confirm = event.target.closest("[data-confirm-roster]");
    if (!confirm) return;
    const row = confirm.closest("tr[data-day]");
    if (!row || !canEnter(row)) return;
    busy(confirm, true);
    post(table.dataset.confirmUrl.replace("0000-00-00", row.dataset.day), new URLSearchParams()).then((result) => {
      if (result.error) {
        busy(confirm, false);
        failedToast(row, result.error);
        confirm.focus();
        return;
      }
      window.ttToast(interpolate(gettext("Confirmed: %s"), [row.dataset.short || row.dataset.day]));
      refocus(row);
    });
  });

  /* ---- the day editor -------------------------------------------------- */

  const modal = document.querySelector("[data-day-modal]");
  if (modal) setUpEditor(modal);

  function setUpEditor(dialog) {
    const form = dialog.querySelector("[data-day-form]");
    const title = dialog.querySelector("[data-day-title]");
    const errorBox = dialog.querySelector("[data-day-error]");
    const errorText = dialog.querySelector("[data-day-error-text]");
    const rosterBox = dialog.querySelector("[data-day-roster]");
    const rosterTimes = dialog.querySelector("[data-day-roster-times]");
    const pairRows = dialog.querySelector("[data-pair-rows]");
    const timesError = dialog.querySelector("[data-times-error]");
    const sum = dialog.querySelector("[data-day-sum]");
    const breakSection = dialog.querySelector("[data-break-section]");
    const breakAuto = dialog.querySelector("[data-break-auto]");
    const breakFields = dialog.querySelector("[data-break-fields]");
    const breakAmount = dialog.querySelector("[data-break-amount]");
    const breakWhy = dialog.querySelector("[data-break-why]");
    const breakError = dialog.querySelector("[data-break-error]");
    const correctionAdd = dialog.querySelector("[data-correction-add]");
    const correctionFields = dialog.querySelector("[data-correction-fields]");
    const correctionAmount = dialog.querySelector("[data-correction-amount]");
    const correctionWhy = dialog.querySelector("[data-correction-why]");
    const correctionError = dialog.querySelector("[data-correction-error]");
    const noteBox = dialog.querySelector("[data-day-note]");
    const saveButton = dialog.querySelector("[data-day-save]");
    const nextButton = dialog.querySelector("[data-day-save-next]");

    let editing = null;      // the row
    let startState = "";     // what the form said when it opened
    let wasManual = false;   // the break was typed over the rules when it opened
    let openedBreak = null;  // its minutes and reason then, so an untouched one is not posted
    let openedWhy = "";
    let saving = false;

    const controller = window.modalController(dialog, {
      backdropCloses: false,
      beforeClose: () => {
        if (saving || !editing || snapshot() === startState) return true;
        window.appConfirm({
          title: gettext("Discard your changes?"),
          body: gettext("What you entered for this day has not been saved."),
          accept: gettext("Discard"),
          danger: true,
        }).then((yes) => { if (yes) controller.close(); });
        return false;
      },
      onClose: () => { editing = null; },
    });

    /* -- the pair lines -- */

    function pairLine(pair) {
      const line = document.createElement("div");
      line.className = "pair-row";
      line.setAttribute("data-pair-row", "");
      [["start", "data-pair-in"], ["end", "data-pair-out"]].forEach((spec) => {
        const input = document.createElement("input");
        input.type = "text";
        input.className = "input input--time";
        input.autocomplete = "off";
        input.spellcheck = false;
        input.inputMode = "decimal";
        input.setAttribute("data-time-input", "clock");
        input.setAttribute(spec[1], "");
        input.value = pair ? pair[spec[0]] || "" : "";
        line.appendChild(input);
        if (spec[0] === "start") {
          const arrow = window.ttIcon("arrow-right");
          arrow.classList.add("pair-arrow");
          line.appendChild(arrow);
        }
      });
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "icon-button icon-button--quiet";
      remove.setAttribute("data-pair-remove", "");
      remove.appendChild(window.ttIcon("x"));
      line.appendChild(remove);
      pairRows.appendChild(line);
      label();
      return line;
    }

    /* Every box is named for its line, so "In, line 2" is announced rather
       than a column of identical "In"s. */
    function label() {
      pairRows.querySelectorAll("[data-pair-row]").forEach((line, index) => {
        const n = String(index + 1);
        line.querySelector("[data-pair-in]").setAttribute("aria-label", interpolate(gettext("In, line %s"), [n]));
        line.querySelector("[data-pair-out]").setAttribute("aria-label", interpolate(gettext("Out, line %s"), [n]));
        line.querySelector("[data-pair-remove]").setAttribute("aria-label", interpolate(gettext("Remove line %s"), [n]));
      });
    }

    function readPairs() {
      return Array.from(pairRows.querySelectorAll("[data-pair-row]"))
        .map((line) => ({
          line: line,
          start: line.querySelector("[data-pair-in]").value.trim(),
          end: line.querySelector("[data-pair-out]").value.trim(),
        }))
        .filter((pair) => pair.start || pair.end);
    }

    /* The server's refusals (apps/timesheets/bookings.py), said here first and
       next to the line, because before saving is when a fix is cheap. The
       server's are the ones that bind. Returns {message, input} or null. */
    function problem(pairs) {
      for (let i = 0; i < pairs.length; i += 1) {
        const pair = pairs[i];
        const n = String(i + 1);
        const inBox = pair.line.querySelector("[data-pair-in]");
        const outBox = pair.line.querySelector("[data-pair-out]");
        if (!pair.start) {
          return { message: interpolate(gettext("Line %s has an Out time but no In time."), [n]), input: inBox };
        }
        if (H.parse(pair.start, true) === null || H.parse(pair.start, true) > DAY) {
          return { message: interpolate(gettext("“%s” is not a time. Try 8:30, 830 or 8,5."), [pair.start]), input: inBox };
        }
        if (pair.end && (H.parse(pair.end, true) === null || H.parse(pair.end, true) > DAY)) {
          return { message: interpolate(gettext("“%s” is not a time. Try 8:30, 830 or 8,5."), [pair.end]), input: outBox };
        }
        if (!pair.end && i < pairs.length - 1) {
          return { message: interpolate(gettext("Line %s has no Out time. Only the last line can be left open, for a shift that is still running."), [n]), input: outBox };
        }
        if (pair.end && H.parse(pair.start, true) % DAY === H.parse(pair.end, true) % DAY) {
          return { message: interpolate(gettext("In and Out on line %s are the same time."), [n]), input: outBox };
        }
      }
      if (overlaps(pairs)) {
        return { message: gettext("Two of the times overlap, so that time would count twice. Change one of them."), input: null };
      }
      return null;
    }

    /* The same timeline the server uses: an Out at or before its In is the
       next morning, and an open line runs on. */
    function overlaps(pairs) {
      const spans = pairs.map((pair) => {
        const from = H.parse(pair.start, true);
        if (!pair.end) return [from, null];
        let to = H.parse(pair.end, true);
        if (to <= from) to += DAY;
        return [from, to];
      }).sort((a, b) => a[0] - b[0]);
      for (let i = 0; i < spans.length - 1; i += 1) {
        if (spans[i][1] === null || spans[i + 1][0] < spans[i][1]) return true;
      }
      return false;
    }

    /* Stretches and the gaps between them, in the order entered (a night
       shift's second stretch is earlier on the clock than its first). Open
       lines count nothing, as on the server. */
    function shape(pairs) {
      const blocks = [];
      const gaps = [];
      let lastEnd = null;
      pairs.forEach((pair) => {
        const from = H.parse(pair.start, true);
        if (lastEnd !== null) {
          let gap = from - lastEnd;
          if (gap < 0) gap += DAY;
          gaps.push(gap);
        }
        if (!pair.end) { lastEnd = null; return; }
        const to = H.parse(pair.end, true);
        blocks.push(to <= from ? to + DAY - from : to - from);
        lastEnd = to;
      });
      return { blocks: blocks, gaps: gaps, gross: blocks.reduce((a, b) => a + b, 0) };
    }

    /* Bare digits are minutes in a break or correction box: nobody means 30
       hours by typing 30 there. Anything with a separator is a duration. The
       sign is kept for a correction. SignedMinutesField reads it the same way
       on the server. */
    function parseLength(raw, signed) {
      let text = String(raw || "").trim();
      if (!text) return 0;
      let sign = 1;
      if (/^[-−–]/.test(text)) { sign = -1; text = text.slice(1).trim(); }
      else if (text.charAt(0) === "+") text = text.slice(1).trim();
      if (!text) return null;
      const minutes = /^\d{1,4}$/.test(text) ? parseInt(text, 10) : H.parse(text, false);
      if (minutes === null) return null;
      if (sign < 0 && !signed) return null;
      return sign * minutes;
    }

    function asLength(minutes, signed) {
      if (!minutes) return "";
      const text = H.hhmm(Math.abs(minutes));
      return minutes < 0 ? "-" + text : (signed ? "+" + text : text);
    }

    /* What the day comes to, while typing. It does not complain: a half-typed
       time is not a wrong one. The complaint comes on Save. */
    function refresh() {
      const pairs = readPairs();
      const ok = pairs.length && !problem(pairs);
      const s = ok ? shape(pairs) : null;
      const required = s ? H.requiredBreak(s.blocks, s.gaps, rules) : 0;
      breakSection.hidden = !(s && s.gross);
      dialog.querySelectorAll("[data-break-rule], [data-break-rule-again]").forEach((node) => {
        node.textContent = H.hhmm(required);
      });
      if (!s || !s.gross) { sum.hidden = true; return; }
      const manual = !breakFields.hidden;
      const typed = parseLength(breakAmount.value, false);
      const breakTaken = manual && typed !== null ? typed : required;
      const correction = !correctionFields.hidden ? parseLength(correctionAmount.value, true) : 0;
      sum.hidden = false;
      dialog.querySelector("[data-sum-gross]").textContent = H.hhmm(s.gross);
      /* The time off between two lines is a break already taken (gaps of 15
         minutes or more, as on the server). Said, so a deduction of nought on a
         day with a lunch hour does not look like a missing break. */
      const between = s.gaps.reduce((total, gap) => total + (gap >= 15 ? gap : 0), 0);
      dialog.querySelector("[data-sum-gap-row]").hidden = !between;
      dialog.querySelector("[data-sum-gap]").textContent = H.hhmm(between);
      dialog.querySelector("[data-sum-break]").textContent = H.hhmm(breakTaken);
      const correctionRow = dialog.querySelector("[data-sum-correction-row]");
      correctionRow.hidden = !correction;
      dialog.querySelector("[data-sum-correction]").textContent = correction ? asLength(correction, true) : "";
      dialog.querySelector("[data-sum-net]").textContent =
        H.hhmm(Math.max(0, s.gross - breakTaken) + (correction || 0));
    }

    function setManualBreak(on, focus) {
      breakAuto.hidden = on;
      breakFields.hidden = !on;
      if (on && !breakAmount.value) breakAmount.value = dialog.querySelector("[data-break-rule]").textContent;
      if (!on) { breakAmount.value = ""; breakWhy.value = ""; }
      breakError.textContent = "";
      refresh();
      if (focus) (on ? breakAmount : dialog.querySelector("[data-break-manual]")).focus();
    }

    function setCorrection(on, focus) {
      correctionAdd.hidden = on;
      correctionFields.hidden = !on;
      if (!on) { correctionAmount.value = ""; correctionWhy.value = ""; }
      correctionError.textContent = "";
      refresh();
      if (focus) (on ? correctionAmount : correctionAdd).focus();
    }

    function snapshot() {
      return JSON.stringify([
        readPairs().map((p) => [p.start, p.end]),
        breakFields.hidden, breakAmount.value, breakWhy.value,
        correctionFields.hidden, correctionAmount.value, correctionWhy.value, noteBox.value,
      ]);
    }

    function clearErrors() {
      errorBox.hidden = true;
      [timesError, breakError, correctionError].forEach((node) => { node.textContent = ""; });
      dialog.querySelectorAll("[aria-invalid]").forEach((node) => node.removeAttribute("aria-invalid"));
    }

    /* prefill: opened from Change beside the rostered times, so the editor
       starts from the roster rather than from nothing. Only on a day with no
       times yet; the snapshot is taken afterwards, so closing it untouched
       asks nothing and saves nothing. */
    function open(row, focusOn, prefill) {
      editing = row;
      title.textContent = row.dataset.label || row.dataset.day;
      clearErrors();

      const planned = roster(row);
      rosterBox.hidden = planned.length === 0;
      rosterTimes.textContent = planned.map((pair) =>
        interpolate(gettext("%(start)s to %(end)s"), { start: pair.start, end: pair.end }, true)).join(", ");

      pairRows.textContent = "";
      const existing = toPairs(readBookings(row));
      existing.forEach(pairLine);
      if (!existing.length && prefill && planned.length) planned.forEach(pairLine);
      else if (!existing.length) pairLine(null);

      const breakCell = row.querySelector("[data-break]");
      wasManual = Boolean(breakCell.dataset.break);
      breakAmount.value = wasManual ? H.hhmm(parseInt(breakCell.dataset.break, 10)) : "";
      breakWhy.value = breakCell.dataset.breakReason || "";
      openedBreak = wasManual ? parseInt(breakCell.dataset.break, 10) : null;
      openedWhy = breakWhy.value;
      breakAuto.hidden = wasManual;
      breakFields.hidden = !wasManual;

      const correctionCell = row.querySelector("[data-correction]");
      const correction = parseInt(correctionCell.dataset.correction || "0", 10);
      correctionAmount.value = asLength(correction, true);
      correctionWhy.value = correctionCell.dataset.reason || "";
      correctionAdd.hidden = Boolean(correction);
      correctionFields.hidden = !correction;

      noteBox.value = row.querySelector("[data-note]").value;
      nextButton.hidden = !nextRow(row);
      refresh();
      startState = snapshot();

      controller.open();
      let target = pairRows.querySelector("[data-pair-in]");
      if (focusOn === "break") target = wasManual ? breakAmount : dialog.querySelector("[data-break-manual]");
      if (focusOn === "correction") target = correctionFields.hidden ? correctionAdd : correctionAmount;
      if (target && !target.closest("[hidden]")) target.focus();
    }

    /* The next day that can take hours and is worth answering: a working day,
       or one with a roster or times on it. Weekends nobody works are skipped. */
    function nextRow(row) {
      const all = rows();
      for (let i = all.indexOf(row) + 1; i < all.length; i += 1) {
        const candidate = all[i];
        if (!canEnter(candidate)) continue;
        if (!candidate.classList.contains("is-off") || candidate.dataset.roster || readBookings(candidate).length) {
          return candidate;
        }
      }
      return null;
    }

    function fail(message, input, box) {
      if (box) box.textContent = message;
      else { errorText.textContent = message; errorBox.hidden = false; }
      if (input) {
        input.setAttribute("aria-invalid", "true");
        input.focus();
      }
    }

    function submit(andNext) {
      if (saving || !editing) return;
      clearErrors();
      const pairs = readPairs();
      const trouble = problem(pairs);
      if (trouble) { fail(trouble.message, trouble.input, timesError); return; }

      const changes = {
        bookings: fromPairs(pairs.map((pair) => ({
          start: H.clockOfDay(H.parse(pair.start, true)),
          end: pair.end ? H.clockOfDay(H.parse(pair.end, true)) : "",
        }))),
        note: noteBox.value.trim(),
      };

      if (!breakFields.hidden && pairs.length) {
        const minutes = parseLength(breakAmount.value, false);
        if (minutes === null || !breakAmount.value.trim()) {
          fail(gettext("The break is not a length. Try 45 or 0:45."), breakAmount, breakError); return;
        }
        /* A typed break left as it opened is not posted: an absent break is
           "unchanged" to save_day, so an override from before reasons were
           asked for stays saveable when only the times or the note change. */
        const untouched = wasManual && minutes === openedBreak && breakWhy.value === openedWhy;
        if (!untouched) {
          if (!breakWhy.value.trim()) {
            fail(gettext("Enter a reason for the break you typed."), breakWhy, breakError); return;
          }
          changes.breakMinutes = String(minutes);
          changes.breakWhy = breakWhy.value.trim();
        }
      } else if (wasManual) {
        changes.breakMinutes = "";
        changes.breakWhy = "";
      }

      const correction = correctionFields.hidden ? 0 : parseLength(correctionAmount.value, true);
      if (correction === null) {
        fail(gettext("The correction is not a length. Try 0:30 or -0:15."), correctionAmount, correctionError); return;
      }
      if (correction && !correctionWhy.value.trim()) {
        fail(gettext("Enter a reason for the correction."), correctionWhy, correctionError); return;
      }
      changes.correction = correction ? String(correction) : "";
      changes.why = correction ? correctionWhy.value.trim() : "";

      const row = editing;
      const pressed = andNext ? nextButton : saveButton;
      saving = true;
      busy(pressed, true);
      pressed.textContent = gettext("Saving");
      save(row, changes).then((result) => {
        saving = false;
        busy(pressed, false);
        if (result.error) {
          // Closed while the save was on its way: the editor is gone, so the
          // refusal is said where every other failure is.
          if (editing !== row) { failedToast(row, result.error); return; }
          // Kept inside the editor, which stays open with what was typed.
          fail(result.error, null, null);
          errorBox.scrollIntoView({ block: "nearest" });
          return;
        }
        savedToast(row);
        const next = andNext ? nextRow(row) : null;
        editing = null;
        controller.close();
        if (next) {
          next.scrollIntoView({ block: "nearest" });
          open(next);
        } else {
          refocus(row);
        }
      });
    }

    form.addEventListener("submit", (event) => { event.preventDefault(); submit(false); });
    nextButton.addEventListener("click", () => submit(true));
    dialog.querySelectorAll("[data-day-cancel]").forEach((button) =>
      button.addEventListener("click", () => controller.requestClose()));

    dialog.querySelector("[data-day-roster-take]").addEventListener("click", () => {
      if (!editing) return;
      pairRows.textContent = "";
      roster(editing).forEach(pairLine);
      refresh();
      const first = pairRows.querySelector("[data-pair-in]");
      if (first) first.focus();
    });
    dialog.querySelector("[data-pair-add]").addEventListener("click", () => {
      pairLine(null).querySelector("[data-pair-in]").focus();
    });
    pairRows.addEventListener("click", (event) => {
      const remove = event.target.closest("[data-pair-remove]");
      if (!remove) return;
      const line = remove.closest("[data-pair-row]");
      const sibling = line.nextElementSibling || line.previousElementSibling;
      line.remove();
      if (!pairRows.children.length) pairLine(null);
      label();
      refresh();
      const focus = (sibling || pairRows.firstElementChild).querySelector("[data-pair-in]");
      if (focus) focus.focus();
    });
    dialog.querySelector("[data-break-manual]").addEventListener("click", () => setManualBreak(true, true));
    dialog.querySelector("[data-break-auto-again]").addEventListener("click", () => setManualBreak(false, true));
    correctionAdd.addEventListener("click", () => setCorrection(true, true));
    dialog.querySelector("[data-correction-remove]").addEventListener("click", () => setCorrection(false, true));

    /* A length box shows hh:mm as soon as it is left, so what was understood
       is on screen before anything is saved. */
    [[breakAmount, false], [correctionAmount, true]].forEach((spec) => {
      spec[0].addEventListener("focusout", () => {
        const minutes = parseLength(spec[0].value, spec[1]);
        spec[0].classList.toggle("is-unreadable", minutes === null);
        if (minutes !== null && spec[0].value.trim()) spec[0].value = asLength(minutes, spec[1]) || "00:00";
      });
    });

    dialog.addEventListener("input", (event) => {
      if (event.target.matches("[aria-invalid]")) event.target.removeAttribute("aria-invalid");
      refresh();
    });
    dialog.addEventListener("focusout", () => window.setTimeout(refresh, 0));

    /* Opening: the times, a figure, or a cell button anywhere in a row. */
    table.addEventListener("click", (event) => {
      const opener = event.target.closest("[data-edit-day]");
      if (!opener) return;
      const row = opener.closest("tr[data-day]");
      if (row && canEnter(row)) open(row, opener.dataset.focus, opener.hasAttribute("data-prefill-roster"));
    });
  }

  /* ---- the absence dropdown -------------------------------------------- */

  /* Choosing an absence posts one form and reloads: an absence changes what
     the whole month is worth, and it is chosen a few times a month. The form
     is the page's one status form, pointed at the row's date. */
  const statusForm = document.querySelector("[data-status-form]");
  if (statusForm) {
    const kindInput = statusForm.querySelector("[data-status-kind]");
    const specialInput = statusForm.querySelector("[data-status-special]");
    const halfInput = statusForm.querySelector("[data-status-half]");
    let posted = false;

    function writeStatus(select) {
      if (posted) return;
      const row = select.closest("tr[data-day]");
      if (!row) return;
      posted = true;
      const chosen = select.options[select.selectedIndex];
      kindInput.value = chosen.dataset.kind || "";
      specialInput.value = chosen.dataset.special || "";
      halfInput.value = chosen.dataset.half || "";
      statusForm.action = table.dataset.statusUrl.replace("0000-00-00", row.dataset.day);
      const field = select.closest("[data-status-cell]");
      if (field) field.classList.add("is-saving");
      select.setAttribute("aria-busy", "true");
      statusForm.requestSubmit();
    }

    /* **A choice, not every option the selection passed over.** A closed native
       select fires `change` on every arrow press, so a keyboard change is held
       until Enter or leaving the cell, and both compare against what the server
       rendered: stepping back to where you started writes nothing. A pointer
       choice is a decision and is written at once. */
    let fromPointer = false;
    table.addEventListener("pointerdown", (event) => {
      fromPointer = Boolean(event.target.closest("[data-status-select]"));
    });
    table.addEventListener("keydown", (event) => {
      // A key after a click (Escape, then an arrow) is a keyboard change again.
      if (event.target.closest("[data-status-select]")) fromPointer = false;
    });
    table.addEventListener("change", (event) => {
      const select = event.target.closest("[data-status-select]");
      if (select && fromPointer) writeStatus(select);
    });
    table.addEventListener("keyup", (event) => {
      const select = event.target.closest("[data-status-select]");
      if (select && event.key === "Enter" && select.value !== select.dataset.saved) writeStatus(select);
    });
    table.addEventListener("focusout", (event) => {
      const select = event.target.closest("[data-status-select]");
      fromPointer = false;
      if (select && select.value !== select.dataset.saved) writeStatus(select);
    });
  }

  /* ---- the note ---------------------------------------------------------- */

  /* Saved when the box is left, and only if it changed. A note that did not
     save is marked as such and keeps what was typed, so it never looks
     saved. */
  table.addEventListener("focusout", (event) => {
    const note = event.target.closest("[data-note]");
    if (!note || note.readOnly) return;
    const stored = note.dataset.saved !== undefined ? note.dataset.saved : note.defaultValue;
    if (note.value === stored) return;
    const row = note.closest("tr[data-day]");
    note.classList.add("is-saving");
    save(row, { note: note.value }).then((result) => {
      note.classList.remove("is-saving");
      if (result.error) {
        note.setAttribute("aria-invalid", "true");
        note.classList.add("is-failed");
        failedToast(row, result.error);
        return;
      }
      note.removeAttribute("aria-invalid");
      note.classList.remove("is-failed");
      note.dataset.saved = note.value;
      savedToast(row);
    });
  });

  /* Enter in a note means "done with this one". */
  table.addEventListener("keydown", (event) => {
    const note = event.target.closest("[data-note]");
    if (note && event.key === "Enter") {
      event.preventDefault();
      note.blur();
    }
  });
})();
