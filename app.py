"""Downly web server: pages, limits and download jobs. All outbound fetching is in worker.py."""
import asyncio
import ipaddress
import json
import os
import re
import secrets
import shutil
import signal
import sys
import tempfile
import time
import urllib.request
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator, model_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

from content import FAQ, GUIDES, LEGAL, TOOLS

ROOT = Path(__file__).parent
SITE_NAME = "Downly"
BASE_URL = (os.environ.get("BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "http://localhost:8000").rstrip("/")
# Feedback goes to this address through resend.com. It is never shown on the site.
FEEDBACK_TO = os.environ.get("FEEDBACK_TO", "")
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
BLOCKLIST = Path(os.environ.get("BLOCKLIST_FILE", ROOT / "blocklist.txt"))
MAX_FILE_MB = int(os.environ.get("MAX_FILE_MB", "2000"))
MAX_JOBS = int(os.environ.get("MAX_JOBS", "3"))
PROBE_SECONDS, JOB_SECONDS = 90, 30 * 60
KEEP_SECONDS = 20 * 60
MAX_WAITING = 20

FILES = Path(os.environ.get("FILES_DIR", Path(tempfile.gettempdir()) / "downly-files"))
# shortcut: jobs and limits live in memory, so run one server process. Move them to Redis to run several.
jobs: dict[str, dict] = {}
hits: dict[str, deque] = defaultdict(deque)
probe_slots = asyncio.Semaphore(4)
job_slots = asyncio.Semaphore(MAX_JOBS)


# --- input ---------------------------------------------------------------------------------

def clean_url(url: str) -> str:
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    try:
        parts = urlsplit(url)
        valid = parts.scheme in ("http", "https") and "." in (parts.hostname or "") and not parts.username
        parts.port
    except ValueError:
        valid = False
    if not valid or re.search(r"\s", url):
        raise ValueError("Paste one complete link, such as https://example.com/photo.")
    if BLOCKLIST.exists():
        for line in BLOCKLIST.read_text("utf-8").splitlines():
            entry = line.strip()
            if entry and not entry.startswith("#") and entry in url:
                raise ValueError("This link was blocked after a copyright claim.")
    return url


class ProbeIn(BaseModel):
    url: str = Field(max_length=2048)
    _url = field_validator("url")(clean_url)


class DownloadIn(ProbeIn):
    kind: Literal["video", "audio", "captions", "images"]
    quality: int = Field(0, ge=0, le=20000)
    start: float = Field(0, ge=0)
    end: float | None = Field(None, gt=0, le=24 * 3600)
    language: str = Field("", max_length=40, pattern=r"^[\w.-]*$")
    format: Literal["srt", "vtt", "txt"] = "srt"
    images: list[str] = Field([], max_length=60)

    @field_validator("images")
    @classmethod
    def _images(cls, urls):
        return [clean_url(u) for u in urls]

    @model_validator(mode="after")
    def _complete(self):
        if self.kind == "images" and not self.images:
            raise ValueError("Select at least one photo.")
        if self.kind == "captions" and not self.language:
            raise ValueError("Choose a caption language.")
        if self.kind == "audio" and self.quality not in (128, 320):
            raise ValueError("Choose 128 or 320 kbps.")
        if self.end is not None and self.end <= self.start:
            raise ValueError("The end time must be after the start time.")
        return self


class FeedbackIn(BaseModel):
    email: str = Field(max_length=200)
    message: str = Field(max_length=5000)
    website: str = Field("", max_length=200)  # hidden from people, so only bots fill it in

    @field_validator("email")
    @classmethod
    def _email(cls, value):
        value = value.strip()
        if not re.fullmatch(r"[^\s@<>,;:\"]+@[^\s@<>,;:\"]+\.[^\s@<>,;:\"]+", value):
            raise ValueError("Check your email address, such as name@example.com.")
        return value

    @field_validator("message")
    @classmethod
    def _message(cls, value):
        if len(value.strip()) < 5:
            raise ValueError("Write a short message first.")
        return value.strip()


# --- limits --------------------------------------------------------------------------------

def visitor(request: Request) -> str:
    """The visitor's address. One IPv6 customer owns a whole /64, so count that as one."""
    host = request.client.host if request.client else "unknown"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if ip.version == 6 else host


def limit(request: Request, name: str, most: int, seconds: int = 600) -> str:
    who, now = visitor(request), time.monotonic()
    recent = hits[f"{name} {who}"]
    while recent and recent[0] < now - seconds:
        recent.popleft()
    if len(recent) >= most:
        raise HTTPException(429, "You have reached the limit for now. Please wait a few minutes.")
    recent.append(now)
    return who


# --- worker processes ----------------------------------------------------------------------

def kill(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


async def run_worker(task: dict, seconds: int, on_start=lambda p: None, on_event=lambda e: None) -> dict:
    process = await asyncio.create_subprocess_exec(
        sys.executable, str(ROOT / "worker.py"), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        start_new_session=True, limit=8 * 1024 * 1024)
    on_start(process)
    last = {}
    try:
        async with asyncio.timeout(seconds):
            process.stdin.write(json.dumps(task).encode())
            process.stdin.close()
            async for line in process.stdout:
                last = json.loads(line)
                if "stage" in last:
                    on_event(last)
            await process.wait()
    except TimeoutError:
        return {"error": "This took too long, so we stopped it. Try a lower quality."}
    except (BrokenPipeError, ConnectionResetError):
        return {"error": "Something went wrong. Please try again."}
    finally:
        kill(process)
    return last if "result" in last or "error" in last else {"error": "Something went wrong. Please try again."}


async def run_job(job: dict, task: dict):
    try:
        async with job_slots:
            if job["status"] == "cancelled":
                return
            job.update(status="working", stage="Starting", percent=None)
            outcome = await run_worker({**task, "do": "download", "folder": str(job["folder"])}, JOB_SECONDS,
                                       on_start=lambda p: job.update(process=p), on_event=job.update)
        if job["status"] == "cancelled":
            return
        if "error" in outcome:
            job.update(status="failed", error=outcome["error"])
        else:
            job.update(status="ready", stage="Ready", percent=100, **outcome["result"])
    except Exception:
        job.update(status="failed", error="Something went wrong. Please try again.")
        raise
    finally:
        job["process"] = None
        job["ended"] = time.monotonic()
        if job["status"] != "ready":
            shutil.rmtree(job["folder"], ignore_errors=True)


def sweep():
    now = time.monotonic()
    for key, job in list(jobs.items()):
        if job["ended"] and now - job["ended"] > KEEP_SECONDS:
            shutil.rmtree(job["folder"], ignore_errors=True)
            del jobs[key]
    for key, recent in list(hits.items()):
        if not recent or recent[-1] < now - 3600:
            del hits[key]


async def sweep_forever():
    while True:
        await asyncio.sleep(60)
        sweep()


@asynccontextmanager
async def lifespan(_app):
    shutil.rmtree(FILES, ignore_errors=True)
    FILES.mkdir(parents=True, mode=0o700)
    sweeper = asyncio.create_task(sweep_forever())
    yield
    sweeper.cancel()
    for job in jobs.values():
        if job["process"]:
            kill(job["process"])
    shutil.rmtree(FILES, ignore_errors=True)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(ROOT / "templates")
# A new version number on every start, so browsers never keep an old stylesheet.
templates.env.globals.update(site=SITE_NAME, base_url=BASE_URL, tools=TOOLS, guides=GUIDES, version=int(time.time()), max_mb=MAX_FILE_MB)

CSP = ("default-src 'self'; img-src 'self' data: https: http:; object-src 'none'; base-uri 'none'; "
       "form-action 'self'; frame-ancestors 'none'")


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith(("/api/", "/files/")):
        response.headers["X-Robots-Tag"] = "noindex"
        response.headers["Cache-Control"] = "no-store"
    elif request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if request.url.query else "public, max-age=86400"
    return response


# --- API -----------------------------------------------------------------------------------

@app.post("/api/probe")
async def probe(body: ProbeIn, request: Request):
    limit(request, "probe", 30)
    async with probe_slots:
        outcome = await run_worker({"do": "probe", "url": body.url}, PROBE_SECONDS)
    if "error" in outcome:
        raise HTTPException(422, outcome["error"])
    return {"url": body.url, **outcome["result"]}


@app.post("/api/jobs", status_code=202)
async def start(body: DownloadIn, request: Request):
    who = limit(request, "job", 15)
    active = [j for j in jobs.values() if j["status"] in ("waiting", "working")]
    if sum(j["who"] == who for j in active) >= 2:
        raise HTTPException(429, "You already have two downloads running. Wait for one to finish.")
    # Keep room for every running job at full size, plus this one.
    needed = (min(len(active), MAX_JOBS) + 1) * MAX_FILE_MB * 1024 * 1024 * 2
    if len(active) >= MAX_WAITING or shutil.disk_usage(FILES).free < needed:
        raise HTTPException(503, "We are busy right now. Please try again in a few minutes.")
    key = secrets.token_urlsafe(18)
    folder = FILES / key
    folder.mkdir(mode=0o700)
    job = jobs[key] = {"who": who, "folder": folder, "status": "waiting", "stage": "Waiting for a free slot", "percent": None,
                       "error": None, "file": None, "bytes": None, "note": None, "process": None, "ended": None}
    job["task"] = asyncio.create_task(run_job(job, body.model_dump()))
    return {"id": key}


def send_feedback(body: FeedbackIn):
    mail = {"from": f"{SITE_NAME} <onboarding@resend.dev>", "to": [FEEDBACK_TO], "reply_to": body.email,
            "subject": f"{SITE_NAME} feedback from {body.email}", "text": f"{body.message}\n\nFrom: {body.email}"}
    request = urllib.request.Request("https://api.resend.com/emails", json.dumps(mail).encode(), {
        "Authorization": f"Bearer {RESEND_API_KEY}", "Content-Type": "application/json", "User-Agent": SITE_NAME})
    urllib.request.urlopen(request, timeout=20).close()


@app.post("/api/feedback")
async def feedback(body: FeedbackIn, request: Request):
    limit(request, "feedback", 5)
    if body.website:
        return {"sent": True}
    try:
        if not (FEEDBACK_TO and RESEND_API_KEY):
            raise RuntimeError("FEEDBACK_TO or RESEND_API_KEY is not set")
        await asyncio.to_thread(send_feedback, body)
    except Exception as error:
        print(f"Feedback was not sent: {error!r}", file=sys.stderr, flush=True)
        raise HTTPException(503, "The message was not sent. Please try again later.")
    return {"sent": True}


def find(key: str) -> dict:
    if key not in jobs:
        raise HTTPException(404, "This download has expired. Please start it again.")
    return jobs[key]


@app.get("/api/jobs/{key}")
async def status(key: str):
    return {name: find(key)[name] for name in ("status", "stage", "percent", "error", "file", "bytes", "note")}


@app.post("/api/jobs/{key}/cancel")
async def cancel(key: str):
    job = find(key)
    if job["status"] in ("waiting", "working"):
        job["status"] = "cancelled"
        if job["process"]:
            kill(job["process"])
    return {"status": job["status"]}


@app.get("/files/{key}")
async def file(key: str):
    job = find(key)
    if job["status"] != "ready":
        raise HTTPException(404, "This file is not ready.")
    return FileResponse(job["folder"] / job["file"], filename=job["file"], media_type="application/octet-stream")


# --- pages ---------------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {"path": "/", "faq": FAQ})


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots():
    return f"User-agent: *\nDisallow: /api/\nDisallow: /files/\n\nSitemap: {BASE_URL}/sitemap.xml\n"


# Proves to Google Search Console who owns the site. Keep it, or the site loses its verification.
GOOGLE_FILE = "googlebb71424ab3fe1402.html"


@app.get(f"/{GOOGLE_FILE}", response_class=HTMLResponse)
async def google_verification():
    return f"google-site-verification: {GOOGLE_FILE}"


@app.get("/sitemap.xml")
async def sitemap():
    paths = ["/"] + [f"/{slug}" for slug in (*TOOLS, *GUIDES, *LEGAL)]
    urls = "".join(f"<url><loc>{BASE_URL}{path}</loc></url>" for path in paths)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
                    media_type="application/xml")


@app.get("/healthz", response_class=PlainTextResponse)
async def healthz():
    # The deploy workflow waits until its own commit answers here.
    return f"ok {os.environ.get('RENDER_GIT_COMMIT', '')}".strip()


@app.get("/{slug}", response_class=HTMLResponse)
async def page(slug: str, request: Request):
    if tool := TOOLS.get(slug) or GUIDES.get(slug):
        return templates.TemplateResponse(request, "tool.html", {"path": f"/{slug}", "tool": tool})
    if slug in LEGAL:
        return templates.TemplateResponse(request, "legal.html", {"path": f"/{slug}", "page": LEGAL[slug], "slug": slug})
    raise HTTPException(404, "Page not found")


@app.exception_handler(RequestValidationError)
async def invalid(_request, error: RequestValidationError):
    message = error.errors()[0]["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": message}, 400)


@app.exception_handler(StarletteHTTPException)
async def failed(request: Request, error: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": error.detail}, error.status_code)
    return templates.TemplateResponse(request, "error.html", {"path": None, "message": error.detail}, status_code=error.status_code)
