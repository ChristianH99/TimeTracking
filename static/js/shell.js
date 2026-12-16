/* The app shell — what base.html carries on every page: the modal machinery
 * (focus management, and the app's own confirm/alert), the unsaved-changes
 * guard, data-confirm forms, the page help pop-up, the language selector, the
 * sidebar toggle and the dismissable messages.
 *
 * A file rather than inline <script> blocks, and that is not a style
 * preference. The app ships a Content-Security-Policy with `script-src 'self'`
 * and no nonce, because a CSP has no way to allow *our* inline script without
 * also allowing injected inline script — which is the whole thing it exists to
 * stop. See config/csp.py.
 */

// Page data handed over by a template through `json_script`. Reads
// defensively: a missing element means the page did not render its data, and
// with `getElementById(...).textContent` that is a TypeError thrown *before*
// the caller's own "nothing to do here" guard can run — which turns a page that
// should quietly do nothing into one with a dead script.
window.pageData = function pageData(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  try {
    return JSON.parse(el.textContent);
  } catch (err) {
    return null;
  }
};

// The CSRF token, for pages that POST with fetch().
//
// Read from the cookie rather than from a token rendered into the page: a .js
// file cannot be handed a template variable, and settings.py keeps
// CSRF_COOKIE_HTTPONLY false for exactly this. Called at use time, not at load
// time — the cookie is rotated on login, and a page left open across one would
// otherwise hold a stale token for as long as it stayed open.
window.csrfToken = function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : "";
};

/* ---- modals -------------------------------------------------------------
 *
 * Every dialog goes through window.modalController. The version where each one
 * hides and shows its own overlay looks right and behaves wrongly:
 * `aria-modal="true"` sits on the markup while nothing moves focus into the
 * dialog, keeps it there, or gives it back afterwards. Tab walks straight
 * through to the page behind the overlay — so a keyboard user can type into a
 * form they cannot see, and the button they pressed loses its place for good.
 */
const FOCUSABLE = [
  "a[href]", "button:not([disabled])", "input:not([disabled])",
  "select:not([disabled])", "textarea:not([disabled])", "[tabindex]",
].join(",");

window.modalController = function modalController(modal, options) {
  const opts = options || {};
  let lastFocused = null;

  const focusable = () =>
    Array.from(modal.querySelectorAll(FOCUSABLE))
      .filter((el) => el.tabIndex !== -1 && el.offsetParent !== null);

  function focusIn() {
    // The first control, or the dialog itself when it holds none (help text).
    const first = focusable()[0];
    if (first) {
      first.focus();
    } else {
      const panel = modal.querySelector(".modal") || modal;
      panel.tabIndex = -1;
      panel.focus();
    }
  }

  function open() {
    if (!modal.hidden) return;
    lastFocused = document.activeElement;
    modal.hidden = false;
    document.body.classList.add("modal-open");
    focusIn();
  }

  function close() {
    if (modal.hidden) return;
    modal.hidden = true;
    // A confirmation can open over another dialog; the page behind stays
    // still until the last one has closed.
    if (!document.querySelector(".modal-overlay:not([hidden])")) {
      document.body.classList.remove("modal-open");
    }
    // Back where they were. A dialog opened from a list row is the case that
    // matters: without this, focus resets to the top of the document and the
    // row they were working on is however many tabs away.
    if (lastFocused && document.contains(lastFocused)) lastFocused.focus();
    lastFocused = null;
    if (opts.onClose) opts.onClose();
  }

  /* A close somebody asked for (Escape, the backdrop, a Cancel button), as
     opposed to one the page decided on. `beforeClose` may refuse it, by
     returning false, and ask first: the day editor does, when something typed
     would be lost. */
  function requestClose() {
    if (opts.beforeClose && opts.beforeClose() === false) return;
    close();
  }

  modal.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      requestClose();
      return;
    }
    if (event.key !== "Tab") return;
    const items = focusable();
    if (!items.length) { event.preventDefault(); return; }
    const first = items[0];
    const last = items[items.length - 1];
    // Wrap, rather than letting Tab walk out of the dialog and behind it.
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });

  if (opts.backdropCloses !== false) {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) requestClose();
    });
  }

  // A dialog the *server* rendered already open never went through open(), so
  // it would otherwise be the one kind with no focus in it at all — which is
  // the worst case: a question on screen and the keyboard somewhere behind the
  // overlay.
  if (!modal.hidden) {
    document.body.classList.add("modal-open");
    focusIn();
  }

  return { open, close, requestClose, element: modal, isOpen: () => !modal.hidden };
};

