import os
import random
import re
import uuid
from urllib.parse import parse_qs, urlparse

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

DEVICES = [
    "Windows 11 · Chrome",
    "macOS · Safari",
    "Android · Chrome",
    "iPhone · Safari",
    "Linux · Firefox",
    "iPad · Safari",
    "Windows 10 · Edge",
    "Android TV · Chrome",
]


def _load_proxies():
    raw = os.environ.get("PROXIES", "")
    return [p.strip() for p in raw.split(",") if p.strip()]


def extract_video_id(url):
    """Return the YouTube video id from common URL formats, or None."""
    if not url:
        return None
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower().replace("www.", "")

    if host == "youtu.be":
        return parsed.path.lstrip("/").split("/")[0] or None
    if host in ("youtube.com", "m.youtube.com", "music.youtube.com"):
        if parsed.path == "/watch":
            vid = parse_qs(parsed.query).get("v", [None])[0]
            if vid:
                return vid
        match = re.match(r"^/(embed|shorts|v|live)/([^/?#]+)", parsed.path)
        if match:
            return match.group(2)
    return None


def build_embed_url(url):
    """Convert any supported video URL into an embeddable, autoplaying URL."""
    vid = extract_video_id(url)
    if vid:
        return (
            f"https://www.youtube.com/embed/{vid}"
            "?autoplay=1&mute=1&playsinline=1&rel=0"
        )
    # Fall back to the raw URL so non-YouTube links still render in the iframe.
    return url


def _mock_ip():
    return ".".join(str(random.randint(1, 254)) for _ in range(4))


def create_app():
    app = Flask(__name__, static_folder=None)
    CORS(app)

    proxies = _load_proxies()
    state = {"proxy_index": 0}

    def get_next_proxy():
        if not proxies:
            return None
        proxy = proxies[state["proxy_index"] % len(proxies)]
        state["proxy_index"] += 1
        return proxy

    @app.post("/api/launch")
    def launch():
        data = request.get_json(silent=True) or {}
        url = data.get("url")
        count = data.get("count")

        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 0

        if not url or count < 1:
            return jsonify({"error": "URL and count are required"}), 400

        max_instances = min(count, 15)
        embed_url = build_embed_url(url)
        instances = []
        for i in range(max_instances):
            proxy = get_next_proxy()
            # When a proxy is configured, surface its host as the "IP"; otherwise mock one.
            if proxy:
                ip = urlparse(proxy).hostname or proxy
            else:
                ip = _mock_ip()
            instances.append(
                {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "embedUrl": embed_url,
                    "launchUrl": url,
                    "device": DEVICES[i % len(DEVICES)],
                    "ip": ip,
                    "proxyUsed": "Yes" if proxy else "No",
                }
            )

        message = (
            f"Using rotating proxies ({len(proxies)} available)"
            if proxies
            else "Running without proxies - each instance uses a simulated IP"
        )
        return jsonify(
            {
                "success": True,
                "total": len(instances),
                "instances": instances,
                "message": message,
            }
        )

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def frontend_files(filename):
        return send_from_directory(FRONTEND_DIR, filename)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port)
