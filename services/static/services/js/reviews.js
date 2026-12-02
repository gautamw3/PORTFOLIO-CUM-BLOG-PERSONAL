document.addEventListener("click", (event) => {
  const toggle = event.target.closest("[data-review-toggle]");
  if (!toggle) {
    return;
  }

  const fullReview = document.getElementById(
    toggle.getAttribute("aria-controls")
  );
  const card = toggle.closest("[data-review-slide]");
  const excerpt = card?.querySelector(".reviews-copy:not(.reviews-copy--full)");
  if (!fullReview || !excerpt) {
    return;
  }

  const expanded = toggle.getAttribute("aria-expanded") === "true";
  fullReview.hidden = expanded;
  excerpt.hidden = !expanded;
  toggle.setAttribute("aria-expanded", String(!expanded));
  toggle.textContent = expanded ? "Read more" : "Read less";
});

document.querySelectorAll("[data-review-carousel]").forEach((carousel) => {
  const slides = Array.from(carousel.querySelectorAll("[data-review-slide]"));
  const interactionRegion =
    carousel.closest("[data-review-carousel-frame]") || carousel;
  const previousButton = interactionRegion.querySelector(
    "[data-review-previous]"
  );
  const nextButton = interactionRegion.querySelector("[data-review-next]");
  if (slides.length < 2) {
    previousButton?.setAttribute("hidden", "");
    nextButton?.setAttribute("hidden", "");
    return;
  }

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let activeIndex = Math.max(
    0,
    slides.findIndex((slide) => slide.classList.contains("is-active"))
  );
  let pointerInside = false;
  let focusInside = false;
  let rotationTimer;

  const showSlide = (index) => {
    const previousSlide = slides[activeIndex];
    activeIndex = (index + slides.length) % slides.length;
    const nextSlide = slides[activeIndex];

    if (previousSlide !== nextSlide) {
      previousSlide.classList.add("is-leaving");
      window.setTimeout(() => previousSlide.classList.remove("is-leaving"), 650);
    }

    slides.forEach((slide, slideIndex) => {
      const isActive = slideIndex === activeIndex;
      slide.classList.toggle("is-active", isActive);
      slide.setAttribute("aria-hidden", String(!isActive));
      slide.toggleAttribute("inert", !isActive);
    });
  };

  const startRotation = () => {
    window.clearInterval(rotationTimer);
    if (
      !reducedMotion &&
      !pointerInside &&
      !focusInside &&
      document.visibilityState === "visible"
    ) {
      rotationTimer = window.setInterval(() => showSlide(activeIndex + 1), 5000);
    }
  };

  previousButton?.addEventListener("click", () => {
    showSlide(activeIndex - 1);
    startRotation();
  });
  nextButton?.addEventListener("click", () => {
    showSlide(activeIndex + 1);
    startRotation();
  });

  interactionRegion.addEventListener("pointerenter", () => {
    pointerInside = true;
    startRotation();
  });
  interactionRegion.addEventListener("pointerleave", () => {
    pointerInside = false;
    startRotation();
  });
  interactionRegion.addEventListener("focusin", () => {
    focusInside = true;
    startRotation();
  });
  interactionRegion.addEventListener("focusout", (event) => {
    if (!interactionRegion.contains(event.relatedTarget)) {
      focusInside = false;
    }
    startRotation();
  });
  document.addEventListener("visibilitychange", startRotation);

  showSlide(activeIndex);
  startRotation();
});

document.addEventListener("DOMContentLoaded", () => {
  const modal = document.getElementById("reviewSubmissionModal");
  if (!modal) {
    return;
  }

  const modalControl = window.jQuery(modal);
  let promptHandled = modal.dataset.openInitially === "true";
  const hasEditableReview = modal.dataset.hasEditableReview === "true";
  const openModal = () => {
    promptHandled = true;
    modalControl.modal("show");
  };

  document.querySelectorAll("[data-open-review-modal]").forEach((button) => {
    button.addEventListener("click", openModal);
  });

  if (promptHandled) {
    openModal();
  } else if (!hasEditableReview) {
    window.setTimeout(() => {
      if (!promptHandled) {
        openModal();
      }
    }, 30000);
  }
});
