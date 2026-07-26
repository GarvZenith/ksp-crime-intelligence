import { AlertTriangle, FileWarning, MapPin, ShieldCheck, TrendingUp, Users } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

import {
  getAlerts, getDistribution, getInsights, getRiskMap, getSummary, getTimeseries,
} from "../api";
import type { Alert, DistrictRisk, DistributionItem, Insights, Summary, TimeseriesPoint } from "../api/types";
import {
  Badge, CHART_COLORS, chartTooltipStyle, PageHeader, Panel, StatCard, useRefreshTick,
} from "../components/ui/core";

export default function Dashboard() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [series, setSeries] = useState<TimeseriesPoint[]>([]);
  const [byType, setByType] = useState<DistributionItem[]>([]);
  const [byTime, setByTime] = useState<DistributionItem[]>([]);
  const [risk, setRisk] = useState<DistrictRisk[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [insights, setInsights] = useState<Insights | null>(null);

  // Auto-refresh: naya data aane par dashboard khud update ho jata hai
  const tick = useRefreshTick(45_000);

  useEffect(() => {
    getSummary().then(setSummary);
    getTimeseries().then(setSeries);
    getDistribution("crime_type").then(setByType);
    getDistribution("time_of_day").then(setByTime);
    getRiskMap().then((r) => setRisk(r.districts));
    getAlerts().then(setAlerts);
    getInsights().then(setInsights);
  }, [tick]);

  if (!summary) return null;

  return (
    <div>
      <PageHeader
        title="Command Dashboard"
        sub="State-wide crime posture · live analytical overview"
        right={<Badge>REAL-TIME ANALYTICS</Badge>}
      />

      {/* KPI row — har card clickable hai aur relevant page kholta hai */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
        <StatCard label="Total Cases" value={summary.total_cases} accent
          to="/cases" hint="Case Explorer"
          icon={<FileWarning className="h-4 w-4 text-slate-600" />} />
        <StatCard label="Open Cases" value={summary.open_cases}
          to="/cases?status=Open,Under Investigation" hint="Open cases"
          icon={<ShieldCheck className="h-4 w-4 text-slate-600" />} />
        <StatCard label="Last 30 Days" value={summary.cases_last_30d} delta={summary.delta_vs_prev_30d_pct}
          to="/predictive" hint="Trends & forecast"
          icon={<TrendingUp className="h-4 w-4 text-slate-600" />} />
        <StatCard label="Avg Severity 30d" value={summary.avg_severity_30d} decimals={2}
          to="/alerts" hint="Alert Center"
          icon={<AlertTriangle className="h-4 w-4 text-slate-600" />} />
        <StatCard label="Offenders Tracked" value={summary.offenders_tracked}
          to="/offenders" hint="Offender profiles"
          icon={<Users className="h-4 w-4 text-slate-600" />} />
        <StatCard label="Police Stations" value={summary.police_stations}
          to="/map" hint="Geo Intelligence"
          icon={<MapPin className="h-4 w-4 text-slate-600" />} />
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-3">
        {/* timeseries */}
        <Panel title="Incident Trend — 12 Months" className="xl:col-span-2">
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={series}>
              <defs>
                <linearGradient id="cyanFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1c2940" strokeDasharray="3 3" />
              <XAxis dataKey="bucket" stroke="#475569" fontSize={10} fontFamily="JetBrains Mono" />
              <YAxis stroke="#475569" fontSize={10} fontFamily="JetBrains Mono" />
              <Tooltip {...chartTooltipStyle} />
              <Area type="monotone" dataKey="count" stroke="#22d3ee" strokeWidth={2} fill="url(#cyanFill)" />
            </AreaChart>
          </ResponsiveContainer>
        </Panel>

        {/* AI brief */}
        <Panel title="AI Strategic Brief" right={<Badge level="HIGH">LIVE INTEL</Badge>}>
          <div className="space-y-2 text-[12px] leading-relaxed text-slate-300">
            {insights?.brief.split("\n").slice(1).map((line, i) => {
              const [head, ...rest] = line.split(":");
              return (
                <p key={i} className="border-l-2 border-cyan/40 pl-2.5">
                  <span className="font-mono font-semibold text-cyan">{head}:</span>
                  {rest.join(":")}
                </p>
              );
            })}
          </div>
        </Panel>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-3">
        {/* by type */}
        <Panel title="Distribution by Crime Type">
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={byType.slice(0, 8)} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid stroke="#1c2940" strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" stroke="#475569" fontSize={10} fontFamily="JetBrains Mono" />
              <YAxis type="category" dataKey="key" stroke="#94a3b8" fontSize={10} width={90} />
              <Tooltip {...chartTooltipStyle} cursor={{ fill: "rgba(34,211,238,0.05)" }} />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {byType.slice(0, 8).map((_, i) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} fillOpacity={0.85} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Panel>

        {/* time of day */}
        <Panel title="Time-of-Day Pattern">
          <ResponsiveContainer width="100%" height={230}>
            <PieChart>
              <Pie data={byTime} dataKey="count" nameKey="key" innerRadius={55} outerRadius={85} paddingAngle={3} stroke="#0c1322">
                {byTime.map((_, i) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} fillOpacity={0.85} />
                ))}
              </Pie>
              {/* cursor={false} — warna Recharts pie ke peeche ek grey/white
                  rectangle draw karta hai (wahi box jo dikh raha tha) */}
              <Tooltip {...chartTooltipStyle} cursor={false} />
            </PieChart>
          </ResponsiveContainer>
          <div className="mt-1 flex flex-wrap justify-center gap-3 text-[10px] text-slate-400">
            {byTime.map((t, i) => (
              <span key={String(t.key)} className="flex items-center gap-1.5 font-mono">
                <span className="h-2 w-2 rounded-sm" style={{ background: CHART_COLORS[i] }} />
                {t.key}
              </span>
            ))}
          </div>
        </Panel>

        {/* risk top 5 + alerts */}
        <Panel title="Highest-Risk Districts" right={<Badge level="MEDIUM">FORECAST</Badge>}>
          <div className="space-y-2.5">
            {risk.slice(0, 5).map((r) => (
              <div key={r.district_id} className="flex items-center gap-3">
                <span className="w-32 truncate text-[12px] text-slate-300">{r.district}</span>
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-edge">
                  <div
                    className={`h-full rounded-full ${r.risk_level === "HIGH" ? "bg-danger" : r.risk_level === "MEDIUM" ? "bg-warn" : "bg-ok"}`}
                    style={{ width: `${r.risk_score}%` }}
                  />
                </div>
                <span className="w-10 text-right font-mono text-[11px] text-slate-400">{r.risk_score}</span>
                <Badge level={r.risk_level}>{r.risk_level}</Badge>
              </div>
            ))}
          </div>
          <div className="glow-line my-3" />
          <h3 className="panel-title mb-2">Latest Alerts</h3>
          <div className="max-h-28 space-y-1.5 overflow-y-auto pr-1">
            {alerts.slice(0, 4).map((a) => (
              <div key={a.id} className="flex items-start gap-2 text-[11px] leading-snug text-slate-400">
                <span className="pulse-dot mt-0.5 shrink-0" style={{ transform: "scale(0.7)" }} />
                <span className="line-clamp-2">{a.message}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
