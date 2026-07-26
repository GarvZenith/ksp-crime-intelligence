# Project Plan — KSP Crime Intelligence Platform

**Internal deadline:** 22 July 2026 (submission window closes 26 July)
**Today:** 17 July 2026 → **5.5 working days**

## Team Split

| | Role | Scope |
|---|---|---|
| **Person 1 (Garv)** | AI + Backend + Data Engineer — "Brain" | Data, DB, APIs, algorithms, AI, reports |
| **Person 2** | Frontend + UI/UX — "Face" | React dashboard, maps, graphs, charts, demo polish |

## Tech Stack (final)

- **Backend:** Python **FastAPI** — ek hi backend mein API + AI/ML (scikit-learn, NetworkX, pandas directly usable). Express + separate Python service reject kiya: 2 backends = 2x integration time.
- **Database:** **SQLite via SQLAlchemy ORM** for prototype (zero-setup, file-based, demo anywhere). ORM ki wajah se PostgreSQL swap = 1 line config change. Production path documented as PostgreSQL + PostGIS.
- **Frontend (Person 2):** React + Vite + TailwindCSS, Leaflet (maps), Cytoscape.js/react-force-graph (network), Recharts (charts)
- **AI:** LLM provider abstraction — Ollama (local) / Anthropic API / deterministic mock fallback, taaki demo kabhi fail na ho
- **Reports:** ReportLab (PDF)

## Compressed Timeline (original Day 1–6 plan → 5.5 days)

Original plan **approved** — structure sahi hai, bas day-wise ko compress kiya:

| Date | Person 1 (Backend/AI) | Person 2 (Frontend) |
|---|---|---|
| **17 Jul** | Architecture, DB schema, dataset generator, CSVs | Project setup, layout shell, design system |
| **18 Jul** | FastAPI setup, DB integration, CRUD + dashboard APIs | Dashboard page, charts with mock data |
| **19 Jul** | Algorithms: hotspots, similarity, network graph, trends | Map view + hotspot layer, network graph view |
| **20 Jul** | AI: LLM integration, summaries, NL search, risk prediction | AI search UI, case detail, offender profiles |
| **21 Jul** | PDF reports, alert engine, API optimization | Alerts UI, report download, integration |
| **22 Jul** | Bug fixing, end-to-end testing, **submission** (video + deck + repo) | Demo polish, video recording |

**Buffer:** 23–26 July agar kuch chhoot jaye.

## Deliverables Checklist

- [ ] Working prototype (backend + frontend integrated)
- [ ] Synthetic CSV datasets (realistic Karnataka data)
- [ ] API documentation
- [ ] Architecture + DB schema docs
- [ ] Demo video + presentation (submission requirements page se verify karna hai)
- [ ] GitHub repo

## Plan Review Notes (original 6-day plan par feedback)

- ✅ Sequencing sahi hai: data → backend → algorithms → AI → reports
- ⚠️ "Day 6 integration support" ko har din spread kiya — Person 2 ko APIs milte hi integrate karna chahiye, end mein nahi
- ⚠️ API contract Day 1 par hi freeze karna zaroori hai taaki Person 2 mock data se parallel kaam kare
- ➕ Added: socio-economic overlay data (challenge explicitly maangta hai, original plan mein missing tha)
