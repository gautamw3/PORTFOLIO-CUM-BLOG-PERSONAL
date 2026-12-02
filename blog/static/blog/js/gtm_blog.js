(() => {
  const content = document.querySelector("#blog-filter-content");
  const status = document.querySelector("#blog-filter-status");
  if (!content || !status) return;

  let activeController = null;

  async function loadListing(url, { pushHistory = false } = {}) {
    const requestUrl = new URL(url, window.location.href);
    if (requestUrl.origin !== window.location.origin) return;

    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const restoreCategoryFocus =
      content.contains(document.activeElement) &&
      document.activeElement.matches(".category-pill");

    content.setAttribute("aria-busy", "true");
    status.textContent = "Loading articles…";

    try {
      const response = await fetch(requestUrl.href, {
        headers: {
          Accept: "application/json",
          "X-Requested-With": "XMLHttpRequest",
        },
        signal: controller.signal,
      });
      if (!response.ok) {
        throw new Error(`The article request failed with status ${response.status}.`);
      }

      const data = await response.json();
      if (
        typeof data.html !== "string" ||
        typeof data.page_title !== "string" ||
        !Number.isInteger(data.article_count) ||
        typeof data.category_name !== "string"
      ) {
        throw new Error("The article response was incomplete.");
      }

      content.innerHTML = data.html;
      document.title = `gautamtalkstech - ${data.page_title}`;
      if (pushHistory) {
        window.history.pushState(
          {},
          "",
          `${requestUrl.pathname}${requestUrl.search}${requestUrl.hash}`,
        );
      }

      const articleLabel = data.article_count === 1 ? "article" : "articles";
      const categoryLabel = data.category_name
        ? ` in ${data.category_name}`
        : "";
      status.textContent = `${data.article_count} ${articleLabel} loaded${categoryLabel}.`;

      if (restoreCategoryFocus) {
        content
          .querySelector('.category-pill[aria-current="page"]')
          ?.focus({ preventScroll: true });
      }
    } catch (error) {
      if (error.name === "AbortError") return;
      console.error("Unable to update the blog category.", error);
      status.textContent =
        "Articles could not be loaded. Your current list is unchanged; please try again.";
    } finally {
      if (activeController === controller) {
        content.removeAttribute("aria-busy");
        activeController = null;
      }
    }
  }

  content.addEventListener("click", (event) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }

    const target = event.target;
    const link =
      target instanceof Element ? target.closest("a.category-pill") : null;
    if (!link || link.target === "_blank" || link.hasAttribute("download")) {
      return;
    }

    const requestUrl = new URL(link.href, window.location.href);
    if (requestUrl.origin !== window.location.origin) return;

    event.preventDefault();
    if (link.getAttribute("aria-current") === "page") return;
    loadListing(requestUrl, { pushHistory: true });
  });

  window.addEventListener("popstate", () => {
    loadListing(window.location.href);
  });
})();
