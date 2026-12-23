"""Public routes: landing page, public conservation tips, and health check."""

from flask import Blueprint, g, jsonify, render_template

from backend.services.water_service import CONSERVATION_TIPS

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def landing():
    """Render the SDG 6 project landing page."""
    return render_template("public/landing.html")


@public_bp.route("/tips")
def tips():
    """Render water conservation tips (uses dashboard layout when authenticated)."""
    categories = sorted({tip["category"] for tip in CONSERVATION_TIPS})
    if g.get("current_user") is not None:
        return render_template(
            "dashboard/tips.html",
            tips=CONSERVATION_TIPS,
            categories=categories,
            active_nav="tips",
        )
    return render_template(
        "public/tips.html",
        tips=CONSERVATION_TIPS,
        categories=categories,
    )


@public_bp.route("/health")
def health():
    """Container/CI readiness health check endpoint."""
    return jsonify({"status": "ok", "service": "water-usage-management"}), 200
