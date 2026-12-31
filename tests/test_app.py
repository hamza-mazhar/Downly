import io
import json
import re
import time
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

import app as site

LINK = "https://example.com/a"


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(site, "FILES", tmp_path / "files")
    monkeypatch.setattr(site, "BLOCKLIST", tmp_path / "blocklist.txt")
    site.jobs.clear()
    site.hits.clear()
    with TestClient(site.app) as c:
        yield c


def fake_worker(outcome, content=b"data"):
    async def run(task, _seconds, on_start=None, on_event=None):
        if task["do"] == "download" and "result" in outcome:
            (site.Path(task["folder"]) / outcome["result"]["file"]).write_bytes(content)
        return outcome
    return run


def wait(client, key):
    for _ in range(100):
        job = client.get(f"/api/jobs/{key}").json()
        if job["status"] not in ("waiting", "working"):
            return job
        time.sleep(.02)
    raise AssertionError(job)


PATHS = ["/", *(f"/{s}" for s in site.TOOLS), *(f"/{s}" for s in site.GUIDES), *(f"/{s}" for s in site.LEGAL)]


def test_every_page_has_its_own_search_text(client):
    titles, descriptions = set(), set()
    for path in PATHS:
        response = client.get(path)
        assert response.status_code == 200
        html = response.text
        assert html.count("<h1") == 1
        titles.add(re.search("<title>(.+?)</title>", html)[1])
        descriptions.add(re.search('name="description" content="(.+?)"', html)[1])
        assert f'rel="canonical" href="{site.BASE_URL}{path}"' in html
    assert len(titles) == len(descriptions) == len(PATHS)


def test_sitemap_and_robots(client):
    locations = [node.text for node in ET.fromstring(client.get("/sitemap.xml").text).iter() if node.tag.endswith("loc")]
    assert locations == [site.BASE_URL + p for p in PATHS]
    assert "/sitemap.xml" in client.get("/robots.txt").text


def test_missing_page(client):
    response = client.get("/nope")
    assert response.status_code == 404 and "noindex" in response.text


@pytest.mark.parametrize("url", ["", "hello", "file:///etc/passwd", "ftp://a.com/x", "http://localhost/", "https://user:pw@a.com/", "https://a.com/ b", "javascript:alert(1)", "http://[bad"])
def test_bad_links_are_refused(client, url):
    response = client.post("/api/probe", json={"url": url})
    assert response.status_code == 400 and isinstance(response.json()["detail"], str)


@pytest.mark.parametrize("extra", [
    {"kind": "images"}, {"kind": "images", "images": ["file:///etc/passwd"]}, {"kind": "images", "images": [LINK] * 61},
    {"kind": "captions"}, {"kind": "captions", "language": "../x"}, {"kind": "audio", "quality": 999},
    {"kind": "video", "start": 9, "end": 3}, {"kind": "shell"}])
def test_bad_downloads_are_refused(client, extra):
    assert client.post("/api/jobs", json={"url": LINK, **extra}).status_code == 400


def test_blocked_link(client):
    site.BLOCKLIST.write_text("# note\nexample.com/a\n")
    assert "copyright" in client.post("/api/probe", json={"url": LINK}).json()["detail"]
    assert client.post("/api/jobs", json={"url": "https://b.com", "kind": "images", "images": [LINK]}).status_code == 400


def test_download_from_start_to_file(client, monkeypatch):
    monkeypatch.setattr(site, "run_worker", fake_worker({"result": {"file": "Ünï clip.mp4", "bytes": 4, "note": None}}))
    key = client.post("/api/jobs", json={"url": LINK, "kind": "video"}).json()["id"]
    assert wait(client, key)["status"] == "ready"
    response = client.get(f"/files/{key}")
    assert response.content == b"data" and response.headers["content-disposition"].startswith("attachment")
    site.jobs[key]["ended"] -= site.KEEP_SECONDS + 1
    folder = site.jobs[key]["folder"]
    site.sweep()
    assert client.get(f"/files/{key}").status_code == 404 and not folder.exists()


