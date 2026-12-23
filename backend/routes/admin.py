"""Admin dashboard routes for user management and system-wide water monitoring."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from backend.db import repositories
from backend.services import auth_service, water_service

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@auth_service.admin_required
def index():
    """Render the administrator overview and user management console."""
    search = request.args.get("q", "").strip().lower()
    metrics = water_service.compute_admin_dashboard_metrics()
    if search:
        metrics["users"] = [
            u
            for u in metrics["users"]
            if search in u["full_name"].lower()
            or search in u["email"].lower()
            or search in u["household_name"].lower()
        ]
    return render_template(
        "admin/index.html",
        metrics=metrics,
        search=search,
        active_nav="admin",
    )


@admin_bp.route("/users/<int:user_id>/limit", methods=["POST"])
@auth_service.admin_required
def update_user_limit(user_id: int):
    """Update any user's monthly water usage limit."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("admin.index"))

    target_user = repositories.get_user_by_id(user_id)
    if target_user is None:
        flash("User not found.", "warning")
        return redirect(url_for("admin.index"))

    success, message = water_service.update_user_monthly_limit(
        user=target_user,
        limit_raw=request.form.get("monthly_limit_liters", ""),
    )
    flash(f"{target_user['full_name']}: {message}", "success" if success else "danger")
    return redirect(url_for("admin.index"))


@admin_bp.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@auth_service.admin_required
def toggle_user_status(user_id: int):
    """Activate or deactivate a user account (cannot deactivate self)."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("admin.index"))

    if user_id == g.current_user["id"]:
        flash("You cannot deactivate your own administrator account.", "warning")
        return redirect(url_for("admin.index"))

    target_user = repositories.get_user_by_id(user_id)
    if target_user is None:
        flash("User not found.", "warning")
        return redirect(url_for("admin.index"))

    new_status = not target_user["is_active"]
    repositories.update_user_status(user_id, new_status)
    state_label = "activated" if new_status else "deactivated"
    flash(f"Account for {target_user['full_name']} has been {state_label}.", "info")
    return redirect(url_for("admin.index"))
