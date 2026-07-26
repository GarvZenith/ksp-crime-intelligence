"""Predictive risk scoring + socio-economic correlation.

Risk score per district (0-100):
  risk = 40 * recent_rate_norm      (per-capita incidents, last 90d)
       + 25 * trend_norm            (monthly growth slope, last 6 months)
       + 20 * severity_norm         (avg severity, last 90d)
       + 15 * unsolved_norm         (open-case ratio)

Forecast: linear extrapolation of monthly counts (numpy polyfit) per district
-> next-30d expected incidents. Transparent baseline; production upgrade =
seasonal model (SARIMA/Prophet) or gradient boosting with socio features.

Socio correlation: Pearson r between district indicators and per-capita
crime rates — the "why behind the where" view.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.config import reference_now

# Reference "today" — env var KSP_REFERENCE_DATE se control hota hai (auto = real date)
DATASET_NOW = pd.Timestamp(reference_now())


def _norm(s: pd.Series) -> pd.Series:
    rng = s.max() - s.min()
    return (s - s.min()) / rng if rng else s * 0


def district_risk(cases: pd.DataFrame, districts: pd.DataFrame,
                  now: pd.Timestamp = DATASET_NOW) -> list[dict]:
    df = cases.copy()
    df["ts"] = pd.to_datetime(df["occurred_at"])
    recent = df[df["ts"] >= now - pd.Timedelta(days=90)]
    d = districts.set_index("id")

    rate = (recent.groupby("district_id").size() / d["population"] * 100_000).fillna(0)
    sev = recent.groupby("district_id")["severity"].mean().reindex(d.index).fillna(0)
    unsolved = (recent[recent["status"].isin(["Open", "Under Investigation"])]
                .groupby("district_id").size() /
                recent.groupby("district_id").size()).reindex(d.index).fillna(0)

    # trend slope over last 6 months
    six = df[df["ts"] >= now - pd.DateOffset(months=6)].copy()
    six["month"] = six["ts"].dt.to_period("M").astype(str)
    months = sorted(six["month"].unique())
    x = np.arange(len(months))
    slopes = {}
    for did, grp in six.groupby("district_id"):
        y = grp.groupby("month").size().reindex(months, fill_value=0).to_numpy(float)
        slopes[did] = float(np.polyfit(x, y, 1)[0]) if len(months) >= 3 else 0.0
    slope_s = pd.Series(slopes).reindex(d.index).fillna(0)

    score = (40 * _norm(rate.reindex(d.index).fillna(0))
             + 25 * _norm(slope_s.clip(lower=0))
             + 20 * _norm(sev)
             + 15 * _norm(unsolved))

    # forecast next 30d per district
    out = []
    for did in d.index:
        y = six[six["district_id"] == did].groupby("month").size().reindex(months, fill_value=0)
        if len(months) >= 3:
            coef = np.polyfit(np.arange(len(y)), y.to_numpy(float), 1)
            forecast = max(0, float(np.polyval(coef, len(y))))
        else:
            forecast = float(y.mean())
        s = float(score.get(did, 0))
        out.append({
            "district_id": int(did),
            "district": d.loc[did, "name"],
            "lat": float(d.loc[did, "lat"]), "lon": float(d.loc[did, "lon"]),
            "risk_score": round(s, 1),
            "risk_level": "HIGH" if s >= 60 else "MEDIUM" if s >= 35 else "LOW",
            "rate_per_100k_90d": round(float(rate.get(did, 0)), 1),
            "trend_slope": round(float(slope_s.get(did, 0)), 2),
            "forecast_next_30d": round(forecast, 0),
            "components": {
                "recent_rate": round(40 * float(_norm(rate.reindex(d.index).fillna(0)).get(did, 0)), 1),
                "trend": round(25 * float(_norm(slope_s.clip(lower=0)).get(did, 0)), 1),
                "severity": round(20 * float(_norm(sev).get(did, 0)), 1),
                "unsolved": round(15 * float(_norm(unsolved).get(did, 0)), 1),
            },
        })
    out.sort(key=lambda r: -r["risk_score"])
    return out


def socio_correlation(cases: pd.DataFrame, districts: pd.DataFrame,
                      socio: pd.DataFrame) -> dict:
    counts = cases.groupby("district_id").size()
    d = districts.set_index("id")
    s = socio.set_index("district_id")
    rate = (counts / d["population"] * 100_000).reindex(d.index).fillna(0)

    prop_types = ["Theft", "Burglary", "Vehicle Theft", "Robbery", "Chain Snatching"]
    prop_rate = (cases[cases["crime_type"].isin(prop_types)].groupby("district_id").size()
                 / d["population"] * 100_000).reindex(d.index).fillna(0)

    indicators = {
        "unemployment_rate": s["unemployment_rate"],
        "literacy_rate": s["literacy_rate"],
        "urbanization_index": d["urbanization_index"],
        "per_capita_income": s["per_capita_income"],
        "population_density": s["population_density"],
    }
    correlations = []
    for name, series in indicators.items():
        aligned = series.reindex(d.index).astype(float)
        correlations.append({
            "indicator": name,
            "r_total_crime": round(float(np.corrcoef(aligned, rate)[0, 1]), 3),
            "r_property_crime": round(float(np.corrcoef(aligned, prop_rate)[0, 1]), 3),
        })
    scatter = [
        {"district": d.loc[i, "name"], "unemployment_rate": float(s.loc[i, "unemployment_rate"]),
         "urbanization_index": float(d.loc[i, "urbanization_index"]),
         "crime_rate_per_100k": round(float(rate[i]), 1),
         "property_crime_rate_per_100k": round(float(prop_rate[i]), 1)}
        for i in d.index if i in s.index
    ]
    return {"correlations": correlations, "scatter": scatter}
