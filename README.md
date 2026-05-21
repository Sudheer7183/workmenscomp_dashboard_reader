# AuditAI — Workers' Comp Audit Management Platform

> **SmartPay Integration · Full-Stack · React + FastAPI + PostgreSQL**

AuditAI is a three-layer audit management platform for Workers' Compensation policies. It ingests SmartPay report files, computes premium and payroll variance, flags high-risk policies, and surfaces actionable insights through a clean carrier-portal UI.

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│  React Frontend  (Vite · Recharts · DM Sans)          │
│  src/pages/Dashboard.jsx                              │
│  src/pages/PoliciesList.jsx                           │
│  src/pages/PolicyDetail.jsx  (5 tabs)                 │
└─────────────────┬────────────────────────────────────┘
                  │  HTTP / JSON  (Axios · /api/v1)
┌─────────────────▼────────────────────────────────────┐
│  FastAPI Backend  (asyncpg · Pydantic v2)             │
│  /api/v1/dashboard/*   — KPIs, charts, search         │
│  /api/v1/policies/*    — list + 5 detail tabs         │
│  /api/v1/ingestion/*   — SmartPay file upload pipeline│
│  /api/v1/carriers|agencies|class-codes|users          │
└─────────────────┬────────────────────────────────────┘
                  │  asyncpg connection pool
┌─────────────────▼────────────────────────────────────┐
│  PostgreSQL 16  (schema: auditai)                     │
│  carriers · policyholders · policies                  │
│  premium_variance · payroll_variance_policy           │
│  payroll_variance_class · zero_payroll                │
│  missing_payroll · ingestion_runs · users             │
└──────────────────────────────────────────────────────┘
          ▲
     Redis 7  (cache + ingestion job queue)
```

---

## Quick Start — Docker Compose (Recommended)

### Prerequisites
- Docker Desktop ≥ 24 with Compose v2

```bash
# 1. Clone / unzip the project
cd auditai

# 2. Copy environment file
cp .env.example .env          # adjust values if needed

# 3. Start all services (DB, Redis, API, Frontend)
docker compose up --build

# 4. Open the app
open http://localhost:3000     # React UI
open http://localhost:8000/docs  # FastAPI Swagger
```

Docker Compose automatically:
- Runs the PostgreSQL 16 container and applies `database/auditai_schema.sql` on first boot
- Starts Redis 7
- Starts the FastAPI server on port **8000**
- Starts the Vite dev server on port **3000**

---

## Manual Setup (Without Docker)

### 1. Database

```bash
# Create DB and user
psql -U postgres -c "CREATE USER auditai WITH PASSWORD 'auditai';"
psql -U postgres -c "CREATE DATABASE auditai OWNER auditai;"

# Apply schema
psql -U auditai -d auditai -f database/auditai_schema.sql
```

### 2. Backend

```bash
cd backend

# Create virtualenv
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL, REDIS_URL, etc.

# Start API server
uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs
```

### 3. Frontend

```bash
cd frontend

# Install Node deps (Node 18+ required)
npm install

# Configure environment
cp .env.example .env
# Default VITE_API_URL=/api/v1 proxied by vite.config.js — no change needed locally

# Start dev server
npm run dev
# → http://localhost:3000
```

---

## Project Structure

```
auditai/
├── .env.example                  # Root env template
├── docker-compose.yml            # One-command local stack
│
├── database/
│   └── auditai_schema.sql        # PostgreSQL DDL — single source of truth
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py               # FastAPI app factory + CORS + routers
│       ├── database.py           # asyncpg pool creation
│       ├── dependencies.py       # get_pool / get_conn / PaginationParams
│       ├── routers/
│       │   ├── dashboard.py      # GET /dashboard/kpis|status|risk|state|variance|search
│       │   ├── policies.py       # GET /policies + /policies/{id}/* tabs
│       │   ├── ingestion.py      # POST /ingestion/upload + run management
│       │   └── reference.py      # /carriers /agencies /class-codes /users
│       └── schemas/
│           ├── __init__.py       # APIModel, PaginatedResponse base classes
│           ├── dashboard.py      # DashboardKPIs, StatusDistribution, etc.
│           ├── policies.py       # PolicyListRow, PolicyDetailHeader, tab models
│           ├── ingestion.py      # IngestionRunOut, IngestionUploadResponse
│           └── reference.py      # CarrierOut, AgencyOut, ClassCodeOut, UserOut
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js            # Dev proxy: /api → http://localhost:8000
    ├── .env.example
    └── src/
        ├── main.jsx              # ReactDOM.createRoot
        ├── App.jsx               # Root: carrier state + page routing
        ├── index.css             # CSS variables + resets
        ├── api/
        │   └── client.js         # Axios instance + typed API calls
        ├── components/
        │   ├── Nav.jsx           # Sticky nav with global search autocomplete
        │   └── shared.jsx        # Badge, KPICard, SectionCard, MetricTile, fmt
        └── pages/
            ├── Dashboard.jsx     # KPIs · Donut charts · State bar · Variance cards
            ├── PoliciesList.jsx  # Filterable, sortable, paginated policy table
            └── PolicyDetail.jsx  # Header + 5 tabs (Premium/Payroll/ClassCode/Reports/AI)
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/dashboard/kpis` | KPI cards (premium, variance) |
| GET | `/api/v1/dashboard/status-distribution` | Policy status donut data |
| GET | `/api/v1/dashboard/risk-distribution` | Risk level donut data |
| GET | `/api/v1/dashboard/state-chart` | Policies by state × risk |
| GET | `/api/v1/dashboard/variance-threshold` | Over/under 30% variance summary |
| GET | `/api/v1/dashboard/search` | Global policy search |
| GET | `/api/v1/policies` | Paginated, filtered policy list |
| GET | `/api/v1/policies/{id}` | Policy detail header |
| GET | `/api/v1/policies/{id}/premium-variance` | Tab 1 |
| GET | `/api/v1/policies/{id}/payroll-variance` | Tab 2 |
| GET | `/api/v1/policies/{id}/class-code-variance` | Tab 3 |
| GET | `/api/v1/policies/{id}/payroll-reports` | Tab 4 (zero + missing) |
| GET | `/api/v1/policies/{id}/analysis` | Tab 5: AI narrative |
| POST | `/api/v1/ingestion/upload` | Upload SmartPay XLSX |
| GET | `/api/v1/ingestion/runs` | List ingestion runs |
| GET | `/api/v1/carriers` | List active carriers |
| GET | `/api/v1/class-codes` | List/search class codes |
| GET | `/health` | Liveness probe |

Full interactive docs: **http://localhost:8000/docs**

---

## SmartPay File Types

| `file_type` | SmartPay Report | DB Table |
|-------------|-----------------|----------|
| `premium_var` | Premium Variance | `premium_variance` |
| `payroll_var_policy` | Payroll Variance (Policy) | `payroll_variance_policy` |
| `payroll_var_class` | Payroll Variance (Class Code) | `payroll_variance_class` |
| `zero_payroll` | Zero Payroll | `zero_payroll` |
| `missing_payroll` | Missing Payroll | `missing_payroll` |

---

## Risk Level Logic

| Level | Condition |
|-------|-----------|
| **High** | ABS(variance_pct − 1) > threshold **AND** open missing payrolls |
| **Medium** | Either condition above |
| **Low** | Neither condition |

Default threshold: **30%** (configurable per-carrier in `carrier_settings`).

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://auditai:auditai@localhost:5432/auditai` | asyncpg DSN |
| `DB_MIN_POOL` | `2` | Min pool connections |
| `DB_MAX_POOL` | `10` | Max pool connections |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis DSN |
| `UPLOAD_DIR` | `/tmp/auditai_uploads` | File storage path |
| `CORS_ORIGINS` | `http://localhost:3000,...` | Allowed frontend origins |
| `VITE_API_URL` | `/api/v1` | Frontend API base (proxied in dev) |

---

## Development Notes

- **Schema changes** — edit `database/auditai_schema.sql` only; it is the single source of truth. Re-run against a fresh DB or use `ALTER TABLE` migrations.
- **Redis** — required for ingestion job queuing. The dashboard caching is additive; the API works without it but will be slower at scale.
- **AI Analysis** — the `ai_analysis` table stores the narrative. The generation worker (not included) should call a language model and write results there; the `/analysis` endpoint serves whatever is stored.
- **RBAC** — the `users`, `role_permissions`, and `carrier_id` scope are wired in the DB schema. The API is currently open; add a JWT middleware that sets `carrier_id` from the token claim to enforce row-level scoping.
