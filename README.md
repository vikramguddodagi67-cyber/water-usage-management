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

## Docker Setup & Execution (Flask + Gunicorn + MySQL 8.0)

This project includes a `Dockerfile`, `.dockerignore`, and `docker-compose.yml` to run the Flask application behind Gunicorn alongside a persistent MySQL 8.0 database while keeping your local SQLite development setup intact.

1. **Create a Docker environment file** (gitignored so secrets are never committed or baked into the image):
   ```powershell
   Copy-Item .env.example .env.docker
   ```
   Open `.env.docker` and replace the placeholder values for:
   - `SECRET_KEY` (use a long random string)
   - `DB_PASSWORD` (strong password for the application MySQL user)
   - `MYSQL_ROOT_PASSWORD` (strong password for the MySQL root user)

   Keeping these in `.env.docker` preserves your existing `.env` file in SQLite mode (`DB_BACKEND=sqlite`). Alternatively, you may add those variables directly to `.env` if you prefer not to pass `--env-file`.

2. **Build and start both services**:
   ```powershell
   docker compose --env-file .env.docker up --build -d
   ```
   Docker Compose starts MySQL first, waits until its health check passes, initializes the database tables via `flask --app wsgi init-db`, and then launches Gunicorn on port `5000` (or your configured `APP_PORT`).

   Open `http://127.0.0.1:5000` in your browser. Health status is available at `http://127.0.0.1:5000/health`.

3. **Optional — Create an Admin account inside Docker**:
   ```powershell
   docker compose --env-file .env.docker exec web flask --app wsgi create-admin
   ```

4. **Check status and logs**:
   ```powershell
   docker compose --env-file .env.docker ps
   docker compose --env-file .env.docker logs -f web
   ```

5. **Stop the containers**:
   ```powershell
   docker compose --env-file .env.docker down
   ```
   MySQL data persists in the `mysql_data` Docker volume across restarts. (Add `-v` only if you want to wipe the database volume completely.)

## Published Docker Image (GHCR)

After the **CI** workflow passes on a push to `main`, `.github/workflows/docker-publish.yml` automatically builds and publishes the image to GitHub Container Registry (GHCR):

- `ghcr.io/vikramguddodagi67-cyber/water-usage-management:latest`
- `ghcr.io/vikramguddodagi67-cyber/water-usage-management:<commit-sha>`

1. **Authenticate to GHCR** *(only needed if the package is set to Private)*:
   ```powershell
   $env:CR_PAT = "<your-github-pat-with-read:packages>"
   $env:CR_PAT | docker login ghcr.io -u vikramguddodagi67-cyber --password-stdin
   ```

2. **Pull the published image**:
   ```powershell
   docker pull ghcr.io/vikramguddodagi67-cyber/water-usage-management:latest
   ```
   To pull a specific immutable build, replace `latest` with a commit SHA tag from GitHub Packages.

3. **Run the image with MySQL** (recommended):
   Ensure your local `.env` (or `.env.docker`) contains `SECRET_KEY`, `DB_PASSWORD`, and `MYSQL_ROOT_PASSWORD`, and start MySQL with Compose, or run the container attached to your existing Compose network (`water-usage-management_water_net`):
   ```powershell
   docker run -d --name water-web `
     --network water-usage-management_water_net `
     -p 5000:5000 `
     -e DB_BACKEND=mysql `
     -e DB_HOST=db `
     -e DB_PORT=3306 `
     -e DB_NAME=water_usage_db `
     -e DB_USER=water_app_user `
     -e DB_PASSWORD="<your-db-password>" `
     -e SECRET_KEY="<your-secret-key>" `
     ghcr.io/vikramguddodagi67-cyber/water-usage-management:latest
   ```
   *(For a quick standalone check using SQLite without MySQL, omit the `DB_*` variables and pass `-e DB_BACKEND=sqlite -e SECRET_KEY="<your-secret-key>"`.)*

   Open `http://127.0.0.1:5000` in your browser or check `http://127.0.0.1:5000/health`.
