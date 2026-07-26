"""Anomaly detection — flags incidents deviating from behavioral norms.

Algorithm: explainable rarity scoring (not a black box — investigators must
be able to see WHY something is flagged):

  score = w1 * MO-rarity + w2 * hour-deviation + w3 * location-oddity

  - MO-rarity      : how unusual each MO tag is for that crime type
                     (1 - P(tag | crime_type))
  - hour-deviation : z-score of incident hour vs the type's hour distribution
  - location-oddity: distance from the district's incident centroid vs typical spread

Why not IsolationForest: needs sklearn, and outputs an opaque score. This
formulation returns human-readable reasons per flag. Complexity: O(n).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def detect_anomalies(cases: pd.DataFrame, top_k: int = 50) -> list[dict]:
    df = cases.copy()
    df["ts"] = pd.to_datetime(df["occurred_at"])
    df["hour"] = df["ts"].dt.hour

    # --- P(tag | crime_type) ---
    tag_prob: dict[str, dict[str, float]] = {}
    for ctype, grp in df.groupby("crime_type"):
        counts: dict[str, int] = {}
        for tags in grp["mo_tags"].fillna(""):
            for t in filter(None, tags.split(",")):
                counts[t] = counts.get(t, 0) + 1
        n = max(1, len(grp))
        tag_prob[ctype] = {t: c / n for t, c in counts.items()}

    # --- hour stats per type (circular-ish approximation is fine at prototype scale) ---
    hour_mu = df.groupby("crime_type")["hour"].mean()
    hour_sd = df.groupby("crime_type")["hour"].std().fillna(4).clip(lower=2)

    # --- district spatial spread ---
    dcent = df.groupby("district_id")[["lat", "lon"]].mean()
    dspread = df.groupby("district_id").apply(
        lambda g: float(np.hypot(g["lat"] - g["lat"].mean(), g["lon"] - g["lon"].mean()).std() or 0.01),
        include_groups=False,
    )

    results = []
    for r in df.itertuples(index=False):
        reasons = []
        probs = tag_prob.get(r.crime_type, {})
        tags = [t for t in str(r.mo_tags or "").split(",") if t]
        rare = [(t, probs.get(t, 0.0)) for t in tags]
        mo_score = float(np.mean([1 - p for _, p in rare])) if rare else 0.0
        for t, p in rare:
            if p < 0.03:
                reasons.append(f"MO tag '{t}' is rare for {r.crime_type} ({p:.1%} of cases)")

        hz = abs(r.hour - hour_mu.get(r.crime_type, 12)) / hour_sd.get(r.crime_type, 4)
        hour_score = min(1.0, hz / 3)
        if hz > 2:
            reasons.append(f"Unusual hour ({r.hour:02d}:00) for {r.crime_type}")

        cent = dcent.loc[r.district_id]
        d = float(np.hypot(r.lat - cent["lat"], r.lon - cent["lon"]))
        loc_z = d / max(dspread.loc[r.district_id], 0.01)
        loc_score = min(1.0, loc_z / 4)
        if loc_z > 3:
            reasons.append("Location far outside the district's usual incident zone")

        score = 0.55 * mo_score + 0.30 * hour_score + 0.15 * loc_score
        if reasons:
            results.append({
                "case_id": int(r.id),
                "fir_number": r.fir_number,
                "crime_type": r.crime_type,
                "district_id": int(r.district_id),
                "occurred_at": str(r.occurred_at),
                "anomaly_score": round(score, 3),
                "reasons": reasons,
            })

    results.sort(key=lambda x: -x["anomaly_score"])
    return results[:top_k]
