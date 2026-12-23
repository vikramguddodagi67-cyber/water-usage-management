"""JSON API routes used by Chart.js visualizations."""

from flask import Blueprint, g, jsonify

from backend.services import auth_service, water_service

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/dashboard-charts")
@auth_service.login_required
def user_charts():
    """Return user dashboard chart datasets as JSON."""
    metrics = water_service.compute_user_dashboard_metrics(g.current_user)
    return jsonify({
        "charts": metrics["charts"],
        "current_month_consumption": metrics["current_month_consumption"],
        "monthly_limit": metrics["monthly_limit"],
        "remaining_liters": metrics["remaining_liters"],
    })


@api_bp.route("/admin-charts")
@auth_service.admin_required
def admin_charts():
    """Return admin dashboard chart datasets as JSON."""
    metrics = water_service.compute_admin_dashboard_metrics()
    return jsonify({"charts": metrics["charts"]})
