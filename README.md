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
- `PROXIES` — optional comma-separated list of proxies to rotate through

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
