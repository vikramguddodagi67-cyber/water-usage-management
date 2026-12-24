"""Database connection management supporting MySQL and local SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

import mysql.connector
from flask import current_app, g


SQLITE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    household_name TEXT NOT NULL DEFAULT 'Main Household',
    monthly_limit_liters REAL NOT NULL DEFAULT 3000.0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS meter_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    previous_reading REAL NOT NULL,
    current_reading REAL NOT NULL,
    consumption_liters REAL NOT NULL,
    reading_date TEXT NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_readings_user_date
    ON meter_readings(user_id, reading_date DESC);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    reading_id INTEGER NULL,
    alert_type TEXT NOT NULL CHECK (alert_type IN ('warning', 'exceeded')),
    message TEXT NOT NULL,
    monthly_consumption REAL NOT NULL,
    monthly_limit REAL NOT NULL,
    is_acknowledged INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reading_id) REFERENCES meter_readings(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_user_ack
    ON alerts(user_id, is_acknowledged, created_at DESC);
"""


class DatabaseAdapter:
    """Thin adapter offering a consistent parameterized query interface over MySQL or SQLite."""

    def __init__(self, backend: str, conn: Any) -> None:
        self.backend = backend
        self.conn = conn

    def _adapt_sql(self, sql: str) -> str:
        if self.backend == "sqlite":
            return sql.replace("%s", "?")
        return sql

    def fetch_one(self, sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
        adapted = self._adapt_sql(sql)
        if self.backend == "sqlite":
            cursor = self.conn.execute(adapted, tuple(params))
            row = cursor.fetchone()
            return dict(row) if row is not None else None
        cursor = self.conn.cursor(dictionary=True)
        try:
            cursor.execute(adapted, tuple(params))
            row = cursor.fetchone()
            return dict(row) if row is not None else None
        finally:
            cursor.close()

    def fetch_all(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        adapted = self._adapt_sql(sql)
        if self.backend == "sqlite":
            cursor = self.conn.execute(adapted, tuple(params))
            return [dict(row) for row in cursor.fetchall()]
        cursor = self.conn.cursor(dictionary=True)
        try:
            cursor.execute(adapted, tuple(params))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        adapted = self._adapt_sql(sql)
        if self.backend == "sqlite":
            cursor = self.conn.execute(adapted, tuple(params))
            self.conn.commit()
            return int(cursor.lastrowid or 0)
        cursor = self.conn.cursor()
        try:
            cursor.execute(adapted, tuple(params))
            self.conn.commit()
            return int(cursor.lastrowid or 0)
        finally:
            cursor.close()

    def close(self) -> None:
        self.conn.close()


def _create_connection() -> DatabaseAdapter:
    backend = current_app.config["DB_BACKEND"]
    if backend == "sqlite":
        db_path = current_app.config["SQLITE_DB_PATH"]
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return DatabaseAdapter("sqlite", conn)

    if backend == "mysql":
        conn = mysql.connector.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            database=current_app.config["DB_NAME"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            autocommit=False,
        )
        return DatabaseAdapter("mysql", conn)

    raise ValueError(f"Unsupported DB_BACKEND: {backend}")


def get_db() -> DatabaseAdapter:
    """Return a request-scoped database adapter."""
    if "db" not in g:
        g.db = _create_connection()
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    """Close the request-scoped database adapter at teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app=None) -> None:
    """Initialize schema tables for SQLite or verify/apply tables on MySQL."""
    target_app = app or current_app
    backend = target_app.config["DB_BACKEND"]

    if backend == "sqlite":
        adapter = get_db()
        adapter.conn.executescript(SQLITE_SCHEMA_SQL)
        adapter.conn.commit()
        return

    if backend == "mysql":
        schema_path = Path(target_app.root_path).parent / "database" / "schema.sql"
        raw_lines = [
            line
            for line in schema_path.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("--")
        ]
        statements = [
            stmt.strip()
            for stmt in "\n".join(raw_lines).split(";")
            if stmt.strip()
            and not stmt.strip().upper().startswith("CREATE DATABASE")
            and not stmt.strip().upper().startswith("USE ")
        ]
        adapter = get_db()
        cursor = adapter.conn.cursor()
        lock_acquired = False
        try:
            # Serialize concurrent startup initialization across Gunicorn workers
            cursor.execute("SELECT GET_LOCK('water_usage_init_db', 30)")
            lock_row = cursor.fetchone()
            lock_acquired = bool(lock_row and lock_row[0] == 1)

            cursor.execute("SHOW TABLES")
            existing_tables = {
                (row[0].decode("utf-8") if isinstance(row[0], (bytes, bytearray)) else str(row[0])).lower()
                for row in cursor.fetchall()
            }
            required_tables = {"users", "meter_readings", "alerts"}
            if not required_tables.issubset(existing_tables):
                for statement in statements:
                    cursor.execute(statement)
                adapter.conn.commit()
        finally:
            if lock_acquired:
                try:
                    cursor.execute("SELECT RELEASE_LOCK('water_usage_init_db')")
                    cursor.fetchone()
                except Exception:
                    pass
            cursor.close()
