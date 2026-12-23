"""Water consumption calculation, limit alerting, and dashboard analytics service."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Any

from flask import current_app

from backend.db import repositories

CONSERVATION_TIPS: list[dict[str, Any]] = [
    {
        "id": 1,
        "category": "Bathroom",
        "title": "Install Low-Flow Aerators & Showerheads",
        "summary": "Reduce tap and shower flow rates without sacrificing water pressure.",
        "savings_liters_day": 35,
        "impact": "High",
        "steps": [
            "Fit 1.5 GPM (5.7 L/min) aerators onto bathroom sink faucets.",
            "Keep showers under 5 minutes using a timer.",
            "Turn off the tap while brushing teeth or shaving.",
        ],
    },
    {
        "id": 2,
        "category": "Leak Detection",
        "title": "Run a Nighttime Water Meter Leak Check",
        "summary": "Catch silent toilet and pipe leaks before they spike your monthly bill.",
        "savings_liters_day": 50,
        "impact": "Critical",
        "steps": [
            "Record your meter reading at night when all taps are shut off.",
            "Compare it first thing in the morning before using any water.",
            "Add food coloring to toilet tanks to check for silent flapper leaks.",
        ],
    },
    {
        "id": 3,
        "category": "Kitchen",
        "title": "Wash Produce in a Basin Instead of Running Water",
        "summary": "Save liters on every meal prep and reuse rinse water for houseplants.",
        "savings_liters_day": 20,
        "impact": "Medium",
        "steps": [
            "Fill a clean bowl to rinse fruits and vegetables.",
            "Run the dishwasher only when completely full.",
            "Keep drinking water chilled in the fridge instead of running the tap until cold.",
        ],
    },
    {
        "id": 4,
        "category": "Laundry",
        "title": "Match Washer Load Size & Run Full Cycles",
        "summary": "Optimizing laundry cycles prevents unnecessary water waste each week.",
        "savings_liters_day": 25,
        "impact": "High",
        "steps": [
            "Wait until you have a full load before running the washing machine.",
            "Select the eco or appropriate water-level setting for smaller loads.",
            "Reuse final rinse water for floor mopping or outdoor cleaning.",
        ],
    },
    {
        "id": 5,
        "category": "Outdoor",
        "title": "Water Gardens Early Morning & Use Drip Irrigation",
        "summary": "Minimize evaporation loss and deliver moisture directly to plant roots.",
        "savings_liters_day": 45,
        "impact": "High",
        "steps": [
            "Water plants before 8:00 AM or after sunset to reduce evaporation.",
            "Apply mulch around garden beds to retain soil moisture.",
            "Use a broom instead of a hose to clean driveways and walkways.",
        ],
    },
    {
        "id": 6,
        "category": "SDG 6 Action",
        "title": "Harvest Rainwater for Non-Potable Uses",
        "summary": "Capture rooftop runoff to offset municipal water consumption.",
        "savings_liters_day": 40,
        "impact": "High",
        "steps": [
            "Install a covered rain barrel beneath roof downspouts with a mesh screen.",
            "Use collected rainwater for gardening and outdoor washing.",
            "Inspect gutters seasonally to keep harvested water clean.",
        ],
    },
]


def _recent_month_keys(count: int = 6, ref_date: date | None = None) -> list[str]:
    """Return the last `count` YYYY-MM strings in chronological order."""
    today = ref_date or date.today()
    year = today.year
    month = today.month
    keys: list[str] = []
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    keys.reverse()
    return keys


def _month_label(ym: str) -> str:
    dt = datetime.strptime(ym, "%Y-%m")
    return dt.strftime("%b %Y")


def evaluate_and_record_alert(
    user: dict[str, Any],
    target_month: str,
    reading_id: int | None = None,
) -> dict[str, Any] | None:
    """Check if the user's consumption in target_month crosses warning or exceeded thresholds."""
    readings = repositories.get_readings_for_user(user["id"])
    monthly_total = sum(
        r["consumption_liters"]
        for r in readings
        if r["reading_date"].startswith(target_month)
    )
    limit = float(user["monthly_limit_liters"])
    if limit <= 0:
        return None

    warning_pct = float(current_app.config["ALERT_WARNING_THRESHOLD_PCT"])
    usage_pct = (monthly_total / limit) * 100.0

    alert_type: str | None = None
    message: str | None = None
    if monthly_total > limit:
        excess = round(monthly_total - limit, 2)
        alert_type = "exceeded"
        message = (
            f"Water limit exceeded for {target_month}: "
            f"{monthly_total:,.1f} L used vs {limit:,.1f} L limit (+{excess:,.1f} L over)."
        )
    elif usage_pct >= warning_pct:
        alert_type = "warning"
        message = (
            f"Approaching monthly water limit for {target_month}: "
            f"{monthly_total:,.1f} L used ({usage_pct:.1f}% of {limit:,.1f} L limit)."
        )

    if alert_type and message:
        alert_id = repositories.create_alert(
            user_id=user["id"],
            reading_id=reading_id,
            alert_type=alert_type,
            message=message,
            monthly_consumption=round(monthly_total, 2),
            monthly_limit=round(limit, 2),
        )
        return {
            "id": alert_id,
            "alert_type": alert_type,
            "message": message,
        }
    return None


