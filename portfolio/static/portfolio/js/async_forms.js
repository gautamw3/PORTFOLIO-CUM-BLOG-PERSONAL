(() => {
  const formSelector = "form[data-async-form]";
  const unsafeTags = new Set([
    "APPLET",
    "BASE",
    "EMBED",
    "FORM",
    "IFRAME",
    "LINK",
    "MATH",
    "META",
    "OBJECT",
    "SCRIPT",
    "STYLE",
    "SVG",
  ]);
  const uriAttributes = new Set([
    "action",
    "formaction",
    "href",
    "poster",
    "src",
    "xlink:href",
  ]);

  function showToast(message, isError) {
    if (!window.toastr) return;
    const title = isError ? "Please review your submission" : "Submission received";
    if (isError) window.toastr.error(message, title);
    else window.toastr.success(message, title);
  }

  function showFeedback(message, isError) {
    showToast(message, isError);
  }

  function clearFieldErrors(form) {
    form.querySelectorAll(".async-field-error").forEach((error) => error.remove());
    form.querySelectorAll('[aria-invalid="true"]').forEach((field) => {
      field.removeAttribute("aria-invalid");
    });
  }

  function containsExecutableMarkup(value) {
    if (!value.includes("<")) return false;
    const documentFragment = new DOMParser().parseFromString(value, "text/html");
    return Array.from(documentFragment.querySelectorAll("*")).some((element) => {
      if (unsafeTags.has(element.tagName)) return true;
      return Array.from(element.attributes).some((attribute) => {
        const name = attribute.name.toLowerCase();
        const normalizedValue = attribute.value
          .replace(/[\t\n\r\f]/g, "")
          .trim()
          .toLowerCase();
        if (name.startsWith("on") || name === "srcdoc") return true;
        if (
          uriAttributes.has(name) &&
          /^(javascript|vbscript|data):/.test(normalizedValue)
        ) {
          return true;
        }
        return (
          name === "style" &&
          /expression\s*\(|url\s*\(|@import\b/i.test(attribute.value)
        );
      });
    });
  }

  function getVisibleText(value) {
    const documentFragment = new DOMParser().parseFromString(value, "text/html");
    documentFragment.body
      .querySelectorAll(
        "address, article, blockquote, br, dd, div, dl, dt, fieldset, figcaption, figure, footer, form, h1, h2, h3, h4, h5, h6, header, hr, li, main, nav, ol, p, pre, section, table, tr, ul",
      )
      .forEach((element) => {
        element.before(documentFragment.createTextNode(" "));
        element.after(documentFragment.createTextNode(" "));
      });
    return (documentFragment.body.textContent || "").trim().replace(/\s+/g, " ");
  }

  function validateBeforeSubmission(form) {
    const invalidField = Array.from(form.elements).find(
      (field) => field.willValidate && !field.validity.valid,
    );
    if (invalidField) {
      const label = Array.from(form.querySelectorAll("label")).find(
        (candidate) => candidate.htmlFor === invalidField.id,
      );
      invalidField.setAttribute("aria-invalid", "true");
      showFeedback(
        invalidField.validationMessage ||
          `Please check the ${label?.textContent.trim() || "highlighted"} field.`,
        true,
      );
      invalidField.focus();
      return false;
    }

    for (const field of form.querySelectorAll("[data-submission-content]")) {
      const minimumLength = Number(field.dataset.minVisibleLength || 0);
      const maximumWords = Number(field.dataset.maxVisibleWords || 0);
      const unsafeMarkup = containsExecutableMarkup(field.value);
      const visibleText = getVisibleText(field.value);
      const wordCount = visibleText ? visibleText.split(" ").length : 0;
      if (
        unsafeMarkup ||
        visibleText.length < minimumLength ||
        (maximumWords > 0 && wordCount > maximumWords)
      ) {
        field.setAttribute("aria-invalid", "true");
        let validationMessage =
          `Please provide at least ${minimumLength} characters of meaningful content.`;
        if (unsafeMarkup) {
          validationMessage = "Remove scripts or executable markup before submitting.";
        } else if (maximumWords > 0 && wordCount > maximumWords) {
          validationMessage = `Keep this field within ${maximumWords} words.`;
        }
        showFeedback(validationMessage, true);
        field.focus();
        return false;
      }
    }

    return true;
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
    clearFieldErrors(form);
    if (!validateBeforeSubmission(form)) return;

    const button = form.querySelector('button[type="submit"], input[type="submit"]');
    const originalButtonContent = button
      ? (button.tagName === "INPUT" ? button.value : button.innerHTML)
      : "";
    form.dataset.submitting = "true";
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
        showFeedback(
          payload.message || "Please correct the highlighted fields and try again.",
          true,
        );
        showFieldErrors(form, payload.errors);
        resetTurnstile(form);
        return;
      }

      showFeedback(payload.message, false);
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
      showFeedback(
        "We couldn’t submit the form right now. Please try again.",
        true,
      );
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
