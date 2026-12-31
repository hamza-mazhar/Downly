"""Does all outbound fetching, in its own process.

The web server starts one worker per request, sends one JSON task on stdin and reads JSON lines
from stdout. A separate process lets the network guard cover every library (yt-dlp included)
and lets the server cancel or time out a task by killing it.
"""
import io
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import certifi
import yt_dlp
from PIL import Image
from yt_dlp.downloader.external import FFmpegFD

MB = 1024 * 1024
MAX_BYTES = int(os.environ.get("MAX_FILE_MB", "2000")) * MB
MAX_SECONDS = int(os.environ.get("MAX_VIDEO_MINUTES", "180")) * 60
MAX_IMAGES = 60
MAX_IMAGE_BYTES = 300 * MB
MIN_IMAGE_SIDE = 200
PREVIEW_WIDTH = 480
IMAGE_EXT = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif", "AVIF": "avif"}
PHOTO_EXT = {*IMAGE_EXT.values(), "jpeg", "svg", "tif", "tiff"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
TLS = ssl.create_default_context(cafile=certifi.where())


class UserError(Exception):
    """A failure whose message is safe and useful to show to the visitor."""


class PhotoPage(Exception):
    """The link is a page about one photo. Carries the address of the original."""


# --- network guard -------------------------------------------------------------------------

def is_public(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    if ip.version == 6:
        if ip.ipv4_mapped:
            return is_public(str(ip.ipv4_mapped))
        # 6to4, Teredo and NAT64 addresses can carry a private IPv4 address inside.
        if ip.sixtofour or ip.teredo or ip in ipaddress.ip_network("64:ff9b::/96"):
            return False
    return ip.is_global and not ip.is_multicast


def install_network_guard():
    """Refuse connections to private addresses.

    Checked at connect time, on the address really used, so redirects and changing DNS
    answers cannot get around it.
    """
    def guarded(original):
        def connect(self, address):
            if not isinstance(address, tuple) or not is_public(str(address[0])):
                raise PermissionError("Blocked: not a public address")
            return original(self, address)
        return connect

    socket.socket.connect = guarded(socket.socket.connect)
    socket.socket.connect_ex = guarded(socket.socket.connect_ex)

    # ffmpeg opens its own connections, which the guard cannot see. It may only touch local files.
    def no_network_ffmpeg(*_args, **_kwargs):
        raise UserError("This type of stream is not supported.")
    FFmpegFD.real_download = no_network_ffmpeg


def fetch(url, referer=None):
    if urlsplit(url).scheme not in ("http", "https"):
        raise UserError("Only http and https links work.")
    # Wikimedia refuses tools that pretend to be a browser, and asks them to say who they are.
    wikimedia = re.search(r"(^|\.)wiki(media|pedia)\.org$", urlsplit(url).hostname or "")
    headers = {"User-Agent": "Downly/1.0 (https://github.com/hamza-mazhar/Downly)" if wikimedia else UA, "Accept": "*/*", "Accept-Language": "en"}
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]|"), headers=headers)
    return urllib.request.urlopen(request, timeout=15, context=TLS)


# --- images --------------------------------------------------------------------------------

SRCSET = re.compile(r"([^\s,]\S*[^\s,])(?:\s+([\d.]+)([wx]))?\s*(?:,|$)")


def preview_in_srcset(srcset):
    """The smallest copy that still looks sharp in the photo grid, so visitors do not load full originals."""
    wide = [(float(size), url) for url, size, unit in SRCSET.findall(srcset or "") if unit == "w" and float(size) >= PREVIEW_WIDTH]
    return min(wide)[1] if wide else None


def largest_in_srcset(srcset):
    best, best_size = None, -1.0
    for url, size, _ in SRCSET.findall(srcset or ""):
        value = float(size or 1)
        if value > best_size:
            best, best_size = url, value
    return best


def bigger_versions(url):
    """Guess the original behind a resized copy. Wrong guesses are harmless: every link is measured."""
    guesses = [
        re.sub(r"//(?:upload|thumb)\.wikimedia\.org/(.+?)/thumb/(\w/\w\w/[^/?]+)/[^/]+$", r"//upload.wikimedia.org/\1/\2", url),
        re.sub(r"(//pbs\.twimg\.com/media/.*[?&]name=)\w+", r"\1orig", url),
        re.sub(r"(/wp-content/uploads/.+)-\d+x\d+(\.\w+)(?:\?.*)?$", r"\1\2", url),
    ]
    return [guess for guess in guesses if guess != url]


class ImageFinder(HTMLParser):
    """Collects groups of links. Each group holds versions of one picture."""

    IMAGE_LINK = re.compile(r"\.(jpe?g|png|webp|gif|avif)$", re.I)

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.groups = []
        self.previews = {}
        self.title = ""
        self._in_title = False
        self._link = None
        self._sources = []

    def _add(self, *urls, preview=None):
        group = []
        for url in urls:
            if not url:
                continue
            try:
                full = urljoin(self.base, url.strip())
            except ValueError:
                continue
            if full.startswith(("http://", "https://")) and full not in group:
                group.append(full)
        if group:
            self.groups.append(list(dict.fromkeys([g for u in group for g in bigger_versions(u)] + group)))
            if preview:
                small = urljoin(self.base, preview)
                self.previews.update((url, small) for url in self.groups[-1])

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "base" and a.get("href"):
            self.base = urljoin(self.base, a["href"])
        elif tag == "title" and not self.title:
            self._in_title = True
        elif tag == "meta" and (a.get("property") or a.get("name")) in ("og:image", "og:image:secure_url", "twitter:image"):
            self._add(a.get("content"))
        elif tag == "a":
            href = a.get("href") or ""
            self._link = href if self.IMAGE_LINK.search(href.split("?")[0]) else None
            if self._link:
                self._add(self._link)
        elif tag == "picture":
            self._sources = []
        elif tag == "source":
            self._sources.append(largest_in_srcset(a.get("srcset") or a.get("data-srcset")))
        elif tag == "img":
            srcset = a.get("srcset") or a.get("data-srcset")
            self._add(self._link, largest_in_srcset(srcset), *self._sources,
                      a.get("data-original"), a.get("data-src"), a.get("src"), preview=preview_in_srcset(srcset))
        for url in re.findall(r"background(?:-image)?\s*:[^;]*url\(\s*['\"]?([^'\")]+)", a.get("style") or ""):
            self._add(url)

    def handle_endtag(self, tag):
        if tag == "a":
            self._link = None
        elif tag == "picture":
            self._sources = []
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


busy_hosts = set()


def measure(url, referer=None):
    """Read only as much of a picture as needed to learn its size. None if it is not a picture."""
    host = urlsplit(url).hostname
    if host in busy_hosts:
        return None
    try:
        with fetch(url, referer) as response:
            length = response.headers.get("Content-Length")
            data = b""
            for limit in (64 * 1024, 512 * 1024, 4 * MB, 20 * MB):
                chunk = response.read(limit - len(data))
                data += chunk
                try:
                    with Image.open(io.BytesIO(data)) as image:
                        if image.format not in IMAGE_EXT:
                            return None
                        return {"url": url, "width": image.width, "height": image.height,
                                "format": IMAGE_EXT[image.format].upper(),
                                "bytes": int(length) if length and length.isdigit() else None}
                except Exception:
                    if not chunk:
                        return None
    except Exception as error:
        if getattr(error, "code", None) == 429:
            busy_hosts.add(host)
        return None


def area(image):
    return image["width"] * image["height"]


def pick_images(groups, referer, previews={}):
    """Measure every version, keep the largest of each picture, drop icons, sort by size."""
    urls = list(dict.fromkeys(url for group in groups for url in group[:5]))[:MAX_IMAGES * 3]
    with ThreadPoolExecutor(6) as pool:
        sizes = dict(zip(urls, pool.map(lambda u: measure(u, referer), urls)))
    best = {}
    claimed = set()
    for group in sorted(groups, key=len, reverse=True):
        if claimed.intersection(group):
            continue
        claimed.update(group)
        found = [sizes[u] for u in group[:5] if sizes.get(u)]
        if found:
            top = max(found, key=area)
            small = min((i for i in found if i["width"] >= PREVIEW_WIDTH), key=area, default=top)
            top = {**top, "preview": previews.get(top["url"], small["url"])}
            if min(top["width"], top["height"]) >= MIN_IMAGE_SIDE:
                # The same file is often linked twice with different settings after the "?".
                best.setdefault((top["url"].split("?")[0], top["width"], top["height"]), top)
    return sorted(best.values(), key=area, reverse=True)[:MAX_IMAGES]


# --- video ---------------------------------------------------------------------------------

FRIENDLY = [
    (r"not a bot|HTTP Error 429|rate.?limit|any player response", "The source site is blocking our server, so this link does not work here right now."),
    (r"\bDRM\b", "This video is copy-protected, so it cannot be downloaded."),
    (r"private|members.only|join this channel", "This post is private. We can only open public links."),
    (r"log.?in|sign in|cookies|authentication|registered users", "This post needs a login. We can only open public links."),
    (r"live event|is live|premiere", "This stream is still live. Try again after it ends."),
    (r"not available in your country|geo.?restrict", "The source does not offer this video in our server's region."),
    (r"unavailable|removed|deleted|HTTP Error 404|HTTP Error 410", "This post is unavailable or was deleted."),
    (r"Blocked: not a public address", "This link does not point to a public website."),
    (r"timed out|Timeout", "The source site took too long to answer. Please try again."),
]


def friendly(error):
    if isinstance(error, UserError):
        return str(error)
    text = str(error)
    for pattern, message in FRIENDLY:
        if re.search(pattern, text, re.I):
            return message
    return "We could not open this link. Check that it is complete and public."


class TooBig(yt_dlp.utils.DownloadCancelled):
    pass


class Quiet:
    def debug(self, _): pass
    info = warning = debug

    def error(self, message):
        print(message, file=sys.stderr)


def options(**extra):
    return {
        "quiet": True, "no_warnings": True, "noprogress": True, "logger": Quiet(), "cachedir": False,
        "noplaylist": True, "playlist_items": "1", "socket_timeout": 20, "retries": 3,
        "http_headers": {"Accept-Language": "en"},
        # Most pixels first. At equal size prefer H.264 and AAC, which play everywhere.
        "format_sort": ["res", "fps", "vcodec:h264", "acodec:aac"],
        "hls_prefer_native": True,
        "postprocessor_args": {"ffmpeg_i": ["-protocol_whitelist", "file,pipe,fd"]},
        **extra,
    }


def is_known_site(url):
    return any(ie.suitable(url) and ie.IE_NAME != "generic" for ie in yt_dlp.extractor.gen_extractor_classes())


def single_video(info):
    if (info.get("extractor_key") or "").startswith("YoutubeTab"):
        raise UserError("This is a playlist or channel. Open one video and paste its link.")
    if info.get("_type") == "playlist":
        entries = [entry for entry in info.get("entries") or [] if entry]
        if not entries:
            raise UserError("We found no video on this page.")
        info = entries[0]
    if (info.get("ext") or "").lower() in PHOTO_EXT:
        raise PhotoPage(info.get("url") or "")
    if info.get("is_live") or info.get("live_status") == "is_upcoming":
        raise UserError("This stream is still live. Try again after it ends.")
    if (info.get("duration") or 0) > MAX_SECONDS:
        raise UserError(f"This video is longer than our limit of {MAX_SECONDS // 60} minutes.")
    # Some sites list a playlist file as a plain download. Saving it gives a small text file, not a video.
    if info.get("formats"):
        info["formats"] = [f for f in info["formats"] if f.get("ext") not in ("mpd", "m3u8", "ism", "f4m")]
    return info


def size_of(fmt):
    return (fmt.get("filesize") or fmt.get("filesize_approx") or 0) if fmt else 0


def list_qualities(info):
    """One entry per frame height, best first. yt-dlp sorts formats from worst to best."""
    formats = info.get("formats") or [info]
    audio = next((f for f in reversed(formats) if f.get("vcodec") == "none" and f.get("acodec") != "none"), None)
    by_height = {}
    for f in formats:
        if f.get("vcodec") != "none" and f.get("height"):
            by_height[f["height"]] = f
    out = []
    for height, f in sorted(by_height.items(), reverse=True):
        width = f.get("width") or 0
        short = min(width, height) if width else height
        size = size_of(f)
        if size and f.get("acodec") == "none":
            size += size_of(audio)
        out.append({"id": height, "label": {2160: "4K", 4320: "8K"}.get(short, f"{short}p"),
                    "width": width, "height": height, "bytes": int(size) or None})
    return out or [{"id": 0, "label": "Original", "width": 0, "height": 0, "bytes": int(size_of(formats[-1])) or None}]


def list_captions(info):
    tracks = [{"id": code, "label": items[-1].get("name") or code, "auto": False}
              for code, items in (info.get("subtitles") or {}).items() if code != "live_chat" and items]
    # Automatic captions include machine translations into 100+ languages. Offer only the spoken one.
    automatic = info.get("automatic_captions") or {}
    spoken = [c for c in automatic if c.endswith("-orig")] or [c for c in (info.get("language"),) if c in automatic]
    tracks += [{"id": c, "label": (automatic[c][-1].get("name") or c).replace(" (Original)", ""), "auto": True}
               for c in spoken if automatic[c]]
    return tracks


def describe_video(info):
    formats = info.get("formats") or [info]
    thumbs = [t["url"] for t in reversed(info.get("thumbnails") or []) if t.get("url")][:6]
    with ThreadPoolExecutor(6) as pool:
        covers = [c for c in pool.map(measure, thumbs) if c]
    return {
        "title": info.get("title") or "Video",
        "author": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration"),
        "site": info.get("extractor_key") or "",
        "cover": max(covers, key=area) if covers else None,
        "qualities": list_qualities(info),
        "has_audio": any(f.get("acodec") != "none" for f in formats),
        "captions": list_captions(info),
    }


def extract(url):
    with yt_dlp.YoutubeDL(options()) as ydl:
        return describe_video(single_video(ydl.extract_info(url, download=False)))


# --- tasks ---------------------------------------------------------------------------------

def probe(task, _emit):
    url = task["url"]
    video, video_error = None, None
    known = is_known_site(url)
    if known:
        try:
            video = extract(url)
        except UserError:
            raise
        except PhotoPage as photo:
            if image := measure(str(photo), url):
                return {"title": unquote(Path(urlsplit(str(photo)).path).name), "video": None, "images": [image]}
        except Exception as error:
            print(repr(error), file=sys.stderr)
            video_error = error
    if video:
        return {"title": video["title"], "video": video, "images": []}

    try:
        with fetch(url) as response:
            final_url = response.geturl()
            kind = response.headers.get_content_type()
            if kind.startswith("image/"):
                image = measure(url)
                if not image:
                    raise UserError("This picture format is not supported.")
                return {"title": unquote(Path(urlsplit(final_url).path).name) or "Picture", "video": None, "images": [image]}
            body = response.read(5 * MB) if "html" in kind else b""
            charset = response.headers.get_content_charset() or "utf-8"
    except Exception as error:
        raise video_error or error

    finder = ImageFinder(final_url)
    if body:
        try:
            finder.feed(body.decode(charset, "replace"))
        except LookupError:
            finder.feed(body.decode("utf-8", "replace"))
    images = pick_images(finder.groups, final_url, finder.previews)
    if not known:
        try:
            video = extract(url)
        except Exception as error:
            print(repr(error), file=sys.stderr)
    if not video and not images:
        raise video_error or UserError("We found no video or large photo on this page.")
    return {"title": (video or {}).get("title") or finder.title.strip() or urlsplit(final_url).hostname, "video": video, "images": images,
            # Photo posts have no video by design, so that is not worth a warning.
            "note": friendly(video_error) if video_error and not re.search(r"\bno (video|media)", str(video_error), re.I) else None}


def safe_name(text, fallback="file"):
    name = re.sub(r"[^\w .()-]+", " ", text or "").strip(" .")
    return re.sub(r"\s+", " ", name)[:100].strip(" .") or fallback


def seconds_label(value):
    value = int(value)
    return f"{value // 3600}h{value // 60 % 60:02d}m{value % 60:02d}s" if value >= 3600 else f"{value // 60}m{value % 60:02d}s"


def trim(source, start, end):
    """Cut without re-encoding: fast and lossless, but the start snaps to a nearby keyframe."""
    target = source.with_name(f"{source.stem} {seconds_label(start)}-{seconds_label(end)}{source.suffix}")
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-ss", str(start), "-i", f"file:{source}",
         "-t", str(end - start), "-map", "0:v?", "-map", "0:a?", "-c", "copy", "-avoid_negative_ts", "make_zero", f"file:{target}"],
        capture_output=True, text=True)
    if result.returncode or not target.exists():
        print(result.stderr, file=sys.stderr)
        raise UserError("We could not cut this video.")
    source.unlink()
    return target


