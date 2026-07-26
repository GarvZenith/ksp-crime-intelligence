# Database Schema — KSP Crime Intelligence Platform

SQLite (dev) via SQLAlchemy ORM → PostgreSQL-compatible design.

## Entity Relationship Overview

```
districts 1──* police_stations 1──* cases
cases *──* offenders   (via case_offenders)
cases *──* victims     (via case_victims)
districts 1──1 socio_economic_profiles
alerts *──1 districts
```

## Tables

### districts
| Column | Type | Notes |
|---|---|---|
| id | PK int | |
| name | text unique | 20 real Karnataka districts |
| region | text | e.g. Bengaluru, Mysuru, Belagavi division |
| lat, lon | float | district centroid |
| population | int | for per-capita rates |
| urbanization_index | float 0–1 | socio overlay |

### police_stations
| Column | Type | Notes |
|---|---|---|
| id | PK | |
| district_id | FK | |
| name | text | |
| lat, lon | float | |

### cases (FIR/incident)
| Column | Type | Notes |
|---|---|---|
| id | PK | |
| fir_number | text unique | e.g. `0087/2026/BLR-E` |
| crime_type | text enum | Theft, Burglary, Robbery, Assault, Murder, Cybercrime, Fraud, Kidnapping, Vehicle Theft, Drug Offense, Extortion, Chain Snatching |
| description | text | MO narrative — similarity/NL search ke liye |
| district_id, station_id | FK | |
| lat, lon | float | incident location (hotspots ke liye) |
| occurred_at | datetime | date + time-of-day (spatiotemporal clustering) |
| reported_at | datetime | |
| status | enum | Open, Under Investigation, Chargesheet Filed, Closed |
| severity | int 1–5 | |
| weapon_used | text nullable | |
| property_value | float nullable | stolen value ₹ |
| mo_tags | text (CSV) | e.g. `night,lock-breaking,two-wheeler` — MO matching |

### offenders
| Column | Type | Notes |
|---|---|---|
| id | PK | |
| name, age, gender | | synthetic |
| home_district_id | FK | |
| known_gang | text nullable | network analysis |
| mo_signature | text | habitual MO tags |
| first_arrest_date | date | |

### case_offenders (junction)
| case_id FK | offender_id FK | role: Accused/Suspect/Convicted |

### victims + case_victims (junction)
| Same pattern — id, name, age, gender | case_id, victim_id |

### socio_economic_profiles
| Column | Type | Notes |
|---|---|---|
| district_id | FK unique | |
| literacy_rate, unemployment_rate, per_capita_income | float | correlation dashboards |
| police_stations_count, population_density | | |

### alerts
| Column | Type | Notes |
|---|---|---|
| id | PK | |
| type | enum | SPIKE, ANOMALY, EMERGING_PATTERN |
| district_id | FK | |
| crime_type | text | |
| message | text | |
| severity | enum | LOW/MEDIUM/HIGH |
| created_at | datetime | |
| is_active | bool | |

## Design Notes

- **mo_tags as CSV text** — prototype simplicity; production mein separate `mo_tags` table + junction. Documented tradeoff.
- **lat/lon plain floats** — SQLite mein PostGIS nahi; haversine in Python. Production: PostGIS `geography` type + spatial index.
- **Junction tables** many-to-many ke liye (ek case mein multiple offenders, ek offender ke multiple cases) — network analysis isi se banta hai: offenders jo cases share karte hain = edges.
- **Indexes:** cases(district_id), cases(crime_type), cases(occurred_at) — dashboard filters in par chalte hain.

## Embedded Patterns in Synthetic Data (demo ke liye critical)

1. **Spatial hotspots** — 2–3 dense clusters per major city (e.g. Bengaluru mein theft cluster near tech corridor)
2. **Temporal patterns** — burglary raat mein, chain snatching morning/evening peaks
3. **Repeat offenders** — ~15% offenders ke 4+ cases, consistent MO tags
4. **Criminal networks** — 4–5 gangs; members share cases → graph mein clusters dikhte hain
5. **Trend spike** — last 60 days mein Cybercrime spike (alert engine demo)
6. **Anomalies** — kuch cases with unusual MO/location/time combos
7. **Socio correlation** — high unemployment districts mein property crime rate zyada
