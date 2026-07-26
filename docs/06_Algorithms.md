# Algorithm Documentation — KSP Crime Intelligence Platform

Har algorithm pure pandas/numpy mein implement kiya gaya hai (no sklearn/networkx dependency) — explainable, portable, aur Python 3.14 par wheel issues se free.

## 1. Hotspot Detection — `analytics/hotspot.py`

- **Input:** cases (lat, lon, occurred_at, crime_type, severity); params `eps_km`, `min_samples`
- **Algorithm:** DBSCAN over haversine distance matrix (custom implementation), then per-cluster temporal profiling (night/morning/afternoon/evening buckets)
- **Output:** clusters with centroid, radius (p90/2), incident count, dominant types, peak time window, intensity (= count × avg severity)
- **Why DBSCAN vs K-Means:** cluster count unknown; arbitrary shapes; noise points stay unclustered
- **Complexity:** O(n²) distance matrix (capped at 4000 points via sampling). Production: PostGIS `ST_ClusterDBSCAN` / ball-tree → O(n log n)
- **Verified:** Bengaluru → 9 clusters found, top cluster = seeded tech-corridor theft zone, peak=night ✓

## 2. Case Similarity — `analytics/similarity.py`

- **Input:** case corpus (crime_type + mo_tags + description), target case_id
- **Algorithm:** custom TF-IDF vectorization → cosine similarity → top-k with **matched terms** (explainability: "matched on gas-cutter, night-entry")
- **Why TF-IDF vs embeddings:** MO tags are short structured tokens — lexical overlap IS the signal; deterministic; zero model download. Production: sentence embeddings + pgvector
- **Complexity:** build O(n·m), query O(n·v); index cached per process
- **Verified:** Assault case → top match score 1.0 with shared road-rage/blunt-weapon terms ✓

## 3. Criminal Network Analysis — `analytics/network.py`

- **Input:** case_offenders junction table
- **Algorithm:** co-offending graph (edge = shared case, weight = #shared); BFS connected components (≥3 members = association); degree centrality per node
- **Output:** nodes/edges JSON (frontend force-graph ready) + components; ego-network mode with depth param for investigator drill-down
- **Complexity:** edges O(Σk²) per case (k small); components O(V+E)
- **Verified:** exactly 5 components recovered = the 5 seeded gangs, largest 8 members ✓

## 4. Trend & Spike Detection — `analytics/trends.py`

- **Algorithm (spikes):** per (district, crime_type): z = (current_30d − hist_mean_30d) / hist_std; spike if z ≥ 2 and count ≥ 5
- **Algorithm (emerging trends):** linear slope (polyfit) of monthly counts, normalized to %/month
- **Why z-score:** transparent ("13x above normal"), no training. Production: STL/Prophet for seasonality
- **Verified:** seeded cybercrime spike detected (Hassan z=8.6; statewide trend +36.7%/month) ✓

## 5. Anomaly Detection — `analytics/anomaly.py`

- **Algorithm:** explainable rarity score = 0.55·MO-rarity (1−P(tag|type)) + 0.30·hour-deviation (z vs type's hour profile) + 0.15·location-oddity (distance vs district spread). Each flag carries human-readable reasons.
- **Why not IsolationForest:** opaque scores; investigators need reasons. Complexity O(n).
- **Verified:** 20 flagged with sensible reasons ✓

## 6. Predictive Risk Scoring — `analytics/risk.py`

- **Score (0–100):** 40·recent per-capita rate + 25·6-month trend slope + 20·avg severity + 15·open-case ratio (each min-max normalized; components exposed in API for transparency)
- **Forecast:** linear extrapolation of monthly counts → next-30d expected incidents. Production: SARIMA / gradient boosting with socio features
- **Verified:** Bengaluru City top (79.4 HIGH), forecast 90 incidents/30d ✓

## 7. Socio-Economic Correlation — `analytics/risk.py`

- **Algorithm:** Pearson r between district indicators (unemployment, literacy, urbanization, income, density) and per-100k crime rates (total + property)
- **Verified:** seeded unemployment↔property-crime link recovered (r = 0.61) ✓

## 8. NL Search Parser — `ai/nl_search.py`

- **Algorithm:** rule-based entity extraction (crime synonyms incl. Hinglish, district names, time expressions, severity words, night filter) → same query path as `/cases` → results + "understood" explanation
- **Why rules first:** deterministic, offline-safe demo; LLM refinement optional layer
- **Verified:** "night burglaries in Bengaluru last 3 months" → 4 filters, 28 results ✓

## 9. AI Narration Layer — `ai/summary.py` + `ai/provider.py`

- **Pattern:** analytics compute FACTS → LLM only narrates (never invents numbers). Provider abstraction: mock (template-rendered facts, default) | Ollama | Anthropic, with automatic mock fallback on any error → demo can never fail.
