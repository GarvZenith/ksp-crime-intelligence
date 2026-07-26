"""Trend analysis + spike detection (drives 'red-zone pulsing' alerts).

Algorithm: per (district, crime_type), compare last-30d count against the
historical 30-day mean/std -> z-score. z >= threshold = spike.

Why z-score over fancy models: transparent ("3.1x above normal"), robust with
24 months of history, zero training. Production: STL decomposition /
Prophet-style seasonality handling.

Complexity: O(n) group-bys.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.config import reference_now

# Reference "today" — env var KSP_REFERENCE_DATE se control hota hai (auto = real date)
DATASET_NOW = pd.Timestamp(reference_now())


def _window_counts(df: pd.DataFrame, now: pd.Timestamp, window_days: int = 30):
    ts = pd.to_datetime(df["occurred_at"])
    hist = df[ts < now - pd.Timedelta(days=window_days)].copy()
    recent = df[ts >= now - pd.Timedelta(days=window_days)]
    return hist, recent, ts


def detect_spikes(
    cases: pd.DataFrame,
    districts: pd.DataFrame,
    z_threshold: float = 2.0,
    window_days: int = 30,
    now: pd.Timestamp = DATASET_NOW,
) -> list[dict]:
    df = cases.copy()
    df["ts"] = pd.to_datetime(df["occurred_at"])
    dname = districts.set_index("id")["name"]

    recent = df[df["ts"] >= now - pd.Timedelta(days=window_days)]
    hist = df[df["ts"] < now - pd.Timedelta(days=window_days)].copy()
    # historical 30-day-bucket counts per (district, type)
    hist["bucket"] = ((now - hist["ts"]).dt.days // window_days)

    spikes = []
    for (did, ctype), grp in hist.groupby(["district_id", "crime_type"]):
        buckets = grp.groupby("bucket").size()
        # reindex over all observed buckets so empty periods count as 0
        all_buckets = range(1, int(hist["bucket"].max()) + 1)
        series = buckets.reindex(all_buckets, fill_value=0)
        mu, sigma = float(series.mean()), float(series.std(ddof=0))
        cur = int(((recent["district_id"] == did) & (recent["crime_type"] == ctype)).sum())
        if sigma < 0.5:
            sigma = max(sigma, 1.0)  # avoid div-by-tiny for sparse series
        z = (cur - mu) / sigma
        if z >= z_threshold and cur >= 5:
            spikes.append({
                "district_id": int(did),
                "district": dname.get(did, str(did)),
                "crime_type": ctype,
                "current_30d": cur,
                "historical_avg_30d": round(mu, 1),
                "z_score": round(z, 2),
                "ratio": round(cur / mu, 1) if mu else None,
                "severity": "HIGH" if z >= 3 else "MEDIUM",
            })
    spikes.sort(key=lambda s: -s["z_score"])
    return spikes


def emerging_trends(cases: pd.DataFrame, months: int = 6,
                    now: pd.Timestamp = DATASET_NOW) -> list[dict]:
    """Crime types with strongest monthly growth (linear slope over recent months)."""
    df = cases.copy()
    df["ts"] = pd.to_datetime(df["occurred_at"])
    df = df[df["ts"] >= now - pd.DateOffset(months=months)]
    df["month"] = df["ts"].dt.to_period("M").astype(str)

    out = []
    months_sorted = sorted(df["month"].unique())
    if len(months_sorted) < 3:
        return out
    x = np.arange(len(months_sorted))
    for ctype, grp in df.groupby("crime_type"):
        series = grp.groupby("month").size().reindex(months_sorted, fill_value=0).to_numpy(float)
        slope = float(np.polyfit(x, series, 1)[0])
        mean = series.mean() or 1
        out.append({
            "crime_type": ctype,
            "monthly_counts": {m: int(c) for m, c in zip(months_sorted, series)},
            "slope_per_month": round(slope, 2),
            "growth_pct_per_month": round(100 * slope / mean, 1),
        })
    out.sort(key=lambda t: -t["growth_pct_per_month"])
    return out