def download_media(task, emit):
    folder, kind = Path(task["folder"]), task["kind"]
    finished = [0]

    def progress(d):
        done = d.get("downloaded_bytes") or 0
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if finished[0] + max(done, d.get("total_bytes") or 0) > MAX_BYTES:
            raise TooBig()
        if d["status"] == "finished":
            finished[0] += done
        sound = (d.get("info_dict") or {}).get("vcodec") == "none"
        emit({"stage": "Downloading sound" if sound else "Downloading video", "percent": min(99, int(done * 100 / total)) if total else None})

    def after(d):
        if d["status"] == "started" and d["postprocessor"] in ("Merger", "ExtractAudio"):
            emit({"stage": "Joining picture and sound" if d["postprocessor"] == "Merger" else "Converting to MP3", "percent": None})

    extra = {"outtmpl": str(folder / "media.%(ext)s"), "progress_hooks": [progress], "postprocessor_hooks": [after],
             "overwrites": True}
    if kind == "audio":
        extra |= {"format": "ba/b", "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": str(task["quality"])}]}
    elif kind == "captions":
        extra |= {"skip_download": True, "writesubtitles": True, "writeautomaticsub": True,
                  "subtitleslangs": [re.escape(task["language"])], "subtitlesformat": "srt/vtt/best"}
    else:
        limit = f"[height<={task['quality']}]" if task["quality"] else ""
        extra |= {"format": f"bv*{limit}+ba/b{limit}/bv*{limit}", "merge_output_format": "mp4"}

    try:
        with yt_dlp.YoutubeDL(options(**extra)) as ydl:
            info = ydl.extract_info(task["url"], download=False)
            title = safe_name(single_video(info).get("title"), "video")
            ydl.process_ie_result(info, download=True)
    except TooBig:
        raise UserError(f"This file is larger than our limit of {MAX_BYTES // MB} MB. Choose a lower quality.")

    files = [f for f in folder.iterdir() if f.is_file()]
    if not files:
        raise UserError("The source did not provide this file.")
    result = max(files, key=lambda f: f.stat().st_size)
    if kind == "captions":
        return save_captions(result, folder / f"{title} {safe_name(task['language'])}.{task['format']}", task["format"])
    result = result.rename(folder / f"{title}{result.suffix}")
    if task.get("end"):
        emit({"stage": "Cutting your clip", "percent": None})
        result = trim(result, task["start"], task["end"])
    return result