/* The app's own confirm() and alert(), in the page's styling and language.
 *
 * Both return a promise, so a caller reads the way the built-ins did:
 *
 *     if (!(await window.appConfirm({ body: "…" }))) return;
 */
(function () {
  const modal = document.querySelector("[data-app-dialog]");
  if (!modal) return;
  const title = modal.querySelector("[data-dialog-title]");
  const body = modal.querySelector("[data-dialog-body]");
  const accept = modal.querySelector("[data-dialog-accept]");
  const cancel = modal.querySelector("[data-dialog-cancel]");
  let settle = null;

  const finish = (answer) => {
    const resolve = settle;
    settle = null;
    controller.close();
    if (resolve) resolve(answer);
  };

  // Closing by Escape or the backdrop is a "no", the same as Cancel.
  const controller = window.modalController(modal, { onClose: () => {
    if (settle) { const resolve = settle; settle = null; resolve(false); }
  } });

  accept.addEventListener("click", () => finish(true));
  cancel.addEventListener("click", () => finish(false));

  function show(config) {
    title.textContent = config.title || "";
    title.hidden = !config.title;
    // Each paragraph its own <p>. The built-in dialogs took one string with
    // newlines in it, which is why every caller of those ends up writing "\n\n".
    body.textContent = "";
    String(config.body || "").split("\n").forEach((line) => {
      if (!line.trim()) return;
      const p = document.createElement("p");
      p.textContent = line;
      body.appendChild(p);
    });
    accept.textContent = config.accept || gettext("OK");
    accept.className = config.danger ? "button button--danger" : "button";
    cancel.hidden = !config.cancellable;
    return new Promise((resolve) => { settle = resolve; controller.open(); });
  }

  window.appConfirm = (config) =>
    show(Object.assign({ cancellable: true, accept: gettext("Continue") }, config));
  window.appAlert = (config) =>
    show(Object.assign({ cancellable: false, accept: gettext("OK") }, config)).then(() => undefined);
})();

/* Guard against leaving a page with unsaved changes.
 *
 * Opt in with data-unsaved-guard on the form. Pages fire an "unsaved-change"
 * event for mutations that are not a plain input/change (adding a formset row,
 * removing one).
 */
(function () {
  const form = document.querySelector("form[data-unsaved-guard]");
  const modal = document.getElementById("unsaved-modal");
  if (!form || !modal) return;

  let dirty = false;
  let bypass = false;      // set once we intend to navigate (save/discard/submit)
  let pendingUrl = null;

  // Controls inside a data-no-dirty region do not change what gets saved
  // (previews, view-only switches), so they must not count as a change.
  const markDirty = (event) => {
    const target = event && event.target;
    if (target && target.closest && target.closest("[data-no-dirty]")) return;
    dirty = true;
  };
  form.addEventListener("input", markDirty);
  form.addEventListener("change", markDirty);
  document.addEventListener("unsaved-change", markDirty);
  form.addEventListener("submit", () => { bypass = true; });

  const controller = window.modalController(modal, { onClose: () => { pendingUrl = null; } });

  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[href]");
    if (!link || bypass || !dirty) return;
    if (link.target === "_blank" || link.hasAttribute("download")) return;
    const href = link.getAttribute("href");
    if (!href || href.startsWith("#") || href.startsWith("mailto:")) return;
    const dest = new URL(link.href, window.location.href);
    if (dest.origin !== window.location.origin) return;  // only guard in-app nav
    event.preventDefault();
    pendingUrl = link.href;
    controller.open();
  });

  /* Closing the tab, and the Back button.
   *
   * The in-page dialog above can only catch a click on a link we render. A tab
   * being closed is the one case a page cannot draw its own dialog for — the
   * browser's is the only thing that can stop it, and the string is ignored by
   * every browser and has been for years.
   */
  window.addEventListener("beforeunload", (event) => {
    if (!dirty || bypass) return;
    event.preventDefault();
    event.returnValue = "";
  });

  modal.querySelector("[data-unsaved-cancel]").addEventListener("click", () => controller.close());
  modal.querySelector("[data-unsaved-discard]").addEventListener("click", () => {
    bypass = true;
    const url = pendingUrl;
    controller.close();
    if (url) window.location.href = url;
  });
  modal.querySelector("[data-unsaved-save]").addEventListener("click", () => {
    bypass = true;
    controller.close();
    // requestSubmit, not submit: form.submit() skips HTML5 constraint
    // validation *and* every submit listener, so "Save" would post a form the
    // Save button itself would have refused.
    form.requestSubmit();
  });
})();

