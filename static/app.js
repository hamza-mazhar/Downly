const $ = (selector, root = document) => root.querySelector(selector);

/** Build an element. Text always goes in as text, so page titles can never inject HTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((child) => child != null && child !== false));
  return node;
}

function icon(name, size = 20) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  for (const [k, v] of Object.entries({ class: "icon", "aria-hidden": "true", width: size, height: size, viewBox: "0 0 24 24" })) svg.setAttribute(k, v);
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", `/static/icons.svg#${name}`);
  svg.append(use);
  return svg;
}

const mb = (bytes) => !bytes ? "" : bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : bytes >= 1e6 ? `${Math.round(bytes / 1e6)} MB` : `${Math.max(1, Math.round(bytes / 1e3))} KB`;
const clock = (s) => {
  s = Math.floor(s);
  const two = (n) => String(n).padStart(2, "0");
  return s >= 3600 ? `${Math.floor(s / 3600)}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}` : `${Math.floor(s / 60)}:${two(s % 60)}`;
};
function readClock(text) {
  if (!/^\d+(:[0-5]?\d){0,2}$/.test(text.trim())) return null;
  return text.trim().split(":").reduce((total, part) => total * 60 + Number(part), 0);
}

async function api(path, body) {
  let response;
  try {
    response = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  } catch {
    throw new Error("We could not reach the server. Check your connection and try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.detail || "Something went wrong. Please try again."), { status: response.status });
  return data;
}

// --- header ---------------------------------------------------------------------------------

$(".theme-button").addEventListener("click", () => {
  const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem("theme", theme); } catch {}
});
$(".menu-button").addEventListener("click", (event) => {
  const open = $("#menu").classList.toggle("open");
  event.currentTarget.setAttribute("aria-expanded", open);
});

// --- feedback --------------------------------------------------------------------------------

$("#feedback")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const { email, message, website } = event.currentTarget.elements;
  const button = $("button", event.currentTarget);
  const status = $("#fb-status");
  for (const field of [email, message]) field.removeAttribute("aria-invalid");
  button.disabled = true;
  status.className = "";
  status.textContent = "Sending";
  try {
    await api("/api/feedback", { email: email.value, message: message.value, website: website.value });
    status.textContent = "Thank you. Your message was sent.";
    message.value = "";
  } catch (error) {
    status.className = "error";
    status.textContent = error.message;
    if (error.status === 400) {
      const field = error.message.includes("email") ? email : message;
      field.setAttribute("aria-invalid", "true");
      field.focus();
    }
  } finally {
    button.disabled = false;
  }
});

// --- find files -----------------------------------------------------------------------------

const form = $("#finder");
const box = $("#result");
const problem = $("#find-error");
let search = 0;
let startNow = false;

form?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = form.elements.url;
  const button = $("button", form);
  problem.hidden = true;
  if (!input.value.trim()) return fail("Paste a link first.");
  const mine = ++search;
  const download = startNow;
  startNow = false;
  button.disabled = true;
  button.textContent = "Searching";
  if ($("#demo")) $("#demo").hidden = true;
  box.hidden = false;
  box.replaceChildren(el("div", { class: "notice", "aria-busy": "true" }, el("span", { class: "spinner" }), "Looking for files. This can take up to a minute."));
  try {
    const found = await api("/api/probe", { url: input.value });
    if (mine === search) {
      show(found);
      // With several photos the visitor still has to choose.
      if (download && (found.video || found.images.length === 1)) $(".tab-body:not([hidden]) .download .primary, .images .download .primary", box).click();
    }
  } catch (error) {
    box.hidden = true;
    fail(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Find files";
  }

  function fail(message) {
    problem.textContent = message;
    problem.hidden = false;
    input.setAttribute("aria-invalid", "true");
    input.focus();
  }
});
form?.elements.url.addEventListener("input", (event) => {
  problem.hidden = true;
  event.target.removeAttribute("aria-invalid");
});

function show(found) {
  const parts = [];
  if (found.note) parts.push(el("p", { class: "error" }, `The video could not be loaded. ${found.note} These photos are from the page.`));
  if (found.video) parts.push(videoPanel(found.url, found.video));
  if (found.images.length) parts.push(imagePanel(found.url, found.images));
  if (form.dataset.tab === "images") parts.reverse();
  box.replaceChildren(...parts);
  box.focus({ preventScroll: true });
  box.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

// --- video ----------------------------------------------------------------------------------

function options(name, legend, items, chosen = 0) {
  return el("fieldset", {}, el("legend", {}, legend), el("div", { class: "options" }, items.map((item, i) =>
    el("label", { class: "option" },
      el("input", { type: "radio", name, value: item.value, checked: i === chosen }),
      el("span", {}, el("b", {}, item.label), item.tag && el("i", {}, item.tag), item.detail && el("small", {}, item.detail)),
      el("span", { class: "size" }, item.size || "")))));
}
const picked = (root, name) => $(`input[name="${name}"]:checked`, root)?.value;

/** The best quality that this server accepts is selected first. */
function qualityOptions(name, video, sizes = true) {
  return options(name, "Quality", video.qualities.map((q, i) => ({
    value: q.id, label: q.label, tag: i === 0 && video.qualities.length > 1 && "Best",
    detail: q.width ? `${q.width} × ${q.height}` : null, size: q.bytes && sizes ? `about ${mb(q.bytes)}` : "",
  })), Math.max(0, video.qualities.findIndex((q) => !q.bytes || q.bytes <= form.dataset.maxMb * 1024 * 1024)));
}

