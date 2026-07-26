import { ScanSearch, Sparkles } from "lucide-react";
import { useState } from "react";

import { aiSearch } from "../api";
import type { SearchResult } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

const SAMPLES = [
  "night burglaries in Bengaluru last 3 months",
  "cyber fraud cases recent",
  "serious crimes in Mysuru this year",
  "chain snatching morning incidents",
];

export default function AISearch() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchResult | null>(null);
  const [loading, setLoading] = useState(false);

  const run = async (q: string) => {
    if (!q.trim()) return;
    setLoading(true);
    setQuery(q);
    setResult(await aiSearch(q));
    setLoading(false);
  };

  return (
    <div>
      <PageHeader
        title="AI Search"
        sub="Natural language investigation queries — English/Hinglish dono chalta hai"
        right={<Badge>NL ENGINE</Badge>}
      />

      <Panel className="mb-4">
        <div className="flex items-center gap-3">
          <ScanSearch className="h-5 w-5 shrink-0 text-cyan" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && run(query)}
            placeholder='Try: "night burglaries in Bengaluru last 3 months"'
            className="flex-1 bg-transparent font-mono text-[14px] text-slate-100 placeholder-slate-600 outline-none"
          />
          <button
            onClick={() => run(query)}
            className="rounded-lg border border-cyan/40 bg-cyan/10 px-4 py-1.5 text-[12px] font-semibold text-cyan transition-shadow hover:shadow-glow"
          >
            {loading ? "ANALYZING…" : "SEARCH"}
          </button>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {SAMPLES.map((s) => (
            <button
              key={s}
              onClick={() => run(s)}
              className="rounded-full border border-edge bg-base/60 px-3 py-1 text-[11px] text-slate-400 transition-colors hover:border-cyan/40 hover:text-cyan"
            >
              {s}
            </button>
          ))}
        </div>
      </Panel>

      {result && (
        <>
          <Panel title="Query Understanding" className="mb-4">
            <div className="flex flex-wrap items-center gap-2">
              <Sparkles className="h-4 w-4 text-cyan" />
              {result.understood.map((u) => (
                <span key={u} className="rounded-md border border-cyan/30 bg-cyan/10 px-2 py-0.5 font-mono text-[11px] text-cyan">
                  {u}
                </span>
              ))}
              <span className="ml-auto font-mono text-[12px] text-slate-500">
                {result.result_count} matches
              </span>
            </div>
          </Panel>

          <Panel title="Results">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-edge text-[10px] uppercase tracking-wider text-slate-500">
                  <th className="pb-2 pr-3">FIR</th>
                  <th className="pb-2 pr-3">Type</th>
                  <th className="pb-2 pr-3">Occurred</th>
                  <th className="pb-2 pr-3">Sev</th>
                  <th className="pb-2 pr-3">Status</th>
                  <th className="pb-2">Description</th>
                </tr>
              </thead>
              <tbody>
                {result.results.map((r) => (
                  <tr key={r.id} className="border-b border-edge/50 text-slate-300 hover:bg-white/[0.03]">
                    <td className="py-2 pr-3 font-mono text-cyan">{r.fir_number}</td>
                    <td className="py-2 pr-3">{r.crime_type}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-slate-500">
                      {new Date(r.occurred_at).toLocaleDateString("en-IN")}
                    </td>
                    <td className="py-2 pr-3">
                      <Badge level={r.severity >= 4 ? "HIGH" : r.severity >= 3 ? "MEDIUM" : "LOW"}>
                        {r.severity}
                      </Badge>
                    </td>
                    <td className="py-2 pr-3 text-[11px]">{r.status}</td>
                    <td className="max-w-[280px] truncate py-2 text-[11px] text-slate-500">{r.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        </>
      )}
    </div>
  );
}
