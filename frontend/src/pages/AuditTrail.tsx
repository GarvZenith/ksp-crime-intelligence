import { ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { getAuditLog, getAuditSummary, isMockMode } from "../api";
import { useAuth } from "../auth/AuthContext";
import { Badge, PageHeader, Panel } from "../components/ui/core";

export default function AuditTrail() {
  const { user } = useAuth();
  const [rows, setRows] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);

  const allowed = user?.role === "SCRB_ADMIN";

  useEffect(() => {
    if (!allowed) return;
    getAuditLog().then((r) => setRows(r.items ?? []));
    getAuditSummary().then(setSummary);
  }, [allowed]);

  if (!allowed) {
    return (
      <div>
        <PageHeader title="Audit Trail" sub="Restricted module" />
        <Panel>
          <p className="text-[13px] text-slate-400">
            Ye module sirf <span className="font-mono text-cyan">SCRB_ADMIN</span> ke
            liye hai. Aapka role: <span className="font-mono">{user?.role}</span>.
          </p>
        </Panel>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Audit Trail"
        sub="Immutable access log — kis officer ne kaunsa record kab dekha"
        right={<Badge level="HIGH">SCRB ADMIN ONLY</Badge>}
      />

      {isMockMode && (
        <Panel className="mb-4 border-warn/30">
          <p className="text-[12px] text-warn">
            Standalone mode — ye sample audit events hain. Live mode mein har
            request backend par record hoti hai.
          </p>
        </Panel>
      )}

      <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Panel title="Total Events">
          <div className="font-mono text-2xl font-bold text-cyan">
            {summary?.total_events ?? "—"}
          </div>
        </Panel>
        <Panel title="Failed / Denied">
          <div className="font-mono text-2xl font-bold text-danger">
            {summary?.failed_events ?? "—"}
          </div>
        </Panel>
        <Panel title="Top Officer" className="lg:col-span-2">
          <div className="text-[13px] text-slate-200">
            {summary?.top_users?.[0]
              ? `${summary.top_users[0].username} · ${summary.top_users[0].events} events`
              : "—"}
          </div>
        </Panel>
      </div>

      <Panel title="Access Log" right={<ShieldCheck className="h-4 w-4 text-ok" />}>
        <div className="max-h-[460px] overflow-y-auto">
          <table className="w-full text-left text-[12px]">
            <thead className="sticky top-0 bg-panel">
              <tr className="border-b border-edge text-[10px] uppercase tracking-wider text-slate-500">
                <th className="p-2">Time</th><th className="p-2">Officer</th>
                <th className="p-2">Action</th><th className="p-2">Resource</th>
                <th className="p-2">IP</th><th className="p-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-b border-edge/40 text-slate-300">
                  <td className="p-2 font-mono text-[10px] text-slate-500">
                    {new Date(r.timestamp).toLocaleString("en-IN")}
                  </td>
                  <td className="p-2 font-mono text-cyan">{r.username}</td>
                  <td className="p-2 font-mono text-[11px]">{r.action}</td>
                  <td className="p-2 font-mono text-[11px] text-slate-400">{r.resource}</td>
                  <td className="p-2 font-mono text-[10px] text-slate-600">{r.ip_address ?? "—"}</td>
                  <td className="p-2">
                    <Badge level={r.status_code >= 400 ? "HIGH" : "LOW"}>{r.status_code}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
