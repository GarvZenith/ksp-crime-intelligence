/**
 * Data gateway — pages/components SIRF is file se data lete hain.
 * Backend ka zikr yahan sirf client.ts ke through hai (thin thread).
 */
import { apiGet, apiPost, apiPostBlob, USE_MOCK } from "./client";
import * as mock from "./mock/data";
import type {
  Alert, Anomaly, CaseList, District, DistrictRisk, DistributionItem, Hotspot,
  Insights, MapPoint, Network, SearchResult, SocioCorrelation, Spike, Summary,
  TimeseriesPoint, Trend,
} from "./types";

export const isMockMode = USE_MOCK;

export const getSummary = () => apiGet<Summary>("/dashboard/summary", mock.SUMMARY);

export const getTimeseries = (months = 12) =>
  apiGet<TimeseriesPoint[]>(`/dashboard/timeseries?months=${months}&granularity=month`, mock.TIMESERIES);

export const getDistribution = (by: string) =>
  apiGet<DistributionItem[]>(`/dashboard/distribution?by=${by}`,
    by === "time_of_day" ? mock.DISTRIBUTION_TIME : mock.DISTRIBUTION_TYPE);

export const getMapPoints = (months = 6) =>
  apiGet<MapPoint[]>(`/dashboard/map-points?months=${months}&limit=3000`, mock.MAP_POINTS);

export const getDistricts = () => apiGet<District[]>("/dashboard/districts", mock.DISTRICTS);

export const getCases = (params = "") =>
  apiGet<CaseList>(`/cases?${params}`, mock.mockCaseList(params));

export const getOffenders = () =>
  apiGet<{ total: number; items: typeof mock.OFFENDERS }>(
    "/offenders?repeat_only=true&page_size=25",
    { total: mock.OFFENDERS.length, items: mock.OFFENDERS });

export const getHotspots = (districtId?: number) =>
  apiGet<{ hotspots: Hotspot[] }>(
    `/analytics/hotspots${districtId ? `?district_id=${districtId}` : ""}`,
    { hotspots: mock.HOTSPOTS });

export const getNetwork = () => apiGet<Network>("/analytics/network", mock.NETWORK);

export const getSpikes = () => apiGet<{ spikes: Spike[] }>("/analytics/spikes", { spikes: mock.SPIKES });

export const getTrends = () => apiGet<{ emerging: Trend[] }>("/analytics/trends", { emerging: mock.TRENDS });

export const getAnomalies = () =>
  apiGet<{ anomalies: Anomaly[] }>("/analytics/anomalies", { anomalies: mock.ANOMALIES });

export const getRiskMap = () =>
  apiGet<{ districts: DistrictRisk[] }>("/analytics/risk-map", { districts: mock.RISK });

export const getSocio = () => apiGet<SocioCorrelation>("/analytics/socio-correlation", mock.SOCIO);

export const getAlerts = () => apiGet<Alert[]>("/alerts", mock.ALERTS);

export const getAlert = (id: number) =>
  apiGet<any>(`/alerts/${id}`, mock.mockAlertDetail(id));

export const getInsights = () => apiGet<Insights>("/ai/insights", mock.INSIGHTS);

export const aiSearch = (query: string) =>
  apiPost<SearchResult>("/ai/search", { query, limit: 50 }, mock.mockSearch(query));

/** Returns PDF blob, ya null (mock mode / backend unreachable). */
export const generateReport = (body: { type: string; case_id?: number; district_id?: number | null }) =>
  apiPostBlob("/reports/generate", body);

// ---------------------------------------------------------------------------
// Audit trail (SCRB_ADMIN only)
// ---------------------------------------------------------------------------
export const getAuditLog = () =>
  apiGet<{ total: number; items: any[] }>("/audit?page_size=100", mock.AUDIT_LOG);

export const getAuditSummary = () =>
  apiGet<any>("/audit/summary", mock.AUDIT_SUMMARY);