/* Page help: the "?" in the topbar opens the help panel, [data-help-modal].
 *
 * Every page has one: it shows the page's own section when the page fills in
 * the help block, and in every case leads to the whole Help page. So the
 * button is shown everywhere (base.html) and this only opens and closes it.
 */
(function () {
  const openers = document.querySelectorAll("[data-help-open]");
  const modal = document.querySelector("[data-help-modal]");
  if (!openers.length || !modal) return;
  const controller = window.modalController(modal);
  openers.forEach((btn) => { btn.hidden = false; });
  openers.forEach((btn) => btn.addEventListener("click", controller.open));
  modal.addEventListener("click", (event) => {
    if (event.target.closest("[data-help-close]")) controller.close();
  });
})();

/* Any form carrying data-confirm asks before it submits — through the app's own
 * dialog, not the browser's. Replaces the inline onsubmit="return confirm(…)"
 * attribute, which a Content-Security-Policy has no way to allow.
 *
 * The answer arrives a turn later than window.confirm's did, so the submit is
 * always stopped and re-issued once somebody has said yes. `agreed` is what
 * stops the second pass asking again.
 */
(function () {
  // The topbar clock asks for itself (below), because it is redrawn after a
  // save on the timesheet and has two different questions to ask.
  document.querySelectorAll("form[data-confirm]:not(.topbar-clock)").forEach((form) => {
    let agreed = false;
    form.addEventListener("submit", async (event) => {
      if (agreed) return;
      event.preventDefault();
      const ok = await window.appConfirm({
        title: form.dataset.confirmTitle || "",
        body: form.dataset.confirm,
        accept: form.dataset.confirmAccept || gettext("Continue"),
        danger: form.matches("[data-confirm-danger]"),
      });
      if (!ok) return;
      agreed = true;
      form.requestSubmit();
    });
  });
})();

// Topbar language menu: open on click, arrows move between the entries, Escape
// or a click outside closes it and gives the focus back to the button.
(function () {
  const root = document.querySelector("[data-lang-switcher]");
  if (!root) return;
  const toggle = root.querySelector("[data-lang-toggle]");
  const menu = root.querySelector("[data-lang-menu]");
  if (!toggle || !menu) return;
  const items = () => Array.from(menu.querySelectorAll("[role='menuitemradio']"));

  const open = () => {
    menu.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    const current = menu.querySelector("[aria-checked='true']") || items()[0];
    if (current) current.focus();
  };
  const close = (refocus) => {
    menu.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
    if (refocus) toggle.focus();
  };

  toggle.addEventListener("click", (event) => {
    event.stopPropagation();
    if (menu.hidden) open(); else close(false);
  });
  document.addEventListener("click", (event) => {
    if (!menu.hidden && !root.contains(event.target)) close(false);
  });
  menu.addEventListener("keydown", (event) => {
    const list = items();
    const at = list.indexOf(document.activeElement);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      list[(at + step + list.length) % list.length].focus();
    } else if (event.key === "Tab") {
      close(false);
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !menu.hidden) close(true);
  });
})();

