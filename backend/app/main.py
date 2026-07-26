"""KSP Crime Intelligence Platform — FastAPI application entrypoint.

Run:  uvicorn app.main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.deps import current_user

import os

from app.core.config import API_PREFIX, CORS_ORIGINS
from app.core.middleware import (AuditMiddleware, RateLimitMiddleware,
                                 RequestContextMiddleware, install_exception_handlers)
from app.api import ai, alerts, analytics, audit, auth, cases, dashboard, offenders, reports

app = FastAPI(
    title="KSP Crime Intelligence Platform",
    description="AI-Driven Crime Analytics & Visualization Platform — Datathon 2026 prototype",
    version="0.1.0",
)

install_exception_handlers(app)

# Middleware order matters: outermost first.
#   context (request id/timing) -> rate limit -> audit -> CORS -> routes
app.add_middleware(AuditMiddleware)
app.add_middleware(
    # 600/min (10 req/sec per IP) — normal UI use (pagination + 45s polling) ke
    # liye kaafi headroom, lekin abuse abhi bhi rukta hai. Login is limiter se
    # exempt hai (middleware mein), taaki data browsing kabhi login block na kare.
    RateLimitMiddleware,
    limit=int(os.getenv("KSP_RATE_LIMIT", "600")),
    window_seconds=int(os.getenv("KSP_RATE_WINDOW", "60")),
)
app.add_middleware(RequestContextMiddleware)

_allow_all = "*" in CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _allow_all else CORS_ORIGINS,
    # CORS spec: wildcard origin ke saath credentials allowed nahi — hum
    # credentials use bhi nahi karte (token-less prototype APIs).
    allow_credentials=not _allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _bootstrap() -> None:
    """Cloud deployment par DB fresh hoti hai — auto seed + alerts."""
    from app.core.bootstrap import ensure_seeded
    try:
        print("[startup] bootstrap:", ensure_seeded())
    except Exception as exc:  # startup kabhi block na ho
        print("[startup] bootstrap skipped:", exc)

# /auth is public (login); /audit enforces SCRB_ADMIN internally.
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(audit.router, prefix=API_PREFIX)

# Every crime-data router requires an authenticated police user.
# Router-level dependency = koi endpoint galti se unprotected nahi reh sakta.
_protected = [Depends(current_user)]
for _router in (dashboard.router, cases.router, offenders.router, analytics.router,
                ai.router, alerts.router, reports.router):
    app.include_router(_router, prefix=API_PREFIX, dependencies=_protected)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ksp-crime-intelligence"}
