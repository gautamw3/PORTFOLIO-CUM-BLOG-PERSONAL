(() => {
  const formSelector = "form[data-async-form]";

  function showFeedback(form, message, isError) {
    const feedback = form.querySelector("[data-async-feedback]");
    if (!feedback) return;
    feedback.textContent = message;
    feedback.hidden = false;
    feedback.classList.add("async-form-feedback");
    feedback.classList.toggle("is-error", isError);
    feedback.setAttribute("role", isError ? "alert" : "status");
  }

  function clearFieldErrors(form) {
    form.querySelectorAll(".async-field-error").forEach((error) => error.remove());
    form.querySelectorAll('[aria-invalid="true"]').forEach((field) => {
      field.removeAttribute("aria-invalid");
    });
  }

  function showFieldErrors(form, errors) {
    Object.entries(errors || {}).forEach(([name, messages]) => {
      const field = Array.from(form.elements).find((element) => element.name === name);
      if (!field) return;
      field.setAttribute("aria-invalid", "true");
      const wrapper = field.closest(".field, .form-group, .mb-3, [class*='col-']");
      if (!wrapper) return;
      const error = document.createElement("p");
      error.className = "async-field-error";
      error.textContent = messages.map((item) => item.message).join(" ");
      wrapper.appendChild(error);
    });
  }

  function resetTurnstile(form) {
    if (window.turnstile && form.querySelector(".cf-turnstile")) {
      window.turnstile.reset();
    }
  }

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.matches(formSelector)) return;
    event.preventDefault();
    if (form.dataset.submitting === "true") return;

    const button = form.querySelector('button[type="submit"], input[type="submit"]');
    const originalButtonContent = button
      ? (button.tagName === "INPUT" ? button.value : button.innerHTML)
      : "";
    form.dataset.submitting = "true";
    clearFieldErrors(form);
    if (button) {
      button.disabled = true;
      if (button.tagName === "INPUT") button.value = "Submitting...";
      else button.textContent = "Submitting...";
    }

    try {
      const response = await fetch(form.action, {
        method: form.method || "POST",
        body: new FormData(form),
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
          "X-Requested-With": "XMLHttpRequest",
        },
      });
      const payload = await response.json();
      if (!response.ok || !payload.success) {
        showFeedback(form, payload.message || "Please correct the highlighted fields and try again.", true);
        showFieldErrors(form, payload.errors);
        resetTurnstile(form);
        return;
      }

      showFeedback(form, payload.message, false);
      resetTurnstile(form);
      if (form.classList.contains("comment-form")) {
        form.reset();
      } else if (button) {
        form.dataset.completed = "true";
        if (button.tagName === "INPUT") button.value = "Message received";
        else button.textContent = "Message received";
        const allowAnotherSubmission = () => {
          if (form.dataset.completed !== "true") return;
          delete form.dataset.completed;
          button.disabled = false;
          if (button.tagName === "INPUT") button.value = originalButtonContent;
          else button.innerHTML = originalButtonContent;
        };
        form.addEventListener("input", allowAnotherSubmission, { once: true });
        form.addEventListener("change", allowAnotherSubmission, { once: true });
        return;
      }
    } catch (error) {
      showFeedback(form, "We couldn’t submit the form right now. Please try again.", true);
      resetTurnstile(form);
    } finally {
      delete form.dataset.submitting;
      if (button && form.dataset.completed !== "true") {
        button.disabled = false;
        if (button.tagName === "INPUT") button.value = originalButtonContent;
        else button.innerHTML = originalButtonContent;
      }
    }
  });
})();
