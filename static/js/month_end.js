/* The month-end page: one tick for everybody, and a confirmation that says to
 * whom.
 *
 * The whole page is "everybody, this month", and making somebody tick eleven
 * boxes to say so is a page that has missed its own point.
 *
 * **The confirmation is this file's own, not `data-confirm`.** It has to say
 * how many people the press reaches and who is left out, and it has to submit
 * with the button that was pressed: Unlock carries `unlock=1`, and a
 * `requestSubmit()` without the button would post a lock instead.
 *
 * Somebody with time off still waiting in the month cannot be locked
 * (`lock_month` refuses the whole press if one of them is ticked). Rather than
 * posting a press the server will refuse, the confirmation names them and they
 * are unticked before the form goes. Unlocking has no such condition.
 *
 * Every sentence is a whole translated sentence with its numbers filled in;
 * nothing is glued together from fragments.
 */
(function () {
  const form = document.querySelector("[data-lock-form]");
  if (!form) return;
  const all = form.querySelector("[data-tick-all]");
  const ticks = Array.from(form.querySelectorAll("[data-tick]"));
  const month = form.dataset.monthLabel || "";

  /* The people filter (people_filter.js) can hide rows. A hidden tick would
     still be posted, so somebody hidden is unticked, and the header box speaks
     only for the people on show: "everybody" on a filtered list must not lock
     the people the manager filtered away. */
  const showing = () => ticks.filter((tick) => !tick.closest("tr").hidden);

  function report() {
    if (!all) return;
    const shown = showing();
    const chosen = shown.filter((one) => one.checked).length;
    all.checked = shown.length > 0 && chosen === shown.length;
    all.indeterminate = chosen > 0 && chosen < shown.length;
  }
  document.addEventListener("peoplefilterchange", () => {
    ticks.forEach((tick) => {
      if (tick.closest("tr").hidden) tick.checked = false;
    });
    report();
  });
  if (all) {
    all.addEventListener("change", () => {
      showing().forEach((tick) => { tick.checked = all.checked; });
    });
    /* Unticking one person must not leave the header box claiming everybody
       is chosen: `indeterminate` is the honest third state. */
    ticks.forEach((tick) => tick.addEventListener("change", report));
  }

  let agreed = false;
  form.addEventListener("submit", async (event) => {
    if (agreed) return;
    event.preventDefault();
    const button = event.submitter;
    const unlocking = Boolean(button && button.name === "unlock");
    const chosen = ticks.filter((one) => one.checked);

    if (!chosen.length) {
      await window.appAlert({
        title: gettext("Nobody is ticked"),
        body: gettext("Tick the people whose month you want to change, or tick the box at the top for everybody."),
      });
      return;
    }

    let config;
    let blocked = [];
    if (unlocking) {
      config = {
        title: interpolate(ngettext("Unlock %(month)s for %(count)s person?", "Unlock %(month)s for %(count)s people?", chosen.length), { month: month, count: chosen.length }, true),
        body: gettext("Their days in this month can be changed again, by them and by you. You can lock the month again at any time."),
        accept: gettext("Unlock month"),
      };
    } else {
      blocked = chosen.filter((one) => one.hasAttribute("data-blocked"));
      const ready = chosen.length - blocked.length;
      const names = blocked.map((one) => one.dataset.name).join(", ");
      if (!ready) {
        await window.appAlert({
          title: gettext("Nobody can be locked yet"),
          body: interpolate(gettext("Time off in this month is still waiting for a decision: %(names)s. Decide it first."), { names: names }, true),
        });
        return;
      }
      const lines = [gettext("Nobody can change their times, absences, corrections or notes in this month afterwards. You can unlock the month or single days again later.")];
      if (blocked.length) {
        lines.push(interpolate(gettext("Not locked, because time off in this month is still waiting for a decision: %(names)s."), { names: names }, true));
      }
      config = {
        title: interpolate(ngettext("Lock %(month)s for %(count)s person?", "Lock %(month)s for %(count)s people?", ready), { month: month, count: ready }, true),
        body: lines.join("\n"),
        accept: gettext("Lock month"),
      };
    }

    if (!(await window.appConfirm(config))) return;
    blocked.forEach((one) => { one.checked = false; });
    agreed = true;
    if (button) form.requestSubmit(button);
    else form.requestSubmit();
  });
})();
