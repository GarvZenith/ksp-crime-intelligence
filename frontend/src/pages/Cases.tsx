import { ChevronLeft, ChevronRight, Search, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { getCases, getDistricts } from "../api";
import type { Case, District } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

const TYPES = ["All", "Theft", "Burglary", "Cybercrime", "Robbery", "Assault",
  "Chain Snatching", "Vehicle Theft", "Fraud", "Drug Offense", "Extortion",
  "Kidnapping", "Murder"];
const STATUSES = [
  { value: "", label: "All Statuses" },
  { value: "Open,Under Investigation", label: "Open + Under Investigation" },
  { value: "Open", label: "Open" },
  { value: "Under Investigation", label: "Under Investigation" },
  { value: "Chargesheet Filed", label: "Chargesheet Filed" },
  { value: "Closed", label: "Closed" },
];
const PAGE_SIZE = 25;

export default function Cases() {
  const [cases, setCases] = useState<Case[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [districts, setDistricts] = useState<District[]>([]);
  const [selected, setSelected] = useState<Case | null>(null);

  const [type, setType] = useState("All");
  const [district, setDistrict] = useState(0);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");

  // Status URL mein rehta hai — dashboard card se aane par pre-set hota hai,
  // aur yahan dropdown se bhi badla ja sakta hai (dono ek hi source use karte hain).
  const [params, setParams] = useSearchParams();
  const statusFilter = params.get("status") ?? "";

  const setStatus = (value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set("status", value); else next.delete("status");
    setParams(next, { replace: true });
  };

  useEffect(() => { getDistricts().then(setDistricts); }, []);

  // typing par har keystroke request na bhejein
  useEffect(() => {
    const id = setTimeout(() => { setSearch(searchInput); setPage(1); }, 350);
    return () => clearTimeout(id);
  }, [searchInput]);

  // Filters/pagination SERVER par jaate hain — poore 5000 cases par search hoti hai,
  // sirf current page ke records par nahi.
  useEffect(() => {
    const qs = new URLSearchParams();
    qs.set("page", String(page));
    qs.set("page_size", String(PAGE_SIZE));
    if (type !== "All") qs.set("crime_type", type);
    if (district) qs.set("district_id", String(district));
    if (search) qs.set("search", search);
    if (statusFilter) qs.set("status", statusFilter);

    setLoading(true);
    getCases(qs.toString())
      .then((r) => {
        // Transient error par backend khali/empty-mock de sakta hai. Agar
        // filters lage hain par 0 aaya to purana data mat udao — refresh par
        // page blank dikhna avoid karo.
        if ((r.items?.length ?? 0) === 0 && (r.total ?? 0) === 0 && page > 1) return;
        setCases(r.items ?? []);
        setTotal(r.total ?? 0);
      })
      .finally(() => setLoading(false));
  }, [type, district, page, search, statusFilter]);

  // filter badalne par page 1 par wapas
  useEffect(() => { setPage(1); }, [type, district, statusFilter]);

  const dName = (id: number) => districts.find((d) => d.id === id)?.name ?? `District ${id}`;

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const from = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1;
  const to = Math.min(page * PAGE_SIZE, total);
  const activeFilters = useMemo(
    () => (type !== "All" ? 1 : 0) + (district ? 1 : 0) + (statusFilter ? 1 : 0) + (search ? 1 : 0),
    [type, district, statusFilter, search]);

  return (
    <div>
      <PageHeader
        title="Case Explorer"
        sub="FIR records · server-side search across the full case database"
        right={
          <Badge>
            {loading ? "LOADING…" : `${total.toLocaleString("en-IN")} MATCHING`}
          </Badge>
        }
      />

      <Panel className="mb-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex min-w-[240px] flex-1 items-center gap-2 rounded-lg border border-edge bg-base px-3 py-1.5 focus-within:border-cyan/50">
            <Search className="h-4 w-4 shrink-0 text-slate-600" />
            <input
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search FIR number, description, MO tags…"
              className="w-full bg-transparent font-mono text-[12px] text-slate-100 placeholder-slate-700 outline-none"
            />
            {searchInput && (
              <button onClick={() => setSearchInput("")} className="text-slate-600 hover:text-slate-300">
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <select value={type} onChange={(e) => setType(e.target.value)}
            className="rounded-lg border border-edge bg-base px-3 py-1.5 text-[12px] text-slate-300 outline-none focus:border-cyan/50">
            {TYPES.map((t) => <option key={t}>{t}</option>)}
          </select>

          <select value={district} onChange={(e) => setDistrict(Number(e.target.value))}
            className="rounded-lg border border-edge bg-base px-3 py-1.5 text-[12px] text-slate-300 outline-none focus:border-cyan/50">
            <option value={0}>All Districts</option>
            {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>

          <select value={statusFilter} onChange={(e) => setStatus(e.target.value)}
            className={`rounded-lg border bg-base px-3 py-1.5 text-[12px] outline-none focus:border-cyan/50
              ${statusFilter ? "border-cyan/40 text-cyan" : "border-edge text-slate-300"}`}>
            {STATUSES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </select>

          {activeFilters > 0 && (
            <button
              onClick={() => { setType("All"); setDistrict(0); setSearchInput(""); setStatus(""); }}
              className="text-[11px] text-slate-500 underline underline-offset-2 hover:text-slate-300"
            >
              Clear all
            </button>
          )}
        </div>

        <p className="mt-2 text-[10px] text-slate-600">
          Search FIR number, description aur MO tags — sab par chalti hai. Isliye
          "fraud" likhne par Cybercrime cases bhi aa sakte hain (unke description
          mein "defrauded / upi-fraud" hota hai). Sirf ek crime type chahiye to
          <span className="text-slate-400"> Type</span> dropdown use karo.
        </p>
      </Panel>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel className="xl:col-span-2 !p-0 overflow-hidden">
          <table className="w-full text-left text-[12px]">
            <thead className="bg-base/60">
              <tr className="border-b border-edge text-[10px] uppercase tracking-wider text-slate-500">
                <th className="p-3">FIR</th><th className="p-3">Type</th>
                <th className="p-3">District</th><th className="p-3">Occurred</th>
                <th className="p-3">Sev</th><th className="p-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((c) => (
                <tr key={c.id} onClick={() => setSelected(c)}
                  className={`cursor-pointer border-b border-edge/40 transition-colors hover:bg-cyan/[0.04] ${selected?.id === c.id ? "bg-cyan/[0.07]" : ""}`}>
                  <td className="p-3 font-mono text-cyan">{c.fir_number}</td>
                  <td className="p-3 text-slate-300">{c.crime_type}</td>
                  <td className="p-3 text-slate-400">{dName(c.district_id)}</td>
                  <td className="p-3 font-mono text-[11px] text-slate-500">
                    {new Date(c.occurred_at).toLocaleDateString("en-IN")}
                  </td>
                  <td className="p-3">
                    <Badge level={c.severity >= 4 ? "HIGH" : c.severity >= 3 ? "MEDIUM" : "LOW"}>{c.severity}</Badge>
                  </td>
                  <td className="p-3 text-[11px] text-slate-400">{c.status}</td>
                </tr>
              ))}
              {!loading && cases.length === 0 && (
                <tr><td colSpan={6} className="p-6 text-center text-[12px] text-slate-500">
                  In filters par koi case nahi mila.
                </td></tr>
              )}
            </tbody>
          </table>

          {/* pagination */}
          <div className="flex items-center justify-between border-t border-edge px-3 py-2">
            <span className="font-mono text-[11px] text-slate-500">
              {from.toLocaleString("en-IN")}–{to.toLocaleString("en-IN")} of{" "}
              <span className="text-slate-300">{total.toLocaleString("en-IN")}</span>
            </span>
            <div className="flex items-center gap-2">
              {/* loading ke dauran disabled — isse request hammering rukti hai
                  (ek page load hone se pehle agla fire nahi hota) */}
              <button
                disabled={page <= 1 || loading}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="flex items-center gap-1 rounded-md border border-edge px-2 py-1 text-[11px] text-slate-400 transition-colors hover:border-cyan/40 hover:text-cyan disabled:opacity-30 disabled:hover:border-edge disabled:hover:text-slate-400"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Prev
              </button>
              <span className="font-mono text-[11px] text-slate-500">
                Page {page} / {totalPages.toLocaleString("en-IN")}
              </span>
              <button
                disabled={page >= totalPages || loading}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="flex items-center gap-1 rounded-md border border-edge px-2 py-1 text-[11px] text-slate-400 transition-colors hover:border-cyan/40 hover:text-cyan disabled:opacity-30 disabled:hover:border-edge disabled:hover:text-slate-400"
              >
                Next <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </Panel>

        <Panel title="Case Intelligence">
          {selected ? (
            <div className="space-y-3 text-[12px]">
              <div>
                <div className="font-mono text-lg font-bold text-cyan text-glow">{selected.fir_number}</div>
                <div className="text-slate-400">{selected.crime_type} · {dName(selected.district_id)}</div>
              </div>
              <p className="leading-relaxed text-slate-300">{selected.description}</p>
              <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
                <div className="rounded-md border border-edge bg-base/50 p-2">
                  <div className="text-slate-500">OCCURRED</div>
                  {new Date(selected.occurred_at).toLocaleString("en-IN")}
                </div>
                <div className="rounded-md border border-edge bg-base/50 p-2">
                  <div className="text-slate-500">STATUS</div>{selected.status}
                </div>
                <div className="rounded-md border border-edge bg-base/50 p-2">
                  <div className="text-slate-500">VALUE</div>
                  {selected.property_value ? `₹${selected.property_value.toLocaleString("en-IN")}` : "—"}
                </div>
                <div className="rounded-md border border-edge bg-base/50 p-2">
                  <div className="text-slate-500">WEAPON</div>{selected.weapon_used || "—"}
                </div>
              </div>
              <div>
                <div className="panel-title mb-1.5">MO Tags</div>
                <div className="flex flex-wrap gap-1.5">
                  {selected.mo_tags.split(",").filter(Boolean).map((t) => (
                    <span key={t} className="rounded-full border border-cyan/30 bg-cyan/10 px-2 py-0.5 font-mono text-[10px] text-cyan">{t}</span>
                  ))}
                </div>
              </div>
              <p className="text-[10px] text-slate-600">
                Similar-case linkage aur AI summary integration ke baad live backend se aayenge.
              </p>
            </div>
          ) : (
            <p className="text-[12px] text-slate-500">Kisi case par click karo — detail yahan khulegi.</p>
          )}
        </Panel>
      </div>
    </div>
  );
}