def test_failed_download_shows_reason_and_leaves_no_files(client, monkeypatch):
    monkeypatch.setattr(site, "run_worker", fake_worker({"error": "This post is private."}))
    key = client.post("/api/jobs", json={"url": LINK, "kind": "video"}).json()["id"]
    assert wait(client, key)["error"] == "This post is private."
    assert client.get(f"/files/{key}").status_code == 404 and not site.jobs[key]["folder"].exists()


def test_cancel_stops_the_process(client, monkeypatch, tmp_path):
    (tmp_path / "worker.py").write_text("import time\ntime.sleep(60)\n")
    monkeypatch.setattr(site, "ROOT", tmp_path)
    key = client.post("/api/jobs", json={"url": LINK, "kind": "video"}).json()["id"]
    for _ in range(100):
        if process := site.jobs[key]["process"]:
            break
        time.sleep(.02)
    client.post(f"/api/jobs/{key}/cancel", json={})
    for _ in range(100):
        if site.jobs[key]["ended"]:
            break
        time.sleep(.02)
    assert process.returncode is not None and site.jobs[key]["status"] == "cancelled" and not site.jobs[key]["folder"].exists()


def test_two_downloads_at_a_time_and_rate_limit(client, monkeypatch, tmp_path):
    (tmp_path / "worker.py").write_text("import time\ntime.sleep(60)\n")
    monkeypatch.setattr(site, "ROOT", tmp_path)
    codes = [client.post("/api/jobs", json={"url": LINK, "kind": "video"}).status_code for _ in range(3)]
    assert codes == [202, 202, 429]
    monkeypatch.setattr(site, "run_worker", fake_worker({"error": "x"}))
    assert [client.post("/api/probe", json={"url": LINK}).status_code for _ in range(31)][-2:] == [422, 429]


def test_full_disk_refuses_new_downloads(client, monkeypatch):
    monkeypatch.setattr(site.shutil, "disk_usage", lambda _: type("D", (), {"free": 0}))
    assert client.post("/api/jobs", json={"url": LINK, "kind": "video"}).status_code == 503


def test_feedback_is_emailed(client, monkeypatch):
    sent = []
    monkeypatch.setattr(site, "FEEDBACK_TO", "owner@example.com")
    monkeypatch.setattr(site, "RESEND_API_KEY", "secret")
    monkeypatch.setattr(site.urllib.request, "urlopen", lambda request, timeout: sent.append(request) or io.BytesIO())
    assert client.post("/api/feedback", json={"email": "a@b.com", "message": "Very useful ✓"}).status_code == 200
    mail = json.loads(sent[0].data)
    assert mail["to"] == ["owner@example.com"] and mail["reply_to"] == "a@b.com" and "Very useful ✓" in mail["text"]
    # A bot that fills the hidden field gets no mail through.
    assert client.post("/api/feedback", json={"email": "a@b.com", "message": "Buy now", "website": "x.com"}).status_code == 200
    assert len(sent) == 1


@pytest.mark.parametrize("body", [{"email": "a@b.com", "message": "  "}, {"message": "Hello there"}, {"message": "Hello there", "email": ""},
                                  {"message": "Hello there", "email": "a@b.com\nBcc: c@d.com"}, {"message": "Hello there", "email": "nope"}])
def test_bad_feedback_is_refused(client, body):
    assert client.post("/api/feedback", json=body).status_code == 400


def test_feedback_failure_is_reported_without_the_address(client, monkeypatch):
    monkeypatch.setattr(site, "FEEDBACK_TO", "owner@example.com")
    monkeypatch.setattr(site, "RESEND_API_KEY", "")
    answer = client.post("/api/feedback", json={"email": "a@b.com", "message": "Hello there"})
    assert answer.status_code == 503 and "owner@example.com" not in answer.text


def test_owner_address_is_never_on_a_page(client, monkeypatch):
    monkeypatch.setattr(site, "FEEDBACK_TO", "owner@example.com")
    assert all("@" not in re.sub(r"<script.*?</script>", "", client.get(path).text, flags=re.S) for path in PATHS)


def test_google_can_verify_the_site(client):
    assert client.get(f"/{site.GOOGLE_FILE}").text == f"google-site-verification: {site.GOOGLE_FILE}"
