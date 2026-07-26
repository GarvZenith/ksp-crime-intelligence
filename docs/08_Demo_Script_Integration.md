# Demo Script + Integration Checklist

## Integration Steps (sirf approval ke baad — 5 min)

1. Backend chalao: `cd backend` → `.venv\Scripts\activate` → `uvicorn app.main:app --port 8000`
2. `frontend` folder mein `.env` file banao, usme ek line: `VITE_USE_MOCK=false`
3. Frontend restart: `npm run dev`
4. Sidebar bottom check: "STANDALONE MODE" → **"LIVE — backend connected"** (green dot)
5. Har page ghumo — data ab real backend se aayega (values almost same dikhengi, kyunki mock unhi seeded values par bana tha)
6. Reports page se PDF download test karo (ab kaam karega)

**Dhaaga todna (rollback):** `.env` se line hatao ya `VITE_USE_MOCK=true` karo → frontend
wapas standalone. Zero code change. Agar live mode mein backend crash bhi ho jaye to
har API call khud mock par fallback karti hai — demo kabhi blank nahi hoga.

## Demo Video Script (~4-5 min)

| # | Screen | Bolna kya hai | Sec |
|---|---|---|---|
| 1 | Challenge slide / title | "KSP ke paas records hain, intelligence nahi — Excel silos mein patterns invisible hain. Humne banaya Crime Intelligence Platform." | 20 |
| 2 | Command Dashboard | "5000 FIRs ka live posture — 30-din delta, crime mix, time-of-day patterns, aur AI-generated strategic brief jo SCRB command ke liye har metric ko action mein translate karta hai." | 40 |
| 3 | Geo Intelligence | "Har dot ek FIR hai. Ye pulsing red zones DBSCAN se detect hue hotspots hain. [Time slider chalao] Raat mein burglary clusters, subah chain-snatching — spatiotemporal layering, jo challenge ne maanga tha." | 50 |
| 4 | Network Analysis | "Ye 5 clusters humne nahi banaye — algorithm ne co-accused records se khud detect kiye. [Node hover] Instant dossier — address, fingerprint ID. [Click] Full criminal record with charged cases. Excel mein ye hafte ka kaam tha." | 50 |
| 5 | AI Search | "[Type: night burglaries in Bengaluru last 3 months] System query samajhta hai — dekhiye 'understood' chips — aur structured filters mein convert karta hai. Investigator ko SQL nahi aani chahiye." | 30 |
| 6 | Predictive Intel | "Risk forecasting: Bengaluru City 79/100, agle 30 din mein ~90 incidents predicted. Neeche socio-economic correlation — unemployment vs property crime r=0.61 — 'why behind the where'." | 40 |
| 7 | Alert Center | "Alert engine ne Hassan mein cybercrime spike pakda — 13x normal, z-score 8.6. Ye proactive policing hai, reactive nahi." | 25 |
| 8 | Reports | "[Generate PDF] Ek click mein SCRB-ready intelligence brief — KPIs, spikes, risk ranking, AI narrative. [PDF kholo]" | 30 |
| 9 | Architecture slide | "FastAPI + React, saare algorithms explainable (DBSCAN, TF-IDF, z-score), LLM sirf computed facts narrate karta hai — kabhi hallucinate nahi karta. Production roadmap: CCTNS integration, PostGIS, pgvector." | 30 |

**Recording tips:** 1080p screen record (OBS), background music halka, har transition par
2 sec pause. Network page ka auto-rotate camera recording mein bahut achha dikhta hai.

## Submission Checklist (26 July se pehle, target 22)

- [ ] Integration test pass (upar wale steps)
- [ ] Demo video (4-5 min, YouTube unlisted ya file)
- [ ] Presentation deck (PPT) — problem, solution, architecture, algorithms, demo screenshots, roadmap
- [ ] GitHub repo push (README + docs saath)
- [ ] **Hack2skill submission page ke exact requirements verify karo** — kya format mangte hain (video length, PPT template, repo public/private)
- [ ] Team details / challenge selection portal par confirm
