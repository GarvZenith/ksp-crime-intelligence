# Prototype Brief — KSP Crime Intelligence Platform

Datathon 2026 · Team Zenithsu · Challenge: AI-Driven Crime Analytics & Visualization Platform

## Problem Statement Addressed

Karnataka State Police maintains extensive crime records, but the current analytical ecosystem is fragmented:
- **Data silos & manual processes** — records live in independent, Excel-based silos with no integrated system.
- **No advanced analytics** — behavioral patterns, social interactions, and organized criminal networks stay undiscovered.
- **Information gaps** — SCRB receives limited, fragmented data, blocking state-wide analysis.
- **Reactive, not proactive** — no tools for emerging-trend detection or evidence-based prevention.

Our platform converts these siloed records into a **Strategic Intelligence Hub** for the State Crime Records Bureau.

## Key Features & Functionalities

1. **Advanced Visualization** — interactive dark-theme dashboards; geospatial map with DBSCAN **crime hotspots** (pulsing red zones) layering location × time-of-day; district drill-down.
2. **Criminological Network & Link Analysis** — 3D/2D co-offending graph that auto-detects organized groups from shared cases; repeat-offender profiles with Modus Operandi across jurisdictions; hidden-association detection.
3. **Predictive & Sociological Dashboards** — 0–100 district risk scores + 30-day forecasts; socio-economic correlation (unemployment ↔ property crime); anomaly call-outs with human-readable reasons.
4. **AI-Driven Intelligence** — natural-language search (English/Hinglish); AI case summaries & strategic briefs (facts computed deterministically, LLM only narrates — never hallucinates); TF-IDF case-similarity linkage.
5. **Automation** — spike/anomaly alert engine; one-click PDF investigation reports & SCRB briefs.
6. **Security & Governance** — authentication, role-based access with jurisdiction scoping (SCRB / District SP / SHO), and an immutable audit trail.

## Technology Stack

- **Frontend:** React 18, Vite, TypeScript, TailwindCSS, Leaflet, react-force-graph (Three.js), Recharts
- **Backend:** Python, FastAPI, SQLAlchemy
- **Analytics/AI:** pandas, numpy (custom DBSCAN, TF-IDF, z-score, graph algorithms — explainable, no black-box); LLM provider abstraction (mock / Ollama / Anthropic → Catalyst QuickML)
- **Database:** built to the **official Karnataka Police FIR ERD**; SQLite (dev) → Catalyst Data Store (prod)
- **Deployment:** Zoho Catalyst — AppSail (backend) + Web Client Hosting (frontend); Catalyst Authentication & API Gateway

## Algorithms (all explainable)

| Feature | Algorithm | Why |
|---|---|---|
| Hotspots | DBSCAN (haversine) | unknown cluster count, arbitrary shapes, noise handling |
| Case similarity | TF-IDF + cosine | deterministic, shows matched MO terms |
| Networks | co-offending graph + connected components | reveals gangs invisible in Excel |
| Spikes/trends | z-score vs history | transparent ("13× above normal") |
| Anomalies | explainable rarity scoring | investigators see *why* flagged |
| Risk | weighted multi-factor + linear forecast | auditable, tunable with SCRB |

## Proposed Impact & Use Case

- **Proactive policing** — hotspot + forecast intelligence enables targeted patrol deployment before crimes cluster.
- **Faster investigations** — network + similarity linkage surfaces organized crime and repeat offenders in seconds, not weeks.
- **State-wide visibility** — SCRB gets a unified, real-time picture across all 20 districts instead of fragmented reports.
- **Accountability** — every record access is audited; jurisdiction scoping enforces least-privilege.
- **Deployment-ready** — built to the official FIR schema and runs on Catalyst, so it can ingest real CCTNS data with configuration only (no code rewrite).

## Ethics Note

Caste/religion fields present in the source ERD are **deliberately excluded** from all analytics to prevent profiling.

---

## Links (fill before submission)

- **GitHub:** `<public repo URL>`
- **Demo Video:** `<YouTube unlisted / Google Drive public URL>`
- **Live (Catalyst):** `<AppSail + client URL>`
- **API docs:** `<AppSail URL>/docs`
