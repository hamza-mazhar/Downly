"""Makes store/downly-store.zip for the Chrome Web Store: python3 store/build.py

The store rejects extensions that help to download YouTube videos, so this version leaves YouTube out.
It also leaves out the copy of Downly on this computer, which store users do not have.
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCE = ROOT / "extension"


def swap(text, *pairs):
    for old, new in pairs:
        assert text.count(old) == 1, f"The extension changed, so update this script: {old!r}"
        text = text.replace(old, new)
    return text


manifest = json.loads((SOURCE / "manifest.json").read_text())
del manifest["host_permissions"]
manifest["content_scripts"][0]["exclude_matches"] = [
    "*://*.youtube.com/*", "*://*.youtube-nocookie.com/*", "*://youtube.googleapis.com/*", manifest["homepage_url"] + "*"]

background = (SOURCE / "background.js").read_text()
start, end = background.index("// A copy of Downly"), background.index("async function open")
background = background[:start] + r"const EXCLUDED = /^https?:\/\/([\w-]+\.)*(youtube\.com|youtube-nocookie\.com|youtu\.be)([:/]|$)/;" + "\n\n" + background[end:]
background = swap(background,
                  ("async function open", "function open"), ("  const base = await site();\n", ""),
                  ("![SITE, LOCAL].some((own) => link.startsWith(own))", "!link.startsWith(SITE) && !EXCLUDED.test(link)"),
                  ("`${base}#download=", "`${SITE}#download="), (" : base,", " : SITE,"))

content = swap((SOURCE / "content.js").read_text(),
               ("  [/(^|\\.)youtube\\.com$/, /^\\/(?:watch\\?v=|shorts\\/)[\\w-]+/],\n", ""),
               ("  // A YouTube video page lists other videos, so only its own address is right.\n", ""),
               ("  const onVideoPage = /(^|\\.)youtube\\.com$/.test(location.hostname) && post.test(location.pathname + location.search);\n", ""),
               ("if (post && !onVideoPage)", "if (post)"))
assert "youtube" not in content.lower() and "LOCAL" not in background

target = ROOT / "store" / "downly-store.zip"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    archive.writestr("manifest.json", json.dumps(manifest, indent=2))
    archive.writestr("background.js", background)
    archive.writestr("content.js", content)
    for name in ("popup.html", "popup.js"):
        archive.write(SOURCE / name, name)
    for icon in sorted((SOURCE / "icons").iterdir()):
        archive.write(icon, f"icons/{icon.name}")
print(target, manifest["version"])
