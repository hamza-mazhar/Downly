const toggle = document.getElementById("on");
const page = document.getElementById("page");

function show(on) {
  toggle.checked = on;
  page.disabled = !on;
  document.getElementById("state").textContent = on ? "On. The icon shows on videos." : "Off. No icon on any website.";
}

chrome.storage.local.get("on").then((saved) => show(saved.on !== false));
toggle.addEventListener("change", () => {
  chrome.storage.local.set({ on: toggle.checked });
  show(toggle.checked);
});
page.addEventListener("click", async () => {
  const [{ id, url, index }] = await chrome.tabs.query({ active: true, currentWindow: true });
  await chrome.runtime.sendMessage({ tab: { id, url, index } });
  close();
});
