# Official ERD Alignment + Catalyst Deployment Plan

Source: `Police_FIR_ER_Diagram.pdf` (organizers ka official DB design) + Resources tab requirements.

## Strategy: ERD = source of truth, Analytics layer = derived views

```
Official ERD tables (CaseMaster, Accused, Victim, ...)   <- data yahan generate hoga
        │  etl_erd_to_analytics.py (mapping script)
        ▼
Humari analytical tables (cases, offenders, ...)          <- backend/analytics unchanged
        ▼
APIs -> Frontend                                          <- unchanged
```

Ye real-world pattern hai (OLTP schema → analytics views). Judges ko story: "System
KSP ke official FIR schema se data ingest karta hai; analytics layer views derive karta
hai." Zero rework, full compliance.

## Field Mapping (humari table ← ERD)

| Humara field | Official ERD source |
|---|---|
| cases.id | CaseMaster.CaseMasterID |
| cases.fir_number | CaseMaster.CrimeNo — **official format adopt**: 1-digit category + 4-digit DistrictID + 4-digit UnitID + 4-digit year + 5-digit serial (e.g. `1044300062026 00001`) |
| cases.crime_type | CrimeSubHead.CrimeHeadName (via CrimeMajorHeadID/CrimeMinorHeadID) |
| cases.description | CaseMaster.BriefFacts |
| cases.occurred_at | Inv_OccuranceTime / CaseMaster.IncidentFromDate |
| cases.reported_at | CaseMaster.InfoReceivedPSDate |
| cases.lat/lon | CaseMaster.latitude/longitude |
| cases.status | CaseStatusMaster.CaseStatusName |
| cases.severity | GravityOffence (Heinous/Non-Heinous) + section weightage se derived 1–5 |
| cases.district_id | Unit.DistrictID (via PoliceStationID) |
| cases.station_id | CaseMaster.PoliceStationID → Unit |
| offenders | Accused (+ ArrestSurrender for arrest history) |
| case_offenders | Accused.CaseMasterID linkage (role ← ArrestSurrender.IsAccused) |
| victims / case_victims | Victim table |
| police_stations | Unit (TypeID = Police Station) |
| districts | District (StateID = Karnataka) |
| — (new realism) | ActSectionAssociation → IPC/BNS sections per case |
| — (new realism) | Employee (IO/SHO), ChargesheetDetails (cstype A/B/C) |

Note: Complainant caste/religion/occupation lookups ERD mein hain — hum generate
karenge lekin analytics mein use NAHI karenge (profiling concerns; presentation mein
bolna ki deliberately excluded — ethics point, judges ko achha lagta hai).

## Naya Data Pipeline

1. `generate_erd_data.py` — official ERD tables ke CSVs (lookups seeded: 20 districts,
   real IPC/BNS acts-sections samples, crime heads/subheads, ranks, statuses)
2. `etl_erd_to_analytics.py` — ERD CSVs → analytical CSVs (upar ki mapping)
3. `seed_db.py` — unchanged

## Catalyst Deployment (MANDATORY — submission invalid without it)

| Humara component | Catalyst service |
|---|---|
| FastAPI backend | **AppSail** (Python managed runtime ya Docker) |
| React frontend | **Web Client Hosting** (static build) |
| SQLite | Prototype: bundled file; roadmap slide: **Data Store** |
| LLM (optional) | **QuickML LLM Serving** — provider abstraction mein `QuickMLProvider` add hoga |
| PDF reports | ReportLab in AppSail (SmartBrowz roadmap mention) |

### Deployment steps
1. Credits claim: https://catalyst.zoho.com/promotions.html?cn=KSPH26 → Zoho account
2. Catalyst CLI install: `npm i -g zcatalyst-cli` → `catalyst login`
3. Project init → AppSail service (backend zip: app/ + data/ + ksp.db + requirements)
4. Frontend: `npm run build` → `dist/` → Web Client Hosting upload
5. Frontend `.env.production`: `VITE_API_BASE=https://<appsail-url>/api/v1`
6. CORS mein Catalyst domain add karna (backend config.py)

## Updated Timeline

| Date | Kaam |
|---|---|
| 18 Jul | ERD generator + ETL + docs; Catalyst account/credits setup |
| 19 Jul | Catalyst deployment (backend + frontend), CORS/env fixes |
| 20 Jul | Deployed app end-to-end test + polish; QuickML LLM try (optional) |
| 21 Jul | Demo video + presentation deck |
| 22 Jul | **Submit** (4 din buffer) |