/* ---- icons ---------------------------------------------------------------
 *
 * The browser's half of the `icon` template tag (apps/timesheets/templatetags/ui.py), for
 * cells a script redraws. The same markup, from the same sprite, whose hashed
 * URL base.html puts on <body data-icons>. Decorative unless given a label.
 */
window.ttIcon = function ttIcon(name, label) {
  // The slashes are escaped because config/tests.py strips a double slash to
  // the end of the line as a comment, even inside a string.
  const ns = "http:\/\/www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("focusable", "false");
  if (label) {
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
  } else {
    svg.setAttribute("aria-hidden", "true");
  }
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", (document.body.dataset.icons || "") + "#i-" + name);
  svg.appendChild(use);
  return svg;
};

/* ---- toasts ----------------------------------------------------------------
 *
 * What a save says for itself: `window.ttToast(text)` or
 * `window.ttToast(text, {error: true})`. Fixed to the bottom of the screen so it
 * is seen wherever the edit was. A success fades after five seconds; a failure
 * stays until somebody dismisses it, because a failed save that disappeared on
 * its own is one nobody noticed. The region is role="status", so both are
 * announced.
 */
(function () {
  const region = document.querySelector("[data-toast-region]");
  window.ttToast = function ttToast(text, options) {
    const opts = options || {};
    if (!region) return;
    // One success at a time: a new save replaces the last "Saved" rather than
    // stacking a column of them. Failures are kept.
    region.querySelectorAll(".toast:not(.toast--error)").forEach((old) => old.remove());
    const toast = document.createElement("div");
    toast.className = "toast" + (opts.error ? " toast--error" : "");
    toast.appendChild(window.ttIcon(opts.error ? "circle-alert" : "circle-check"));
    const words = document.createElement("span");
    words.textContent = text;
    toast.appendChild(words);
    if (opts.error) {
      const close = document.createElement("button");
      close.type = "button";
      close.className = "toast-close";
      close.setAttribute("aria-label", gettext("Dismiss"));
      close.appendChild(window.ttIcon("x"));
      close.addEventListener("click", () => toast.remove());
      toast.appendChild(close);
    } else {
      window.setTimeout(() => toast.remove(), 5000);
    }
    region.appendChild(toast);
    return toast;
  };
})();

/* ---- the "?" -------------------------------------------------------------
 *
 * A toggletip: a button beside a label, and one or two sentences that open on
 * click, tap or Enter and close on Escape, a click outside, or a second press.
 *
 *     <span class="tip">
 *       <button type="button" class="tip-btn" data-tip="The sentence."
 *               aria-label="Explain: Target" aria-expanded="false">(the circle-help icon)</button>
 *     </span>
 *
 * The text is on the button rather than in a hidden element: there is then
 * nothing for a page to forget to hide, and a row a script has redrawn needs no
 * second element kept in step. One bubble for the page, created here, filled
 * with the text when it opens and emptied when it closes. It is role="status",
 * so a screen reader reads the sentence out the moment it appears, which a
 * hidden element being unhidden does not reliably do.
 *
 * Positioned with `position: fixed` from the button's rectangle, so it escapes
 * a scrolling table or a dialog without being clipped, and moved back inside
 * the viewport when it would cross an edge. Delegated from the document, so a
 * "?" inside a redrawn cell or a dialog opened later works with no wiring.
 * Hover is not a way to open it: a tip that opens on hover cannot be read on a
 * tablet and gets in the way of the pointer on a laptop.
 */
