# College Lost & Found Management System
**VTU Project 1BCP308 — Phase 0: Foundation**

---

## Overview

A full-stack web application for managing lost and found items within a college campus. Students and staff can report lost or found items, and the system automatically matches them using configurable scoring weights.

**Stack:**
- **Frontend:** React + Vite (JavaScript), React Router, TanStack Query, react-i18next, Vitest
- **Backend:** Python 3.11+, Flask (app factory + blueprints), Flask-SQLAlchemy, Flask-Migrate, Flask-CORS
- **Database:** MySQL 8, InnoDB, utf8mb4

---

## Project Structure

```
lost-found-system/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # App factory
│   │   ├── config.py            # Config classes
│   │   ├── api/v1/              # Blueprints (routes)
│   │   ├── models/              # SQLAlchemy models
│   │   ├── repositories/        # DB query layer
│   │   ├── services/            # Business logic
│   │   ├── jobs/                # APScheduler jobs (Phase B)
│   │   └── utils/               # Helpers, error handlers
│   ├── migrations/              # Alembic migrations
│   ├── tests/                   # pytest tests
│   ├── requirements.txt
│   └── run.py
├── database/
│   ├── seeds/                   # Seed scripts
│   └── documentation/
│       └── schema.md
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/            # API client
│   │   ├── hooks/
│   │   ├── locales/             # i18n JSON files
│   │   ├── styles/
│   │   └── utils/
│   ├── public/
│   ├── index.html
│   └── vite.config.js
├── docs/
│   ├── MASTER_PROMPT.md
│   ├── DECISIONS.md
│   ├── diagrams/                # Mermaid source files
│   ├── architecture/
│   └── security/
├── scripts/                     # Utility scripts
├── uploads/                     # (gitignored) uploaded files
├── backups/                     # (gitignored) database backups
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Prerequisites

| Tool | Minimum Version | Install |
|------|----------------|---------|
| Python | 3.11+ | [python.org](https://www.python.org/) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org/) |
| npm | 9+ | Included with Node |
| MySQL | 8.0+ | [mysql.com](https://dev.mysql.com/downloads/) OR Docker |
| Git | 2.x | [git-scm.com](https://git-scm.com/) |
| Docker *(optional)* | 24+ | [docker.com](https://www.docker.com/) |

---

## Quick Start

### 1. Clone & configure environment

```bash
git clone <repo-url>
cd lost-found-system
cp .env.example .env
# Edit .env — fill in SECRET_KEY, MYSQL_PASSWORD, etc.
```

### 2. Database — Option A: Docker (recommended)

```bash
docker compose up -d mysql
# Wait ~20s for the healthcheck to pass
docker compose logs mysql
```

### 2. Database — Option B: Native MySQL

```sql
-- Run in MySQL client as root:
CREATE DATABASE lostfound CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'lostfound_user'@'localhost' IDENTIFIED BY '<your_password>';
GRANT ALL PRIVILEGES ON lostfound.* TO 'lostfound_user'@'localhost';
FLUSH PRIVILEGES;
```

Then set `DATABASE_URL` in `.env` accordingly.

### 3. Backend setup

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt

# Apply database migrations
flask db upgrade

# Seed demo data and create the initial admin account.
# Replace the placeholder for BOOTSTRAP_SUPERADMIN_PASSWORD in your local .env first.
python seed_data.py
# The initial admin email defaults to admin@kit.edu.in; set BOOTSTRAP_SUPERADMIN_EMAIL to change it.

# Start the development server
python run.py
# Backend is now at http://localhost:5000
```

### 4. Frontend setup

```bash
cd frontend
cp .env.example .env
# Edit frontend/.env if your backend runs on a non-default port
npm install
npm run dev
# Frontend is now at http://localhost:5173
```

### 5. Verify everything works

- Open http://localhost:5173
- The Home page should show **"Backend: Healthy | Database: Connected"**
- Or call directly: `curl http://localhost:5000/api/v1/health`

