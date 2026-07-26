# Frontend Architecture & Design — KSP Crime Intelligence Platform

## Concept: "Command Center" UI

Enterprise intelligence software jaisa — SCRB ka strategic operations room. Futuristic dark theme, lekin police analysts ke liye readable aur functional.

## Tech Stack

| Layer | Choice | Kyun |
|---|---|---|
| Framework | React 18 + Vite + TypeScript | Fast dev, typed contracts, industry standard |
| Styling | TailwindCSS + custom design tokens | Rapid, consistent |
| Charts | Recharts | Declarative, dashboard-grade |
| Maps | Leaflet + react-leaflet (dark CARTO tiles) | Free, no API key, offline-safe tiles fallback |
| Network Graph | react-force-graph-3d (Three.js) | **3D rotating criminal network** — futuristic centerpiece |
| Icons | lucide-react | Clean, consistent |
| Routing | react-router-dom | Standard |

## THE THIN THREAD — Integration Strategy (critical)

Requirement: frontend backend se **ek patle dhaage** se juda ho; todne par dono side zero-bug alag ho jayein. Integration sirf approval ke baad.

```
       pages/ components/          <- kabhi fetch nahi karte
              │
        src/api/index.ts           <- SINGLE data gateway (typed functions)
         │              │
   mock/data.ts    client.ts       <- YAHI EK FILE backend jaanti hai
   (default ON)    (fetch, sirf flag on hone par active)
```

Rules:
1. **Sirf `src/api/client.ts`** mein backend URL/fetch hai. Poore codebase mein aur kahin `fetch`/URL nahi.
2. Default **mock mode**: `VITE_USE_MOCK` unset/true → saara data `mock/data.ts` se (backend ke exact response shapes + seeded values ke saath, taaki integration ke baad UI pixel-same rahe).
3. **Integration (approval ke baad):** `.env` mein `VITE_USE_MOCK=false` — bas. Code change zero.
4. **Separation (dhaaga todna):** flag wapas hata do — frontend phir standalone. `client.ts` delete bhi kar do to sirf `api/index.ts` ki 1 import line badalti hai.
5. Real API fail ho to bhi **auto-fallback mock par** — demo kabhi blank nahi hoga.

## Design System

| Token | Value | Use |
|---|---|---|
| bg-base | `#060a13` | App background (deep space navy) |
| bg-panel | `#0c1322` / glass `rgba(15,23,42,.6)` + blur | Cards/panels |
| border | `#1c2940` | Panel borders, 1px |
| accent-cyan | `#22d3ee` | Primary accent, active states, glows |
| accent-blue | `#3b82f6` | Charts, links |
| danger | `#f43f5e` | Alerts, spikes, red-zone pulse |
| warn | `#f59e0b` | Medium severity |
| ok | `#34d399` | Low risk, success |
| text-primary | `#e2e8f0` | Headings |
| text-muted | `#64748b` | Labels, meta |
| Font UI | Inter (fallback system-ui) | Body |
| Font data | JetBrains Mono | Numbers, FIR ids, coordinates |

Futuristic effects: glassmorphism panels, cyan glow on hover/active, animated scanline header, pulsing red hotspot rings (CSS `@keyframes pulse-ring`), grid overlay background, count-up KPI numbers, 3D network graph.

## Pages (9)

| Route | Page | Key elements |
|---|---|---|
| `/` | Command Dashboard | KPI cards (count-up), crime timeseries area chart, type distribution, time-of-day radar, live alert ticker, risk top-5 |
| `/map` | Geo Intelligence | Dark Leaflet map, incident layer, **pulsing hotspot rings**, time-of-day slider, district drill-down, risk choropleth toggle |
| `/network` | Network Analysis | **3D force graph** — gangs color-coded, node = offender (size = case count), click = ego view + profile panel |
| `/cases` | Case Explorer | Filterable table, severity chips, case detail drawer, similar-cases panel |
| `/offenders` | Offender Profiles | Repeat offender list, MO tag cloud, jurisdiction span, case timeline |
| `/search` | AI Search | Natural language bar ("night burglaries in Bengaluru..."), "understood" chips, results |
| `/predictive` | Predictive Intel | District risk ranking + forecast, socio-economic correlation scatter, anomaly callouts |
| `/alerts` | Alert Center | SPIKE/ANOMALY feed, severity filters, red pulse indicators |
| `/reports` | Reports | Report generator UI (case/district), PDF download |

## Folder Structure

```
frontend/
├── index.html, vite.config.ts, tailwind.config.js, tsconfig.json, package.json
└── src/
    ├── main.tsx, App.tsx (router), index.css (tokens + effects)
    ├── api/
    │   ├── index.ts      # gateway — pages sirf isse import karte hain
    │   ├── client.ts     # THE THREAD (fetch, flag-gated)
    │   ├── types.ts      # response types = backend contract
    │   └── mock/data.ts  # seeded-data-accurate mock responses
    ├── components/
    │   ├── layout/  (Shell, Sidebar, Topbar)
    │   └── ui/      (StatCard, Panel, Badge, Loader, ...)
    ├── pages/       (9 pages)
    └── lib/         (utils, constants)
```

## Run

```bat
cd frontend
npm install
npm run dev        :: http://localhost:5173  (mock mode — backend ki zaroorat NAHI)
```

Integration (sirf approval ke baad): `frontend/.env` → `VITE_USE_MOCK=false` + backend on :8000.
