"""Authenticated user dashboard, water limit updates, and alert acknowledgement."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from backend.db import repositories
from backend.services import auth_service, water_service

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@auth_service.login_required
def index():
    """Render the user's SaaS water consumption dashboard."""
    metrics = water_service.compute_user_dashboard_metrics(g.current_user)
    return render_template(
        "dashboard/index.html",
        metrics=metrics,
        active_nav="dashboard",
    )


@dashboard_bp.route("/limit", methods=["POST"])
@auth_service.login_required
def update_limit():
    """Update the authenticated user's monthly water usage limit."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("dashboard.index"))

    success, message = water_service.update_user_monthly_limit(
        user=g.current_user,
        limit_raw=request.form.get("monthly_limit_liters", ""),
    )
    flash(message, "success" if success else "danger")
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/alerts/<int:alert_id>/ack", methods=["POST"])
@auth_service.login_required
def acknowledge_alert(alert_id: int):
    """Mark an alert notification as acknowledged for the current user."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("dashboard.index"))

    repositories.acknowledge_alert(alert_id=alert_id, user_id=g.current_user["id"])
    flash("Alert acknowledged.", "info")
    return redirect(url_for("dashboard.index"))
