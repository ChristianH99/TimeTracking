/* The employee list: find one name among many, and keep the people who have
 * left out of the way.
 *
 * Both are conveniences on top of a list that is complete without them, so the
 * bar is rendered hidden and shown here. The people filter beside the buttons
 * is people_filter.js; a row it took out carries `data-filtered-out`, and the
 * search here only ever hides more. Nothing is saved and no sentence is
 * written: the "nobody matches" line is in the page and only shown or hidden.
 */
(function () {
  const bar = document.querySelector("[data-list-filter]");
  const table = document.querySelector("[data-people-table]");
  if (!bar || !table) return;

  const search = bar.querySelector("[data-people-search]");
  const showLeft = bar.querySelector("[data-people-left]");
  const nothing = document.querySelector("[data-people-nomatch]");
  const rows = Array.from(table.querySelectorAll("[data-people-row]"));
  const groups = Array.from(table.querySelectorAll("[data-people-group]"));

  bar.hidden = false;

  function apply() {
    const needle = search.value.trim().toLowerCase();
    const leftShown = showLeft ? showLeft.checked : true;
    let visible = 0;

    rows.forEach((row) => {
      const matches = !needle || row.dataset.name.indexOf(needle) !== -1;
      // A person who left is shown when asked for, or when the search names
      // them: typing a name and getting nothing because they left is the
      // version that makes somebody think they were never added.
      // The people filter (people_filter.js) has the last word: somebody
      // unticked there stays out of the list whatever the search says.
      const show = matches && (leftShown || !row.hasAttribute("data-left") || !!needle)
        && !row.hasAttribute("data-filtered-out");
      row.hidden = !show;
      if (show) visible += 1;
    });

    // A division heading is shown only while a person under it is.
    groups.forEach((group) => {
      let next = group.nextElementSibling;
      let any = false;
      while (next && !next.hasAttribute("data-people-group")) {
        if (!next.hidden) any = true;
        next = next.nextElementSibling;
      }
      group.hidden = !any;
    });

    if (nothing) nothing.hidden = visible !== 0;
  }

  search.addEventListener("input", apply);
  document.addEventListener("peoplefilterchange", apply);
  if (showLeft) showLeft.addEventListener("change", apply);
  apply();
})();
