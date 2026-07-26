# KSP Crime Intelligence Platform

**AI-Driven Crime Analytics & Visualization Platform** — Datathon 2026 (Karnataka State Police × Hack2skill).

Replaces siloed, Excel-based crime records with an integrated intelligence platform for the State Crime Records Bureau (SCRB): interactive dashboards, spatiotemporal hotspot detection, criminal-network link analysis, AI-assisted natural-language search & case summaries, predictive risk scoring, socio-economic correlation, and automated PDF intelligence reports — with role-based access control and a full audit trail.

> Built to the official Karnataka Police FIR database schema, deployable on Zoho Catalyst.

---

## Features

- **Command Dashboard** — live KPIs, 12-month incident trend, crime-type & time-of-day distribution, AI strategic brief, highest-risk districts. Auto-refreshes.
- **Geo Intelligence** — dark map with incident layer, **pulsing hotspot rings** (DBSCAN), time-of-day slider, district risk overlay.
- **Network Analysis** — 3D/2D co-offending graph; gangs auto-detected from shared cases; click a node for full criminal record (address, phone, fingerprint ID, charged cases).
- **Case Explorer** — full-text server-side search + filters (type, district, status) across all cases, paginated.
- **Offender Profiles** — repeat-offender tracking, MO signatures, cross-jurisdiction linkage.
- **AI Search** — English/Hinglish natural-language queries → structured filters.
- **Predictive Intel** — district risk forecast, unemployment↔property-crime correlation, emerging typologies, anomaly call-outs.
- **Alert Center** — spike & anomaly alerts; click for full detail + linked cases.
- **Reports** — one-click PDF investigation reports & SCRB intelligence briefs.
- **Audit Trail** (SCRB Admin) — immutable log of who accessed which record, when.

## Security

- Authentication (self-hosted JWT-style, or **Catalyst Authentication**)
- Role-based access + **jurisdiction scoping**: SCRB Admin (state), District SP (district), SHO (station)
- Audit logging on every request, rate limiting, global error handling, PBKDF2 password hashing
- See `docs/12_Security_Architecture.md`

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, TypeScript, TailwindCSS, Leaflet, react-force-graph (Three.js), Recharts |
| Backend | Python, FastAPI, SQLAlchemy |
| Analytics | pandas, numpy (custom DBSCAN, TF-IDF, z-score, graph algorithms — no heavy ML deps) |
| AI | Provider abstraction: mock / Ollama / Anthropic (→ Catalyst QuickML in production) |
| Database | SQLite (dev) → PostgreSQL / Catalyst Data Store (prod) |
| Reports | ReportLab (PDF) |
| Deployment | Zoho Catalyst (AppSail + Web Client Hosting) |

---

## Repository Layout

```
KSP/
├── backend/
│   ├── app/            # api/ services/ analytics/ ai/ auth/ core/ models/ reports/
│   ├── data/           # analytics-format CSVs  (data/erd/ = official ERD format)
│   ├── scripts/        # generate_data.py, generate_erd_data.py, etl_erd_to_analytics.py,
│   │                   #   seed_db.py, seed_users.py
│   ├── app-config.json # Catalyst AppSail config
│   └── requirements.txt
└── frontend/
    └── src/            # api/ (thin-thread) auth/ components/ pages/
```

---

## Quick Start (Windows)

Two terminals — backend first, then frontend.

### 1. Backend

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python scripts\generate_data.py     :: synthetic data (deterministic, seed 42)
python scripts\seed_db.py           :: build & load ksp.db
python scripts\seed_users.py        :: create police accounts

uvicorn app.main:app --reload --port 8000
```

Backend at **http://localhost:8000** · API docs at **/docs**.
(Alerts & demo users are also auto-created on startup.)

### 2. Frontend

```bat
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**.

### Login

| Username | Password | Access |
|---|---|---|
| `scrb.admin` | `ksp@2026` | State-wide + Audit Trail |
| `blr.sp` | `ksp@2026` | Bengaluru City only |
| `blr.sho` | `ksp@2026` | Single police station |

---

## Data Formats (switchable)

The system reads the **official Karnataka Police FIR schema** and derives its analytics tables from it:

```bat
python scripts\generate_erd_data.py         :: official ERD tables -> data/erd/
python scripts\seed_db.py --source erd      :: ERD -> ETL -> analytics -> seed
```

`--source native` (default) uses the analytics format directly. Both paths feed the identical backend. See `docs/09_ERD_Alignment_Catalyst.md`.

---

## Configuration (env vars — no code changes needed)

| Variable | Default | Purpose |
|---|---|---|
| `KSP_DATABASE_URL` | sqlite file | swap to PostgreSQL / Data Store |
| `KSP_REFERENCE_DATE` | `2026-07-15` | `auto` = use real system date (for live data) |
| `KSP_AUTH_PROVIDER` | `local` | `catalyst` for Catalyst Authentication |
| `KSP_AI_PROVIDER` | `mock` | `ollama` / `anthropic` |
| `KSP_CORS_ORIGINS` | localhost + `*` | deployed frontend domain |
| `VITE_USE_MOCK` (frontend) | `false` | `true` = standalone demo, no backend |
| `VITE_API_BASE` (frontend) | localhost | deployed backend URL |

Full reference: `docs/11_Configuration_Reference.md`.

---

## Deployment (Zoho Catalyst)

Deployment is mandatory for evaluation. Step-by-step guide with verified CLI commands: **`docs/10_Catalyst_Deployment_Guide.md`**.

Summary: backend → Catalyst **AppSail** (Python), frontend `npm run build` → **Web Client Hosting**. The backend self-seeds on first boot.

---

## Documentation

Full project docs in `docs/`:
`01` Problem Statement · `02` Project Plan · `03` Architecture · `04` DB Schema · `05` API · `06` Algorithms · `07` Frontend · `08` Demo Script · `09` ERD & Catalyst · `10` Deployment · `11` Configuration · `12` Security.

## Note on Data

No real crime data is used. Synthetic data across 20 real Karnataka districts carries **embedded ground-truth patterns** (hotspots, gang networks, repeat-offender MOs, a cybercrime spike, anomalies, socio-economic correlation) so every analytics feature is demonstrably working. Caste/religion fields exist in the source ERD but are **deliberately excluded** from analytics to avoid profiling.
