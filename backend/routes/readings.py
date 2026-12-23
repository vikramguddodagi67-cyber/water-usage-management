"""Water meter reading submission, usage history filtering, deletion, and CSV export."""

import csv
import io
from datetime import date

from flask import (
    Blueprint,
    Response,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.db import repositories
from backend.services import auth_service, water_service

readings_bp = Blueprint("readings", __name__)


@readings_bp.route("/readings/new", methods=["GET", "POST"])
@auth_service.login_required
def new_reading():
    """Display and process the water meter reading form."""
    latest = repositories.get_latest_reading_for_user(g.current_user["id"])
    suggested_prev = f"{latest['current_reading']:.2f}" if latest else "0.00"
    today_iso = date.today().isoformat()

    form_data = {
        "previous_reading": suggested_prev,
        "current_reading": "",
        "reading_date": today_iso,
        "notes": "",
    }

    if request.method == "POST":
        if not auth_service.validate_csrf_token():
            flash("Invalid security token. Please try again.", "danger")
            return redirect(url_for("readings.new_reading"))

        form_data = {
            "previous_reading": request.form.get("previous_reading", ""),
            "current_reading": request.form.get("current_reading", ""),
            "reading_date": request.form.get("reading_date", today_iso),
            "notes": request.form.get("notes", ""),
        }
        success, message, result = water_service.record_meter_reading(
            user=g.current_user,
            previous_raw=form_data["previous_reading"],
            current_raw=form_data["current_reading"],
            reading_date_raw=form_data["reading_date"],
            notes=form_data["notes"],
        )
        if success:
            flash(message, "success")
            if result and result.get("alert"):
                alert = result["alert"]
                category = "danger" if alert["alert_type"] == "exceeded" else "warning"
                flash(alert["message"], category)
            return redirect(url_for("dashboard.index"))
        flash(message, "danger")

    return render_template(
        "dashboard/meter_reading.html",
        form_data=form_data,
        latest_reading=latest,
        active_nav="new_reading",
    )


@readings_bp.route("/history")
@auth_service.login_required
def history():
    """Render searchable/filterable water usage history for the signed-in user."""
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    query = request.args.get("q", "").strip().lower()

    readings = repositories.get_readings_for_user(
        user_id=g.current_user["id"],
        start_date=start_date or None,
        end_date=end_date or None,
    )
    if query:
        readings = [
            r
            for r in readings
            if query in (r.get("notes") or "").lower() or query in r["reading_date"]
        ]

    filtered_total = round(sum(r["consumption_liters"] for r in readings), 2)
    filtered_avg = round(filtered_total / len(readings), 2) if readings else 0.0

    return render_template(
        "dashboard/history.html",
        readings=readings,
        filtered_total=filtered_total,
        filtered_avg=filtered_avg,
        start_date=start_date,
        end_date=end_date,
        query=query,
        active_nav="history",
    )


@readings_bp.route("/readings/<int:reading_id>/delete", methods=["POST"])
@auth_service.login_required
def delete_reading(reading_id: int):
    """Delete a user's meter reading."""
    if not auth_service.validate_csrf_token():
        flash("Invalid security token.", "danger")
        return redirect(url_for("readings.history"))

    existing = repositories.get_reading_by_id(reading_id, g.current_user["id"])
    if existing is None:
        flash("Meter reading not found.", "warning")
        return redirect(url_for("readings.history"))

    repositories.delete_reading(reading_id, g.current_user["id"])
    flash("Meter reading removed from history.", "info")
    return redirect(url_for("readings.history"))


@readings_bp.route("/history/export")
@auth_service.login_required
def export_csv():
    """Export the user's filtered water usage history as CSV."""
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    readings = repositories.get_readings_for_user(
        user_id=g.current_user["id"],
        start_date=start_date or None,
        end_date=end_date or None,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Reading ID",
        "Reading Date",
        "Previous Reading (L)",
        "Current Reading (L)",
        "Consumption (L)",
        "Notes",
    ])
    for r in readings:
        writer.writerow([
            r["id"],
            r["reading_date"],
            f"{r['previous_reading']:.2f}",
            f"{r['current_reading']:.2f}",
            f"{r['consumption_liters']:.2f}",
            r.get("notes", ""),
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=water_usage_history.csv"},
    )
