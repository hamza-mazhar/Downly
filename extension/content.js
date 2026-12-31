// Shows one small button on the video under the pointer. Nothing is read or sent until it is clicked.

// In a feed the address bar does not name the video, so look for the link of the post around it.
const FEEDS = [
  [/(^|\.)(x|twitter)\.com$/, /^\/\w+\/status\/\d+/],
  [/(^|\.)instagram\.com$/, /^\/(?:[\w.]+\/)?(?:p|reel)\/[\w-]+/],
  [/(^|\.)tiktok\.com$/, /^\/@[\w.-]+\/video\/\d+/],
  [/(^|\.)facebook\.com$/, /^\/(?:reel\/\d+|[\w.]+\/videos\/(?:[\w.-]+\/)?\d+)/],
  [/(^|\.)bsky\.app$/, /^\/profile\/[^/]+\/post\/\w+/],
  [/(^|\.)youtube\.com$/, /^\/(?:watch\?v=|shorts\/)[\w-]+/],
];
// Photos there are private, so the Downly server cannot open them. Google's own download command can.
const PHOTOS = location.origin === "https://photos.google.com" && window === top;
const photoOpen = () => location.pathname.includes("/photo/");

function savePhoto() {
  if (!photoOpen()) return alert("Open one photo or video first, then click Downly again.");
  document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "D", code: "KeyD", keyCode: 68, which: 68, shiftKey: true, bubbles: true, cancelable: true }));
}

function linkFor(video) {
  const post = FEEDS.find(([host]) => host.test(location.hostname))?.[1];
  // A YouTube video page lists other videos, so only its own address is right.
  const onVideoPage = /(^|\.)youtube\.com$/.test(location.hostname) && post.test(location.pathname + location.search);
  if (post && !onVideoPage) {
    for (let node = video.parentElement; node && node.querySelectorAll("video").length === 1; node = node.parentElement) {
      for (const a of node.querySelectorAll("a[href]")) {
        const path = a.origin === location.origin && (a.pathname + a.search).match(post)?.[0];
        if (path) return location.origin + path;
      }
    }
  }
  return location.href;
}

let on = false;
let current = null;
const host = document.createElement("div");
const button = document.createElement("button");
// Styles are set from code, because a page's security rules can block <style> elements.
host.style.cssText = "all: initial; position: fixed; z-index: 2147483647; display: none;";
button.style.cssText = "all: initial; box-sizing: border-box; width: 40px; height: 40px; border: 2px solid #fff; border-radius: 12px; background: #2f54eb; cursor: pointer; display: grid; place-items: center; box-shadow: 0 2px 8px rgb(0 0 0 / .4);";
button.type = "button";
button.title = "Download with Downly";
button.setAttribute("aria-label", "Download with Downly");
const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
for (const [name, value] of Object.entries({ width: 28, height: 28, viewBox: "0 0 28 28", "aria-hidden": "true" })) svg.setAttribute(name, value);
for (const [name, value] of Object.entries({ d: "M14 7v9M10 12.5l4 4 4-4M9 21h10", fill: "none", stroke: "#fff", "stroke-width": 2.4, "stroke-linecap": "round", "stroke-linejoin": "round" })) path.setAttribute(name, value);
svg.append(path);
button.append(svg);
host.attachShadow({ mode: "closed" }).append(button);

function hide() {
  current = null;
  host.style.display = "none";
}

function place(x, y) {
  if (!on) return;
  const video = [...document.querySelectorAll("video")].findLast((v) => {
    const box = v.getBoundingClientRect();
    return box.width >= 200 && box.height >= 110 && x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;
  });
  if (!video) return hide();
  current = video;
  const box = video.getBoundingClientRect();
  host.style.left = `${Math.min(box.right, document.documentElement.clientWidth) - 52}px`;
  host.style.top = `${Math.max(box.top, 0) + 12}px`;
  host.style.display = "block";
  if (!host.isConnected) document.documentElement.append(host);
}

const showOnPhotos = () => { host.style.display = on && photoOpen() ? "block" : "none"; };

if (PHOTOS) {
  // Videos there play inside a frame that hides the pointer from this page, so the button stays visible.
  Object.assign(host.style, { top: "72px", right: "24px" });
  document.documentElement.append(host);
  navigation.addEventListener("currententrychange", showOnPhotos);
  chrome.runtime.onMessage.addListener(() => savePhoto());
} else {
  let waiting = false;
  document.addEventListener("pointermove", ({ clientX, clientY }) => {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(() => { waiting = false; place(clientX, clientY); });
  }, { passive: true, capture: true });
  document.addEventListener("scroll", hide, { passive: true, capture: true });
  document.documentElement.addEventListener("pointerleave", hide);
}

// The page behind must not react to a click on the button, such as by pausing the video.
for (const type of ["pointerdown", "mousedown", "pointerup", "mouseup", "click"]) host.addEventListener(type, (event) => event.stopPropagation());
button.addEventListener("click", (event) => {
  // A page cannot press the button by itself.
  if (!event.isTrusted) return;
  if (PHOTOS) savePhoto();
  else if (current) chrome.runtime.sendMessage({ link: linkFor(current) });
});

// The switch in the popup works at once in every open tab.
function setOn(value) {
  on = value !== false;
  PHOTOS ? showOnPhotos() : hide();
}
chrome.storage.local.get("on").then((saved) => setOn(saved.on));
chrome.storage.onChanged.addListener((changes) => { if (changes.on) setOn(changes.on.newValue); });