def record_meter_reading(
    user: dict[str, Any],
    previous_raw: str,
    current_raw: str,
    reading_date_raw: str,
    notes: str = "",
) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate meter reading inputs, persist consumption, and trigger limit alerts if needed."""
    try:
        previous_val = round(float(previous_raw), 2)
        current_val = round(float(current_raw), 2)
    except (TypeError, ValueError):
        return False, "Meter readings must be valid numeric values.", None

    if previous_val < 0 or current_val < 0:
        return False, "Meter readings cannot be negative.", None
    if current_val < previous_val:
        return False, "Current meter reading must be greater than or equal to previous reading.", None

    reading_date_str = reading_date_raw.strip()
    try:
        parsed_date = datetime.strptime(reading_date_str, "%Y-%m-%d").date()
    except ValueError:
        return False, "Please provide a valid reading date (YYYY-MM-DD).", None

    consumption = round(current_val - previous_val, 2)
    clean_notes = notes.strip()[:255]

    reading_id = repositories.create_reading(
        user_id=user["id"],
        previous_reading=previous_val,
        current_reading=current_val,
        consumption_liters=consumption,
        reading_date=parsed_date.isoformat(),
        notes=clean_notes,
    )

    target_month = parsed_date.strftime("%Y-%m")
    alert = evaluate_and_record_alert(user=user, target_month=target_month, reading_id=reading_id)
    return True, f"Reading saved! Calculated consumption: {consumption:,.2f} L.", {
        "reading_id": reading_id,
        "consumption_liters": consumption,
        "alert": alert,
    }


def update_user_monthly_limit(user: dict[str, Any], limit_raw: str) -> tuple[bool, str]:
    """Update a user's monthly water limit and re-evaluate current month alerts."""
    try:
        new_limit = round(float(limit_raw), 2)
    except (TypeError, ValueError):
        return False, "Please enter a valid numeric water limit."

    if new_limit <= 0 or new_limit > 1_000_000:
        return False, "Water usage limit must be between 1 and 1,000,000 liters."

    repositories.update_user_limit(user["id"], new_limit)
    updated_user = dict(user)
    updated_user["monthly_limit_liters"] = new_limit
    current_month = date.today().strftime("%Y-%m")
    evaluate_and_record_alert(updated_user, current_month)
    return True, f"Monthly water usage limit updated to {new_limit:,.0f} L."


