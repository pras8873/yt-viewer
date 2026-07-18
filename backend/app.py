import os
import uuid

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")


def _load_proxies():
    raw = os.environ.get("PROXIES", "")
    return [p.strip() for p in raw.split(",") if p.strip()]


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
        instances = []
        for _ in range(max_instances):
            proxy = get_next_proxy()
            instances.append(
                {
                    "id": str(uuid.uuid4()),
                    "url": url,
                    "proxyUsed": "Yes" if proxy else "No",
                    "launchUrl": url,
                }
            )

        message = (
            f"Using rotating proxies ({len(proxies)} available)"
            if proxies
            else "Running without proxies - all instances use server IP"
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
