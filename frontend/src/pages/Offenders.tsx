import { useEffect, useState } from "react";

import { getDistricts, getOffenders } from "../api";
import type { District, Offender } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

export default function Offenders() {
  const [offenders, setOffenders] = useState<(Offender & { case_count: number })[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [selected, setSelected] = useState<(Offender & { case_count: number }) | null>(null);

  useEffect(() => {
    getOffenders().then((r) => setOffenders(r.items as any));
    getDistricts().then(setDistricts);
  }, []);

  const dName = (id: number) => districts.find((d) => d.id === id)?.name ?? "—";

  return (
    <div>
      <PageHeader
        title="Offender Profiles"
        sub="Repeat offender tracking · MO signatures · cross-jurisdiction linkage"
        right={<Badge level="HIGH">REPEAT OFFENDERS</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel className="xl:col-span-2 !p-0 overflow-hidden">
          <table className="w-full text-left text-[12px]">
            <thead className="bg-base/60">
              <tr className="border-b border-edge text-[10px] uppercase tracking-wider text-slate-500">
                <th className="p-3">Name</th><th className="p-3">Age</th>
                <th className="p-3">Home District</th><th className="p-3">Gang</th>
                <th className="p-3 text-right">Linked Cases</th>
              </tr>
            </thead>
            <tbody>
              {offenders.map((o) => (
                <tr key={o.id} onClick={() => setSelected(o)}
                  className={`cursor-pointer border-b border-edge/40 transition-colors hover:bg-cyan/[0.04] ${selected?.id === o.id ? "bg-cyan/[0.07]" : ""}`}>
                  <td className="p-3 font-medium text-slate-200">{o.name}</td>
                  <td className="p-3 font-mono text-slate-400">{o.age}</td>
                  <td className="p-3 text-slate-400">{dName(o.home_district_id)}</td>
                  <td className="p-3">
                    {o.known_gang ? <Badge level="HIGH">{o.known_gang}</Badge> : <span className="text-slate-600">—</span>}
                  </td>
                  <td className="p-3 text-right font-mono font-semibold text-cyan">{o.case_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Profile Detail">
          {selected ? (
            <div className="space-y-3 text-[12px]">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-full border border-cyan/40 bg-cyan/10 font-mono text-lg font-bold text-cyan">
                  {selected.name.split(" ").map((w) => w[0]).join("")}
                </div>
                <div>
                  <div className="font-semibold text-slate-100">{selected.name}</div>
                  <div className="font-mono text-[11px] text-slate-500">
                    ID #{selected.id} · {selected.gender} · {selected.age} yrs
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-center font-mono">
                <div className="rounded-lg border border-edge bg-base/50 p-2.5">
                  <div className="text-xl font-bold text-danger">{selected.case_count}</div>
                  <div className="text-[10px] uppercase tracking-wider text-slate-500">Linked Cases</div>
                </div>
                <div className="rounded-lg border border-edge bg-base/50 p-2.5">
                  <div className="truncate text-[13px] font-semibold text-slate-200">{dName(selected.home_district_id)}</div>
                  <div className="text-[10px] uppercase tracking-wider text-slate-500">Home District</div>
                </div>
              </div>
              {selected.known_gang && (
                <div>
                  <div className="panel-title mb-1">Affiliation</div>
                  <Badge level="HIGH">{selected.known_gang}</Badge>
                </div>
              )}
              {selected.mo_signature && (
                <div>
                  <div className="panel-title mb-1.5">MO Signature</div>
                  <div className="flex flex-wrap gap-1.5">
                    {selected.mo_signature.split(":")[1]?.split(",").map((t) => (
                      <span key={t} className="rounded-full border border-warn/40 bg-warn/10 px-2 py-0.5 font-mono text-[10px] text-warn">{t}</span>
                    ))}
                  </div>
                  <p className="mt-1 text-[10px] text-slate-600">
                    Consistent MO — naye cases se auto-match hota hai (similarity engine).
                  </p>
                </div>
              )}
              <p className="text-[10px] text-slate-600">
                Full case timeline + network ego-view integration ke baad live aayega.
              </p>
            </div>
          ) : (
            <p className="text-[12px] text-slate-500">Profile select karo.</p>
          )}
        </Panel>
      </div>
    </div>
  );
}
