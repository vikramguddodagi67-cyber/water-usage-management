# Water Usage Tracking and Management System (SDG 6)

A full-stack web application aligned with **UN Sustainable Development Goal 6 (Clean Water and Sanitation)** for tracking household water meter readings, monitoring consumption trends, enforcing monthly usage limits with automated alerts, and administering system-wide usage.

## Folder Structure

```text
water-usage-management/
├── .env.example
├── .gitignore
├── requirements.txt
├── wsgi.py
├── backend/
│   ├── __init__.py          # Flask app factory, error handlers, CLI commands
│   ├── config.py            # Environment-based configuration
│   ├── db/
│   │   ├── connection.py    # MySQL & local SQLite adapter
│   │   └── repositories.py  # Parameterized SQL queries
│   ├── services/
│   │   ├── auth_service.py  # Password hashing, session auth, CSRF protection
│   │   └── water_service.py # Consumption math, alerts, dashboard & admin metrics
│   └── routes/
│       ├── public.py        # Landing page, conservation tips, /health
│       ├── auth.py          # Register, login, logout
│       ├── dashboard.py     # User dashboard, limit config, alert ack
│       ├── readings.py      # Meter reading form, history filter, CSV export
│       ├── admin.py         # Admin console & user quota management
│       └── api.py           # JSON endpoints for Chart.js
├── database/
│   ├── schema.sql           # MySQL 8.0+ DDL
│   └── seed.sql             # Reference SQL notes
├── frontend/
│   ├── static/
│   │   ├── css/             # main.css, landing.css, dashboard.css
│   │   └── js/              # main.js, meter-form.js, charts.js, tips.js
│   └── templates/           # Jinja2 layouts, public, auth, dashboard, admin, errors
└── tests/
    └── test_app.py          # Automated pytest / unittest suite
```

## Setup & Local Execution

1. **Create and activate a virtual environment** (recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   - For **MySQL**: set `DB_BACKEND=mysql`, fill in `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and run `database/schema.sql` against your MySQL server (or run `flask --app wsgi init-db` after creating the database).
   - For **quick local Phase 1 development without MySQL**: set `DB_BACKEND=sqlite` in `.env` (tables initialize automatically in `instance/water_usage.db`).

3. **Optional — Create an Admin account**:
   ```powershell
   flask --app wsgi create-admin
   ```

4. **Run the Flask server**:
   ```powershell
   python wsgi.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

5. **Run automated tests**:
   ```powershell
   python -m unittest discover -s tests -v
   ```
