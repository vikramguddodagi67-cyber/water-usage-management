"""Automated end-to-end tests for the Water Usage Tracking & Management System."""

import os
import tempfile
import unittest
from datetime import date

from werkzeug.security import generate_password_hash

from backend import create_app
from backend.config import TestingConfig
from backend.db import repositories


class WaterUsageAppTestCase(unittest.TestCase):
    """Test suite covering auth, meter calculations, alerts, history, and admin flows."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        db_file = os.path.join(self.temp_dir.name, "test_water.db")

        class IsolatedTestConfig(TestingConfig):
            SQLITE_DB_PATH = db_file

        self.app = create_app(IsolatedTestConfig)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _register_and_login(
        self,
        email: str = "user@example.com",
        password: str = "secret123",
        limit: str = "1000",
    ) -> None:
        res = self.client.post(
            "/register",
            data={
                "full_name": "Test User",
                "email": email,
                "household_name": "Unit 101",
                "monthly_limit_liters": limit,
                "password": password,
                "confirm_password": password,
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        login_res = self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )
        self.assertEqual(login_res.status_code, 200)

    def test_public_pages_and_healthcheck(self) -> None:
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/tips").status_code, 200)
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")

    def test_unauthenticated_redirect(self) -> None:
        res = self.client.get("/dashboard/")
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login", res.headers["Location"])

    def test_meter_reading_calculation_and_limit_alert(self) -> None:
        self._register_and_login(limit="1000")
        today_str = date.today().isoformat()

        # Invalid negative reading should be rejected
        bad_res = self.client.post(
            "/readings/new",
            data={
                "previous_reading": "500",
                "current_reading": "400",
                "reading_date": today_str,
                "notes": "Invalid",
            },
            follow_redirects=True,
        )
        self.assertIn(b"greater than or equal to previous reading", bad_res.data)

        # Valid reading exceeding 1000L monthly limit triggers an alert
        ok_res = self.client.post(
            "/readings/new",
            data={
                "previous_reading": "1000",
                "current_reading": "2250",
                "reading_date": today_str,
                "notes": "Garden and household",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertIn(b"1,250.00 L", ok_res.data)
        self.assertIn(b"Water Limit Exceeded!", ok_res.data)

        # Check Chart.js JSON endpoint
        chart_res = self.client.get("/api/dashboard-charts")
        self.assertEqual(chart_res.status_code, 200)
        payload = chart_res.get_json()
        self.assertEqual(payload["current_month_consumption"], 1250.0)
        self.assertEqual(payload["monthly_limit"], 1000.0)

        # History & CSV export
        hist_res = self.client.get("/history")
        self.assertEqual(hist_res.status_code, 200)
        self.assertIn(b"Garden and household", hist_res.data)

        csv_res = self.client.get("/history/export")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn(b"1250.00", csv_res.data)

    def test_admin_access_control_and_management(self) -> None:
        # Regular user gets 403 on /admin/
        self._register_and_login(email="regular@example.com")
        forbidden = self.client.get("/admin/")
        self.assertEqual(forbidden.status_code, 403)
        self.client.post("/logout")

        # Create admin directly in test DB and log in
        with self.app.app_context():
            repositories.create_user(
                full_name="System Admin",
                email="admin@example.com",
                password_hash=generate_password_hash("adminpass123"),
                household_name="HQ",
                monthly_limit_liters=5000.0,
                role="admin",
            )
            regular = repositories.get_user_by_email("regular@example.com")
            self.assertIsNotNone(regular)
            regular_id = regular["id"]

        res = self.client.post(
            "/login",
            data={"email": "admin@example.com", "password": "adminpass123"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Admin Monitoring Console", res.data)

        # Admin updates regular user's monthly limit
        limit_res = self.client.post(
            f"/admin/users/{regular_id}/limit",
            data={"monthly_limit_liters": "4500"},
            follow_redirects=True,
        )
        self.assertEqual(limit_res.status_code, 200)
        self.assertIn(b"4,500 L", limit_res.data)

        # Admin charts API
        admin_charts = self.client.get("/api/admin-charts")
        self.assertEqual(admin_charts.status_code, 200)
        self.assertIn("monthly_labels", admin_charts.get_json()["charts"])

        # Admin toggles regular user status -> deactivated
        toggle_res = self.client.post(
            f"/admin/users/{regular_id}/toggle-status",
            follow_redirects=True,
        )
        self.assertEqual(toggle_res.status_code, 200)
        self.assertIn(b"deactivated", toggle_res.data)

    def test_user_limit_update_alert_ack_and_reading_delete(self) -> None:
        self._register_and_login(email="flow@example.com", limit="2000")
        today_str = date.today().isoformat()

        # Submit reading of 1800L (90% -> warning alert)
        self.client.post(
            "/readings/new",
            data={
                "previous_reading": "0",
                "current_reading": "1800",
                "reading_date": today_str,
                "notes": "Initial meter check",
            },
            follow_redirects=True,
        )

        # Lower limit to 1500L -> triggers exceeded alert
        lim_res = self.client.post(
            "/dashboard/limit",
            data={"monthly_limit_liters": "1500"},
            follow_redirects=True,
        )
        self.assertEqual(lim_res.status_code, 200)
        self.assertIn(b"Water Limit Exceeded!", lim_res.data)

        with self.app.app_context():
            user = repositories.get_user_by_email("flow@example.com")
            alerts = repositories.get_alerts_for_user(user["id"], include_acknowledged=False)
            readings = repositories.get_readings_for_user(user["id"])
            self.assertGreaterEqual(len(alerts), 1)
            self.assertEqual(len(readings), 1)
            alert_id = alerts[0]["id"]
            reading_id = readings[0]["id"]

        # Acknowledge alert
        ack_res = self.client.post(f"/dashboard/alerts/{alert_id}/ack", follow_redirects=True)
        self.assertEqual(ack_res.status_code, 200)
        self.assertIn(b"Alert acknowledged.", ack_res.data)

        # Delete reading
        del_res = self.client.post(f"/readings/{reading_id}/delete", follow_redirects=True)
        self.assertEqual(del_res.status_code, 200)
        self.assertIn(b"Meter reading removed from history.", del_res.data)


if __name__ == "__main__":
    unittest.main()
