/* The people filter, shared by Who is off, Employees and Month end.
 *
 * A tick box per person, hiding and showing the rows that carry
 * `data-person-row="<pk>"`. Nothing here posts, saves or remembers anything:
 * the page always arrives with everybody showing, and the ticks are how a
 * manager says which people they are looking at for the next half minute. A
 * filter that persisted would be a setting, and a setting that hid a
 * colleague's holiday from the coverage grid without saying so is the one
 * failure the absence calendar cannot afford.
 *
 * With no script the boxes do nothing and every row is on show, which is the
 * right way round: the filter is an aid to reading the page, not its job.
 *
 * **The page is told, and may hide more.** A row the filter has taken out
 * carries `data-filtered-out` as well as `hidden`, and every change fires
 * `peoplefilterchange` on the document. A page with reasons of its own to hide
 * a row (the Employees search) recomputes from both; one that must not act on
 * a hidden row (Month end, whose hidden ticks would still be posted) unticks
 * it; one with totals (Who is off) recounts them.
 *
 * **This file writes no text.** While somebody is hidden it writes two
 * figures, "3/11", beside the filter's name, so a filtered page never looks
 * like the whole team; a figure is not a sentence and needs no catalogue.
 * Same rule as monthpicker.js.
 */
(function () {
  const filter = document.querySelector("[data-people-filter]");
  if (!filter) return;

  const everybody = filter.querySelector("[data-filter-all]");
  const ticks = Array.from(filter.querySelectorAll("[data-filter-person]"));
  /* A tick per division, each governing the people whose own tick carries its
     key, the same relationship "everybody" has with all of them. */
  const groups = Array.from(filter.querySelectorAll("[data-filter-division]"));
  const membersOf = (group) => ticks.filter(
    (tick) => tick.dataset.division === group.dataset.filterDivision
  );
  const shownCount = filter.querySelector("[data-filter-count]");

  /* The filter is a disclosure in the toolbar. It closes on Escape and on a
     press outside it, as every other pop-up on the page does, and Escape gives
     the focus back to its button. */
  document.addEventListener("click", (event) => {
    if (filter.open && !filter.contains(event.target)) filter.open = false;
  });
  filter.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && filter.open) {
      filter.open = false;
      filter.querySelector("summary").focus();
    }
  });

  /* The row is hidden with the `hidden` property rather than a class: it is
     the one that also takes the row out of the accessibility tree, so a screen
     reader does not announce eleven rows on a page showing two. */
  function draw() {
    ticks.forEach((tick) => {
      const rows = document.querySelectorAll(
        '[data-person-row="' + tick.dataset.filterPerson + '"]'
      );
      rows.forEach((row) => {
        row.hidden = !tick.checked;
        row.toggleAttribute("data-filtered-out", !tick.checked);
      });
    });
    /* The "everybody" box reports rather than commands, whenever it is not the
       box that was pressed; `indeterminate` is its honest third state. */
    const on = ticks.filter((tick) => tick.checked).length;
    everybody.checked = on === ticks.length;
    everybody.indeterminate = on > 0 && on < ticks.length;
    /* How many of how many are showing, beside the filter's name, only while
       somebody is hidden: two figures, not a sentence. */
    if (shownCount) {
      shownCount.hidden = on === ticks.length;
      shownCount.textContent = on + "/" + ticks.length;
    }
    /* Each division box reports the same way. */
    groups.forEach((group) => {
      const members = membersOf(group);
      const shown = members.filter((tick) => tick.checked).length;
      group.checked = members.length > 0 && shown === members.length;
      group.indeterminate = shown > 0 && shown < members.length;
    });
    document.dispatchEvent(new CustomEvent("peoplefilterchange"));
  }

  everybody.addEventListener("change", () => {
    ticks.forEach((tick) => { tick.checked = everybody.checked; });
    draw();
  });
  ticks.forEach((tick) => tick.addEventListener("change", draw));
  groups.forEach((group) => group.addEventListener("change", () => {
    membersOf(group).forEach((tick) => { tick.checked = group.checked; });
    draw();
  }));

  draw();
})();
