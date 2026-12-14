/* One person's case on the requests page: every decision goes through a dialog
 * that says what will happen and to whom before it is posted.
 *
 * Each request carries its own texts, rendered by the server, for both answers
 * (`data-decision-text="yes"` and `"no"`): the title, the facts, what will
 * happen and the button's name. This file copies the chosen one into the
 * dialog and points the dialog's form at the request. It writes no sentence of
 * its own.
 *
 * "No" needs a reply (declining a request, refusing a cancellation), and the
 * dialog will not post without one; `DecisionForm` refuses it as well, so the
 * rule holds without this file too. With no script, each row's own form posts
 * directly.
 */
(function () {
  const overlay = document.querySelector("[data-decide-dialog]");
  if (!overlay || !window.modalController) return;

  const form = overlay.querySelector("[data-decide-dialog-form]");
  const title = overlay.querySelector("[data-decide-title]");
  const body = overlay.querySelector("[data-decide-body]");
  const approve = overlay.querySelector("[data-decide-approve]");
  const reply = overlay.querySelector("[data-decide-reply]");
  const error = overlay.querySelector("[data-decide-error]");
  const accept = overlay.querySelector("[data-decide-accept]");
  const required = overlay.querySelector("[data-reply-required]");
  const optional = overlay.querySelector("[data-reply-optional]");
  const missing = overlay.querySelector("[data-reply-missing]");
  let needsReply = false;
  let sending = false;

  const controller = window.modalController(overlay, {
    backdropCloses: false,
    beforeClose: () => !sending,
  });
  overlay.querySelectorAll("[data-decide-close]").forEach((button) => {
    button.addEventListener("click", () => controller.requestClose());
  });

  function clearError() {
    error.textContent = "";
    reply.removeAttribute("aria-invalid");
  }

  function open(rowForm, answer) {
    const texts = rowForm.parentElement.querySelector('[data-decision-text="' + answer + '"]');
    if (!texts) return false;
    needsReply = texts.hasAttribute("data-needs-reply");
    form.action = rowForm.action;
    approve.value = answer === "yes" ? "1" : "";
    title.textContent = texts.dataset.title || "";
    accept.textContent = texts.dataset.accept || "";
    /* The "no" answers decline or refuse something somebody asked for, so the
       button wears the danger colour; "yes" is the page's primary action. */
    accept.className = answer === "yes" ? "button" : "button button--danger";
    body.textContent = "";
    Array.from(texts.children).forEach((child) => body.appendChild(child.cloneNode(true)));
    required.hidden = !needsReply;
    optional.hidden = needsReply;
    reply.required = needsReply;
    reply.value = "";
    clearError();
    controller.open();
    reply.focus();
    return true;
  }

  document.querySelectorAll("form[data-decide]").forEach((rowForm) => {
    rowForm.addEventListener("submit", (event) => {
      const answer = event.submitter && event.submitter.dataset.decision;
      if (!answer) return;
      if (open(rowForm, answer)) event.preventDefault();
    });
  });

  reply.addEventListener("input", clearError);

  form.addEventListener("submit", (event) => {
    if (needsReply && !reply.value.trim()) {
      event.preventDefault();
      error.textContent = missing.textContent;
      reply.setAttribute("aria-invalid", "true");
      reply.focus();
      return;
    }
    sending = true;
    accept.disabled = true;
    accept.setAttribute("aria-busy", "true");
    accept.classList.add("is-busy");
  });
})();
