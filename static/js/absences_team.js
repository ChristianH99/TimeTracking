/* The absence calendar's footer, following the people filter.
 *
 * The filter itself is people_filter.js, shared with Employees and Month end;
 * this file only keeps the count of who is away under each day in step with
 * the rows it leaves showing. Writing a number is not writing text, so this
 * stays out of the JavaScript catalogue.
 */
(function () {
  const table = document.querySelector("[data-coverage]");
  if (!table) return;
  const counts = Array.from(table.querySelectorAll("[data-count]"));

  /* The server renders the whole team's figure, which is the right answer for
   * the page as it arrives. The moment somebody unticks two colleagues the
   * question changes ("how thin is Thursday *among these people*") and a
   * footer still counting the hidden rows would be a total sitting under a grid
   * that disagrees with it, which is worse than no total at all.
   *
   * A zero is drawn as nothing, the same as the server draws it: a strip of
   * noughts across thirty-one columns is thirty-one figures saying nothing. */
  function recount() {
    const showing = Array.from(table.querySelectorAll("[data-person-row]"))
      .filter((row) => !row.hidden)
      .map((row) => Array.from(row.querySelectorAll(".coverage-cell")));

    counts.forEach((cell, index) => {
      const away = showing.filter(
        (cells) => cells[index] && cells[index].classList.contains("is-away")
      ).length;
      cell.textContent = away ? String(away) : "";
      cell.classList.toggle("has-some", away > 0);
    });
  }

  document.addEventListener("peoplefilterchange", recount);
  recount();
})();
