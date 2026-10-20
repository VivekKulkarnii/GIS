"""
app.py — Flask application entry point.
─────────────────────────────────────────────────────────
Serves the interactive dashboard and REST API endpoints.
Run:  python -m branch4_backend_frontend.app
"""

import os
import sys

# Ensure project root is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from flask import Flask
from flask_cors import CORS

from branch4_backend_frontend.routes.pages import pages_bp
from branch4_backend_frontend.routes.api import api_bp


def create_app() -> Flask:
    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
        template_folder=os.path.join(os.path.dirname(__file__), "templates"),
    )
    CORS(app)

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    return app


if __name__ == "__main__":
    app = create_app()
    print("\nDashboard -> http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)
