# Security Architecture — KSP Crime Intelligence Platform

Crime records mein victim names, accused details aur addresses hote hain. Isliye
security ko prototype mein bhi seriously implement kiya gaya hai, sirf roadmap
slide par nahi.

## 1. Authentication (Catalyst service #17)

Provider abstraction — wahi pattern jo LLM layer mein hai:

| `KSP_AUTH_PROVIDER` | Kya hota hai | Use kab |
|---|---|---|
| `local` (default) | Accounts DB mein, HMAC-SHA256 signed tokens | Local dev, offline demo |
| `catalyst` | **Catalyst Authentication** — frontend Web SDK se sign-in, backend Python SDK se session verify | Deployed submission |

Provider badalna = env var badalna. Code change zero.

**Token design** (local provider): JWT-style `header.payload.signature`, HMAC-SHA256,
8-hour expiry. Python standard library se implement kiya — koi third-party crypto
dependency nahi, matlab poora code auditable hai (police system ke liye relevant).

**Password storage:** PBKDF2-HMAC-SHA256, 120,000 iterations, per-user random salt,
constant-time comparison (timing attacks se bachav). Plain passwords kahin store
nahi hote.

Verified: galat password reject ✓ · token tamper detect ✓ · expiry enforce ✓

## 2. Authorization — Role-Based Access + Jurisdiction Scoping

Ye sirf UI hiding nahi hai — **backend par enforce hota hai**.

| Role | Data scope |
|---|---|
| `SCRB_ADMIN` | Poora Karnataka |
| `DISTRICT_SP` | Sirf apna district |
| `SHO` | Sirf apna police station |

Implementation (`app/auth/deps.py` → `Scope`): user ka requested filter scope ko
**narrow kar sakta hai, widen kabhi nahi**. SHO agar dusre district ka data maange
to usko apne hi station ka data milta hai.

**Information-leak protection:** jurisdiction ke bahar ka case maangne par **404
milta hai, 403 nahi**. 403 dene se confirm ho jata ki wo record exist karta hai —
ye khud ek leak hai.

Har crime-data router par router-level dependency lagi hai, isliye koi endpoint
galti se unprotected nahi reh sakta.

## 3. Audit Trail — accountability

`audit_logs` table: har authenticated request record hoti hai — **kaun officer,
kaunsa resource, kab, kis IP se, response code, duration**.

- Middleware se automatic — developer ko yaad rakhne ki zaroorat nahi
- Failed logins bhi record hote hain (brute-force detection)
- Read-only API (`/api/v1/audit`) — koi update/delete endpoint nahi, tamper-evident
- Sirf `SCRB_ADMIN` dekh sakta hai
- Frontend mein dedicated **Audit Trail** page

Ye police systems mein legally required hota hai — criminal record misuse ki
investigation isi se hoti hai.

## 4. Rate Limiting (Catalyst service #18 ke saath defence-in-depth)

- Catalyst **API Gateway** edge par throttling karta hai
- App ke andar bhi sliding-window limiter (default 120 req/min per IP, env se
  configurable) — direct access par bhi protection rahe
- 429 response mein `Retry-After` header

## 5. Error Handling

Teen global handlers:

| Case | Response |
|---|---|
| HTTP errors (404/401/403) | Clean JSON envelope + request ID |
| Validation errors | 422 with field-level details |
| Unhandled exceptions | **500 with generic message** — stack trace sirf server logs mein |

Har response mein `X-Request-ID` — user error report kare to log turant trace ho.
Stack traces kabhi client tak nahi jaate (information disclosure prevention).

## 6. Baaki security measures

| Measure | Status |
|---|---|
| SQL injection | ✅ SQLAlchemy ORM — saari queries parameterized |
| Input validation | ✅ Pydantic/FastAPI type + range validation |
| Secrets | ✅ Env vars (`KSP_SECRET_KEY`, API keys) — repo mein kabhi nahi |
| HTTPS/TLS | ✅ Catalyst platform provides |
| CORS | ✅ Env-configurable; wildcard ke saath credentials disabled (spec-correct) |
| Session storage | ✅ `sessionStorage`, `localStorage` nahi — shared police terminals par tab band hote hi token gayab |
| User enumeration | ✅ Login failure par identical message |
| Ethnic/religious profiling | ✅ ERD mein caste/religion columns hain par analytics mein **deliberately use nahi** kiye |

## 7. Honest gaps (production roadmap)

- **MFA** — police systems mein hona chahiye; Catalyst Authentication support karta hai
- **Data-at-rest encryption** — Catalyst Data Store par migrate karne se milega
- **PII masking/redaction** — victim names role ke hisaab se mask hone chahiye
- **Automated security testing** — SAST/dependency scanning CI mein (Catalyst Pipelines)
- **Session revocation list** — abhi token expiry tak valid rehta hai
- **Rate limiter state** — in-memory hai, multi-instance par shared cache
  (Catalyst Cache) chahiye

Ye gaps prototype scope ke bahar hain, lekin identify kiye gaye hain — jo unidentified
gap se behtar hai.

## Setup

```bat
:: local accounts seed
python scripts\seed_users.py

:: production par zaroori
set KSP_SECRET_KEY=<random-strong-key>
set KSP_DEMO_PASSWORD=<strong-password>
:: ya Catalyst Auth par switch
set KSP_AUTH_PROVIDER=catalyst
```

Demo accounts (password `ksp@2026`):

| Username | Role | Scope |
|---|---|---|
| `scrb.admin` | SCRB_ADMIN | State-wide |
| `blr.sp` | DISTRICT_SP | Bengaluru City |
| `mys.sp` | DISTRICT_SP | Mysuru |
| `blr.sho` | SHO | Ek police station |

**Demo mein dikhane layak:** `blr.sho` se login karo → Case Explorer mein sirf uske
station ke cases dikhte hain. `scrb.admin` se login karo → poora state + Audit Trail
page jisme dikhta hai ki SHO ne abhi kya-kya access kiya.
