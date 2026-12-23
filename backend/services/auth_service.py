"""Authentication, authorization, and lightweight CSRF utilities."""

from __future__ import annotations

import re
import secrets
from functools import wraps
from typing import Any, Callable

from flask import abort, current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from backend.db import repositories

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def generate_csrf_token() -> str:
    """Return a per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token() -> bool:
    """Verify submitted CSRF token against the session token."""
    if current_app.config.get("TESTING"):
        return True
    session_token = session.get("_csrf_token")
    submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    return bool(session_token and submitted and secrets.compare_digest(session_token, submitted))


def load_logged_in_user() -> None:
    """Populate g.current_user from the session before each request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.current_user = None
        return
    user = repositories.get_user_by_id(int(user_id))
    if user is None or not user["is_active"]:
        session.clear()
        g.current_user = None
        return
    g.current_user = user


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated user for a route."""

    @wraps(view)
    def wrapped_view(*args: Any, **kwargs: Any) -> Any:
        if g.get("current_user") is None:
            flash("Please sign in to access your water dashboard.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated administrator for a route."""

    @wraps(view)
    @login_required
    def wrapped_view(*args: Any, **kwargs: Any) -> Any:
        if g.current_user.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view


def register_user(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    household_name: str,
    monthly_limit_raw: str,
) -> tuple[bool, str, int | None]:
    """Validate and register a new user account."""
    full_name = full_name.strip()
    email = email.strip().lower()
    household_name = household_name.strip() or "Main Household"

    if not full_name or len(full_name) < 2:
        return False, "Full name must be at least 2 characters.", None
    if not EMAIL_REGEX.match(email):
        return False, "Please enter a valid email address.", None
    if len(password) < 6:
        return False, "Password must be at least 6 characters long.", None
    if password != confirm_password:
        return False, "Passwords do not match.", None

    try:
        monthly_limit = float(monthly_limit_raw) if monthly_limit_raw.strip() else float(
            current_app.config["DEFAULT_MONTHLY_LIMIT_LITERS"]
        )
    except ValueError:
        return False, "Monthly water limit must be a valid number.", None

    if monthly_limit <= 0 or monthly_limit > 1_000_000:
        return False, "Monthly water limit must be between 1 and 1,000,000 liters.", None

    if repositories.get_user_by_email(email) is not None:
        return False, "An account with this email already exists.", None

    password_hash = generate_password_hash(password)
    user_id = repositories.create_user(
        full_name=full_name,
        email=email,
        password_hash=password_hash,
        household_name=household_name,
        monthly_limit_liters=round(monthly_limit, 2),
        role="user",
    )
    return True, "Account created successfully! Please sign in.", user_id


def authenticate_user(email: str, password: str) -> tuple[bool, str, dict[str, Any] | None]:
    """Verify email and password credentials."""
    email = email.strip().lower()
    if not email or not password:
        return False, "Email and password are required.", None

    user = repositories.get_user_by_email(email)
    if user is None or not check_password_hash(user["password_hash"], password):
        return False, "Invalid email or password.", None

    if not user["is_active"]:
        return False, "Your account has been deactivated. Please contact an administrator.", None

    return True, f"Welcome back, {user['full_name']}!", user