def save_captions(source, target, fmt):
    srt = source
    if source.suffix != ".srt":
        srt = source.with_suffix(".out.srt")
        convert(source, srt)
    if fmt == "srt":
        return srt.rename(target)
    if fmt == "vtt":
        convert(srt, target)
        return target
    lines = []
    for line in srt.read_text("utf-8", "replace").splitlines():
        line = re.sub(r"<[^>]+>|\{[^}]+\}", "", line).strip()
        # Rolling captions repeat the previous line.
        if line and not line.isdigit() and "-->" not in line and (not lines or lines[-1] != line):
            lines.append(line)
    target.write_text("\n".join(lines) + "\n", "utf-8")
    return target


def convert(source, target):
    result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-protocol_whitelist", "file", "-i", f"file:{source}", f"file:{target}"],
                            capture_output=True, text=True)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        raise UserError("We could not convert these captions.")


def save_image(url, referer, folder, index, budget):
    limit, size = min(MAX_IMAGE_BYTES, budget), 0
    part = folder / "photo.part"
    with fetch(url, referer) as response, part.open("wb") as out:
        while chunk := response.read(MB):
            size += len(chunk)
            if size > limit:
                raise UserError("These photos are larger than our size limit. Select fewer.")
            out.write(chunk)
    try:
        with Image.open(part) as image:
            extension = IMAGE_EXT[image.format]
    except Exception:
        raise UserError("One of the links is not a photo.")
    stem = safe_name(Path(unquote(urlsplit(url).path)).stem, "photo")
    path = folder / f"{index:02d} {stem}.{extension}"
    return part.rename(path)