function videoPanel(url, video) {
  const tabs = [
    ["video", "film", "Video", () => [qualityOptions("quality", video),
      video.qualities[0].height > 1080 && el("p", { class: "hint" }, "If a file above 1080p does not open, use VLC or choose 1080p.")],
      (root) => ({ kind: "video", quality: Number(picked(root, "quality")) }), "Download video"],
    video.has_audio && ["audio", "note", "Audio", () => [options("rate", "MP3 quality", [
      { value: 320, label: "320 kbps", tag: "Best", size: video.duration ? `about ${mb(video.duration * 40000)}` : "" },
      { value: 128, label: "128 kbps", detail: "Smaller file, good for speech", size: video.duration ? `about ${mb(video.duration * 16000)}` : "" }])],
      (root) => ({ kind: "audio", quality: Number(picked(root, "rate")) }), "Download MP3"],
    video.cover && ["cover", "cover", "Cover", () => [options("cover", "Cover image", [
      { value: 0, label: `${video.cover.width} × ${video.cover.height}`, detail: video.cover.format, size: mb(video.cover.bytes) }])],
      () => ({ kind: "images", images: [video.cover.url] }), "Download cover"],
    video.captions.length && ["captions", "text", "Captions", () => [
      el("label", { class: "field" }, "Language", el("select", { name: "language" }, video.captions.map((c) => el("option", { value: c.id }, c.auto ? `${c.label} (automatic)` : c.label)))),
      options("format", "File type", [{ value: "srt", label: "SRT", detail: "For players and editors" }, { value: "vtt", label: "VTT", detail: "For web pages" }, { value: "txt", label: "TXT", detail: "Words only, no times" }])],
      (root) => ({ kind: "captions", language: $("select", root).value, format: picked(root, "format") }), "Download captions"],
    video.duration && ["trim", "cut", "Trim", () => [
      el("div", { class: "times" },
        el("label", { class: "field" }, "Start", el("input", { name: "start", value: "0:00", inputmode: "text", autocomplete: "off" })),
        el("label", { class: "field" }, "End", el("input", { name: "end", value: clock(video.duration), inputmode: "text", autocomplete: "off" }))),
      el("p", { class: "hint" }, "Write times like 1:30. The clip may start a few seconds early."),
      qualityOptions("trim-quality", video, false)],
      (root) => {
        const start = readClock($('[name="start"]', root).value), end = readClock($('[name="end"]', root).value);
        if (start == null || end == null) throw new Error("Write the times like 1:30.");
        if (end <= start) throw new Error("The end time must be after the start time.");
        if (start >= video.duration) throw new Error(`The video is only ${clock(video.duration)} long.`);
        return { kind: "video", quality: Number(picked(root, "trim-quality")), start, end: Math.min(end, Math.ceil(video.duration)) };
      }, "Download clip"],
  ].filter(Boolean);

  // Bodies are kept, not rebuilt, so switching tabs never stops a running download.
  const bodies = tabs.map(([id, , , content, request, action]) => {
    const fields = el("div", { class: "fields" }, content());
    return el("div", { role: "tabpanel", id: `panel-${id}`, "aria-labelledby": `tab-${id}`, class: "tab-body", hidden: true },
      fields, downloader(url, () => request(fields), () => action));
  });
  const buttons = tabs.map(([id, iconName, label], i) => el("button", {
    type: "button", role: "tab", class: "tab", id: `tab-${id}`, "aria-controls": `panel-${id}`,
    onclick: () => select(i),
    onkeydown: (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (step) { const next = (i + step + tabs.length) % tabs.length; select(next); buttons[next].focus(); }
    },
  }, icon(iconName, 19), label));

  function select(index) {
    buttons.forEach((b, i) => { b.setAttribute("aria-selected", i === index); b.tabIndex = i === index ? 0 : -1; });
    bodies.forEach((body, i) => { body.hidden = i !== index; });
  }
  select(Math.max(0, tabs.findIndex(([id]) => id === form.dataset.tab)));

  return el("div", { class: "panel" },
    el("div", { class: "panel-media" },
      el("div", { class: "player" },
        video.cover ? el("img", { src: video.cover.url, alt: "", referrerpolicy: "no-referrer", width: video.cover.width, height: video.cover.height }) : el("div", { class: "no-cover" }, icon("film", 40)),
        video.duration && el("span", { class: "badge" }, clock(video.duration))),
      el("h2", { class: "media-title" }, video.title), video.author && el("p", { class: "muted" }, video.author)),
    el("div", { class: "panel-side" }, el("div", { class: "tabs", role: "tablist", "aria-label": "What to download" }, buttons), bodies));
}

