"""Data access repositories with portable, parameterized SQL queries."""

from __future__ import annotations

from datetime import date
from typing import Any

from backend.db.connection import get_db


def _normalize_user(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    row["monthly_limit_liters"] = float(row["monthly_limit_liters"])
    row["is_active"] = bool(row["is_active"])
    return row


def _normalize_reading(row: dict[str, Any]) -> dict[str, Any]:
    row["previous_reading"] = float(row["previous_reading"])
    row["current_reading"] = float(row["current_reading"])
    row["consumption_liters"] = float(row["consumption_liters"])
    if isinstance(row.get("reading_date"), date):
        row["reading_date"] = row["reading_date"].isoformat()
    else:
        row["reading_date"] = str(row["reading_date"])
    return row


def _normalize_alert(row: dict[str, Any]) -> dict[str, Any]:
    row["monthly_consumption"] = float(row["monthly_consumption"])
    row["monthly_limit"] = float(row["monthly_limit"])
    row["is_acknowledged"] = bool(row["is_acknowledged"])
    return row


# ---------------------------------------------------------------------------
# User Repository
# ---------------------------------------------------------------------------

def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    row = get_db().fetch_one(
        """
        SELECT id, full_name, email, password_hash, role, household_name,
               monthly_limit_liters, is_active, created_at
        FROM users
        WHERE id = %s
        """,
        (user_id,),
    )
    return _normalize_user(row)


def get_user_by_email(email: str) -> dict[str, Any] | None:
    row = get_db().fetch_one(
        """
        SELECT id, full_name, email, password_hash, role, household_name,
               monthly_limit_liters, is_active, created_at
        FROM users
        WHERE LOWER(email) = LOWER(%s)
        """,
        (email,),
    )
    return _normalize_user(row)


def create_user(
    full_name: str,
    email: str,
    password_hash: str,
    household_name: str,
    monthly_limit_liters: float,
    role: str = "user",
) -> int:
    return get_db().execute(
        """
        INSERT INTO users (full_name, email, password_hash, role, household_name, monthly_limit_liters)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (full_name, email.lower(), password_hash, role, household_name, monthly_limit_liters),
    )


def count_users() -> int:
    row = get_db().fetch_one("SELECT COUNT(*) AS total FROM users")
    return int(row["total"]) if row else 0


def list_all_users() -> list[dict[str, Any]]:
    rows = get_db().fetch_all(
        """
        SELECT id, full_name, email, role, household_name,
               monthly_limit_liters, is_active, created_at
        FROM users
        ORDER BY created_at DESC, id DESC
        """
    )
    return [_normalize_user(r) for r in rows if r is not None]


def update_user_limit(user_id: int, monthly_limit_liters: float) -> None:
    get_db().execute(
        "UPDATE users SET monthly_limit_liters = %s WHERE id = %s",
        (monthly_limit_liters, user_id),
    )


def update_user_status(user_id: int, is_active: bool) -> None:
    get_db().execute(
        "UPDATE users SET is_active = %s WHERE id = %s",
        (1 if is_active else 0, user_id),
    )


# ---------------------------------------------------------------------------
# Meter Readings Repository
# ---------------------------------------------------------------------------

def create_reading(
    user_id: int,
    previous_reading: float,
    current_reading: float,
    consumption_liters: float,
    reading_date: str,
    notes: str = "",
) -> int:
    return get_db().execute(
        """
        INSERT INTO meter_readings
            (user_id, previous_reading, current_reading, consumption_liters, reading_date, notes)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (user_id, previous_reading, current_reading, consumption_liters, reading_date, notes),
    )


def get_latest_reading_for_user(user_id: int) -> dict[str, Any] | None:
    row = get_db().fetch_one(
        """
        SELECT id, user_id, previous_reading, current_reading,
               consumption_liters, reading_date, notes, created_at
        FROM meter_readings
        WHERE user_id = %s
        ORDER BY reading_date DESC, id DESC
        LIMIT 1
        """,
        (user_id,),
    )
    return _normalize_reading(row) if row else None


def get_readings_for_user(
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    clauses = ["user_id = %s"]
    params: list[Any] = [user_id]
    if start_date:
        clauses.append("reading_date >= %s")
        params.append(start_date)
    if end_date:
        clauses.append("reading_date <= %s")
        params.append(end_date)

    sql = f"""
        SELECT id, user_id, previous_reading, current_reading,
               consumption_liters, reading_date, notes, created_at
        FROM meter_readings
        WHERE {' AND '.join(clauses)}
        ORDER BY reading_date DESC, id DESC
    """
    if limit is not None:
        sql += " LIMIT %s"
        params.append(limit)

    rows = get_db().fetch_all(sql, params)
    return [_normalize_reading(r) for r in rows]


def get_reading_by_id(reading_id: int, user_id: int) -> dict[str, Any] | None:
    row = get_db().fetch_one(
        """
        SELECT id, user_id, previous_reading, current_reading,
               consumption_liters, reading_date, notes, created_at
        FROM meter_readings
        WHERE id = %s AND user_id = %s
        """,
        (reading_id, user_id),
    )
    return _normalize_reading(row) if row else None


def delete_reading(reading_id: int, user_id: int) -> None:
    get_db().execute(
        "DELETE FROM meter_readings WHERE id = %s AND user_id = %s",
        (reading_id, user_id),
    )


def get_all_readings_with_users() -> list[dict[str, Any]]:
    rows = get_db().fetch_all(
        """
        SELECT r.id, r.user_id, r.previous_reading, r.current_reading,
               r.consumption_liters, r.reading_date, r.notes,
               u.full_name, u.email, u.household_name, u.monthly_limit_liters
        FROM meter_readings r
        JOIN users u ON u.id = r.user_id
        ORDER BY r.reading_date DESC, r.id DESC
        """
    )
    results = []
    for row in rows:
        item = _normalize_reading(row)
        item["monthly_limit_liters"] = float(item["monthly_limit_liters"])
        results.append(item)
    return results


# ---------------------------------------------------------------------------
# Alerts Repository
# ---------------------------------------------------------------------------

def create_alert(
    user_id: int,
    reading_id: int | None,
    alert_type: str,
    message: str,
    monthly_consumption: float,
    monthly_limit: float,
) -> int:
    return get_db().execute(
        """
        INSERT INTO alerts
            (user_id, reading_id, alert_type, message, monthly_consumption, monthly_limit)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (user_id, reading_id, alert_type, message, monthly_consumption, monthly_limit),
    )


def get_alerts_for_user(
    user_id: int,
    include_acknowledged: bool = False,
) -> list[dict[str, Any]]:
    sql = """
        SELECT id, user_id, reading_id, alert_type, message,
               monthly_consumption, monthly_limit, is_acknowledged, created_at
        FROM alerts
        WHERE user_id = %s
    """
    if not include_acknowledged:
        sql += " AND is_acknowledged = 0"
    sql += " ORDER BY created_at DESC, id DESC"
    rows = get_db().fetch_all(sql, (user_id,))
    return [_normalize_alert(r) for r in rows]


def acknowledge_alert(alert_id: int, user_id: int) -> None:
    get_db().execute(
        "UPDATE alerts SET is_acknowledged = 1 WHERE id = %s AND user_id = %s",
        (alert_id, user_id),
    )


def get_recent_alerts_all_users(limit: int = 20) -> list[dict[str, Any]]:
    rows = get_db().fetch_all(
        """
        SELECT a.id, a.user_id, a.reading_id, a.alert_type, a.message,
               a.monthly_consumption, a.monthly_limit, a.is_acknowledged, a.created_at,
               u.full_name, u.email, u.household_name
        FROM alerts a
        JOIN users u ON u.id = a.user_id
        ORDER BY a.created_at DESC, a.id DESC
        LIMIT %s
        """,
        (limit,),
    )
    return [_normalize_alert(r) for r in rows]