---

## Running Tests

### Backend

```bash
cd backend
venv\Scripts\activate   # or source venv/bin/activate
pytest -v
```

### Frontend

```bash
cd frontend
npm test          # run Vitest
npm run lint      # ESLint
npm run build     # production build
npm run e2e:auth  # run authentication E2E tests (Playwright)
```

### Lint & format (backend)

```bash
cd backend
ruff check .
ruff format --check .
```

---

## Running End-to-End Tests

### Option A: npm run e2e (with full test suite)

This runs the complete E2E test suite using Playwright:

```bash
cd frontend
npm install
npm run e2e
```

This requires:
- Backend running on `http://localhost:5000`
- Frontend running on `http://localhost:5175`

### Option B: Full demo environment with seeding

This starts a complete demo environment with seeded data:

```powershell
# PowerShell - Set password and run demo
$env:BOOTSTRAP_SUPERADMIN_PASSWORD = "DemoPass123!"
.\scripts\start_demo.ps1
```

Or in one line:

```powershell
$env:BOOTSTRAP_SUPERADMIN_PASSWORD = "DemoPass123!"; .\scripts\start_demo.ps1
```

The script:
- Creates a fresh `demo.db` SQLite database in `backend/instance/`
- Runs database migrations
- Seeds demo data (categories, buildings, locations, matching config)
- Creates the synthetic admin user
- Starts both Flask backend (port 5000) and Vite frontend (port 5175)

### E2E Test Credentials

Once the demo is running, use these credentials:

| Field | Value |
|-------|-------|
| Email | `demo@demo.com` (or set `BOOTSTRAP_SUPERADMIN_EMAIL`) |
| Password | Value of `BOOTSTRAP_SUPERADMIN_PASSWORD` |

### Troubleshooting

If you see "Admin account locked" or rate limiting errors:

```bash
# Reset admin password from the demo database
cd backend
sqlite3 instance/demo.db "UPDATE auth_user SET login_attempts = NULL, last_login_attempt = NULL WHERE profile_id = (SELECT id FROM user_profile WHERE email = 'demo@demo.com');"
```

---

## Development Commands

| Command | Description |
|---------|-------------|
| `flask db migrate -m "message"` | Generate a new Alembic migration |
| `flask db upgrade` | Apply all pending migrations |
| `flask db downgrade` | Revert last migration |
| `python seed_data.py` (from `backend/`) | Insert demo data and create the initial admin |

---

## Environment Variables Reference

See `.env.example` for the full list with descriptions.

**You MUST set these before running:**
- `SECRET_KEY` — random 32+ character string
- `MYSQL_PASSWORD` — MySQL user password
- `DATABASE_URL` — full connection string
- `BOOTSTRAP_SUPERADMIN_PASSWORD` — password for the initial `SUPERADMIN` account

---

## Phase Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| **0 — Foundation** | Scaffold, DB schema, health endpoint, frontend shell | ✅ Complete |
| **A — Auth + RBAC** | JWT auth, roles (Student, Staff, Admin, SuperAdmin) | ✅ Complete |
| **B — Reports** | CRUD for lost/found reports, file upload, role access | ✅ Complete |
| **C — Matching** | Auto-matching engine, scoring | 🔜 |
| **D — Claims** | Claim workflow, verification, handover | 🔜 |
| **E — Notifications** | Email/in-app alerts | 🔜 |
| **F — Admin** | Analytics, audit logs, settings management | 🔜 |

---

### Test Status

- **Backend tests:** 245 passed, 1 skipped
- **E2E tests:** All Playwright tests passed
- **Linting:** ruff check passed

---

## Contributing

1. Branch from `main`: `git checkout -b feature/your-feature`
2. Write tests for new code
3. Run `pytest` and `ruff check .` before committing
4. Open a Pull Request

---

*VTU Project — 1BCP308 | Demo data only — no real student information stored*