def download_images(task, emit):
    folder, urls = Path(task["folder"]), task["images"]
    saved, used, last_error = [], 0, None
    for index, url in enumerate(urls, 1):
        emit({"stage": f"Saving photo {index} of {len(urls)}", "percent": int((index - 1) * 100 / len(urls))})
        try:
            path = save_image(url, task["url"], folder, index, MAX_BYTES - used)
        except Exception as error:
            print(repr(error), file=sys.stderr)
            last_error = error
            continue
        used += path.stat().st_size
        saved.append(path)
    if not saved:
        raise last_error
    note = f"{len(urls) - len(saved)} of {len(urls)} photos could not be saved." if len(saved) < len(urls) else None
    if len(urls) == 1:
        return saved[0].rename(folder / saved[0].name[3:]), None
    target = folder / f"{safe_name(urlsplit(task['url']).hostname, 'photos')} photos.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as archive:
        for path in saved:
            archive.write(path, path.name)
            path.unlink()
    return target, note


def download(task, emit):
    if task["kind"] == "images":
        path, note = download_images(task, emit)
    else:
        path, note = download_media(task, emit), None
    return {"file": path.name, "bytes": path.stat().st_size, "note": note}


def main():
    out, sys.stdout = sys.stdout, sys.stderr

    def emit(message):
        out.write(json.dumps(message) + "\n")
        out.flush()

    install_network_guard()
    task = json.loads(sys.stdin.read())
    try:
        emit({"result": {"probe": probe, "download": download}[task["do"]](task, emit)})
    except Exception as error:
        print(repr(error), file=sys.stderr)
        emit({"error": friendly(error)})


if __name__ == "__main__":
    main()
