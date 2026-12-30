// Runs before the page is drawn, so the saved theme never flashes.
(() => {
  let theme;
  try { theme = localStorage.getItem("theme"); } catch {}
  document.documentElement.dataset.theme = theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
})();
