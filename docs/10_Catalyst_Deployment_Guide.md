# Catalyst Deployment Guide — KSP Crime Intelligence Platform

**Deployment via Catalyst is MANDATORY** (Resources tab: "without exception").
Ye guide official Catalyst docs se verify ki gayi hai (links neeche).

## Kya kahan deploy hoga

| Component | Catalyst service | Stack |
|---|---|---|
| FastAPI backend (`backend/`) | **AppSail** — Catalyst-Managed Runtime | Python |
| React frontend (`frontend/dist`) | **Web Client Hosting** (client) | static |

Backend already deployment-ready hai:
- `app-config.json` — startup command, memory, env vars
- `app/core/bootstrap.py` — startup par DB khud seed ho jati hai (AppSail instance
  fresh disk ke saath aati hai, isliye ye zaroori tha) + alerts generate
- CORS env se configurable (`KSP_CORS_ORIGINS`, default `*`)

---

## STEP 0 — Prerequisites (ek baar)

```bat
node -v          :: >= 14 chahiye
npm install -g zcatalyst-cli
catalyst -v
catalyst login   :: browser khulega — Zoho account se login
```

---

## STEP 1 — Backend deploy (AppSail)

```bat
cd E:\Project\KSP\backend
catalyst init
```

CLI prompts par ye jawab dena:

| Prompt | Jawab |
|---|---|
| Project select/create | naya project banao: `KSPIntel` (ya existing select) |
| Resource type | **AppSail** select karo |
| Runtime type | **Catalyst-Managed Runtime** (Docker nahi) |
| Sample project? | **N** (humara apna app hai) |
| Is this the source directory? | **Y** |
| App name | `ksp-intel-api` |
| Build path | `E:\Project\KSP\backend` (absolute path) |
| Stack | **Python 3.11** (ya 3.10/3.12/3.13 — 3.9 mat chuno, wo deprecated hai aur code 3.10+ chahta hai) |

Init ke baad CLI apna `app-config.json` bana/overwrite kar sakti hai. **Usme ye 2
values check karke set karo** (humari file mein already hain):

```json
"command": "sh -c 'uvicorn app.main:app --host 0.0.0.0 --port ${X_ZOHO_CATALYST_LISTEN_PORT}'",
"memory": 512
```

> Kyun `sh -c`: AppSail startup command bina shell ke chalta hai, isliye
> `${X_ZOHO_CATALYST_LISTEN_PORT}` expand karne ke liye shell wrap zaroori hai
> (official docs mein yahi likha hai). Port env var ka default 9000 hai.

Phir deploy:

```bat
catalyst deploy appsail
```

CLI end mein **endpoint URL** dega, jaise:
`https://ksp-intel-api-XXXXXXXX.development.catalystappsail.in`

### Backend verify
Browser mein kholo:
- `<APPSAIL_URL>/health` → `{"status":"ok",...}`
- `<APPSAIL_URL>/docs` → Swagger UI
- `<APPSAIL_URL>/api/v1/dashboard/summary` → `total_cases: 5000`

Pehli request thodi slow hogi (instance spawn + auto-seed). Baad mein fast.

---

## STEP 2 — Frontend deploy (Web Client Hosting)

Pehle production API URL set karo — `frontend\.env.production` banao:

```
VITE_USE_MOCK=false
VITE_API_BASE=https://<APPSAIL_URL>/api/v1
```

Build karo:

```bat
cd E:\Project\KSP\frontend
npm run build          :: dist/ folder banega
```

Client resource init + deploy:

```bat
catalyst init          :: is baar "Client" resource select karo
```

| Prompt | Jawab |
|---|---|
| Resource type | **Client** |
| Client directory | `client` (default) |
| Framework | plain/none (hum apna Vite build daalenge) |

Ab `frontend\dist\*` ka saara content `client\` folder mein copy karo
(index.html client folder ki root mein hona chahiye), phir:

```bat
catalyst deploy client
```

CLI client URL dega — **yahi final demo link hai** jo submission mein dena hai.

---

## STEP 3 — Post-deploy checks

- [ ] `<APPSAIL_URL>/health` → ok
- [ ] Client URL khulta hai, sidebar bottom par **"LIVE — backend connected"** (green)
- [ ] Dashboard numbers aa rahe hain (5000 cases)
- [ ] Map, 3D network, AI search, alerts sab chal rahe hain
- [ ] Reports → Generate PDF download hota hai
- [ ] Agar backend down ho to bhi UI mock par fallback ho jata hai (thin thread) —
      demo kabhi blank nahi

## Troubleshooting

| Problem | Fix |
|---|---|
| Deploy ke baad 502 / app not starting | Console → AppSail → Configurations → startup command check karo (`sh -c '...'` wala) |
| Dependencies install nahi hui | `requirements.txt` build path ki root mein hona chahiye (`backend\requirements.txt` — hai) |
| Frontend mein data nahi aa raha, console mein CORS error | AppSail env var `KSP_CORS_ORIGINS` = `*` (ya client domain) set karo, redeploy |
| Frontend mock data dikha raha hai | `.env.production` mein `VITE_USE_MOCK=false` + `VITE_API_BASE` sahi hai? Rebuild + redeploy |
| Slow first load | Normal — instance cold start + auto-seed. Demo se pehle ek baar URL kholke warm kar lena. |

## Submission mein kya dena hai

- **Live demo link** (client URL)
- **API link** (`<APPSAIL_URL>/docs`)
- GitHub repo
- Demo video + deck

---

Sources: [Deploy AppSail from CLI](https://docs.catalyst.zoho.com/en/serverless/help/appsail/catalyst-managed-runtimes/deploy-from-cli/) · [AppSail Configurations](https://docs.catalyst.zoho.com/en/serverless/help/appsail/appsail-configurations/) · [Python on AppSail](https://docs.catalyst.zoho.com/en/serverless/help/appsail/help-guides/python/overview/) · [Install Catalyst CLI](https://docs.catalyst.zoho.com/en/getting-started/installing-catalyst-cli/)
