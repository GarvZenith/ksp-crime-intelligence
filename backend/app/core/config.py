"""Central configuration. Env vars override defaults."""
import os
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/
DATA_DIR = BASE_DIR / "data"

DATABASE_URL = os.getenv("KSP_DATABASE_URL", f"sqlite:///{BASE_DIR / 'ksp.db'}")

# AI provider: "mock" | "ollama" | "anthropic"
AI_PROVIDER = os.getenv("KSP_AI_PROVIDER", "mock")
OLLAMA_URL = os.getenv("KSP_OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("KSP_OLLAMA_MODEL", "llama3.1")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("KSP_ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")

# ---------------------------------------------------------------------------
# Reference "today" — saare time-based analytics (30-day windows, trends,
# forecasts, NL date parsing) is ek hi value se chalte hain.
#
#   KSP_REFERENCE_DATE=auto         -> real system date (production / real data)
#   KSP_REFERENCE_DATE=2026-07-15   -> fixed date (demo stability ke liye default,
#                                      kyunki synthetic dataset isi din tak ka hai)
#
# Real FIR data lagane par sirf env var "auto" karna hai — code touch nahi.
# ---------------------------------------------------------------------------
_ref = os.getenv("KSP_REFERENCE_DATE", "2026-07-15").strip().lower()


def reference_now() -> datetime:
    if _ref in ("auto", "now", "today", ""):
        return datetime.now()
    return datetime.fromisoformat(_ref)


API_PREFIX = "/api/v1"

# CORS — deployed frontend (Catalyst Web Client Hosting) ka domain alag hota hai,
# isliye env se override kar sakte hain. Default "*" (prototype; no credentials).
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "KSP_CORS_ORIGINS", "http://localhost:5173,http://localhost:3000,*"
).split(",") if o.strip()]

# Catalyst AppSail listen port (docs: X_ZOHO_CATALYST_LISTEN_PORT, default 9000)
LISTEN_PORT = int(os.getenv("X_ZOHO_CATALYST_LISTEN_PORT", "8000"))

# Alert engine thresholds
SPIKE_ZSCORE_THRESHOLD = 2.0
SPIKE_WINDOW_DAYS = 30
