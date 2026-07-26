import { ArrowLeft, BellRing, MapPin, Radar, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { getAlert } from "../api";
import { Badge, PageHeader, Panel } from "../components/ui/core";

export default function AlertDetail() {
  const { alertId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!alertId) return;
    setLoading(true);
    getAlert(Number(alertId))
      .then(setData)
      .finally(() => setLoading(false));
  }, [alertId]);

  if (loading) {
    return (
      <div className="font-mono text-[12px] uppercase tracking-[0.2em] text-slate-600">
        Loading alert…
      </div>
    );
  }
  if (!data?.alert) {
    return (
      <div>
        <PageHeader title="Alert not found" sub="Ye alert ab active nahi hai" />
        <Panel>
          <Link to="/alerts" className="text-[13px] text-cyan hover:underline">
            ← Back to Alert Center
          </Link>
        </Panel>
      </div>
    );
  }

  const a = data.alert;
  const ctx = data.context ?? {};
  const isSpike = a.type === "SPIKE";
  const delta = ctx.cases_prev_30d
    ? Math.round(((ctx.cases_last_30d - ctx.cases_prev_30d) / ctx.cases_prev_30d) * 100)
    : null;

  return (
    <div>
      <button
        onClick={() => navigate("/alerts")}
        className="mb-3 flex items-center gap-1.5 text-[12px] text-slate-500 transition-colors hover:text-cyan"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Alert Center
      </button>

      <PageHeader
        title={`${a.crime_type} — ${data.district}`}
        sub={`${a.type === "SPIKE" ? "Crime spike detected" : "Behavioural anomaly flagged"} · Alert #${a.id}`}
        right={<Badge level={a.severity}>{a.severity}</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        {/* ---- main ---- */}
        <div className="space-y-4 xl:col-span-2">
          <Panel title="Alert Detail">
            <div className="flex items-start gap-3">
              <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border ${
                isSpike ? "border-danger/40 bg-danger/10 text-danger"
                        : "border-warn/40 bg-warn/10 text-warn"}`}>
                {isSpike ? <TrendingUp className="h-5 w-5" /> : <Radar className="h-5 w-5" />}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-[13px] leading-relaxed text-slate-200">{a.message}</p>
                <div className="mt-2 flex flex-wrap gap-3 font-mono text-[10px] text-slate-500">
                  <span>TYPE: <span className="text-slate-300">{a.type}</span></span>
                  <span>DISTRICT: <span className="text-slate-300">{data.district}</span></span>
                  <span>RAISED: <span className="text-slate-300">
                    {new Date(a.created_at).toLocaleString("en-IN")}
                  </span></span>
                </div>
              </div>
            </div>
          </Panel>

          <Panel title={`Recent ${a.crime_type} cases — ${data.district}`}>
            {data.recent_cases?.length ? (
              <table className="w-full text-left text-[12px]">
                <thead>
                  <tr className="border-b border-edge text-[10px] uppercase tracking-wider text-slate-500">
                    <th className="pb-2 pr-3">FIR</th><th className="pb-2 pr-3">Occurred</th>
                    <th className="pb-2 pr-3">Sev</th><th className="pb-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_cases.map((c: any) => (
                    <tr key={c.id} className="border-b border-edge/40 text-slate-300">
                      <td className="py-2 pr-3 font-mono text-cyan">{c.fir_number}</td>
                      <td className="py-2 pr-3 font-mono text-[11px] text-slate-500">
                        {new Date(c.occurred_at).toLocaleDateString("en-IN")}
                      </td>
                      <td className="py-2 pr-3">
                        <Badge level={c.severity >= 4 ? "HIGH" : c.severity >= 3 ? "MEDIUM" : "LOW"}>
                          {c.severity}
                        </Badge>
                      </td>
                      <td className="py-2 text-[11px]">{c.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="text-[12px] text-slate-500">Koi linked case nahi mila.</p>
            )}
          </Panel>
        </div>

        {/* ---- side ---- */}
        <div className="space-y-4">
          <Panel title="Impact Snapshot">
            <div className="space-y-2">
              <div className="rounded-lg border border-edge bg-base/50 p-3 text-center">
                <div className="font-mono text-2xl font-bold text-danger">{ctx.cases_last_30d ?? "—"}</div>
                <div className="text-[10px] uppercase tracking-wider text-slate-500">Cases · last 30 days</div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-edge bg-base/50 p-2 text-center">
                  <div className="font-mono text-lg font-bold text-slate-200">{ctx.cases_prev_30d ?? "—"}</div>
                  <div className="text-[9px] uppercase tracking-wider text-slate-500">Prev 30 days</div>
                </div>
                <div className="rounded-lg border border-edge bg-base/50 p-2 text-center">
                  <div className="font-mono text-lg font-bold text-warn">{ctx.open_cases ?? "—"}</div>
                  <div className="text-[9px] uppercase tracking-wider text-slate-500">Still open</div>
                </div>
              </div>
              {delta !== null && (
                <div className={`rounded-lg border px-3 py-2 text-center font-mono text-[12px] ${
                  delta >= 0 ? "border-danger/30 bg-danger/10 text-danger"
                             : "border-ok/30 bg-ok/10 text-ok"}`}>
                  {delta >= 0 ? "▲" : "▼"} {Math.abs(delta)}% vs previous 30 days
                </div>
              )}
            </div>
          </Panel>

          <Panel title="Recommended Action">
            <ul className="space-y-2 text-[12px] leading-relaxed text-slate-300">
              <li className="flex gap-2">
                <BellRing className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan" />
                Notify jurisdiction SHO and brief the {data.district} control room.
              </li>
              <li className="flex gap-2">
                <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan" />
                {isSpike
                  ? "Deploy targeted patrols in the affected hotspot during peak hours."
                  : "Review the flagged case against similar MO records for linkage."}
              </li>
              <li className="flex gap-2">
                <TrendingUp className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan" />
                Re-assess after 14 days; alert clears automatically if the rate normalises.
              </li>
            </ul>
          </Panel>

          <Panel title="Investigate Further">
            <div className="space-y-2">
              <Link
                to={`/cases?status=Open,Under Investigation`}
                className="block rounded-lg border border-edge bg-base/50 px-3 py-2 text-[12px] text-slate-300 transition-colors hover:border-cyan/40 hover:text-cyan"
              >
                Open cases in Case Explorer →
              </Link>
              <Link to="/map"
                className="block rounded-lg border border-edge bg-base/50 px-3 py-2 text-[12px] text-slate-300 transition-colors hover:border-cyan/40 hover:text-cyan">
                View hotspots on map →
              </Link>
              <Link to="/predictive"
                className="block rounded-lg border border-edge bg-base/50 px-3 py-2 text-[12px] text-slate-300 transition-colors hover:border-cyan/40 hover:text-cyan">
                Risk forecast for this district →
              </Link>
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
}
