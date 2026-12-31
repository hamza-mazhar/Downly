import io
import socket
import subprocess
import sys

import pytest
from PIL import Image

import worker


@pytest.mark.parametrize("address", [
    "127.0.0.1", "10.0.0.5", "172.16.0.1", "192.168.1.1", "169.254.169.254", "0.0.0.0", "100.64.0.1", "224.0.0.1",
    "::1", "fe80::1%en0", "fd00::1", "::ffff:127.0.0.1", "::ffff:169.254.169.254", "64:ff9b::7f00:1", "2002:7f00:1::", "not-an-ip", "",
])
def test_private_addresses_are_refused(address):
    assert not worker.is_public(address)


@pytest.mark.parametrize("address", ["8.8.8.8", "2606:4700:4700::1111", "::ffff:8.8.8.8"])
def test_public_addresses_are_allowed(address):
    assert worker.is_public(address)


def test_guard_stops_a_real_connection():
    """Runs in its own process, because the guard changes the socket class for good."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        code = f"""
import worker, yt_dlp
worker.install_network_guard()
for name in ("127.0.0.1", "localhost"):
    try:
        worker.fetch(f"http://{{name}}:{port}/")
    except Exception as error:
        assert "Blocked" in str(error), error
    else:
        raise SystemExit("not blocked")
try:
    worker.extract("http://127.0.0.1:{port}/video.mp4")
except Exception as error:
    assert "Blocked" in str(error), error
else:
    raise SystemExit("yt-dlp not blocked")
