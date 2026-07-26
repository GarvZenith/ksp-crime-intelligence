"""Spatiotemporal crime hotspot detection.

Algorithm: DBSCAN with haversine distance (custom numpy implementation —
no sklearn dependency, fully explainable).

Why DBSCAN over K-Means:
  - cluster count unknown upfront
  - finds arbitrary-shaped dense zones
  - labels sparse incidents as noise instead of forcing them into a cluster

Input : cases DataFrame (lat, lon, crime_type, occurred_at, severity)
Output: list of clusters w/ centroid, radius, count, dominant crime types,
        time-of-day profile, intensity score
Complexity: O(n^2) distance matrix — fine for prototype scale (5k points
        after filtering). Production: ball-tree / PostGIS ST_ClusterDBSCAN.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

EARTH_R_KM = 6371.0088


def _haversine_matrix(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Pairwise haversine distance (km). O(n^2) memory — cap n upstream."""
    la, lo = np.radians(lat), np.radians(lon)
    dla = la[:, None] - la[None, :]
    dlo = lo[:, None] - lo[None, :]
    a = np.sin(dla / 2) ** 2 + np.cos(la[:, None]) * np.cos(la[None, :]) * np.sin(dlo / 2) ** 2
    return 2 * EARTH_R_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def _dbscan(dist: np.ndarray, eps_km: float, min_samples: int) -> np.ndarray:
    """Classic DBSCAN over a precomputed distance matrix. Returns labels (-1 = noise)."""
    n = dist.shape[0]
    neighbors = [np.flatnonzero(dist[i] <= eps_km) for i in range(n)]
    labels = np.full(n, -1)
    visited = np.zeros(n, bool)
    cluster = 0
    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        if len(neighbors[i]) < min_samples:
            continue
        # expand cluster (BFS)
        labels[i] = cluster
        queue = list(neighbors[i])
        while queue:
            j = queue.pop()
            if not visited[j]:
                visited[j] = True
                if len(neighbors[j]) >= min_samples:
                    queue.extend(neighbors[j])
            if labels[j] == -1:
                labels[j] = cluster
        cluster += 1
    return labels


TIME_BUCKETS = [(0, 6, "night"), (6, 12, "morning"), (12, 18, "afternoon"), (18, 24, "evening")]


def detect_hotspots(
    cases: pd.DataFrame,
    eps_km: float = 2.0,
    min_samples: int = 15,
    max_points: int = 4000,
) -> list[dict]:
    """Detect spatial clusters and profile them temporally."""
    df = cases.dropna(subset=["lat", "lon"]).copy()
    if len(df) > max_points:
        df = df.sample(max_points, random_state=7)
    if df.empty:
        return []

    dist = _haversine_matrix(df["lat"].to_numpy(), df["lon"].to_numpy())
    df["cluster"] = _dbscan(dist, eps_km, min_samples)

    hotspots = []
    ts = pd.to_datetime(df["occurred_at"])
    df["hour"] = ts.dt.hour
    for cid, grp in df[df["cluster"] >= 0].groupby("cluster"):
        profile = {}
        for lo, hi, name in TIME_BUCKETS:
            profile[name] = int(((grp["hour"] >= lo) & (grp["hour"] < hi)).sum())
        top_types = grp["crime_type"].value_counts().head(3)
        hotspots.append({
            "cluster_id": int(cid),
            "centroid": {"lat": round(float(grp["lat"].mean()), 5),
                         "lon": round(float(grp["lon"].mean()), 5)},
            "radius_km": round(float(
                np.percentile(dist[np.ix_(grp.index.map(df.index.get_loc),
                                          grp.index.map(df.index.get_loc))], 90) / 2), 2),
            "incident_count": int(len(grp)),
            "avg_severity": round(float(grp["severity"].mean()), 2),
            "dominant_types": [{"type": t, "count": int(c)} for t, c in top_types.items()],
            "time_profile": profile,
            "peak_window": max(profile, key=profile.get),
            "intensity": round(float(len(grp) * grp["severity"].mean()), 1),
        })
    hotspots.sort(key=lambda h: -h["intensity"])
    return hotspots
