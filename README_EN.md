# 91Fetch

English | [简体中文](README.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-f5c542.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab.svg)](https://www.python.org/)
[![Version: 1.9.0](https://img.shields.io/badge/Version-1.9.0-e96b43.svg)](https://github.com/HFPlayAI/91Porn-Fetch/releases)

## About

91Fetch is a Windows desktop app for **91porn-family sites (91PORN / 91PINSE)**: the whole app is a single `91Fetch.exe` (native window via pywebview + WebView2) — no browser tab, no console window. Browse/search videos, stream online (MP4 / HLS through the app's local proxy), download single or batch (resume + global queue), play local files, and keep classic (91porn.com) and pinse (91pinse etc.) site profiles that can be switched in one click.

Based on the upstream project: [https://github.com/ChaosTechDev/91Fetch](https://github.com/ChaosTechDev/91Fetch) with modifications.

## Usage

### 1. Download and run
- Download the single-file **`91Fetch-v1.9.0.exe`** (or newer) from [Releases](https://github.com/HFPlayAI/91Porn-Fetch/releases), put it in a **writable folder** and double-click — Python is not required.
- Requires **64-bit Windows 10/11**; if the WebView2 Runtime is missing, install *Microsoft Edge WebView2 Runtime* once.
- The exe is unsigned: on SmartScreen click "More info → Run anyway".
- Data (catalog, settings, download state, login cookies, videos) lives next to the exe in `downloads/` and `site.json`; keep / copy them when upgrading or moving machines.

### 2. Configure the proxy first (VPN required)
- **A VPN is required.** Before use, set your local proxy in **Settings → Network Proxy** (e.g. `127.0.0.1:7897`) and run "Test connection".
- Crawling, resolving, streaming, downloads, thumbnails and login all go through this proxy.

### 3. Sites and accounts (91PINSE recommended)
- **91PORN (91porn.com) is account-gated**: videos from the last 10 days need a logged-in account; accounts younger than 7 days can watch at most 10 newest videos per day. Log in via Settings → Account (slider captcha) or paste a browser-exported Cookie.
- **91PINSE is recommended**: no login required, streaming and downloads are not affected. Switch sites from the top-bar site selector.
- Download tasks remember their own site, so switching sites does not affect existing tasks.

### 4. Basic usage
- Browse categories on the left; the top-bar search works on every page (title / username / video ID / URL).
- Click a video card to open the player: downloaded files play locally, others stream online; `Space` play/pause, `←/→` seek 5 s, `↑/↓` volume, `Esc` close.
- Right-click a card → Download, or tick cards and click "下载所选".
- Download manager: summary chips (all / downloading / queued / paused / completed / failed) are clickable filters; right-click completed tasks for Play / Open local file, unfinished tasks for Play online / Resume.
- Settings: proxy, download folder, archive layout, parallel downloads, fragments, UI refresh, sites, account.

### 5. Troubleshooting
- Can't log in: make sure the active site is 91porn.com (91PINSE needs no login) and drag the slider piece exactly into the gap; or paste a browser Cookie.
- "注册未满 7 天…今天已达上限": new-account daily limit of 10 newest videos; wait for tomorrow, use an older account, or watch older videos.
- 403 / SSL / interrupted downloads: switch Clash node and resume; keep parallel downloads at 1–2.
- Logs: `downloads/app.log`.

## Edition Differences

- **Windows desktop edition (this repository and its Releases)**: extract the package and run `启动.cmd` for local use. It provides manual browsing, selection, and download queues; it does not include background scheduled downloads, container account login, or NAS-specific paths.
- **Docker edition**: a separate container deployment for NAS/servers, with scheduled downloads, inventory scanning, account login, and container path mappings. Docker files and NAS configuration are not included in this desktop Release.

Both editions share the site parser and download core, but their data directories and deployment methods are separate. Choose the edition that matches your environment and do not copy Docker environment variables or NAS paths into the desktop settings.

## Features

- Browse nine 91porn categories, author pages, and custom listing URLs
- Site-wide search by title or username, or paste a viewkey / video URL to open one video directly
- Cache listing pages locally (first page 5 min, deeper pages 30 min) and prefetch the next page; scrolling to the bottom loads more seamlessly
- Display titles, thumbnails, authors, durations, view counts, and viewkeys
- Click any video card in the catalog to open the popup player: downloaded files play locally and everything else streams online (proxied MP4 with Range, proxied HLS, with seek support); covers show "downloaded / downloading xx% / queued / paused", and a toast appears when a download finishes
- Player keyboard controls: `Space` play/pause (native, single toggle), `←` / `→` seek back/forward 5 seconds, `↑` / `↓` volume, `Esc` close
- Top-bar search and site switcher are always available on every page; the left sidebar stays pinned while content scrolls; confirmations use a centered in-app dialog without a 127.0.0.1 title
- Top-bar "使用说明" (Help) button opens a centered usage note (configure the local proxy in Settings first; 91PORN is account-limited, 91PINSE is recommended as it needs no login)
- Right-click any video card for a context menu with Play / Download (shows Re-download when a file already exists and disables the item while queued)
- Download tasks are independent of the active site: each task records its site (shown as a 91porn.com / 91pinse badge) and keeps using that site's rules after switching; summary counters (all / downloading / queued / paused / completed / failed) are clickable filters; right-click a completed task for Play / Open local file and an unfinished task for Play online / Resume download
- Account login supports the new slider captcha; videos from the last 10 days require a logged-in session to stream or download (guests can only watch older videos), or paste a browser-exported Cookie in Settings
- Select one or all videos and keep browsing after adding downloads
- Queue additional downloads while another batch is running
- Resolve `.m3u8` and `.mp4` streams with concurrent HLS fragments, retries, and resume support
- Filter downloads by all, incomplete, or completed; select, retry, and remove tasks
- "Download all incomplete" only re-queues the tasks listed in download management (the count is shown on the button and it is disabled at 0); removed tasks and never-downloaded catalog entries are no longer pulled back into the queue
- The bottom-left card shows live active download count, total speed, and queue size, refreshed at the configured interval; **pause / resume** is supported, pausing keeps the `.part` file and resuming continues from the breakpoint
- Stalled connections reconnect automatically: the site throttles per egress IP behind Cloudflare, squeezing a single connection down to tens of KB/s or even 99 B/s without closing TCP. When the real rate stays below 8 KB/s over a 40-second window the transfer is interrupted and resumed from `.part` (up to 2 reconnects), so tasks no longer hang forever at "downloading"
- Signed media URLs (valid for roughly 3 hours) are reused while fresh instead of re-resolving the video page, so restoring dozens of queued tasks does not fire a burst of requests that triggers the site's IP block (`403 error 1106`, lifts by itself in 1–2 minutes)
- Downloads share one **global queue**: every entry point (download selected / download all incomplete / resume / retry one) is capped by the configured parallel count. Set it to 2 and only 2 videos download at a time, the rest wait in order and a new one starts as soon as a slot frees up; a single connection is capped by the site CDN at roughly 150–300 KB/s, so throughput scales with the parallel count
- Nothing starts downloading at launch: tasks interrupted by a shutdown are marked paused and only continue when you click resume; download tasks, progress, and completion state are persisted
- Persist tasks, progress, and completion state; resume interrupted tasks after restart
- Scan the download directory, deduplicate by viewkey, and show downloaded status across categories
- Light and dark themes, list transitions, and partial progress updates
- Custom proxy: enter an address such as `127.0.0.1:7897` and every crawl, resolve, login, and download request goes through it, with a built-in connectivity test
- Site list: add other 91PORN sites, save them, and switch the active site from the top bar or the settings page; already-crawled entries are re-pointed to the new domain
- Local settings for download directory, archive layout, concurrency, and UI refresh interval

## Windows Quick Start

**Desktop app (recommended)**: double-click `91Fetch.exe` in the project folder to open a native window (Windows WebView2 runtime) — no browser tab, no console window. Data lives next to the exe: an exe in the project root reuses the existing `site.json` and `downloads/`; an exe in an empty folder creates `site.json` on first run and runs standalone.

**The whole app is a single exe file**: copy it to another machine and it runs as-is (64-bit Windows 10/11; on rare stripped-down systems install Microsoft Edge WebView2 Runtime once). Catalog and download history are not packed inside the exe — copy `site.json` and `downloads/` too if you want to bring your data along.

Rebuild the exe (install `pyinstaller` first):

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name 91Fetch --paths src `
  --add-data "src/viewkey_batch/static;viewkey_batch/static" --add-data "site.example.json;." `
  --collect-all webview --collect-all yt_dlp --collect-all imageio_ffmpeg --collect-submodules uvicorn `
  src/viewkey_batch/desktop.py
```

The build lands in `dist/91Fetch.exe` and runs from any folder.

Development mode (Windows 10/11 + Python 3.11 or newer): `启动.cmd` creates `.venv`, installs dependencies and opens the desktop window; or manually:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
Copy-Item site.example.json site.json
.\.venv\Scripts\python.exe -m viewkey_batch.desktop   # desktop window
.\.venv\Scripts\python.exe -m viewkey_batch.web       # local web mode (development)
```

Application data is stored in `downloads/` by default, with videos in `downloads/videos/`. The video directory and archive layout can be changed in Settings. Keep `downloads/` when upgrading.

## Site Configuration and Rate Limits

`启动.cmd` creates `site.json` from `site.example.json` on first run. Edit it to adjust category URLs, request interval, jitter, retries, and backoff settings.

### Rule profiles (multiple site structures)

Mirror sites do not share one page structure, so switching the host alone would scrape nothing. Two rule profiles ship built in:

| Profile | Video page | Stream source | Applies to |
| --- | --- | --- | --- |
| `classic` | `/view_video.php?viewkey=xxx` | Inline in the detail page (`strencode2(...)`) | 91porn and mirrors with the same layout |
| `pinse` | `/v/475058` (ID in the path) | `POST /api/videos/<id>/playback` returning an m3u8 | 91pinse and mirrors with the same layout |

- The site list stores a `profile` plus the full `rules` for every entry in `downloads/sites.json`. Switching a site replaces the whole `site.json`, so keys that only exist in the previous profile are dropped instead of leaking into the new one.
- Adding a site with "auto detect" picks the profile from the hostname (anything containing `pinse` uses `pinse`) and falls back to `classic`.
- Categories the active site does not have are greyed out in the sidebar.
- `pinse`-style sites serve HLS with MPEG-TS segments; `imageio-ffmpeg` (bundled ffmpeg) remuxes them to standard MP4 without re-encoding. Without that dependency the file is kept as `.ts`, playable in VLC / PotPlayer / mpv.
- A new layout only needs a new entry in `src/viewkey_batch/profiles.py` (card selectors, how the ID is derived, how the stream is resolved); no parser changes required.

Requests are rate-limited by default. The client backs off on `429` and `5xx` responses and stops the current task when it detects a challenge page. Category browsing establishes a site session and adds a cache-busting query value to prevent stale cross-category results. Media pages are resolved again before each download to refresh expiring CDN URLs.

## Command Line

```powershell
91fetch crawl --category latest --max-pages 10
91fetch crawl --author AUTHOR_ID
91fetch download --workers 2 --fragments 4
91fetch run --category featured --workers 2 --fragments 4
```

The web interface is the default workflow. The CLI is intended for one-off scripted tasks.

## License

91Fetch is released under the [MIT License](LICENSE). You may use, copy, modify, merge, publish, distribute, sublicense, and sell copies of the software, provided that the copyright and license notices remain in copies or substantial portions of the software. The software is provided as-is without warranty.

Users are responsible for confirming that they may save downloaded content and for complying with the target site's terms and applicable local rules.
