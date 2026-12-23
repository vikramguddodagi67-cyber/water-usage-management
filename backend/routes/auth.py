"""Authentication routes: user registration, login, and logout."""

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from backend.services import auth_service

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new household/user account."""
    if g.get("current_user") is not None:
        return redirect(url_for("dashboard.index"))

    form_data = {
        "full_name": "",
        "email": "",
        "household_name": "",
        "monthly_limit_liters": "3000",
    }

    if request.method == "POST":
        if not auth_service.validate_csrf_token():
            flash("Invalid security token. Please try submitting the form again.", "danger")
            return redirect(url_for("auth.register"))

        form_data = {
            "full_name": request.form.get("full_name", ""),
            "email": request.form.get("email", ""),
            "household_name": request.form.get("household_name", ""),
            "monthly_limit_liters": request.form.get("monthly_limit_liters", "3000"),
        }
        success, message, _user_id = auth_service.register_user(
            full_name=form_data["full_name"],
            email=form_data["email"],
            password=request.form.get("password", ""),
            confirm_password=request.form.get("confirm_password", ""),
            household_name=form_data["household_name"],
            monthly_limit_raw=form_data["monthly_limit_liters"],
        )
        if success:
            flash(message, "success")
            return redirect(url_for("auth.login"))
        flash(message, "danger")

    return render_template("auth/register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user or admin."""
    if g.get("current_user") is not None:
        return redirect(url_for("dashboard.index"))

    email_value = ""
    if request.method == "POST":
        if not auth_service.validate_csrf_token():
            flash("Invalid security token. Please try signing in again.", "danger")
            return redirect(url_for("auth.login"))

        email_value = request.form.get("email", "")
        password = request.form.get("password", "")
        success, message, user = auth_service.authenticate_user(email_value, password)
        if success and user is not None:
            session.clear()
            session["user_id"] = user["id"]
            flash(message, "success")
            next_path = request.args.get("next", "")
            if next_path.startswith("/") and not next_path.startswith("//"):
                return redirect(next_path)
            if user["role"] == "admin":
                return redirect(url_for("admin.index"))
            return redirect(url_for("dashboard.index"))
        flash(message, "danger")

    return render_template("auth/login.html", email=email_value)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """End the user's authenticated session."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("public.landing"))

    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("public.landing"))
