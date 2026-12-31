const SITE = "https://downly-eqvx.onrender.com/";
// A copy of Downly on this computer is used first. It has no small size limit, and YouTube does not block it.
const LOCAL = "http://127.0.0.1:8000/";

async function site() {
  try {
    const page = await fetch(LOCAL, { signal: AbortSignal.timeout(1500) });
    // Another program can use the same port.
    if ((await page.text()).includes('content="Downly"')) return LOCAL;
  } catch {}
  return SITE;
}

async function open(link, tab) {
  const base = await site();
  const ok = /^https?:/.test(link) && ![SITE, LOCAL].some((own) => link.startsWith(own));
  chrome.tabs.create({ url: ok ? `${base}#download=${encodeURIComponent(link)}` : base, index: tab.index + 1 });
}

function openPage(tab) {
  if (!tab.url?.startsWith("https://photos.google.com/")) return open(tab.url ?? "", tab);
  // No answer means the page was open before the extension was installed or updated.
  chrome.tabs.sendMessage(tab.id, "save", { frameId: 0 }).catch(() => chrome.tabs.reload(tab.id));
}

// The popup sends the tab it was opened on. The icon on a video sends a link.
chrome.runtime.onMessage.addListener((message, sender) => { message.tab ? openPage(message.tab) : open(message.link, sender.tab); });
