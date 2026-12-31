# Downly

**Live demo:** https://downly-eqvx.onrender.com (free server: the first visit can take a minute, and YouTube blocks it)

Paste a link and save the video or photos in the highest quality the source offers. No sign-up and no pop-ups.

![Downly home page](docs/home.png)

## Features

| Tool | What it does |
| --- | --- |
| Video downloader | MP4 with sound, up to 4K or 8K when the source has it, with the file size shown first |
| Image downloader | Finds the photos on a page, largest version first, and saves several as one ZIP |
| Thumbnail downloader | The largest cover image of a video |
| Video to MP3 | 320 or 128 kbps |
| Caption downloader | SRT, VTT or plain text |
| Video trimmer | Saves only the part between two times, without losing quality |

Also: light and dark mode, mobile layout, keyboard and screen reader support, and a feedback form that sends an email.

## Screenshots

**Video: choose a quality**

![Quality choices for a video](docs/video.png)

**Photos: pick several and save one ZIP**

![Photos found on a page, with two selected](docs/photos.png)

**Mobile, dark mode**

<img src="docs/mobile.png" width="280" alt="Home page on a phone in dark mode"> <img src="docs/mobile-video.png" width="280" alt="Video result on a phone in dark mode">

The sample video is [Big Buck Bunny](https://peach.blender.org/) (CC BY 3.0, Blender Foundation). The sample photos are from [NASA](https://www.nasa.gov/image-of-the-day/).

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/), [ffmpeg](https://ffmpeg.org/) and [Deno](https://deno.com/).

```bash
git clone https://github.com/hamza-mazhar/Downly.git
cd Downly
uv run uvicorn app:app --port 8000
```

Open http://localhost:8000. Run the tests with `uv run pytest`.

## Chrome extension

Point at a video on any website and click the small Downly icon. The video's link opens in Downly, and the best quality that the server accepts downloads by itself.

![The Downly icon on a web video](docs/extension.png)

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose the `extension` folder.

Click Downly in the Chrome toolbar, or press `Alt+Shift+D`, to open its menu. The switch turns the icon off or on in every tab. **Download from this page** sends the current page, for sites where the icon does not appear.

- It reads no pages in the background and sends nothing until you click. A click sends only the link.
- If Downly runs on your computer, the extension uses that copy for every site. On a Mac, double-click `start.command` to start it. Otherwise it uses the live site.
- YouTube works only with the copy on your computer, because YouTube blocks the live server.
- On Google Photos, open a photo or video first. The icon starts Google's own download, so private items work.
- The Chrome Web Store [rejects extensions](https://developer.chrome.com/docs/webstore/troubleshooting) that help to download YouTube videos. `python3 store/build.py` makes a version without YouTube for the store. The texts for the form are in `store/listing.md`.
- For your own server, change the address in `extension/background.js` and `extension/manifest.json`.

## Put it online for free

| Host | Free plan | Good for |
| --- | --- | --- |
| [Oracle Cloud Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | 2 CPUs, 12 GB memory, 10 TB traffic a month. Sign-up asks for a bank card | The real site, with 4K video |
| [Render](https://render.com/docs/free) | 0.1 CPU, 512 MB memory, little traffic. Sleeps after 15 minutes without visitors | A quick try-out with small files |

Vercel, Netlify and GitHub Pages cannot run it: downloads take minutes and need ffmpeg and disk space.

### Oracle Cloud

1. Create an account and choose a home region near your visitors. It cannot be changed later.
2. Create an instance: image **Ubuntu 24.04**, shape **VM.Standard.A1.Flex** with 2 OCPUs and 12 GB memory, a public IPv4 address, and a boot volume of 100 GB.
3. Under **Advanced options**, **Cloud-init script**, paste this with your own values:

   ```bash
   #!/bin/bash
   export FEEDBACK_TO="you@example.com" RESEND_API_KEY="re_..."
   curl -fsSL https://raw.githubusercontent.com/hamza-mazhar/Downly/main/setup.sh | bash
   ```

4. In the instance's subnet, open the security list and add ingress rules for TCP ports 80 and 443 from `0.0.0.0/0`.
5. After about 10 minutes, open `https://<public IP>.sslip.io`, for example `https://203.0.113.7.sslip.io`.

For your own domain, point its `A` record to the IP address, change `DOMAIN` in `/opt/downly/.env`, and run `docker compose up -d` in that folder.

The same script works on any Ubuntu server.

### Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/hamza-mazhar/Downly)

Files are limited to 200 MB there.

### Automatic deploys

Every push to `main` runs the tests and builds the Docker image on GitHub. If both pass, GitHub asks Render to deploy the newest commit and waits until the live site runs it. Set it up once:

1. In Render, open the service, then **Settings**, and copy the **Deploy Hook** address. Treat it like a password.
2. On GitHub, open **Settings**, **Secrets and variables**, **Actions**, **New repository secret**. Name it `RENDER_DEPLOY_HOOK` and paste the address.

The **Actions** tab shows each run. **Deployments** on the repository's front page shows what is live. For your own copy, change the site address in `.github/workflows/check.yml`.

### Feedback form

1. Sign up at [resend.com](https://resend.com) with the address that should receive the feedback, and create an API key.
2. Set `FEEDBACK_TO` to that address and `RESEND_API_KEY` to the key, on the server only.

Messages arrive with the sender's address, so you can answer with Reply. Your address is never shown on the site.

### Settings

| Name | Meaning |
| --- | --- |
| `DOMAIN` | The site's address, without `https://` |
| `FEEDBACK_TO`, `RESEND_API_KEY` | Where feedback goes, and the key that sends it |
| `MAX_FILE_MB`, `MAX_VIDEO_MINUTES`, `MAX_JOBS` | Limits for one file, one video and simultaneous downloads |

### Keep it working

- Sites change often. Update yt-dlp with `uv lock --upgrade-package yt-dlp`, then build again.
- To block a link after a copyright claim, add it to `blocklist.txt`. No restart is needed.
- Run one server process only. Jobs and visitor limits are kept in memory.

## How it works

- `app.py`: pages, limits and download jobs (FastAPI)
- `worker.py`: all outbound fetching, in a separate process per request (yt-dlp, ffmpeg, Pillow)
- `content.py`: page text
- `extension/`: the Chrome extension
- `templates/`, `static/`: the site, without a JavaScript framework

Links to private network addresses are refused, also after a redirect. Files are deleted after 20 minutes.

## Known limits

- YouTube blocks many cloud servers, so a hosted copy may fail where a home computer works.
- Posts that need a login, copy-protected videos, playlists and running live streams are not supported.

## Legal

Only save content you own, have permission to use, or may legally keep. Each website's terms also apply. YouTube's terms restrict downloading.
