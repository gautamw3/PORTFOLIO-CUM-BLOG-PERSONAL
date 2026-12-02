document.querySelectorAll(".profile-home-progress-bar[aria-valuenow]").forEach((progressBar) => {
  const value = Number.parseFloat(progressBar.getAttribute("aria-valuenow"));
  if (Number.isFinite(value)) {
    progressBar.style.width = `${Math.max(0, Math.min(100, value))}%`;
  }
});
