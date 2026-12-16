/* Time off: the year's day dialog, opened from a square or from the buttons at
 * the top of the page.
 *
 * **The squares are the only representation of the year.** Every square
 * carries what it is on data attributes the server wrote, and the dialog is
 * filled from the square that was pressed. There is no second copy of the year
 * here to disagree with the grid.
 *
 * **This file writes no text.** Every sentence and every button label is
 * rendered by the template and shown or hidden from here, so the German stays
 * in one catalogue and reads as prose.
 */
(function () {
  const grid = document.querySelector("[data-year-calendar]");
  const modal = document.querySelector("[data-book-modal]");
  if (!grid || !modal) return;

  const controller = window.modalController(modal);
  const q = (selector) => modal.querySelector(selector);

  const title = q("[data-book-title]");
  const existing = q("[data-book-existing]");
  const fresh = q("[data-book-new]");
  const cancelForm = q("[data-book-cancel-form]");
  const withdraw = q("[data-book-withdraw]");
  const ask = q("[data-book-ask]");
  const notes = {
    withdraw: q("[data-book-note-withdraw]"),
    ask: q("[data-book-note-ask]"),
    "": q("[data-book-note-waiting]"),
  };
  const start = q("[data-book-start]");
  const end = q("[data-book-end]");
  const halfDay = q("[data-book-halfday]");
  const note = q("[data-book-note]");
  const noteField = q("[data-book-note-field]");
  const special = q("[data-book-special]");

  /* A half day is one date only (the model and both forms refuse it on a
     range). Offered only while the two dates agree, and unticked as well as
     disabled when they do not, so it never looks answered. */
  function syncHalf() {
    const single = Boolean(start.value) && start.value === end.value;
    if (!single) halfDay.checked = false;
    halfDay.disabled = !single;
  }

  function kind() {
    const chosen = modal.querySelector("[data-book-kind]:checked");
    return chosen ? chosen.value : "holiday";
  }

  /* The hint, the button label and the fields that belong to the kind chosen.
     Sickness has no note at all: the note box is where a diagnosis would end
     up, and this app holds no health data. Cleared as well as hidden. */
  function syncKind() {
    const current = kind();
    modal.querySelectorAll("[data-book-hint]").forEach((hint) => {
      hint.hidden = hint.dataset.bookHint !== current;
    });
    modal.querySelectorAll("[data-book-submit-for]").forEach((label) => {
      label.hidden = label.dataset.bookSubmitFor !== current;
    });
    if (current === "sick") note.value = "";
    noteField.hidden = current === "sick";
    if (special) {
      special.hidden = current !== "special";
      special.querySelector("select").disabled = current !== "special";
    }
  }

  function openExisting(day) {
    q("[data-book-what]").textContent = day.dataset.what || "";
    q("[data-book-when]").textContent = day.dataset.when || "";
    q("[data-book-state]").textContent = day.dataset.state || "";
    q("[data-book-half]").hidden = day.dataset.half !== "1";
    q("[data-book-group]").hidden = day.dataset.group !== "1";
    const action = day.dataset.action || "";
    withdraw.hidden = action !== "withdraw";
    ask.hidden = action !== "ask";
    Object.keys(notes).forEach((name) => {
      if (notes[name]) notes[name].hidden = name !== action;
    });
    /* Nothing to press on a cancellation already asked for, so the form has
       no action rather than one the server would refuse. */
    cancelForm.action = action
      ? grid.dataset.cancelUrl.replace("/0/", "/" + day.dataset.absence + "/")
      : "";
    existing.hidden = false;
    fresh.hidden = true;
  }

  function openFresh(date, chosenKind) {
    start.value = date;
    end.value = date;
    note.value = "";
    const radio = modal.querySelector('[data-book-kind][value="' + (chosenKind || "holiday") + '"]')
      || modal.querySelector("[data-book-kind]");
    if (radio) radio.checked = true;
    syncKind();
    syncHalf();
    existing.hidden = true;
    fresh.hidden = false;
  }

  /* -- picking a range: the first tap marks a day, the second opens the dialog -- */

  const pickBar = document.querySelector("[data-pick-bar]");
  let picked = null;

  function unpick() {
    if (!picked) return;
    picked.classList.remove("is-picked");
    picked.removeAttribute("aria-pressed");
    picked = null;
    pickBar.hidden = true;
  }

  function pick(day) {
    unpick();
    picked = day;
    day.classList.add("is-picked");
    day.setAttribute("aria-pressed", "true");
    pickBar.querySelector("[data-pick-day]").textContent = day.dataset.label || "";
    pickBar.hidden = false;
  }

  /* The title is the day's label for one day, and the two dates joined by
     the pattern the template wrote ("%(start)s to %(end)s") for a range. */
  function openRange(first, last) {
    unpick();
    const from = first.dataset.date < last.dataset.date ? first : last;
    const to = from === first ? last : first;
    title.textContent = from === to ? (from.dataset.label || "") : rangeTitle(from, to);
    openFresh(from.dataset.date);
    end.value = to.dataset.date;
    syncHalf();
    // After the halves are set: modalController focuses the first visible
    // control, and one inside a hidden half is not one.
    controller.open();
  }

  function rangeTitle(from, to) {
    return grid.dataset.rangeTitle
      .replace("%(start)s", from.dataset.short)
      .replace("%(end)s", to.dataset.short);
  }

  grid.addEventListener("click", (event) => {
    const day = event.target.closest("button[data-date]");
    if (!day) return;
    if (day.dataset.absence) {
      unpick();
      title.textContent = day.dataset.label || "";
      openExisting(day);
      controller.open();
      return;
    }
    if (picked) openRange(picked, day);
    else pick(day);
  });

  if (pickBar) {
    pickBar.querySelector("[data-pick-one]").addEventListener("click", () => {
      if (picked) openRange(picked, picked);
    });
    pickBar.querySelector("[data-pick-cancel]").addEventListener("click", () => {
      const day = picked;
      unpick();
      if (day) day.focus();
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && picked && modal.hidden) {
      const day = picked;
      unpick();
      day.focus();
    }
  });

  /* The buttons at the top of the page open the same dialog on today. */
  document.querySelectorAll("[data-book-open]").forEach((button) => {
    button.addEventListener("click", () => {
      title.textContent = button.textContent.trim();
      openFresh(grid.dataset.today, button.dataset.bookOpen);
      controller.open();
    });
  });

  [start, end].forEach((input) => {
    input.addEventListener("change", () => {
      // The end follows the start rather than being left behind it, which the
      // server would refuse after a reload.
      if (end.value && start.value && end.value < start.value) end.value = start.value;
      syncHalf();
    });
  });
  modal.querySelectorAll("[data-book-kind]").forEach((radio) => radio.addEventListener("change", syncKind));
  modal.addEventListener("click", (event) => {
    if (event.target.closest("[data-book-cancel], [data-book-close]")) controller.close();
  });

  /* A sent form says so while the page reloads, so a second press does not
     send it twice. */
  fresh.addEventListener("submit", () => {
    const button = fresh.querySelector("[data-book-submit]");
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
  });
})();
