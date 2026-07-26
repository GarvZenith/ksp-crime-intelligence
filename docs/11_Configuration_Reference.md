# Configuration Reference — kya env se badal sakte hain

Goal: **real data ya naya environment aane par source code touch na karna pade.**
Sab kuch environment variables se control hota hai.

## Backend env vars (`app/core/config.py`)

| Variable | Default | Kya karta hai |
|---|---|---|
| `KSP_DATABASE_URL` | `sqlite:///backend/ksp.db` | DB connection. PostgreSQL par jaana ho to bas ye badlo — ORM ki wajah se code same rehta hai |
| `KSP_REFERENCE_DATE` | `2026-07-15` | Saare time-based analytics ka "aaj". **Real data ke liye `auto` set karo** → system date use hoga |
| `KSP_AI_PROVIDER` | `mock` | `mock` \| `ollama` \| `anthropic` — LLM backend |
| `KSP_OLLAMA_URL` / `KSP_OLLAMA_MODEL` | `localhost:11434` / `llama3.1` | Local LLM |
| `ANTHROPIC_API_KEY` / `KSP_ANTHROPIC_MODEL` | — | Cloud LLM |
| `KSP_CORS_ORIGINS` | `localhost:5173,localhost:3000,*` | Deployed frontend ka domain |
| `X_ZOHO_CATALYST_LISTEN_PORT` | `8000` | Catalyst khud set karta hai |

## Frontend env vars (`frontend/.env`)

| Variable | Default | Kya karta hai |
|---|---|---|
| `VITE_USE_MOCK` | `true` (mock) | `false` = backend se live data (thin thread switch) |
| `VITE_API_BASE` | `http://localhost:8000/api/v1` | Backend URL — deploy par Catalyst URL |

## Analytics thresholds (`config.py`, code default hai par env-ready)

| Setting | Default | Note |
|---|---|---|
| `SPIKE_ZSCORE_THRESHOLD` | 2.0 | Spike detect karne ki sensitivity |
| `SPIKE_WINDOW_DAYS` | 30 | Comparison window |
| Hotspot `eps_km`, `min_samples` | 2.0, 15 | **API params hain** — har request mein badal sakte ho, code nahi |

## Real data aane par kya karna hoga (checklist)

1. `KSP_REFERENCE_DATE=auto` set karo
2. Data ko official ERD format mein `data/erd/` mein rakho → `python scripts\seed_db.py --source erd`
3. Naye crime types aayein to `nl_search.py` ke `CRIME_SYNONYMS` mein add karo *(ye ek jagah hai jahan editing lagegi — synonyms inherently language-specific hain)*
4. Bas. Baaki sab automatic:
   - Naye districts → DB se aate hain, hardcoded nahi
   - Naye gangs → frontend colours auto-assign hote hain
   - Naye police stations, officers, sections → sab data-driven

## Jo abhi bhi code mein hai (honest list)

| Cheez | Kahan | Kyun theek hai / kab badalna hoga |
|---|---|---|
| Crime type synonyms (Hinglish NL search) | `ai/nl_search.py` | Language mapping hai — naye crime type par ek line add. Production mein LLM layer ise replace kar deta hai |
| Risk score weights (40/25/20/15) | `analytics/risk.py` | Domain tuning — SCRB ke saath calibrate hona chahiye, isliye code mein explicit rakha (transparent) |
| Anomaly score weights (0.55/0.30/0.15) | `analytics/anomaly.py` | Same — explainability ke liye visible |
| Synthetic data constants (districts, gangs, MO tags) | `scripts/generate_*.py` | Sirf **data generation** ke liye — real data aane par ye scripts chalti hi nahi |
| Demo mock data | `frontend/src/api/mock/` | Sirf standalone mode ke liye; live mode mein use hi nahi hota |

Matlab: **runtime code mein koi environment-specific ya dataset-specific hardcoding
nahi hai.** Jo values code mein hain wo domain tuning parameters hain, jinhe
deliberately visible rakha gaya hai (police analysts ko dikhna chahiye ki risk score
kaise bana).