(function () {
  const bubble = document.createElement("div");
  bubble.className = "tip-bubble";
  bubble.setAttribute("role", "status");
  bubble.id = "tip-bubble";
  document.body.appendChild(bubble);
  let owner = null;

  function place() {
    if (!owner) return;
    const gap = 8;
    const at = owner.getBoundingClientRect();
    // Above or below the whole fact, not just the "?": the figure a tip
    // explains sits right under its label, and a bubble over it hides the
    // very number somebody opened the tip to understand.
    const span = (owner.closest(".fact") || owner).getBoundingClientRect();
    const box = bubble.getBoundingClientRect();
    const roomBelow = window.innerHeight - span.bottom;
    let top = roomBelow >= box.height + gap ? span.bottom + gap : span.top - box.height - gap;
    top = Math.max(gap, Math.min(top, window.innerHeight - box.height - gap));
    let left = at.left + at.width / 2 - box.width / 2;
    left = Math.max(gap, Math.min(left, window.innerWidth - box.width - gap));
    // CSSOM, not a style attribute: a CSP with style-src 'self' refuses
    // style="…" in markup, and does not refuse a script setting a property.
    bubble.style.top = Math.round(top) + "px";
    bubble.style.left = Math.round(left) + "px";
  }

  function close(refocus) {
    if (!owner) return;
    owner.setAttribute("aria-expanded", "false");
    owner.removeAttribute("aria-describedby");
    if (refocus) owner.focus();
    owner = null;
    bubble.textContent = "";
  }

  function open(button) {
    close(false);
    owner = button;
    button.setAttribute("aria-expanded", "true");
    bubble.textContent = button.dataset.tip || "";
    // A tip opened inside a dialog has to sit above the dialog.
    place();
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-tip]");
    if (button) {
      event.preventDefault();
      if (owner === button) close(false); else open(button);
      return;
    }
    if (owner && !bubble.contains(event.target)) close(false);
  });
  // Capture, so Escape closes the tip and not also the dialog it sits in.
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && owner) {
      event.stopPropagation();
      event.preventDefault();
      close(true);
    }
  }, true);
  window.addEventListener("resize", place);
  window.addEventListener("scroll", place, true);
})();

/* ---- the on-screen keyboard ---------------------------------------------
 *
 * On a tablet the keyboard covers the bottom of the layout viewport without
 * resizing it, so a dialog centred in it has its Save button underneath the
 * keys. `--vvh` is the height that is actually visible; the stylesheet caps a
 * dialog at it on touch screens, so its body scrolls and its buttons stay in
 * sight. The focused field is scrolled into the part that is left.
 */
(function () {
  const viewport = window.visualViewport;
  if (!viewport) return;
  const root = document.documentElement;
  function sync() {
    root.style.setProperty("--vvh", Math.round(viewport.height) + "px");
  }
  viewport.addEventListener("resize", () => {
    sync();
    const field = document.activeElement;
    if (field && field.closest && field.closest(".modal") && field.matches("input, textarea, select")) {
      field.scrollIntoView({ block: "nearest" });
    }
  });
  sync();
})();

// The sidebar toggle.
(function () {
  const shell = document.querySelector(".shell");
  const overlay = document.getElementById("shell-overlay");
  const toggle = document.getElementById("shell-hamburger");
  if (!shell || !overlay || !toggle) return;

  const isMobile = () => window.matchMedia("(max-width: 900px)").matches;
  const STORE = "timetrack.sidebar-collapsed";

  // Collapsing is a preference about the whole app, not about one page. Left
  // unstored it resets on every navigation, so somebody who wanted the width
  // has to collapse it again on each page they open. Desktop only: on a phone
  // the sidebar is off-canvas anyway and opening it is a momentary thing.
  let stored = null;
  try { stored = window.localStorage.getItem(STORE); } catch (err) { stored = null; }
  if (stored === "1") shell.classList.add("sidebar-collapsed");

  // "Expanded" is derived differently per viewport, which is also why the
  // attribute is not rendered by the template: the server cannot know which
  // one it is about to be read on.
  function syncAria() {
    const shown = isMobile()
      ? shell.classList.contains("sidebar-open")
      : !shell.classList.contains("sidebar-collapsed");
    toggle.setAttribute("aria-expanded", String(shown));
  }

  toggle.addEventListener("click", () => {
    if (isMobile()) {
      shell.classList.toggle("sidebar-open");
    } else {
      const collapsed = shell.classList.toggle("sidebar-collapsed");
      try { window.localStorage.setItem(STORE, collapsed ? "1" : "0"); } catch (err) { /* private mode */ }
    }
    syncAria();
  });
  overlay.addEventListener("click", () => {
    shell.classList.remove("sidebar-open");
    syncAria();
  });
  window.addEventListener("resize", syncAria);
  syncAria();
})();

