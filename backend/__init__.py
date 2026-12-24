"""Flask application factory, error handlers, and CLI utilities."""

from __future__ import annotations

import os
from pathlib import Path

import click
from flask import Flask, g, render_template
from werkzeug.security import generate_password_hash

from backend.config import Config
from backend.db import close_db, init_db, repositories
from backend.routes import (
    admin_bp,
    api_bp,
    auth_bp,
    dashboard_bp,
    public_bp,
    readings_bp,
)
from backend.services.auth_service import generate_csrf_token, load_logged_in_user


def create_app(config_class: type[Config] = Config) -> Flask:
    """Create and configure the Flask application instance."""
    project_root = Path(__file__).resolve().parent.parent
    template_dir = project_root / "frontend" / "templates"
    static_dir = project_root / "frontend" / "static"

    app = Flask(
        __name__,
        template_folder=str(template_dir),
        static_folder=str(static_dir),
    )
    app.config.from_object(config_class)

    # Register request lifecycle hooks
    app.before_request(load_logged_in_user)
    app.teardown_appcontext(close_db)

    # Initialize database tables automatically on startup (idempotent for SQLite and MySQL)
    with app.app_context():
        if app.config["DB_BACKEND"] in ("sqlite", "mysql"):
            init_db(app)

    # Expose template helpers consistently across all pages
    @app.context_processor
    def inject_template_globals() -> dict:
        return {
            "current_user": g.get("current_user"),
            "csrf_token": generate_csrf_token,
        }

    # Register modular Blueprints
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(readings_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_err):
        return render_template("errors/500.html"), 500

    # CLI Commands for setup & Phase 2 automation
    @app.cli.command("init-db")
    def init_db_command() -> None:
        """Create database tables for the configured backend."""
        init_db(app)
        click.echo(f"Initialized database schema ({app.config['DB_BACKEND']}).")

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True, help="Administrator full name")
    @click.option("--email", prompt=True, help="Administrator email address")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Administrator password",
    )
    def create_admin_command(name: str, email: str, password: str) -> None:
        """Create an administrator account securely via CLI."""
        existing = repositories.get_user_by_email(email)
        if existing is not None:
            click.echo(f"User with email {email} already exists.", err=True)
            raise SystemExit(1)

        repositories.create_user(
            full_name=name.strip(),
            email=email.strip().lower(),
            password_hash=generate_password_hash(password),
            household_name="Municipal Admin Office",
            monthly_limit_liters=float(app.config["DEFAULT_MONTHLY_LIMIT_LITERS"]),
            role="admin",
        )
        click.echo(f"Created administrator account for {email.strip().lower()}.")

    @app.cli.command("seed-demo")
    @click.option(
        "--password",
        default=lambda: os.getenv("DEMO_ACCOUNT_PASSWORD", ""),
        prompt="Password for generated demo accounts",
        hide_input=True,
        confirmation_prompt=True,
        help="Password applied to generated demo accounts",
    )
    def seed_demo_command(password: str) -> None:
        """Seed sample household accounts and meter readings for demonstration."""
        from datetime import date, timedelta

        if len(password) < 6:
            click.echo("Password must be at least 6 characters.", err=True)
            raise SystemExit(1)

        init_db(app)
        demo_accounts = [
            ("Admin Coordinator", "admin@aquapulse.local", "admin", "SDG 6 Monitoring Desk", 5000.0),
            ("Aarav Sharma", "aarav@aquapulse.local", "user", "Greenview Apt 4B", 3000.0),
            ("Meera Nair", "meera@aquapulse.local", "user", "Lakewood Villa 12", 2500.0),
        ]

        today = date.today()
        created = 0
        for full_name, email, role, household, limit_val in demo_accounts:
            if repositories.get_user_by_email(email) is not None:
                continue
            uid = repositories.create_user(
                full_name=full_name,
                email=email,
                password_hash=generate_password_hash(password),
                household_name=household,
                monthly_limit_liters=limit_val,
                role=role,
            )
            created += 1
            if role == "user":
                # Create 4 realistic chronological readings
                base = 10000.0 if "aarav" in email else 5200.0
                offsets = [(-45, 720.0), (-25, 810.0), (-10, 1450.0), (-2, 1680.0)]
                prev = base
                for day_offset, delta in offsets:
                    curr = prev + delta
                    r_date = (today + timedelta(days=day_offset)).isoformat()
                    rid = repositories.create_reading(
                        user_id=uid,
                        previous_reading=prev,
                        current_reading=curr,
                        consumption_liters=delta,
                        reading_date=r_date,
                        notes="Routine meter check",
                    )
                    prev = curr
                    if day_offset == -2 and "aarav" in email:
                        repositories.create_alert(
                            user_id=uid,
                            reading_id=rid,
                            alert_type="exceeded",
                            message=(
                                f"Water limit exceeded for {today.strftime('%Y-%m')}: "
                                f"3,130.0 L used vs {limit_val:,.1f} L limit."
                            ),
                            monthly_consumption=3130.0,
                            monthly_limit=limit_val,
                        )
        click.echo(f"Demo seed complete ({created} new accounts created).")

    return app
