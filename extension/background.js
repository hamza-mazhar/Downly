const SITE = "https://downly-eqvx.onrender.com/";
// The Chrome Web Store does not accept extensions that help to download YouTube videos.
const EXCLUDED = /(^|\.)(youtube\.com|youtube-nocookie\.com|youtu\.be)$/;

function open(link, tab) {
  let ok = false;
  try {
    const { protocol, hostname, origin } = new URL(link);
    ok = /^https?:$/.test(protocol) && !EXCLUDED.test(hostname) && origin !== new URL(SITE).origin;
  } catch {}
  chrome.tabs.create({ url: ok ? `${SITE}#download=${encodeURIComponent(link)}` : SITE, index: tab.index + 1 });
}

chrome.action.onClicked.addListener((tab) => open(tab.url, tab));
chrome.runtime.onMessage.addListener((message, sender) => { open(message.link, sender.tab); });
