/** Response types — mirror of the backend API contract (05_API_Documentation.md). */

export interface Summary {
  total_cases: number;
  open_cases: number;
  cases_last_30d: number;
  delta_vs_prev_30d_pct: number;
  districts: number;
  police_stations: number;
  offenders_tracked: number;
  avg_severity_30d: number;
}

export interface TimeseriesPoint { bucket: string; count: number; }
export interface DistributionItem { key: string | number; count: number; }

export interface MapPoint {
  id: number; lat: number; lon: number; type: string;
  severity: number; occurred_at: string;
}

export interface District {
  id: number; name: string; region: string;
  lat: number; lon: number; population: number;
}

export interface Hotspot {
  cluster_id: number;
  centroid: { lat: number; lon: number };
  radius_km: number;
  incident_count: number;
  avg_severity: number;
  dominant_types: { type: string; count: number }[];
  time_profile: Record<string, number>;
  peak_window: string;
  intensity: number;
}

export interface Case {
  id: number; fir_number: string; crime_type: string; description: string;
  district_id: number; station_id: number; lat: number; lon: number;
  occurred_at: string; status: string; severity: number;
  weapon_used?: string | null; property_value: number; mo_tags: string;
}

export interface CaseList { total: number; page: number; page_size: number; items: Case[]; }

export interface Offender {
  id: number; name: string; age: number; gender: string;
  home_district_id: number; known_gang?: string | null;
  mo_signature?: string | null; case_count?: number;
}

export interface DossierCase {
  fir_number: string; crime_type: string; year: number;
  status: string; severity: number;
}

export interface Dossier {
  address: string; phone: string; fingerprint_id: string;
  age: number; gender: string;
  charged_cases: DossierCase[];
}

export interface GraphNode {
  id: number; name: string; gang: string | null;
  degree: number; case_count: number;
  dossier?: Dossier;
}
export interface GraphEdge { source: number; target: number; weight: number; }
export interface Network {
  nodes: GraphNode[]; edges: GraphEdge[];
  components?: { size: number; members: number[]; total_shared_cases: number }[];
}

export interface Spike {
  district_id: number; district: string; crime_type: string;
  current_30d: number; historical_avg_30d: number;
  z_score: number; ratio: number | null; severity: string;
}

export interface Trend {
  crime_type: string; monthly_counts: Record<string, number>;
  slope_per_month: number; growth_pct_per_month: number;
}

export interface Anomaly {
  case_id: number; fir_number: string; crime_type: string;
  district_id: number; occurred_at: string;
  anomaly_score: number; reasons: string[];
}

export interface DistrictRisk {
  district_id: number; district: string; lat: number; lon: number;
  risk_score: number; risk_level: "HIGH" | "MEDIUM" | "LOW";
  rate_per_100k_90d: number; trend_slope: number; forecast_next_30d: number;
  components: { recent_rate: number; trend: number; severity: number; unsolved: number };
}

export interface SocioCorrelation {
  correlations: { indicator: string; r_total_crime: number; r_property_crime: number }[];
  scatter: {
    district: string; unemployment_rate: number; urbanization_index: number;
    crime_rate_per_100k: number; property_crime_rate_per_100k: number;
  }[];
}

export interface SearchResult {
  query: string; understood: string[];
  filters_applied: Record<string, unknown>;
  result_count: number;
  results: (Pick<Case, "id" | "fir_number" | "crime_type" | "district_id" | "occurred_at" | "severity" | "status" | "description">)[];
}

export interface Alert {
  id: number; type: "SPIKE" | "ANOMALY" | "EMERGING_PATTERN";
  district_id: number; crime_type: string; message: string;
  severity: "LOW" | "MEDIUM" | "HIGH"; created_at: string; is_active: boolean;
}

export interface Insights {
  brief: string; provider: string;
  facts: { spikes: Spike[]; trends: Trend[]; risk: DistrictRisk[]; network: { components: number; largest: number } };
}