def compute_user_dashboard_metrics(user: dict[str, Any]) -> dict[str, Any]:
    """Assemble all KPIs, alert status, recent readings, and Chart.js datasets for a user."""
    readings = repositories.get_readings_for_user(user["id"])
    today = date.today()
    current_month = today.strftime("%Y-%m")

    total_consumption = round(sum(r["consumption_liters"] for r in readings), 2)
    current_month_consumption = round(
        sum(r["consumption_liters"] for r in readings if r["reading_date"].startswith(current_month)),
        2,
    )
    avg_daily_consumption = round(current_month_consumption / max(today.day, 1), 2)
    monthly_limit = float(user["monthly_limit_liters"])
    usage_pct = round((current_month_consumption / monthly_limit) * 100.0, 1) if monthly_limit > 0 else 0.0
    warning_threshold = float(current_app.config["ALERT_WARNING_THRESHOLD_PCT"])

    if current_month_consumption > monthly_limit:
        limit_status = "exceeded"
    elif usage_pct >= warning_threshold:
        limit_status = "warning"
    else:
        limit_status = "normal"

    # Monthly bar chart (last 6 months)
    month_keys = _recent_month_keys(6, today)
    monthly_totals: dict[str, float] = defaultdict(float)
    for reading in readings:
        ym = reading["reading_date"][:7]
        if ym in month_keys:
            monthly_totals[ym] += reading["consumption_liters"]

    # Chronological trend of last 10 readings
    recent_10 = list(reversed(readings[:10]))

    unacked_alerts = repositories.get_alerts_for_user(user["id"], include_acknowledged=False)

    return {
        "total_consumption": total_consumption,
        "current_month_consumption": current_month_consumption,
        "avg_daily_consumption": avg_daily_consumption,
        "monthly_limit": monthly_limit,
        "remaining_liters": round(max(monthly_limit - current_month_consumption, 0.0), 2),
        "excess_liters": round(max(current_month_consumption - monthly_limit, 0.0), 2),
        "usage_pct": usage_pct,
        "limit_status": limit_status,
        "readings_count": len(readings),
        "recent_readings": readings[:6],
        "latest_reading": readings[0] if readings else None,
        "unacked_alerts": unacked_alerts,
        "charts": {
            "monthly_labels": [_month_label(k) for k in month_keys],
            "monthly_values": [round(monthly_totals[k], 2) for k in month_keys],
            "monthly_limit_line": [monthly_limit for _ in month_keys],
            "trend_labels": [r["reading_date"] for r in recent_10],
            "trend_values": [r["consumption_liters"] for r in recent_10],
        },
    }


def compute_admin_dashboard_metrics() -> dict[str, Any]:
    """Assemble system-wide analytics, per-user usage table, and Chart.js data for admins."""
    users = repositories.list_all_users()
    all_readings = repositories.get_all_readings_with_users()
    recent_alerts = repositories.get_recent_alerts_all_users(limit=15)

    today = date.today()
    current_month = today.strftime("%Y-%m")
    month_keys = _recent_month_keys(6, today)

    user_total: dict[int, float] = defaultdict(float)
    user_month: dict[int, float] = defaultdict(float)
    user_readings_count: dict[int, int] = defaultdict(int)
    system_monthly: dict[str, float] = defaultdict(float)

    for reading in all_readings:
        uid = int(reading["user_id"])
        liters = reading["consumption_liters"]
        user_total[uid] += liters
        user_readings_count[uid] += 1
        ym = reading["reading_date"][:7]
        if ym == current_month:
            user_month[uid] += liters
        if ym in month_keys:
            system_monthly[ym] += liters

    user_rows: list[dict[str, Any]] = []
    users_over_limit = 0
    for user in users:
        uid = int(user["id"])
        month_use = round(user_month[uid], 2)
        total_use = round(user_total[uid], 2)
        limit = float(user["monthly_limit_liters"])
        pct = round((month_use / limit) * 100.0, 1) if limit > 0 else 0.0
        if month_use > limit:
            status = "exceeded"
            users_over_limit += 1
        elif pct >= float(current_app.config["ALERT_WARNING_THRESHOLD_PCT"]):
            status = "warning"
        else:
            status = "normal"

        user_rows.append({
            **user,
            "current_month_consumption": month_use,
            "total_consumption": total_use,
            "readings_count": user_readings_count[uid],
            "usage_pct": pct,
            "status": status,
        })

    top_consumers = sorted(
        user_rows, key=lambda item: item["current_month_consumption"], reverse=True
    )[:6]

    return {
        "total_users": len(users),
        "active_users": sum(1 for u in users if u["is_active"]),
        "total_consumption": round(sum(user_total.values()), 2),
        "current_month_consumption": round(sum(user_month.values()), 2),
        "users_over_limit": users_over_limit,
        "unacked_alerts_count": sum(1 for a in recent_alerts if not a["is_acknowledged"]),
        "users": user_rows,
        "recent_alerts": recent_alerts,
        "charts": {
            "monthly_labels": [_month_label(k) for k in month_keys],
            "monthly_values": [round(system_monthly[k], 2) for k in month_keys],
            "top_user_labels": [u["full_name"] for u in top_consumers],
            "top_user_values": [u["current_month_consumption"] for u in top_consumers],
        },
    }