// --- images ---------------------------------------------------------------------------------

function imagePanel(url, images) {
  const chosen = new Set(images.length === 1 ? [images[0].url] : []);
  const fits = { all: () => true, hd: (i) => Math.max(i.width, i.height) >= 1920, uhd: (i) => Math.max(i.width, i.height) >= 3840 };
  let filter = "all";
  const visible = () => images.filter(fits[filter]);

  const grid = el("div", { class: "photos" });
  const count = el("p", { class: "count" });
  const all = el("button", { type: "button", class: "secondary", onclick: () => {
    const every = visible().every((i) => chosen.has(i.url));
    visible().forEach((i) => every ? chosen.delete(i.url) : chosen.add(i.url));
    draw();
  } });
  const save = downloader(url, () => {
    if (!chosen.size) throw new Error("Select at least one photo.");
    return { kind: "images", images: images.filter((i) => chosen.has(i.url)).map((i) => i.url) };
  }, () => chosen.size > 1 ? `Download ${chosen.size} as ZIP` : "Download photo");

  const filters = el("div", { class: "filters", role: "group", "aria-label": "Photo size" }, [["all", "All sizes"], ["hd", "1080p and up"], ["uhd", "4K and up"]].map(([id, label]) =>
    el("button", { type: "button", "aria-pressed": String(id === filter), onclick: (event) => {
      filter = id;
      for (const b of filters.children) b.setAttribute("aria-pressed", b === event.currentTarget);
      draw();
    } }, label)));

  function summary() {
    const list = images.filter((i) => chosen.has(i.url));
    const total = list.every((i) => i.bytes) ? list.reduce((sum, i) => sum + i.bytes, 0) : 0;
    count.textContent = `${list.length} selected${total ? `, ${mb(total)}` : ""}`;
    all.textContent = visible().length && visible().every((i) => chosen.has(i.url)) ? "Clear all" : "Select all";
    save.refresh();
  }
  function draw() {
    grid.replaceChildren(...visible().map((image, i) => el("label", { class: "photo" },
      el("span", { class: "frame" },
        el("img", { src: image.preview || image.url, alt: "", loading: "lazy", referrerpolicy: "no-referrer", onerror: (e) => e.target.classList.add("broken") }),
        el("input", { type: "checkbox", checked: chosen.has(image.url), "aria-label": `Photo ${i + 1}, ${image.width} × ${image.height}`, onchange: (e) => {
          e.target.checked ? chosen.add(image.url) : chosen.delete(image.url);
          summary();
        } })),
      el("span", { class: "facts" }, el("b", {}, `${image.width} × ${image.height}`), el("span", {}, [image.format, mb(image.bytes)].filter(Boolean).join(", "))))));
    if (!grid.children.length) grid.append(el("p", { class: "muted" }, "No photos of this size."));
    summary();
  }
  draw();

  return el("section", { class: "images" },
    el("div", { class: "images-head" }, el("div", {}, el("h2", {}, images.length === 1 ? "1 photo found" : `${images.length} photos found`), el("p", { class: "muted" }, "Largest first. Small icons are hidden.")), images.length > 1 && filters),
    grid, el("div", { class: "bar" }, count, images.length > 1 && all, save));
}

