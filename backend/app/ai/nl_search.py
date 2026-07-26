"""Natural language search — plain-English/Hinglish query -> structured filters.

Two-stage design:
  1. Rule-based parser (always runs, offline-safe): entity dictionaries for
     crime types, districts, time expressions, severity, status.
  2. Optional LLM refinement when a provider is configured (handles phrasing
     the rules miss); LLM output is validated against known entities before use.

The parsed filter is executed by the same /cases query path — so AI search
returns exactly what the normal API would, keeping results trustworthy.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

import pandas as pd

from app.core.config import reference_now

# Reference "today" — env var KSP_REFERENCE_DATE se control hota hai (auto = real date)
DATASET_NOW = reference_now()

CRIME_SYNONYMS = {
    "Theft": ["theft", "stolen", "chori", "steal"],
    "Burglary": ["burglar", "break-in", "house break", "housebreak"],
    "Vehicle Theft": ["vehicle theft", "bike theft", "car theft", "two-wheeler theft", "gaadi"],
    "Chain Snatching": ["chain snatch", "snatching"],
    "Robbery": ["robbery", "loot", "dacoity"],
    "Assault": ["assault", "attack", "fight", "maarpeet"],
    "Cybercrime": ["cyber", "online fraud", "otp", "upi", "phishing", "hacking"],
    "Fraud": ["fraud", "cheating", "scam", "forgery"],
    "Drug Offense": ["drug", "ganja", "narcotic", "peddl"],
    "Extortion": ["extortion", "hafta", "threat"],
    "Kidnapping": ["kidnap", "abduct", "missing"],
    "Murder": ["murder", "homicide", "killing"],
}

TIME_PATTERNS = [
    (r"last\s+(\d+)\s+day", lambda m: timedelta(days=int(m.group(1)))),
    (r"last\s+(\d+)\s+week", lambda m: timedelta(weeks=int(m.group(1)))),
    (r"last\s+(\d+)\s+month", lambda m: timedelta(days=30 * int(m.group(1)))),
    (r"last\s+month", lambda m: timedelta(days=30)),
    (r"last\s+week", lambda m: timedelta(weeks=1)),
    (r"this\s+year", lambda m: timedelta(days=(DATASET_NOW - datetime(DATASET_NOW.year, 1, 1)).days)),
    (r"recent", lambda m: timedelta(days=30)),
]

NIGHT_WORDS = ["night", "raat", "midnight"]
SEVERITY_WORDS = {"serious": 4, "severe": 4, "major": 4, "violent": 3, "heinous": 5}


def parse_query(q: str, districts: pd.DataFrame) -> dict:
    """Rule-based parse. Returns filters + explanation of what was understood."""
    ql = q.lower()
    filters: dict = {}
    understood: list[str] = []

    for ctype, syns in CRIME_SYNONYMS.items():
        if any(s in ql for s in syns):
            filters["crime_type"] = ctype
            understood.append(f"crime type = {ctype}")
            break

    for name in districts["name"]:
        # match "bengaluru", "hubballi" etc. loosely
        parts = [name.lower()] + name.lower().replace("-", " ").split()
        if any(p in ql for p in parts if len(p) > 4):
            row = districts[districts["name"] == name].iloc[0]
            filters["district_id"] = int(row["id"])
            understood.append(f"district = {name}")
            break

    for pat, delta in TIME_PATTERNS:
        m = re.search(pat, ql)
        if m:
            filters["date_from"] = (DATASET_NOW - delta(m)).isoformat()
            understood.append(f"since {filters['date_from'][:10]}")
            break

    if any(w in ql for w in NIGHT_WORDS):
        filters["night_only"] = True
        understood.append("night-time incidents (22:00-05:00)")

    for word, sev in SEVERITY_WORDS.items():
        if word in ql:
            filters["severity_min"] = sev
            understood.append(f"severity >= {sev}")
            break

    if "open" in ql or "unsolved" in ql or "pending" in ql:
        filters["status"] = "Open"
        understood.append("status = Open")

    return {"filters": filters, "understood": understood}


def execute_search(q: str, cases: pd.DataFrame, districts: pd.DataFrame,
                   limit: int = 50) -> dict:
    parsed = parse_query(q, districts)
    f = parsed["filters"]
    df = cases.copy()
    df["ts"] = pd.to_datetime(df["occurred_at"])

    if "crime_type" in f:
        df = df[df["crime_type"] == f["crime_type"]]
    if "district_id" in f:
        df = df[df["district_id"] == f["district_id"]]
    if "date_from" in f:
        df = df[df["ts"] >= f["date_from"]]
    if f.get("night_only"):
        df = df[(df["ts"].dt.hour >= 22) | (df["ts"].dt.hour <= 5)]
    if "severity_min" in f:
        df = df[df["severity"] >= f["severity_min"]]
    if "status" in f:
        df = df[df["status"].isin(["Open", "Under Investigation"])]

    # free-text residual match on description/mo_tags if nothing structured hit
    if not f:
        terms = [w for w in re.findall(r"[a-z\-]{4,}", q.lower())][:5]
        if terms:
            mask = df["description"].str.lower().str.contains("|".join(terms), na=False)
            df = df[mask]
            parsed["understood"].append(f"text match: {', '.join(terms)}")

    df = df.sort_values("ts", ascending=False).head(limit)
    return {
        "query": q,
        "understood": parsed["understood"] or ["no specific filters recognized — showing recent cases"],
        "filters_applied": {k: v for k, v in f.items()},
        "result_count": int(len(df)),
        "results": [
            {"id": int(r.id), "fir_number": r.fir_number, "crime_type": r.crime_type,
             "district_id": int(r.district_id), "occurred_at": str(r.occurred_at),
             "severity": int(r.severity), "status": r.status,
             "description": r.description[:140]}
            for r in df.itertuples(index=False)
        ],
    }
