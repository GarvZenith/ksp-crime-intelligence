# API Documentation — KSP Crime Intelligence Platform

Base URL: `http://localhost:8000/api/v1` · Interactive docs: `http://localhost:8000/docs`

## Dashboard

| Endpoint | Params | Returns |
|---|---|---|
| `GET /dashboard/summary` | — | KPIs: total/open cases, 30d delta %, districts, stations, offenders, avg severity |
| `GET /dashboard/timeseries` | `district_id, crime_type, months, granularity=day\|week\|month` | `[{bucket, count}]` |
| `GET /dashboard/distribution` | `by=crime_type\|district\|time_of_day\|status\|severity, months` | `[{key, count}]` |
| `GET /dashboard/map-points` | `district_id, crime_type, months, limit` | incident points for Leaflet layer |
| `GET /dashboard/districts` | — | district list with centroids |

## Cases & Offenders

| Endpoint | Notes |
|---|---|
| `GET /cases` | Filters: `district_id, station_id, crime_type, status, severity_min, date_from, date_to, search, page, page_size`. Paginated. |
| `GET /cases/{id}` | Case + district/station names + linked offenders (role, gang) + victims |
| `GET /offenders` | Filters: `gang, district_id, repeat_only, search`. Sorted by case count. |
| `GET /offenders/{id}` | Profile + case history + **MO profile** (tag frequencies) + jurisdictions spanned |
| `GET /offenders/meta/gangs` | Known gangs with member counts |

## Analytics

| Endpoint | Params | Returns |
|---|---|---|
| `GET /analytics/hotspots` | `district_id, crime_type, eps_km=2.0, min_samples=15` | clusters: centroid, radius, count, dominant types, time-of-day profile, peak window, intensity |
| `GET /analytics/similar-cases/{id}` | `top_k` | ranked matches with score + matched terms (explainable) |
| `GET /analytics/network` | `offender_id` (ego view) or none (full), `depth, min_component_size` | `{nodes, edges, components}` — nodes carry gang/degree/case_count |
| `GET /analytics/trends` | `months` | fastest-growing crime types with monthly counts + slope |
| `GET /analytics/spikes` | `z_threshold=2.0` | district×type spikes vs historical average (z-score) |
| `GET /analytics/anomalies` | `top_k` | flagged cases with human-readable reasons |
| `GET /analytics/risk-map` | — | per-district 0–100 risk score + level + 30d forecast + score components |
| `GET /analytics/socio-correlation` | — | Pearson r per indicator + district scatter data |

## AI

| Endpoint | Body | Notes |
|---|---|---|
| `POST /ai/search` | `{"query": "night burglaries in Bengaluru last 3 months", "limit": 50}` | Returns `understood` (parse explanation), `filters_applied`, results. Rule-based parser; works offline. |
| `POST /ai/summarize/{case_id}` | — | Investigation summary + similar cases. `provider` field shows mock/ollama/anthropic. |
| `GET /ai/insights` | — | Strategic brief for SCRB: spikes, trends, risk, networks + recommendations |

## Alerts & Reports

| Endpoint | Notes |
|---|---|
| `GET /alerts?active_only=true` | SPIKE / ANOMALY alerts with severity |
| `POST /alerts/refresh` | Recomputes alerts from current data (idempotent) |
| `POST /reports/generate` | Body: `{"type":"case","case_id":101}` or `{"type":"district","district_id":1}` (omit district_id for state-wide). Returns PDF download. |

## Design Notes

- All AI numeric claims come from analytics FACTS — the LLM only narrates; mock mode renders the same facts as templates (demo can never hallucinate or fail).
- Analytics endpoints read via a cached DataFrame loader (invalidated on row-count change).
- Errors: 404 unknown ids, 422 invalid params. Standard FastAPI error envelope.
