import { ChevronRight, Radar, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { getAlerts } from "../api";
import type { Alert } from "../api/types";
import { Badge, PageHeader, Panel, useRefreshTick } from "../components/ui/core";

const FILTERS = ["ALL", "SPIKE", "ANOMALY"] as const;

export default function Alerts() {
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("ALL");
  const tick = useRefreshTick(45_000);   // naye alerts khud aa jayenge

  useEffect(() => { getAlerts().then((a) => setAlerts(Array.isArray(a) ? a : [])); }, [tick]);

  const filtered = useMemo(
    () => alerts.filter((a) => filter === "ALL" || a.type === filter),
    [alerts, filter],
  );

  return (
    <div>
      <PageHeader
        title="Alert Center"
        sub="Spike detection · anomaly flags · automated red-zone monitoring"
        right={
          <span className="flex items-center gap-2">
            <span className="pulse-dot" />
            <Badge level="HIGH">{alerts.length} ACTIVE</Badge>
          </span>
        }
      />

      <div className="mb-4 flex gap-2">
        {FILTERS.map((f) => (
          <button key={f} onClick={() => setFilter(f)}
            className={`rounded-lg border px-4 py-1.5 text-[12px] font-semibold transition-all ${
              filter === f
                ? "border-cyan/40 bg-cyan/10 text-cyan shadow-glow"
                : "border-edge text-slate-500 hover:text-slate-300"
            }`}>
            {f}
          </button>
        ))}
      </div>

      {filtered.length === 0 && (
        <Panel>
          <p className="text-[13px] text-slate-400">
            Is filter par koi active alert nahi hai.
          </p>
          <p className="mt-1 text-[11px] text-slate-600">
            Alert engine spikes aur anomalies se alerts banata hai. Agar list
            khali lage to backend par <span className="font-mono text-cyan">POST /api/v1/alerts/refresh</span> chalao —
            server restart par ye khud bhi ho jata hai.
          </p>
        </Panel>
      )}

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
        {filtered.map((a) => (
          <Panel
            key={a.id}
            className={`group cursor-pointer transition-all duration-200 hover:-translate-y-0.5 hover:border-cyan/40
              ${a.severity === "HIGH" ? "border-danger/30 hover:shadow-glow-red" : "hover:shadow-glow"}`}
          >
            <div onClick={() => navigate(`/alerts/${a.id}`)} className="flex items-start gap-3">
              <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${
                a.type === "SPIKE" ? "border-danger/40 bg-danger/10 text-danger" : "border-warn/40 bg-warn/10 text-warn"
              }`}>
                {a.type === "SPIKE" ? <TrendingUp className="h-4 w-4" /> : <Radar className="h-4 w-4" />}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[11px] font-bold tracking-wider text-slate-400">{a.type}</span>
                  <Badge level={a.severity}>{a.severity}</Badge>
                  <span className="ml-auto font-mono text-[10px] text-slate-600">
                    {new Date(a.created_at).toLocaleDateString("en-IN")}
                  </span>
                </div>
                <p className="mt-1.5 text-[12px] leading-relaxed text-slate-300">{a.message}</p>
                <div className="mt-2 flex items-center gap-1 text-[10px] text-slate-600 transition-colors group-hover:text-cyan">
                  View full detail & linked cases
                  <ChevronRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
                </div>
              </div>
            </div>
          </Panel>
        ))}
      </div>
    </div>
  );
}
