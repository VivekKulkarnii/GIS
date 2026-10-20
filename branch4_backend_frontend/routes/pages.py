"""
pages.py — HTML page routes (server-side rendered via Jinja2).
"""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    """Dashboard landing page."""
    return render_template("index.html")


@pages_bp.route("/about")
def about():
    """About / methodology page."""
    return render_template("about.html")
