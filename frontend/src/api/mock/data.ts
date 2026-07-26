/**
 * Mock dataset — backend ke seeded (seed=42) outputs ke EXACT key values par
 * based, taaki integration ke baad UI mein koi visual difference na aaye.
 * (total 5000 cases, Hassan cyber spike z=8.6, 5 gangs, BLR risk 79.4, etc.)
 */
import type {
  Alert, Anomaly, Case, CaseList, District, DistrictRisk, DistributionItem,
  Hotspot, Insights, MapPoint, Network, Offender, SearchResult, SocioCorrelation,
  Spike, Summary, TimeseriesPoint, Trend,
} from "../types";

// ---------- deterministic pseudo-random (UI stable rahe) ----------
let _s = 42;
const rnd = () => ((_s = (_s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);

export const DISTRICTS: District[] = [
  { id: 1, name: "Bengaluru City", region: "Bengaluru Division", lat: 12.9716, lon: 77.5946, population: 9621551 },
  { id: 2, name: "Bengaluru Rural", region: "Bengaluru Division", lat: 13.2846, lon: 77.61, population: 990923 },
  { id: 3, name: "Mysuru", region: "Mysuru Division", lat: 12.2958, lon: 76.6394, population: 3001127 },
  { id: 4, name: "Mangaluru", region: "Mysuru Division", lat: 12.9141, lon: 74.856, population: 2089649 },
  { id: 5, name: "Hubballi-Dharwad", region: "Belagavi Division", lat: 15.3647, lon: 75.124, population: 1847023 },
  { id: 6, name: "Belagavi", region: "Belagavi Division", lat: 15.8497, lon: 74.4977, population: 4779661 },
  { id: 7, name: "Kalaburagi", region: "Kalaburagi Division", lat: 17.3297, lon: 76.8343, population: 2566326 },
  { id: 8, name: "Ballari", region: "Kalaburagi Division", lat: 15.1394, lon: 76.9214, population: 2452595 },
  { id: 9, name: "Shivamogga", region: "Belagavi Division", lat: 13.9299, lon: 75.5681, population: 1752753 },
  { id: 10, name: "Tumakuru", region: "Bengaluru Division", lat: 13.3379, lon: 77.1173, population: 2678980 },
  { id: 11, name: "Vijayapura", region: "Belagavi Division", lat: 16.8302, lon: 75.71, population: 2177331 },
  { id: 12, name: "Davanagere", region: "Belagavi Division", lat: 14.4644, lon: 75.9218, population: 1945497 },
  { id: 13, name: "Udupi", region: "Mysuru Division", lat: 13.3409, lon: 74.7421, population: 1177361 },
  { id: 14, name: "Hassan", region: "Mysuru Division", lat: 13.0068, lon: 76.0996, population: 1776421 },
  { id: 15, name: "Mandya", region: "Mysuru Division", lat: 12.5218, lon: 76.8951, population: 1805769 },
  { id: 16, name: "Raichur", region: "Kalaburagi Division", lat: 16.212, lon: 77.3439, population: 1928812 },
  { id: 17, name: "Bidar", region: "Kalaburagi Division", lat: 17.9104, lon: 77.5199, population: 1703300 },
  { id: 18, name: "Chitradurga", region: "Bengaluru Division", lat: 14.2251, lon: 76.398, population: 1659456 },
  { id: 19, name: "Kolar", region: "Bengaluru Division", lat: 13.1357, lon: 78.1326, population: 1536401 },
  { id: 20, name: "Dakshina Kannada", region: "Mysuru Division", lat: 12.8438, lon: 75.2479, population: 2083625 },
];

// ---------------------------------------------------------------------------
// 5000 deterministic cases — SABHI dashboard numbers inhi se DERIVE hote hain,
// taaki "Total Cases" card aur Case Explorer count hamesha match karein (live
// backend jaisa). Source code chhota rehta hai (loop), sirf runtime memory mein
// 5000 objects banate hain — bundle size par asar nahi.
// ---------------------------------------------------------------------------
const CRIME_TYPE_WEIGHTS: [string, number][] = [
  ["Theft", 0.20], ["Burglary", 0.12], ["Assault", 0.12], ["Cybercrime", 0.11],
  ["Vehicle Theft", 0.10], ["Fraud", 0.08], ["Robbery", 0.07],
  ["Chain Snatching", 0.07], ["Drug Offense", 0.06], ["Extortion", 0.04],
  ["Kidnapping", 0.03], ["Murder", 0.02],
];
const CRIME_TYPES = CRIME_TYPE_WEIGHTS.map(([t]) => t);

const DESCS: Record<string, string> = {
  Theft: "Complainant reported mobile phone stolen at market area. Suspect used pickpocket technique in a crowd setting.",
  Burglary: "House break-in at residential layout. Entry through lock-breaking, occurred during night-entry.",
  Cybercrime: "Victim defrauded via upi-fraud scheme. Contacted through phishing, digital evidence collected.",
  Robbery: "Armed robbery at highway stretch. Accused threatened victim at knife-point.",
  Assault: "Physical assault at bus stand arising from road-rage.",
  "Chain Snatching": "Gold chain snatched from victim during morning-walk. Two accused on two-wheeler.",
  "Vehicle Theft": "Two-wheeler stolen from parking-lot. Suspect used duplicate-key method.",
  Fraud: "Fraud involving forged-documents at commercial complex. Victim induced to transfer funds.",
  "Drug Offense": "Seizure of contraband near campus area. Accused involved in peddling.",
  Extortion: "Extortion demand from business owner via threat-call. Protection-money pattern.",
  Kidnapping: "Person reported missing. Investigation indicates ransom motive, vehicle used.",
  Murder: "Homicide linked to personal-enmity. Weapon: knife. Investigation ongoing.",
};
const TAGS: Record<string, string> = {
  Theft: "pickpocket,crowd", Burglary: "lock-breaking,night-entry",
  Cybercrime: "upi-fraud,phishing", Robbery: "knife-point,highway",
  Assault: "road-rage,dispute", "Chain Snatching": "two-wheeler,morning-walk",
  "Vehicle Theft": "duplicate-key,parking-lot", Fraud: "forged-documents,fake-identity",
  "Drug Offense": "peddling,ganja", Extortion: "hafta,threat-call",
  Kidnapping: "ransom,vehicle-used", Murder: "personal-enmity,weapon-knife",
};
const NOW_MS = Date.parse("2026-07-15T00:00:00");
const DAY_MS = 86400000;
const wPick = <T,>(items: [T, number][]): T => {
  let total = 0; for (const [, w] of items) total += w;
  let r = rnd() * total;
  for (const [v, w] of items) { r -= w; if (r <= 0) return v; }
  return items[items.length - 1][0];
};

export const CASES: Case[] = (() => {
  const rows: Case[] = [];
  const distW: [(typeof DISTRICTS)[number], number][] = DISTRICTS.map((d) =>
    [d, d.population * (d.id === 1 ? 3 : d.id <= 4 ? 1.4 : 0.8)]);
  const fir: Record<number, number> = {};
  for (let i = 0; i < 5000; i++) {
    const recent = rnd() < 0.09;                       // recent-heavy (spike)
    const ageDays = recent ? Math.floor(rnd() * 60) : 60 + Math.floor(rnd() * 670);
    const occ = new Date(NOW_MS - ageDays * DAY_MS - Math.floor(rnd() * DAY_MS));
    const hour = rnd() < 0.4 ? Math.floor(rnd() * 6) + 18 : rnd() < 0.4 ? Math.floor(rnd() * 6) : Math.floor(rnd() * 12) + 6;
    occ.setHours(hour, Math.floor(rnd() * 60), 0, 0);
    const type = recent && rnd() < 0.5 ? "Cybercrime" : wPick(CRIME_TYPE_WEIGHTS);
    const d = wPick(distW);
    fir[d.id] = (fir[d.id] ?? 0) + 1;
    const year = occ.getFullYear();
    const status = ageDays < 30
      ? (rnd() < 0.7 ? "Open" : "Under Investigation")
      : ["Open", "Under Investigation", "Chargesheet Filed", "Closed"][Math.floor(rnd() * 4)];
    const prop = ["Cybercrime", "Theft", "Fraud", "Robbery", "Extortion", "Burglary", "Vehicle Theft"].includes(type)
      ? 5000 + Math.floor(rnd() * 250000) : 0;
    rows.push({
      id: i + 1,
      fir_number: `${String(fir[d.id]).padStart(4, "0")}/${year}/${d.name.slice(0, 3).toUpperCase()}`,
      crime_type: type, description: DESCS[type], district_id: d.id,
      station_id: ((d.id * 7 + i) % 83) + 1,
      lat: d.lat + (rnd() - 0.5) * 0.12, lon: d.lon + (rnd() - 0.5) * 0.12,
      occurred_at: occ.toISOString().slice(0, 19),
      status, severity: 1 + Math.floor(rnd() * 5),
      weapon_used: type === "Robbery" || type === "Murder" ? "Knife" : null,
      property_value: prop, mo_tags: TAGS[type],
    });
  }
  return rows;
})();

// ---- derive dashboard numbers FROM the 5000 cases (guaranteed consistent) ----
const _ts = (s: string) => Date.parse(s);
const _last30 = CASES.filter((c) => _ts(c.occurred_at) >= NOW_MS - 30 * DAY_MS);
const _prev30 = CASES.filter((c) => _ts(c.occurred_at) < NOW_MS - 30 * DAY_MS && _ts(c.occurred_at) >= NOW_MS - 60 * DAY_MS);
const _open = CASES.filter((c) => c.status === "Open" || c.status === "Under Investigation");

export const SUMMARY: Summary = {
  total_cases: CASES.length,
  open_cases: _open.length,
  cases_last_30d: _last30.length,
  delta_vs_prev_30d_pct: _prev30.length
    ? Math.round(((_last30.length - _prev30.length) / _prev30.length) * 1000) / 10 : 0,
  districts: 20, police_stations: 83, offenders_tracked: 833,
  avg_severity_30d: _last30.length
    ? Math.round((_last30.reduce((s, c) => s + c.severity, 0) / _last30.length) * 100) / 100 : 0,
};

export const TIMESERIES: TimeseriesPoint[] = (() => {
  const buckets: Record<string, number> = {};
  for (let m = 11; m >= 0; m--) {
    const dt = new Date(NOW_MS); dt.setMonth(dt.getMonth() - m);
    buckets[`${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}`] = 0;
  }
  for (const c of CASES) {
    const k = c.occurred_at.slice(0, 7);
    if (k in buckets) buckets[k]++;
  }
  return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
})();

export const DISTRIBUTION_TYPE: DistributionItem[] = (() => {
  const m: Record<string, number> = {};
  for (const c of CASES) m[c.crime_type] = (m[c.crime_type] ?? 0) + 1;
  return Object.entries(m).map(([key, count]) => ({ key, count })).sort((a, b) => b.count - a.count);
})();

export const DISTRIBUTION_TIME: DistributionItem[] = (() => {
  const b = { "Night (00-06)": 0, "Morning (06-12)": 0, "Afternoon (12-18)": 0, "Evening (18-24)": 0 };
  for (const c of CASES) {
    const h = new Date(c.occurred_at).getHours();
    if (h < 6) b["Night (00-06)"]++; else if (h < 12) b["Morning (06-12)"]++;
    else if (h < 18) b["Afternoon (12-18)"]++; else b["Evening (18-24)"]++;
  }
  return Object.entries(b).map(([key, count]) => ({ key, count }));
})();

export const MAP_POINTS: MapPoint[] = (() => {
  const pts: MapPoint[] = [];
  // hotspot clusters (Bengaluru tech corridor / south / central + other cities)
  const clusters = [
    { lat: 13.0166, lon: 77.6596, n: 220, types: ["Theft", "Vehicle Theft"] },
    { lat: 12.9416, lon: 77.5746, n: 150, types: ["Burglary", "Chain Snatching"] },
    { lat: 12.9816, lon: 77.6046, n: 110, types: ["Robbery", "Assault"] },
    { lat: 12.3158, lon: 76.6544, n: 80, types: ["Theft", "Chain Snatching"] },
    { lat: 12.9291, lon: 74.876, n: 70, types: ["Drug Offense", "Assault"] },
    { lat: 15.3847, lon: 75.109, n: 65, types: ["Vehicle Theft", "Burglary"] },
  ];
  let id = 1;
  for (const c of clusters) {
    for (let i = 0; i < c.n; i++) {
      pts.push({
        id: id++, lat: c.lat + (rnd() - 0.5) * 0.03, lon: c.lon + (rnd() - 0.5) * 0.03,
        type: c.types[Math.floor(rnd() * c.types.length)],
        severity: 1 + Math.floor(rnd() * 4),
        occurred_at: `2026-0${1 + Math.floor(rnd() * 7)}-15T${String(Math.floor(rnd() * 24)).padStart(2, "0")}:00:00`,
      });
    }
  }
  // scattered statewide
  for (const d of DISTRICTS) {
    for (let i = 0; i < 25; i++) {
      pts.push({
        id: id++, lat: d.lat + (rnd() - 0.5) * 0.25, lon: d.lon + (rnd() - 0.5) * 0.25,
        type: CRIME_TYPES[Math.floor(rnd() * CRIME_TYPES.length)],
        severity: 1 + Math.floor(rnd() * 5),
        occurred_at: `2026-0${1 + Math.floor(rnd() * 7)}-10T${String(Math.floor(rnd() * 24)).padStart(2, "0")}:30:00`,
      });
    }
  }
  return pts;
})();

export const HOTSPOTS: Hotspot[] = [
  { cluster_id: 0, centroid: { lat: 13.0166, lon: 77.6596 }, radius_km: 1.9, incident_count: 1174,
    avg_severity: 2.4, dominant_types: [{ type: "Theft", count: 512 }, { type: "Burglary", count: 289 }, { type: "Vehicle Theft", count: 201 }],
    time_profile: { night: 520, morning: 130, afternoon: 214, evening: 310 }, peak_window: "night", intensity: 2817.6 },
  { cluster_id: 1, centroid: { lat: 12.9416, lon: 77.5746 }, radius_km: 1.3, incident_count: 486,
    avg_severity: 2.6, dominant_types: [{ type: "Burglary", count: 231 }, { type: "Chain Snatching", count: 140 }],
    time_profile: { night: 260, morning: 96, afternoon: 55, evening: 75 }, peak_window: "night", intensity: 1263.6 },
  { cluster_id: 2, centroid: { lat: 12.9816, lon: 77.6046 }, radius_km: 1.0, incident_count: 268,
    avg_severity: 3.1, dominant_types: [{ type: "Robbery", count: 122 }, { type: "Assault", count: 98 }],
    time_profile: { night: 118, morning: 30, afternoon: 48, evening: 72 }, peak_window: "night", intensity: 830.8 },
  { cluster_id: 3, centroid: { lat: 12.3158, lon: 76.6544 }, radius_km: 0.9, incident_count: 154,
    avg_severity: 2.2, dominant_types: [{ type: "Theft", count: 81 }, { type: "Chain Snatching", count: 47 }],
    time_profile: { night: 24, morning: 61, afternoon: 33, evening: 36 }, peak_window: "morning", intensity: 338.8 },
  { cluster_id: 4, centroid: { lat: 12.9291, lon: 74.876 }, radius_km: 0.8, incident_count: 132,
    avg_severity: 2.9, dominant_types: [{ type: "Drug Offense", count: 71 }, { type: "Assault", count: 39 }],
    time_profile: { night: 66, morning: 12, afternoon: 21, evening: 33 }, peak_window: "night", intensity: 382.8 },
];

// ---------- network: 5 gangs (exact seeded structure) ----------
export const NETWORK: Network = (() => {
  const gangs = [
    { name: "Highway 48 Network", size: 8, base: 100 },
    { name: "Port Road Cartel", size: 8, base: 120 },
    { name: "Silk Board Gang", size: 7, base: 140 },
    { name: "Old City Syndicate", size: 6, base: 160 },
    { name: "Cyber Cell X", size: 5, base: 180 },
  ];
  const first = ["Ravi", "Suresh", "Manju", "Prakash", "Kiran", "Santosh", "Mahesh", "Venkatesh", "Raju", "Harish", "Nagesh", "Umesh"];
  const last = ["Kumar", "Gowda", "Reddy", "Shetty", "Rao", "Naik", "Patil", "Hegde"];
  const localities = ["Rajajinagar", "KR Market Area", "Shivajinagar", "Yeshwanthpur", "Old Hubli Road",
    "Bunder Area", "Station Road", "Gandhi Nagar", "Camp Extension", "Market Layout"];
  const gangCrimes: Record<string, string[]> = {
    "Silk Board Gang": ["Chain Snatching", "Vehicle Theft", "Theft"],
    "Highway 48 Network": ["Robbery", "Vehicle Theft", "Extortion"],
    "Old City Syndicate": ["Extortion", "Assault", "Robbery"],
    "Cyber Cell X": ["Cybercrime", "Fraud"],
    "Port Road Cartel": ["Drug Offense", "Extortion", "Assault"],
  };
  const statuses = ["Convicted", "Chargesheet Filed", "Under Trial", "Under Investigation"];
  const nodes: Network["nodes"] = [];
  const edges: Network["edges"] = [];
  const components: NonNullable<Network["components"]> = [];
  for (const g of gangs) {
    const members: number[] = [];
    for (let i = 0; i < g.size; i++) {
      const id = g.base + i;
      members.push(id);
      const caseCount = 4 + Math.floor(rnd() * 30);
      const crimes = gangCrimes[g.name];
      const nCharged = 3 + Math.floor(rnd() * 3);
      nodes.push({
        id, name: `${first[(g.base + i) % first.length]} ${last[(g.base + i * 3) % last.length]}`,
        gang: g.name, degree: 0, case_count: caseCount,
        dossier: {
          age: 22 + Math.floor(rnd() * 25),
          gender: "M",
          address: `${localities[(g.base + i) % localities.length]}, ${g.name === "Silk Board Gang" || g.name === "Cyber Cell X" ? "Bengaluru City" : g.name === "Port Road Cartel" ? "Mangaluru" : g.name === "Old City Syndicate" ? "Kalaburagi" : "Tumakuru"}`,
          phone: `+91 9${Math.floor(rnd() * 9)}XXX-XX${Math.floor(10 + rnd() * 89)}`,
          fingerprint_id: `AFIS-KA-${String(id).padStart(4, "0")}-${Math.floor(0x1000 + rnd() * 0xefff).toString(16).toUpperCase()}`,
          charged_cases: Array.from({ length: nCharged }, (_, k) => ({
            fir_number: `${String(40 + id + k * 7).padStart(4, "0")}/${2023 + (k % 4)}/${g.name.slice(0, 3).toUpperCase()}`,
            crime_type: crimes[Math.floor(rnd() * crimes.length)],
            year: 2023 + (k % 4),
            status: statuses[Math.floor(rnd() * statuses.length)],
            severity: 2 + Math.floor(rnd() * 4),
          })),
        },
      });
    }
    for (let i = 0; i < members.length; i++)
      for (let j = i + 1; j < members.length; j++)
        if (rnd() < 0.55) edges.push({ source: members[i], target: members[j], weight: 1 + Math.floor(rnd() * 6) });
    components.push({ size: g.size, members, total_shared_cases: 40 + Math.floor(rnd() * 80) });
  }
  const deg = new Map<number, number>();
  for (const e of edges) {
    deg.set(e.source as number, (deg.get(e.source as number) ?? 0) + 1);
    deg.set(e.target as number, (deg.get(e.target as number) ?? 0) + 1);
  }
  for (const n of nodes) n.degree = deg.get(n.id) ?? 0;
  return { nodes, edges, components };
})();

export const SPIKES: Spike[] = [
  { district_id: 14, district: "Hassan", crime_type: "Cybercrime", current_30d: 6, historical_avg_30d: 0.5, z_score: 8.6, ratio: 13.1, severity: "HIGH" },
  { district_id: 6, district: "Belagavi", crime_type: "Cybercrime", current_30d: 16, historical_avg_30d: 2.6, z_score: 6.8, ratio: 6.2, severity: "HIGH" },
  { district_id: 1, district: "Bengaluru City", crime_type: "Cybercrime", current_30d: 58, historical_avg_30d: 18.4, z_score: 5.9, ratio: 3.2, severity: "HIGH" },
  { district_id: 3, district: "Mysuru", crime_type: "Cybercrime", current_30d: 14, historical_avg_30d: 3.8, z_score: 4.4, ratio: 3.7, severity: "HIGH" },
  { district_id: 10, district: "Tumakuru", crime_type: "Cybercrime", current_30d: 9, historical_avg_30d: 2.4, z_score: 3.6, ratio: 3.8, severity: "HIGH" },
  { district_id: 7, district: "Kalaburagi", crime_type: "Cybercrime", current_30d: 8, historical_avg_30d: 2.2, z_score: 3.1, ratio: 3.6, severity: "HIGH" },
  { district_id: 12, district: "Davanagere", crime_type: "Cybercrime", current_30d: 7, historical_avg_30d: 2.1, z_score: 2.8, ratio: 3.3, severity: "MEDIUM" },
  { district_id: 9, district: "Shivamogga", crime_type: "Theft", current_30d: 11, historical_avg_30d: 5.2, z_score: 2.6, ratio: 2.1, severity: "MEDIUM" },
  { district_id: 16, district: "Raichur", crime_type: "Cybercrime", current_30d: 6, historical_avg_30d: 1.9, z_score: 2.4, ratio: 3.2, severity: "MEDIUM" },
  { district_id: 5, district: "Hubballi-Dharwad", crime_type: "Cybercrime", current_30d: 8, historical_avg_30d: 2.9, z_score: 2.3, ratio: 2.8, severity: "MEDIUM" },
  { district_id: 4, district: "Mangaluru", crime_type: "Fraud", current_30d: 7, historical_avg_30d: 2.8, z_score: 2.2, ratio: 2.5, severity: "MEDIUM" },
  { district_id: 15, district: "Mandya", crime_type: "Assault", current_30d: 8, historical_avg_30d: 3.4, z_score: 2.1, ratio: 2.4, severity: "MEDIUM" },
];

export const TRENDS: Trend[] = [
  { crime_type: "Cybercrime", monthly_counts: { "2026-02": 24, "2026-03": 29, "2026-04": 38, "2026-05": 52, "2026-06": 96, "2026-07": 61 }, slope_per_month: 14.2, growth_pct_per_month: 36.7 },
  { crime_type: "Fraud", monthly_counts: { "2026-02": 15, "2026-03": 16, "2026-04": 18, "2026-05": 19, "2026-06": 23, "2026-07": 20 }, slope_per_month: 1.5, growth_pct_per_month: 8.1 },
  { crime_type: "Vehicle Theft", monthly_counts: { "2026-02": 19, "2026-03": 20, "2026-04": 21, "2026-05": 22, "2026-06": 24, "2026-07": 21 }, slope_per_month: 0.7, growth_pct_per_month: 3.4 },
  { crime_type: "Theft", monthly_counts: { "2026-02": 41, "2026-03": 43, "2026-04": 42, "2026-05": 44, "2026-06": 47, "2026-07": 42 }, slope_per_month: 0.6, growth_pct_per_month: 1.4 },
];

export const RISK: DistrictRisk[] = (() => {
  const top: [number, number, "HIGH" | "MEDIUM" | "LOW", number][] = [
    [1, 79.4, "HIGH", 90], [9, 54.2, "MEDIUM", 21], [16, 46.9, "MEDIUM", 17],
    [7, 44.1, "MEDIUM", 19], [6, 41.8, "MEDIUM", 26], [14, 39.6, "MEDIUM", 12],
    [3, 37.2, "MEDIUM", 22], [8, 33.4, "LOW", 15], [10, 31.9, "LOW", 16],
    [5, 30.2, "LOW", 14], [4, 28.7, "LOW", 13], [11, 26.3, "LOW", 11],
    [12, 25.1, "LOW", 12], [15, 23.8, "LOW", 10], [19, 22.4, "LOW", 9],
    [18, 21.7, "LOW", 9], [17, 20.9, "LOW", 8], [13, 19.2, "LOW", 7],
    [20, 18.6, "LOW", 10], [2, 15.3, "LOW", 6],
  ];
  return top.map(([id, score, level, fc]) => {
    const d = DISTRICTS.find((x) => x.id === id)!;
    return {
      district_id: id, district: d.name, lat: d.lat, lon: d.lon,
      risk_score: score, risk_level: level,
      rate_per_100k_90d: Math.round(score * 1.6 * 10) / 10,
      trend_slope: Math.round((score / 30) * 100) / 100,
      forecast_next_30d: fc,
      components: {
        recent_rate: Math.round(score * 0.44 * 10) / 10,
        trend: Math.round(score * 0.26 * 10) / 10,
        severity: Math.round(score * 0.19 * 10) / 10,
        unsolved: Math.round(score * 0.11 * 10) / 10,
      },
    };
  });
})();

export const SOCIO: SocioCorrelation = {
  correlations: [
    { indicator: "unemployment_rate", r_total_crime: 0.361, r_property_crime: 0.605 },
    { indicator: "urbanization_index", r_total_crime: 0.542, r_property_crime: 0.487 },
    { indicator: "population_density", r_total_crime: 0.418, r_property_crime: 0.395 },
    { indicator: "literacy_rate", r_total_crime: -0.213, r_property_crime: -0.288 },
    { indicator: "per_capita_income", r_total_crime: 0.194, r_property_crime: 0.089 },
  ],
  scatter: DISTRICTS.map((d, i) => ({
    district: d.name,
    unemployment_rate: Math.round((2.5 + rnd() * 7) * 100) / 100,
    urbanization_index: [0.95, 0.45, 0.62, 0.58, 0.57, 0.4, 0.38, 0.42, 0.44, 0.41, 0.35, 0.43, 0.48, 0.36, 0.34, 0.3, 0.32, 0.33, 0.37, 0.52][i],
    crime_rate_per_100k: Math.round((RISK.find((r) => r.district_id === d.id)!.risk_score * 2.1 + rnd() * 20) * 10) / 10,
    property_crime_rate_per_100k: Math.round((RISK.find((r) => r.district_id === d.id)!.risk_score * 1.2 + rnd() * 12) * 10) / 10,
  })),
};

export const ANOMALIES: Anomaly[] = [
  { case_id: 1108, fir_number: "0110/2026/BEL", crime_type: "Robbery", district_id: 6, occurred_at: "2026-03-04T04:12:00", anomaly_score: 0.73, reasons: ["MO tag 'phishing' is rare for Robbery (0.4% of cases)", "Unusual hour (04:00) for Robbery"] },
  { case_id: 2417, fir_number: "0088/2025/KAL", crime_type: "Burglary", district_id: 7, occurred_at: "2025-11-19T13:05:00", anomaly_score: 0.69, reasons: ["MO tag 'upi-fraud' is rare for Burglary (0.2% of cases)", "Unusual hour (13:00) for Burglary"] },
  { case_id: 3320, fir_number: "0141/2026/MYS", crime_type: "Chain Snatching", district_id: 3, occurred_at: "2026-02-08T02:40:00", anomaly_score: 0.66, reasons: ["Unusual hour (02:00) for Chain Snatching", "Location far outside the district's usual incident zone"] },
  { case_id: 901, fir_number: "0034/2025/SHI", crime_type: "Theft", district_id: 9, occurred_at: "2025-09-27T05:15:00", anomaly_score: 0.61, reasons: ["MO tag 'ransom' is rare for Theft (0.3% of cases)"] },
  { case_id: 4205, fir_number: "0199/2026/BEN", crime_type: "Fraud", district_id: 1, occurred_at: "2026-05-30T04:55:00", anomaly_score: 0.58, reasons: ["Unusual hour (04:00) for Fraud", "MO tag 'gas-cutter' is rare for Fraud (0.1% of cases)"] },
];

export const CASE_LIST: CaseList = { total: CASES.length, page: 1, page_size: 25, items: CASES.slice(0, 25) };

/**
 * Standalone mode ka server-side-jaisa case search.
 * Live backend ke /cases contract ko mirror karta hai (filter + paginate),
 * taaki mock aur live dono mein UI bilkul same behave kare.
 */
export function mockCaseList(query: string): CaseList {
  const p = new URLSearchParams(query);
  const page = Number(p.get("page") ?? 1);
  const pageSize = Number(p.get("page_size") ?? 25);
  const crimeType = p.get("crime_type");
  const districtId = p.get("district_id");
  const status = p.get("status");
  const search = (p.get("search") ?? "").toLowerCase();

  let rows = CASES.slice();
  if (crimeType) rows = rows.filter((c) => c.crime_type === crimeType);
  if (districtId) rows = rows.filter((c) => c.district_id === Number(districtId));
  if (status) {
    const wanted = status.split(",").map((s) => s.trim());
    rows = rows.filter((c) => wanted.includes(c.status));
  }
  if (search) {
    rows = rows.filter((c) =>
      c.description.toLowerCase().includes(search) ||
      c.fir_number.toLowerCase().includes(search) ||
      c.mo_tags.toLowerCase().includes(search));
  }
  rows.sort((a, b) => b.occurred_at.localeCompare(a.occurred_at));

  const start = (page - 1) * pageSize;
  return { total: rows.length, page, page_size: pageSize, items: rows.slice(start, start + pageSize) };
}

export const OFFENDERS: (Offender & { case_count: number })[] = [
  { id: 170, name: "Mallikarjun Naik", age: 34, gender: "M", home_district_id: 1, known_gang: "Silk Board Gang", mo_signature: null, case_count: 38 },
  { id: 143, name: "Santosh Patil", age: 29, gender: "M", home_district_id: 10, known_gang: "Highway 48 Network", mo_signature: null, case_count: 31 },
  { id: 122, name: "Raju Shetty", age: 41, gender: "M", home_district_id: 4, known_gang: "Port Road Cartel", mo_signature: null, case_count: 27 },
  { id: 164, name: "Kiran Gowda", age: 26, gender: "M", home_district_id: 7, known_gang: "Old City Syndicate", mo_signature: null, case_count: 24 },
  { id: 187, name: "Harish Reddy", age: 31, gender: "M", home_district_id: 1, known_gang: "Cyber Cell X", mo_signature: null, case_count: 22 },
  { id: 341, name: "Nagesh Rao", age: 38, gender: "M", home_district_id: 3, known_gang: null, mo_signature: "Burglary:lock-breaking,night-entry", case_count: 9 },
  { id: 402, name: "Umesh Hegde", age: 27, gender: "M", home_district_id: 9, known_gang: null, mo_signature: "Theft:pickpocket,crowd", case_count: 7 },
  { id: 518, name: "Girish Swamy", age: 33, gender: "M", home_district_id: 5, known_gang: null, mo_signature: "Vehicle Theft:duplicate-key,parking-lot", case_count: 6 },
];

export const ALERTS: Alert[] = SPIKES.slice(0, 8).map((s, i) => ({
  id: i + 1, type: "SPIKE", district_id: s.district_id, crime_type: s.crime_type,
  message: `${s.crime_type} spike in ${s.district}: ${s.current_30d} incidents in 30 days vs avg ${s.historical_avg_30d} (${s.ratio}x, z=${s.z_score})`,
  severity: s.severity as Alert["severity"], created_at: "2026-07-15T09:00:00", is_active: true,
})).concat(ANOMALIES.slice(0, 4).map((a, i) => ({
  id: 100 + i, type: "ANOMALY" as const, district_id: a.district_id, crime_type: a.crime_type,
  message: `Anomalous case ${a.fir_number}: ${a.reasons[0]}`,
  severity: "MEDIUM" as const, created_at: "2026-07-15T09:00:00", is_active: true,
})));

/** Alert detail (standalone mode) — live backend ke /alerts/{id} jaisa shape. */
export function mockAlertDetail(id: number) {
  const alert = ALERTS.find((a) => a.id === id) ?? ALERTS[0];
  const district = DISTRICTS.find((d) => d.id === alert.district_id);
  const spike = SPIKES.find(
    (s) => s.district_id === alert.district_id && s.crime_type === alert.crime_type);
  const related = CASES.filter((c) => c.crime_type === alert.crime_type).slice(0, 10);
  return {
    alert,
    district: district?.name ?? `District ${alert.district_id}`,
    context: {
      cases_last_30d: spike?.current_30d ?? related.length,
      cases_prev_30d: Math.round(spike?.historical_avg_30d ?? Math.max(1, related.length / 3)),
      open_cases: related.filter((c) => ["Open", "Under Investigation"].includes(c.status)).length,
    },
    recent_cases: related,
  };
}

export const INSIGHTS: Insights = {
  brief: "STATE CRIME INTELLIGENCE BRIEF\nALERT: Cybercrime in Hassan is at 6 incidents in 30 days vs a historical average of 0.5 (13.1x normal, z=8.6). Recommend targeted deployment.\nEMERGING: Cybercrime is the fastest-growing category (36.7% per month over 6 months).\nHIGHEST RISK: Bengaluru City (score 79.4/100, forecast 90 incidents next 30 days).\nNETWORKS: 5 active co-offending groups tracked; largest has 8 members.",
  provider: "mock",
  facts: { spikes: SPIKES.slice(0, 3), trends: TRENDS.slice(0, 3), risk: RISK.slice(0, 3), network: { components: 5, largest: 8 } },
};

// ---------------------------------------------------------------------------
// Audit trail (standalone mode sample)
// ---------------------------------------------------------------------------
const AUDIT_PATHS = [
  "/api/v1/dashboard/summary", "/api/v1/cases", "/api/v1/analytics/hotspots",
  "/api/v1/analytics/network", "/api/v1/ai/search", "/api/v1/offenders/170",
  "/api/v1/reports/generate", "/api/v1/alerts",
];
const AUDIT_USERS = ["scrb.admin", "blr.sp", "blr.sho", "mys.sp"];

export const AUDIT_LOG = {
  total: 60,
  items: Array.from({ length: 60 }, (_, i) => {
    const failed = i % 17 === 0;
    return {
      id: 1000 - i,
      username: AUDIT_USERS[i % AUDIT_USERS.length],
      action: i % 7 === 0 ? "POST" : "GET",
      resource: AUDIT_PATHS[i % AUDIT_PATHS.length],
      query: i % 3 === 0 ? "district_id=1" : null,
      status_code: failed ? 403 : 200,
      ip_address: `10.12.${(i % 6) + 1}.${(i * 7) % 250}`,
      duration_ms: 20 + ((i * 13) % 380),
      timestamp: new Date(Date.parse("2026-07-15T18:00:00") - i * 7 * 60000).toISOString(),
    };
  }),
};

export const AUDIT_SUMMARY = {
  total_events: 1284,
  failed_events: 23,
  top_users: [
    { username: "scrb.admin", events: 512 }, { username: "blr.sp", events: 371 },
    { username: "blr.sho", events: 248 }, { username: "mys.sp", events: 153 },
  ],
  top_resources: AUDIT_PATHS.slice(0, 5).map((r, i) => ({ resource: r, events: 300 - i * 40 })),
};

export function mockSearch(query: string): SearchResult {
  const q = query.toLowerCase();
  const understood: string[] = [];
  let items = CASES.slice();
  const typeHit = CRIME_TYPES.find((t) => q.includes(t.toLowerCase().split(" ")[0]));
  if (q.includes("cyber")) { items = items.filter((c) => c.crime_type === "Cybercrime"); understood.push("crime type = Cybercrime"); }
  else if (q.includes("burglar")) { items = items.filter((c) => c.crime_type === "Burglary"); understood.push("crime type = Burglary"); }
  else if (typeHit) { items = items.filter((c) => c.crime_type === typeHit); understood.push(`crime type = ${typeHit}`); }
  const dHit = DISTRICTS.find((d) => q.includes(d.name.toLowerCase().split(" ")[0].split("-")[0]));
  if (dHit) {
    const scoped = items.filter((c) => c.district_id === dHit.id);
    // district filter results khaali kar de to relax karo (mock corpus chhota hai)
    if (scoped.length) { items = scoped; understood.push(`district = ${dHit.name}`); }
    else understood.push(`district = ${dHit.name} (no matches — showing statewide)`);
  }
  if (q.includes("night") || q.includes("raat")) understood.push("night-time incidents (22:00-05:00)");
  if (q.includes("recent") || q.includes("last")) understood.push("since 2026-06-15");
  if (q.includes("serious") || q.includes("severe")) { items = items.filter((c) => c.severity >= 4); understood.push("severity >= 4"); }
  return {
    query, understood: understood.length ? understood : ["no specific filters recognized — showing recent cases"],
    filters_applied: {}, result_count: items.length,
    results: items.slice(0, 20).map((c) => ({
      id: c.id, fir_number: c.fir_number, crime_type: c.crime_type, district_id: c.district_id,
      occurred_at: c.occurred_at, severity: c.severity, status: c.status, description: c.description,
    })),
  };
}
