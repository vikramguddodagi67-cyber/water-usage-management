"""WSGI entry point for local development and production servers (e.g. Gunicorn in Docker)."""

import os

from backend import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
