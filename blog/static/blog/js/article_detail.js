document.querySelectorAll(".article-content pre").forEach((pre) => {
  const code = pre.querySelector("code");
  if (!code) return;

  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy-code";
  button.textContent = "Copy code";
  button.setAttribute("aria-label", "Copy code example");
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.innerText);
      button.textContent = "Copied";
    } catch (error) {
      button.textContent = "Copy unavailable";
    }
    window.setTimeout(() => { button.textContent = "Copy code"; }, 1800);
  });
  pre.appendChild(button);
});
