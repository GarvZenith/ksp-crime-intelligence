# System Architecture — KSP Crime Intelligence Platform

## High-Level Design

```
┌─────────────────────────────────────────────────────────┐
│  FRONTEND (React + Vite + Tailwind)          [Person 2] │
│  Dashboard │ Map/Hotspots │ Network Graph │ AI Search   │
│  Case Explorer │ Offender Profiles │ Alerts │ Reports   │
└────────────────────────┬────────────────────────────────┘
                         │ REST (JSON) /api/v1
┌────────────────────────┴────────────────────────────────┐
│  BACKEND — FastAPI (Python)                  [Person 1] │
│                                                          │
│  api/        → routers (thin controllers)                │
│  services/   → business logic                            │
│  analytics/  → hotspot, similarity, network, trends,     │
│                anomaly, risk (pure functions, testable)  │
│  ai/         → LLM provider abstraction, summary,        │
│                NL search, insights                       │
│  reports/    → PDF generation (ReportLab)                │
│  models/     → SQLAlchemy ORM                            │
│  schemas/    → Pydantic (request/response contracts)     │
│  core/       → config, db session, constants             │
└────────────────────────┬────────────────────────────────┘
                         │
        ┌────────────────┴───────────┐
        │  SQLite (dev) / PostgreSQL │
        │  Seed: synthetic CSVs      │
        └────────────────────────────┘
```

## Layer Rules

- Routers kabhi direct DB query nahi karte — services layer ke through
- Analytics = pure functions (DataFrame in → result out), API se decoupled, unit-testable
- AI layer provider-agnostic: `LLMProvider` interface → `OllamaProvider` | `AnthropicProvider` | `MockProvider` (env var se select; mock = demo kabhi crash nahi hota)

## Folder Structure (KSP/)

```
KSP/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config.py, database.py
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── api/           # routers: cases, offenders, dashboard,
│   │   │                  #   analytics, ai, alerts, reports
│   │   ├── services/      # business logic
│   │   ├── analytics/     # hotspot.py, similarity.py, network.py,
│   │   │                  #   trends.py, anomaly.py, risk.py
│   │   ├── ai/            # provider.py, summary.py, nl_search.py
│   │   └── reports/       # pdf_generator.py
│   ├── data/              # generated CSVs
│   ├── scripts/           # generate_data.py, seed_db.py
│   ├── tests/
│   └── requirements.txt
├── frontend/              # Person 2 (React)
└── README.md
```

## Key Decisions & Why

| Decision | Why | Alternative rejected |
|---|---|---|
| FastAPI single backend | AI/ML libs (sklearn, networkx, pandas) native; auto OpenAPI docs | Express + Python microservice — 2x integration overhead for a prototype |
| SQLite + SQLAlchemy | Zero setup, portable demo; ORM = Postgres swap trivial | Direct Postgres — setup friction har demo machine par |
| Synthetic data with embedded patterns | Real KSP data unavailable; patterns embed karne se algorithms demo mein kuch dikhaate hain | Random data — algorithms ko kuch nahi milta, demo flat |
| LLM provider abstraction + mock fallback | Demo network/API-key independent | Hard dependency on one API — single point of demo failure |
| DBSCAN for hotspots | Cluster count pehle se nahi pata, arbitrary shapes, noise handling | K-Means — k fix karna padta, circular clusters assume karta |

## API Contract (v1 — frozen for Person 2)

Base: `/api/v1`

| Endpoint | Purpose |
|---|---|
| `GET /dashboard/summary` | KPIs: total cases, districts, trend deltas |
| `GET /dashboard/timeseries?district=&crime_type=&granularity=` | Trend charts |
| `GET /dashboard/distribution?by=crime_type\|district\|time_of_day` | Breakdown charts |
| `GET /cases` (filters: district, station, type, date range, severity) | Case explorer |
| `GET /cases/{id}` | Case detail |
| `GET /offenders`, `GET /offenders/{id}` | Offender profiles + linked cases |
| `GET /analytics/hotspots?district=&time_window=` | GeoJSON clusters |
| `GET /analytics/similar-cases/{case_id}` | Ranked similar cases |
| `GET /analytics/network?offender_id=&depth=` | Nodes+edges graph JSON |
| `GET /analytics/trends` | Emerging trends + spike detection |
| `GET /analytics/anomalies` | Anomalous incidents |
| `GET /analytics/risk-map` | District/station risk scores |
| `GET /analytics/socio-correlation` | Crime vs socio-economic overlay |
| `POST /ai/search` | Natural language → structured query + results |
| `POST /ai/summarize/{case_id}` | AI case summary |
| `GET /alerts` | Active spike/anomaly alerts |
| `POST /reports/generate` | PDF investigation report |
