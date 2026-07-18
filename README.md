# Multi Video Instance Launcher

A small Flask app that opens multiple browser instances of a given video/stream URL.
The Flask backend also serves the frontend, so a single process runs everything.

## Requirements

- Python 3.9+

## Run locally

```bash
cd backend
cp .env.example .env          # sets PORT=3000
pip install -r requirements.txt
cd ..
python run.py                 # serves API + frontend on http://localhost:3000
```

Then open http://localhost:3000 in your browser, enter a video URL and the number
of instances, and click **Launch**.

### Environment variables

- `PORT` — port to listen on (default `3000`)
- `PROXIES` — optional comma-separated list of proxy URLs (e.g. `http://user:pass@host:port`). Each launched instance is assigned one round-robin, and its **real egress IP** is verified by making a request through it.
- `IP_ECHO_URL` — service used to detect a proxy's egress IP (default `https://api.ipify.org?format=json`)
- `PROXY_TIMEOUT` — seconds to wait when verifying a proxy (default `6`)

### Proxy routing

- With `PROXIES` set, `/api/launch` returns each instance's verified `ip` and `verified: true`; the UI shows a `proxy ✓` badge. Unreachable proxies fall back to the proxy host with `verified: false` (`proxy ✗`).
- Without `PROXIES`, instances get a simulated IP (`verified: false`, `simulated` badge).
- `GET /api/proxies` lists each configured proxy and its detected egress IP — use it as a health check.

Note: the embedded players still stream from the viewer's browser IP. `PROXIES` associates each instance with a real, distinct backend IP; routing actual playback through different IPs would require server-side headless browsers per instance.

## Deploy on DigitalOcean

On a droplet (Ubuntu):

```bash
git clone https://github.com/pras8873/yt-viewer.git
cd yt-viewer/backend
pip install -r requirements.txt
cd ..
gunicorn --chdir backend --bind 0.0.0.0:3000 app:app
```

`gunicorn` is included in `requirements.txt`. Put it behind Nginx (or use the
DigitalOcean App Platform with run command `gunicorn --chdir backend --bind 0.0.0.0:$PORT app:app`).

## Notes

- Proxy rotation is only active if you set the `PROXIES` env var; otherwise all
  instances use the server IP.
- Browsers may block many popups — allow popups for the page.