/* Django's messages — "“Kartoffelsalat” was saved".
 *
 * As a plain <ul> a screen reader is never told anything happened: the page
 * simply has one more list on it than before. role="status" (in base.html)
 * announces politely, and each message gets a dismiss button — they otherwise
 * sit there until the next navigation, above the very form somebody is using.
 */
(function () {
  document.querySelectorAll(".messages .notice").forEach((notice) => {
    const close = document.createElement("button");
    close.type = "button";
    close.className = "notice-dismiss";
    close.setAttribute("aria-label", gettext("Dismiss"));
    close.appendChild(window.ttIcon("x"));
    close.addEventListener("click", () => notice.remove());
    notice.appendChild(close);
  });
})();

/* The topbar clock, ticking.
 *
 * Two numbers move on their own: the time of day beside Start, and how long a
 * running shift has been going. Both were rendered once and then sat there
 * being wrong until the next navigation — which on a page somebody leaves open
 * all morning is most of the morning.
 *
 * **It costs one timer and two text writes a minute.** No request, no layout
 * beyond the two spans, nothing fetched and nothing stored. That is the whole
 * budget for it; if it ever wants more than that it should go instead.
 *
 * **Ticked forward from the server's figure, not read off the browser's clock.**
 * `new Date()` is a *second* clock, and it is the wrong one for the colleague
 * whose `Employee.time_zone` is filled in — their browser may be anywhere. The
 * page is handed the employee's own wall clock as minutes since midnight and
 * this adds the real time that has passed since the page loaded, which is right
 * in every zone and across the two nights the clocks move.
 *
 * The elapsed figure is `minutes_so_far`, which apps/timesheets/models.py is
 * explicit is "a number to look at" and is never stored or summed. Watching it
 * count is exactly what it is for; nothing on the timesheet moves.
 */
(function () {
  // hh:mm, written here rather than borrowed from hours.js: that file is loaded
  // by the pages that need it and not by the shell, and pulling it onto every
  // page in the app to format two numbers is the wrong trade. (Naming its
  // global in this comment would also make config/tests.py insist every page
  // load it — the check greps the source, and rightly does not try to tell a
  // comment from code.)
  const pad = (value) => String(value).padStart(2, "0");
  let timer = null;

  function bind(form) {
    const now = form.querySelector("[data-clock-now]");
    const elapsed = form.querySelector("[data-clock-elapsed]");
    const loadedAt = Date.now();
    const startNow = now ? parseInt(now.dataset.clockNow, 10) : 0;
    const startElapsed = elapsed ? parseInt(elapsed.dataset.clockElapsed, 10) : 0;
    const passed = () => Math.floor((Date.now() - loadedAt) / 60000);

    function tick() {
      if (now) {
        // Wrapped at midnight: a page left open overnight rolls to 00:00 rather
        // than reaching 24:37.
        const minutes = (startNow + passed()) % (24 * 60);
        now.textContent = pad(Math.floor(minutes / 60)) + ":" + pad(minutes % 60);
      }
      if (elapsed) {
        const minutes = startElapsed + passed();
        elapsed.textContent = pad(Math.floor(minutes / 60)) + ":" + pad(minutes % 60);
      }
    }

    // Every fifteen seconds rather than every minute: the display only changes
    // once a minute, but a timer aligned to page load would otherwise show each
    // new minute up to sixty seconds late, which is exactly when somebody is
    // looking at it to decide whether to press Stop.
    if (timer) window.clearInterval(timer);
    timer = now || elapsed ? window.setInterval(tick, 15000) : null;

    /* Two questions, asked through the app's own dialog. Clock out with
       nothing elapsed would be a stretch of no length, which the server
       refuses: the press was a mistake, so it offers to delete the clock in
       instead. Clock in on a day already confirmed says that the confirmation
       goes. */
    let agreed = false;
    form.addEventListener("submit", async (event) => {
      if (agreed) return;
      const discard = Boolean(elapsed) && startElapsed + passed() === 0 && Boolean(form.dataset.discardBody);
      if (!discard && !form.dataset.confirm) return;
      event.preventDefault();
      const ok = await window.appConfirm(discard ? {
        title: form.dataset.discardTitle || "",
        body: form.dataset.discardBody,
        accept: form.dataset.discardAccept,
        danger: true,
      } : {
        title: form.dataset.confirmTitle || "",
        body: form.dataset.confirm,
        accept: form.dataset.confirmAccept || gettext("Continue"),
      });
      if (!ok) return;
      if (discard) {
        const flag = document.createElement("input");
        flag.type = "hidden";
        flag.name = "discard";
        flag.value = "1";
        form.appendChild(flag);
      }
      agreed = true;
      form.requestSubmit();
    });
  }

  const form = document.querySelector("form.topbar-clock");
  if (form) bind(form);

  /* A save on the timesheet answers with the clock as it now stands: the day
     editor can delete a running stretch or leave an In open, and a bar drawn
     at page load would go on ticking a shift that is gone. */
  window.ttClockReplace = (html) => {
    const old = document.querySelector("form.topbar-clock");
    if (!old || typeof html !== "string") return;
    const holder = document.createElement("div");
    holder.innerHTML = html.trim();
    const fresh = holder.querySelector("form.topbar-clock");
    if (!fresh) return;
    old.replaceWith(fresh);
    bind(fresh);
  };
})();