// --- download -------------------------------------------------------------------------------

/** The download button and everything that follows: progress, cancel, error, ready. */
function downloader(url, request, label) {
  const root = el("div", { class: "download" });
  let current = null;

  const idle = (error) => root.replaceChildren(
    el("button", { type: "button", class: "primary wide", onclick: begin }, icon("down", 18), el("span", { class: "label" }, label())),
    ...(error ? [el("p", { class: "error", role: "alert" }, error)] : []));
  root.refresh = () => { const text = $(".label", root); if (text) { text.textContent = label(); $(".error", root)?.remove(); } };

  async function begin() {
    let body;
    try { body = { url, ...request() }; } catch (error) { return idle(error.message); }
    const title = el("b", {}, "Starting");
    const percent = el("span");
    const fill = el("div", { class: "fill" });
    const track = el("div", { class: "track", role: "progressbar", "aria-label": "Download progress", "aria-valuemin": 0, "aria-valuemax": 100 }, fill);
    root.replaceChildren(el("div", { class: "progress" }, el("div", { class: "progress-head" }, title, percent), track,
      el("p", { class: "hint" }, "Keep this page open. The file saves by itself when it is ready."),
      el("button", { type: "button", class: "secondary wide", onclick: () => { const id = current; current = null; if (id) api(`/api/jobs/${id}/cancel`, {}).catch(() => {}); idle(); } }, "Cancel")));
    let id;
    try {
      ({ id } = await api("/api/jobs", body));
    } catch (error) { return idle(error.message); }
    if (!root.isConnected || !$(".progress", root)) return void api(`/api/jobs/${id}/cancel`, {}).catch(() => {});
    current = id;

    let misses = 0;
    while (current === id) {
      await new Promise((done) => setTimeout(done, 1000));
      if (current !== id) return;
      if (!root.isConnected) { current = null; return void api(`/api/jobs/${id}/cancel`, {}).catch(() => {}); }
      let job;
      try { job = await api(`/api/jobs/${id}`); misses = 0; } catch (error) {
        if (error.status !== 404 && ++misses < 10) continue;
        current = null;
        return idle(error.message);
      }
      if (current !== id) return;
      if (job.status === "ready") { current = null; return ready(id, job); }
      if (job.status === "failed" || job.status === "cancelled") { current = null; return idle(job.error); }
      title.textContent = job.stage;
      percent.textContent = job.percent == null ? "" : `${job.percent}%`;
      track.classList.toggle("unknown", job.percent == null);
      fill.style.width = `${job.percent ?? 100}%`;
      job.percent == null ? track.removeAttribute("aria-valuenow") : track.setAttribute("aria-valuenow", job.percent);
    }
  }

  function ready(id, job) {
    const link = el("a", { class: "primary wide", href: `/files/${id}`, download: job.file }, icon("down", 18), "Save again");
    root.replaceChildren(el("p", { class: "done", role: "status" }, el("b", {}, "Your file is ready"), ` ${job.file} (${mb(job.bytes)})`), ...(job.note ? [el("p", { class: "hint" }, job.note)] : []), link,
      el("button", { type: "button", class: "secondary wide", onclick: () => idle() }, "Download something else"),
      el("p", { class: "hint" }, "We delete the file from our server after 20 minutes."));
    link.click();
  }

  idle();
  return root;
}

// --- link from the browser extension --------------------------------------------------------

// The link comes after "#", so it is not part of the page request and does not reach access logs.
const sent = new URLSearchParams(location.hash.slice(1)).get("download");
if (form && sent) {
  history.replaceState(null, "", location.pathname);  // a reload must not download again
  form.elements.url.value = sent;
  startNow = true;
  form.requestSubmit();
}
