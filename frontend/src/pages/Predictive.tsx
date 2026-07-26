import { useEffect, useState } from "react";
import {
  CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";

import { getAnomalies, getRiskMap, getSocio, getTrends } from "../api";
import type { Anomaly, DistrictRisk, SocioCorrelation, Trend } from "../api/types";
import { Badge, chartTooltipStyle, PageHeader, Panel } from "../components/ui/core";

export default function Predictive() {
  const [risk, setRisk] = useState<DistrictRisk[]>([]);
  const [socio, setSocio] = useState<SocioCorrelation | null>(null);
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [trends, setTrends] = useState<Trend[]>([]);

  useEffect(() => {
    getRiskMap().then((r) => setRisk(r.districts));
    getSocio().then(setSocio);
    getAnomalies().then((a) => setAnomalies(a.anomalies));
    getTrends().then((t) => setTrends(t.emerging));
  }, []);

  return (
    <div>
      <PageHeader
        title="Predictive Intelligence"
        sub="Risk forecasting · socio-economic correlation · anomaly call-outs"
        right={<Badge level="MEDIUM">AI/ML MODELS</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel title="District Risk Forecast (next 30 days)">
          <div className="max-h-[320px] space-y-2 overflow-y-auto pr-1">
            {risk.map((r) => (
              <div key={r.district_id} className="rounded-lg border border-edge/60 bg-base/40 p-2.5">
                <div className="flex items-center gap-3">
                  <span className="w-36 truncate text-[12px] font-medium text-slate-200">{r.district}</span>
                  <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-edge">
                    <div
                      className={`h-full ${r.risk_level === "HIGH" ? "bg-danger" : r.risk_level === "MEDIUM" ? "bg-warn" : "bg-ok"}`}
                      style={{ width: `${r.risk_score}%` }}
                    />
                  </div>
                  <span className="w-12 text-right font-mono text-[12px] text-slate-300">{r.risk_score}</span>
                  <Badge level={r.risk_level}>{r.risk_level}</Badge>
                </div>
                <div className="mt-1.5 flex gap-4 pl-1 font-mono text-[10px] text-slate-500">
                  <span>forecast: <span className="text-cyan">{r.forecast_next_30d}</span> incidents</span>
                  <span>rate: {r.rate_per_100k_90d}/100k</span>
                  <span>trend: {r.trend_slope > 0 ? "+" : ""}{r.trend_slope}/mo</span>
                </div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Socio-Economic Correlation — Unemployment vs Property Crime">
          <ResponsiveContainer width="100%" height={264}>
            {/* bottom margin badhaya — warna "Unemployment %" label kat jata tha */}
            <ScatterChart margin={{ left: 5, right: 12, top: 8, bottom: 24 }}>
              <CartesianGrid stroke="#1c2940" strokeDasharray="3 3" />
              <XAxis
                dataKey="unemployment_rate" name="Unemployment %" type="number"
                stroke="#475569" fontSize={10} fontFamily="JetBrains Mono"
                label={{ value: "Unemployment %", position: "insideBottom", offset: -14, fill: "#64748b", fontSize: 10 }}
              />
              <YAxis
                dataKey="property_crime_rate_per_100k" name="Property crime /100k" type="number"
                stroke="#475569" fontSize={10} fontFamily="JetBrains Mono"
              />
              <ZAxis dataKey="urbanization_index" range={[40, 300]} name="Urbanization" />
              <Tooltip
                {...chartTooltipStyle}
                cursor={{ strokeDasharray: "3 3" }}
                formatter={(v: any, n: any) => [v, n]}
                labelFormatter={() => ""}
              />
              <Scatter data={socio?.scatter ?? []} fill="#22d3ee" fillOpacity={0.75} />
            </ScatterChart>
          </ResponsiveContainer>
          <div className="mt-1 grid grid-cols-2 gap-2">
            {socio?.correlations.slice(0, 4).map((c) => (
              <div key={c.indicator} className="rounded-md border border-edge/60 bg-base/40 px-2 py-1.5 font-mono text-[10px]">
                <span className="text-slate-500">{c.indicator}</span>
                <span className={`float-right font-semibold ${Math.abs(c.r_property_crime) > 0.4 ? "text-cyan" : "text-slate-400"}`}>
                  r = {c.r_property_crime}
                </span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      {/* Dono panels ki height fix aur barabar — jiska content bada ho usme
          scroll aata hai, layout kabhi bhi ek taraf lamba nahi hota. */}
      <div className="mt-4 grid h-[420px] grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel title="Emerging Crime Typologies" className="flex min-h-0 flex-col">
          <div className="min-h-0 flex-1 space-y-2.5 overflow-y-auto pr-1">
            {trends.map((t) => (
              <div key={t.crime_type} className="flex items-center gap-3">
                <span className="w-32 text-[12px] text-slate-300">{t.crime_type}</span>
                <div className="flex h-8 flex-1 items-end gap-1">
                  {Object.values(t.monthly_counts).map((v, i, arr) => (
                    <div
                      key={i}
                      className="flex-1 rounded-sm bg-cyan/70"
                      style={{ height: `${(v / Math.max(...arr)) * 100}%`, opacity: 0.4 + (i / arr.length) * 0.6 }}
                    />
                  ))}
                </div>
                <span className={`w-20 text-right font-mono text-[12px] font-semibold ${t.growth_pct_per_month > 15 ? "text-danger" : "text-slate-400"}`}>
                  {t.growth_pct_per_month > 0 ? "+" : ""}{t.growth_pct_per_month}%/mo
                </span>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Anomaly Call-outs" className="flex min-h-0 flex-col"
               right={<Badge level="MEDIUM">{anomalies.length} FLAGGED</Badge>}>
          <div className="min-h-0 flex-1 space-y-2 overflow-y-auto pr-1">
            {anomalies.map((a) => (
              <div key={a.case_id} className="rounded-lg border border-warn/20 bg-warn/[0.04] p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[12px] text-warn">{a.fir_number}</span>
                  <span className="font-mono text-[11px] text-slate-500">score {a.anomaly_score}</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-400">
                  {a.crime_type} · {a.reasons[0]}
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
