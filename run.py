"""Single entrypoint that runs the Flask backend and serves the frontend together.

Usage:
    python run.py

Environment variables:
    PORT     Port to listen on (default: 3000)
    PROXIES  Optional comma-separated list of proxies to rotate through
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

from app import app  # noqa: E402

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    print(f"Server running on http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port)