/* The Settings disclosure in the sidebar footer.
 *
 * Only the *memory*. The opening and closing is <details>, which works with no
 * script at all — this remembers which way it was left so it does not shut on
 * every navigation, which for a menu somebody is working through (People, then
 * Sign-in) means re-opening it at every step.
 *
 * The server's own `open` wins on load. It is set when one of the pages inside
 * the group is the current one, and a menu that hides the page you are looking
 * at reads as broken however it was left last time.
 */
(function () {
  const group = document.querySelector("[data-shell-settings]");
  if (!group) return;
  const KEY = "timetrack.settings-open";

  if (!group.open) {
    try {
      if (window.localStorage.getItem(KEY) === "1") group.open = true;
    } catch (err) {
      /* storage off; the group simply starts closed */
    }
  }

  group.addEventListener("toggle", () => {
    try {
      window.localStorage.setItem(KEY, group.open ? "1" : "0");
    } catch (err) {
      /* nothing to do; the state just does not outlive the page */
    }
  });
})();

/**
 * Copy a value to the clipboard.
 *
 * Generic, and in shell.js rather than in a page script, because it is one
 * behaviour with no page-specific knowledge and putting it here means no
 * template has to grow a <script> tag to get it — see
 * config/tests.py::test_no_page_loads_a_script_without_what_it_reaches_for.
 *
 * The value that needs this most is the OIDC redirect URI, which has to be
 * registered with the provider byte for byte: mistyping it produces a login
 * loop with no error message anywhere, and it is long enough that selecting it
 * by hand on a phone is where the mistake gets made.
 *
 * `writeText` needs a secure context, which the app is not while somebody is
 * setting it up over http://<nas>:8000. So the fallback is a real one, not a
 * courtesy: select the text so a plain Ctrl-C works.
 */
(function () {
  const buttons = document.querySelectorAll("[data-copy-target]");
  if (!buttons.length) return;

  function select(node) {
    const range = document.createRange();
    range.selectNodeContents(node);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  buttons.forEach((button) => {
    const original = button.textContent;
    button.addEventListener("click", () => {
      const source = document.getElementById(button.dataset.copyTarget);
      if (!source) return;
      const text = source.textContent.trim();

      const done = (message) => {
        button.textContent = message;
        window.setTimeout(() => { button.textContent = original; }, 2000);
      };

      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(
          () => done(gettext("Copied")),
          () => { select(source); done(gettext("Press Ctrl-C")); },
        );
        return;
      }
      select(source);
      done(gettext("Press Ctrl-C"));
    });
  });
})();
