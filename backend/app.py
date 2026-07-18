import os
import random
import re
import uuid
from urllib.parse import parse_qs, urlparse

import requests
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

IP_ECHO_URL = os.environ.get("IP_ECHO_URL", "https://api.ipify.org?format=json")
PROXY_TIMEOUT = float(os.environ.get("PROXY_TIMEOUT", "6"))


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


def detect_egress_ip(proxy):
    """Return the real outbound IP seen when routing through `proxy`, or None.

    Makes a single request to IP_ECHO_URL through the proxy. The response may be
    JSON ({"ip": ...}) or a bare IP string.
    """
    try:
        resp = requests.get(
            IP_ECHO_URL,
            proxies={"http": proxy, "https": proxy},
            timeout=PROXY_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return None
    text = resp.text.strip()
    try:
        return resp.json().get("ip") or None
    except ValueError:
        return text or None


def create_app():
    app = Flask(__name__, static_folder=None)
    CORS(app)

    proxies = _load_proxies()
    state = {"proxy_index": 0, "egress_cache": {}}

    def egress_ip_for(proxy):
        cache = state["egress_cache"]
        if proxy not in cache:
            cache[proxy] = detect_egress_ip(proxy)
        return cache[proxy]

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
        video_id = extract_video_id(url)
        instances = []
        for i in range(max_instances):
            proxy = get_next_proxy()
            if proxy:
                egress = egress_ip_for(proxy)
                verified = egress is not None
                ip = egress or (urlparse(proxy).hostname or proxy)
            else:
                ip = _mock_ip()
                verified = False
            instances.append(
                {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "embedUrl": embed_url,
                    "videoId": video_id,
                    "launchUrl": url,
                    "device": DEVICES[i % len(DEVICES)],
                    "ip": ip,
                    "proxyUsed": "Yes" if proxy else "No",
                    "verified": verified,
                }
            )

        message = (
            f"Routing through {len(proxies)} proxy(ies) - each instance has a real egress IP"
            if proxies
            else "No proxies configured - each instance uses a simulated IP"
        )
        return jsonify(
            {
                "success": True,
                "total": len(instances),
                "instances": instances,
                "message": message,
            }
        )

    @app.get("/api/proxies")
    def list_proxies():
        """Health-check: report each configured proxy and its verified egress IP."""
        results = []
        for proxy in proxies:
            egress = egress_ip_for(proxy)
            results.append(
                {
                    "proxy": urlparse(proxy).hostname or proxy,
                    "egressIp": egress,
                    "reachable": egress is not None,
                }
            )
        return jsonify({"count": len(proxies), "proxies": results})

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