"""
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.com/a.jpg", "data:image/png;base64,AAAA"])
def test_only_web_links_are_fetched(url):
    with pytest.raises(worker.UserError):
        worker.fetch(url)


def test_srcset_picks_the_largest():
    assert worker.largest_in_srcset("a.jpg 400w, b.jpg 1600w, c.jpg 800w") == "b.jpg"
    assert worker.largest_in_srcset("a.jpg, b.jpg 2x") == "b.jpg"
    assert worker.largest_in_srcset("https://x.com/w_1,h_2/a.jpg 300w, https://x.com/w_9,h_9/a.jpg 900w") == "https://x.com/w_9,h_9/a.jpg"
    assert worker.largest_in_srcset("") is None


def find(html):
    finder = worker.ImageFinder("https://site.com/post/")
    finder.feed(html)
    return finder.groups


def test_finder_groups_versions_of_one_photo():
    groups = find('<a href="/full.jpg"><img src="small.jpg" srcset="m.jpg 800w, l.jpg 1200w"></a>')
    assert ["https://site.com/full.jpg", "https://site.com/post/l.jpg", "https://site.com/post/small.jpg"] in groups


def test_grid_preview_is_a_small_copy(monkeypatch):
    finder = worker.ImageFinder("https://site.com/post/")
    finder.feed('<img src="s.jpg" srcset="s.jpg 300w, m.jpg 768w, l.jpg 4000w"><img src="only.jpg">')
    monkeypatch.setattr(worker, "measure", lambda url, referer=None: {"url": url, "width": 4000 if "l.jpg" in url else 900, "height": 900})
    picked = worker.pick_images(finder.groups, None, finder.previews)
    assert [(i["url"][-6:], i["preview"][-6:]) for i in picked] == [("/l.jpg", "/m.jpg"), ("ly.jpg", "ly.jpg")]


def test_finder_reads_lazy_background_and_social_images():
    urls = [u for g in find('''<meta property="og:image" content="/og.png"><img data-src="lazy.jpg" src="data:image/gif;base64,x">
        <div style="background-image: url('bg.webp')"></div><img src="file:///etc/passwd"><img src="http://[bad">''') for u in g]
    assert urls == ["https://site.com/og.png", "https://site.com/post/lazy.jpg", "https://site.com/post/bg.webp"]


def test_originals_are_guessed():
    assert worker.bigger_versions("https://b.com/wp-content/uploads/2026/01/cat-1024x768.jpg") == ["https://b.com/wp-content/uploads/2026/01/cat.jpg"]
    assert worker.bigger_versions("https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/A.jpg/960px-A.jpg?x=1") == ["https://upload.wikimedia.org/wikipedia/commons/8/8c/A.jpg"]
    assert worker.bigger_versions("https://b.com/cat.jpg") == []


def test_pick_images_keeps_largest_and_drops_icons(monkeypatch):
    sizes = {"small": (400, 300), "big": (4000, 3000), "icon": (64, 64), "mid": (1000, 800)}
    monkeypatch.setattr(worker, "measure", lambda u, _=None: {"url": u, "width": sizes[u][0], "height": sizes[u][1]} if u in sizes else None)
    picked = worker.pick_images([["small"], ["icon"], ["mid"], ["gone", "big", "small"]], None)
    assert [i["url"] for i in picked] == ["big", "mid"]


def test_same_photo_with_other_settings_is_listed_once(monkeypatch):
    monkeypatch.setattr(worker, "measure", lambda u, _=None: {"url": u, "width": 900, "height": 900})
    assert len(worker.pick_images([["https://a.com/x.jpg?w=1"], ["https://a.com/x.jpg?w=2"], ["https://a.com/y.jpg"]], None)) == 2


def test_known_site_errors_reach_the_visitor(monkeypatch):
    def playlist(_):
        raise worker.UserError("playlist")
    monkeypatch.setattr(worker, "is_known_site", lambda _: True)
    monkeypatch.setattr(worker, "extract", playlist)
    with pytest.raises(worker.UserError, match="playlist"):
        worker.probe({"url": "https://a.com"}, None)


def test_qualities_are_listed_best_first_with_sound_included():
    info = {"formats": [
        {"vcodec": "none", "acodec": "mp4a", "filesize": 10},
        {"vcodec": "avc1", "acodec": "none", "width": 1280, "height": 720, "filesize": 100},
        {"vcodec": "vp9", "acodec": "none", "width": 3840, "height": 2160, "filesize": 900},
        {"vcodec": "none", "acodec": "none", "format_id": "storyboard"}]}
    assert [(q["label"], q["bytes"]) for q in worker.list_qualities(info)] == [("4K", 910), ("720p", 110)]
    upright = {"formats": [{"vcodec": "avc1", "acodec": "mp4a", "width": 1080, "height": 1920}]}
    assert worker.list_qualities(upright)[0]["label"] == "1080p"
    assert worker.list_qualities({"url": "x"})[0]["label"] == "Original"


@pytest.mark.parametrize("info, words", [
    ({"extractor_key": "YoutubeTab", "_type": "playlist", "entries": [{}]}, "playlist"),
    ({"is_live": True}, "live"), ({"duration": 10 ** 6}, "longer"), ({"_type": "playlist", "entries": []}, "no video")])
def test_unsupported_videos_are_explained(info, words):
    with pytest.raises(worker.UserError, match=words):
        worker.single_video(info)


def test_a_page_about_one_photo_gives_that_photo(monkeypatch):
    original = "https://upload.wikimedia.org/a/The%20Earth.jpg"
    monkeypatch.setattr(worker, "is_known_site", lambda url: True)
    monkeypatch.setattr(worker, "extract", lambda url: worker.single_video({"ext": "jpg", "url": original}))
    monkeypatch.setattr(worker, "measure", lambda url, referer=None: {"url": url})
    assert worker.probe({"url": "https://a.com"}, None) == {"title": "The Earth.jpg", "video": None, "images": [{"url": original}]}


def test_playlist_files_are_not_offered_as_videos():
    video, stream = {"ext": "webm", "protocol": "https"}, {"ext": "mp4", "protocol": "m3u8_native"}
    assert worker.single_video({"formats": [video, {"ext": "mpd", "protocol": "https"}, {"ext": "m3u8", "protocol": "m3u8"}, stream]})["formats"] == [video, stream]


@pytest.mark.parametrize("name", ["../../etc/passwd", "a/b\\c", "  ..  ", "x" * 500, 'q"<>|:*?', "\n\r"])
def test_file_names_are_safe(name):
    safe = worker.safe_name(name)
    assert safe and len(safe) <= 100 and not safe.startswith(".") and not set(safe) & set('/\\"<>|:*?\n\r')


def test_errors_are_translated():
    assert "login" in worker.friendly(Exception("ERROR: You need to log in to access this content"))
    assert "blocking" in worker.friendly(Exception("Sign in to confirm you're not a bot"))
    assert "blocking" in worker.friendly(Exception("ERROR: [youtube] x: Failed to extract any player response; please report"))
    assert "/Users" not in worker.friendly(Exception("Traceback /Users/me/secret"))


def test_photos_become_one_zip_and_failures_are_reported(monkeypatch, tmp_path):
    picture = io.BytesIO()
    Image.new("RGB", (300, 300)).save(picture, "PNG")

    class Response(io.BytesIO):
        pass
    monkeypatch.setattr(worker, "fetch", lambda url, _=None: Response(b"<html>" if "bad" in url else picture.getvalue()))
    task = {"folder": tmp_path, "url": "https://site.com/", "images": ["https://site.com/a.jpg", "https://site.com/bad.jpg", "https://site.com/a.jpg"]}
    path, note = worker.download_images(task, lambda _: None)
    import zipfile
    assert zipfile.ZipFile(path).namelist() == ["01 a.png", "03 a.png"]
    assert note == "1 of 3 photos could not be saved."


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=6:r=10", "-f", "lavfi", "-i", "sine=d=6", "-g", "10", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_trim_cuts_the_clip(clip):
    result = worker.trim(clip, 2, 4)
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(result)], capture_output=True, text=True).stdout)
    assert result.name == "clip 0m02s-0m04s.mp4" and 1.5 < seconds < 3.2 and not clip.exists()


def test_captions_convert(tmp_path):
    def source():
        path = tmp_path / "media.en.vtt"
        path.write_text("WEBVTT\n\n00:01.000 --> 00:02.000\n<b>Hello</b>\n\n00:02.000 --> 00:03.000\nHello\n\n00:03.000 --> 00:04.000\nWorld\n")
        return path
    assert worker.save_captions(source(), tmp_path / "a.txt", "txt").read_text() == "Hello\nWorld\n"
    assert "00:00:01,000 --> 00:00:02,000" in worker.save_captions(source(), tmp_path / "a.srt", "srt").read_text()
    assert worker.save_captions(source(), tmp_path / "a.vtt", "vtt").read_text().startswith("WEBVTT")
