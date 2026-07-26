import { ChevronDown, FileDown, FileText } from "lucide-react";
import { useEffect, useState } from "react";

import { generateReport, getDistricts, isMockMode } from "../api";
import type { District } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

/** PDF ke har section ka description + sample output (preview ke liye). */
const SECTIONS = [
  {
    title: "Key Indicators",
    desc: "30-day KPIs, delta vs history, severity profile",
    sample: `Total Cases            5,000
Open Cases             2,203
Cases Last 30 Days       384   (▲ 6.4% vs prev 30d)
Avg Severity (30d)      2.93
Districts / Stations   20 / 83`,
  },
  {
    title: "AI Strategic Brief",
    desc: "Spikes, emerging trends, risk ranking — LLM-narrated from computed facts",
    sample: `ALERT: Cybercrime in Hassan is at 6 incidents in 30 days vs a
historical average of 0.5 (13.1x normal, z=8.6). Recommend
targeted deployment.

EMERGING: Cybercrime is the fastest-growing category
(36.7% per month over 6 months).`,
  },
  {
    title: "Active Crime Spikes",
    desc: "District × crime-type z-score table",
    sample: `District          Crime Type   30d   Hist Avg   z-score
Hassan            Cybercrime     6        0.5      8.6
Belagavi          Cybercrime    16        2.6      6.8
Bengaluru City    Cybercrime    58       18.4      5.9`,
  },
  {
    title: "District Risk Ranking",
    desc: "0–100 scores + 30-day forecast",
    sample: `District          Risk   Level    Forecast (30d)
Bengaluru City    79.4   HIGH        90
Shivamogga        54.2   MEDIUM      21
Raichur           46.9   MEDIUM      17`,
  },
  {
    title: "Top Hotspots",
    desc: "DBSCAN clusters with peak time windows",
    sample: `#   Incidents   Peak Window   Dominant Types        Avg Sev
1        1,174   night         Theft, Burglary           2.4
2          486   night         Burglary, Chain Snatch    2.6
3          268   night         Robbery, Assault          3.1`,
  },
  {
    title: "Linked Cases & Persons",
    desc: "(Case reports) similarity matches + MO analysis",
    sample: `Accused: Mallikarjun Naik (Silk Board Gang) — 38 linked cases

Similar cases (TF-IDF):
  1022/2026/BEN   score 1.00   road-rage, blunt-weapon
  2965/2026/BEN   score 0.94   road-rage, dispute`,
  },
];

/** Standalone-mode report: build a styled HTML doc and open the print dialog. */
function openPrintableReport(type: "district" | "case", districtId: number, districts: District[]) {
  const dName = districtId ? (districts.find((d) => d.id === districtId)?.name ?? "District") : "Karnataka (State-wide)";
  const today = new Date().toLocaleString("en-IN");
  const rows = (arr: (string | number)[][]) =>
    arr.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");

  const body = type === "case"
    ? `<h2>Case Details</h2>
       <table><tr><th>Field</th><th>Value</th></tr>
       ${rows([["FIR", "0007/2026/BEN"], ["Crime Type", "Cybercrime"], ["Severity", "3 / 5"],
               ["Status", "Under Investigation"], ["MO Tags", "upi-fraud, phishing"]])}</table>
       <h2>AI-Assisted Analysis</h2>
       <p>Pattern link: similar cases detected sharing MO elements (upi-fraud, phishing).
       Recommended: review linked FIRs for common suspects and coordinate with concerned stations.</p>`
    : `<h2>Key Indicators (last 30 days)</h2>
       <table><tr><th>Metric</th><th>Value</th></tr>
       ${rows([["Total Cases", "5,000"], ["Open Cases", "2,203"], ["Last 30 Days", "384 (▲ 6.4%)"],
               ["Avg Severity", "2.93 / 5"]])}</table>
       <h2>Active Crime Spikes</h2>
       <table><tr><th>District</th><th>Crime</th><th>30d</th><th>Hist Avg</th><th>z</th></tr>
       ${rows([["Hassan", "Cybercrime", 6, 0.5, 8.6], ["Belagavi", "Cybercrime", 16, 2.6, 6.8],
               ["Bengaluru City", "Cybercrime", 58, 18.4, 5.9]])}</table>
       <h2>District Risk Ranking</h2>
       <table><tr><th>District</th><th>Risk</th><th>Level</th><th>Forecast 30d</th></tr>
       ${rows([["Bengaluru City", 79.4, "HIGH", 90], ["Shivamogga", 54.2, "MEDIUM", 21],
               ["Raichur", 46.9, "MEDIUM", 17]])}</table>`;

  const html = `<!doctype html><html><head><meta charset="utf-8"><title>KSP Intelligence Report</title>
  <style>
    body{font-family:Arial,Helvetica,sans-serif;color:#111;margin:40px;font-size:13px}
    .hdr{border-bottom:2px solid #b91c1c;padding-bottom:8px;margin-bottom:16px}
    .hdr .org{font-size:10px;letter-spacing:2px;color:#666}
    h1{font-size:18px;color:#122341;margin:2px 0}
    h2{font-size:13px;color:#122341;margin:18px 0 6px;border-left:3px solid #22d3ee;padding-left:6px}
    table{border-collapse:collapse;width:100%;margin:4px 0}
    th{background:#122341;color:#fff;text-align:left;padding:5px 8px;font-size:11px}
    td{border:1px solid #ddd;padding:5px 8px;font-size:11px}
    .meta{font-size:10px;color:#666;margin-top:2px}
    @media print{.noprint{display:none}}
  </style></head><body>
  <div class="hdr">
    <div class="org">KARNATAKA STATE POLICE</div>
    <h1>${type === "case" ? "Investigation Report" : "Crime Intelligence Brief"} — ${dName}</h1>
    <div class="meta">State Crime Records Bureau · Generated ${today} · CONFIDENTIAL — For official use only</div>
  </div>
  ${body}
  <p class="meta" style="margin-top:24px">Auto-generated by the KSP Crime Intelligence Platform.</p>
  <button class="noprint" onclick="window.print()" style="margin-top:20px;padding:8px 16px">Print / Save as PDF</button>
  </body></html>`;

  const w = window.open("", "_blank");
  if (w) {
    w.document.write(html);
    w.document.close();
    setTimeout(() => w.print(), 400);
  }
}

export default function Reports() {
  const [districts, setDistricts] = useState<District[]>([]);
  const [type, setType] = useState<"district" | "case">("district");
  const [districtId, setDistrictId] = useState(0);
  const [caseId, setCaseId] = useState("101");
  const [status, setStatus] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);

  useEffect(() => { getDistricts().then(setDistricts); }, []);

  const generate = async () => {
    if (isMockMode) {
      // Standalone mode: browser se hi print-ready report banate hain (naya
      // window + print dialog → "Save as PDF"). Live mode mein backend ReportLab
      // se asli PDF aata hai; deployed demo bhi tab bhi report de sakta hai.
      openPrintableReport(type, districtId, districts);
      setStatus("Report kholi gayi — print dialog mein 'Save as PDF' choose karo.");
      return;
    }
    setStatus("Generating…");
    const blob = await generateReport(
      type === "case"
        ? { type, case_id: Number(caseId) }
        : { type, district_id: districtId || null },
    );
    if (!blob) {
      setStatus("Backend unreachable — report generate nahi hui.");
      return;
    }
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = type === "case" ? `investigation_report_${caseId}.pdf` : "intelligence_brief.pdf";
    a.click();
    URL.revokeObjectURL(url);
    setStatus("PDF downloaded.");
  };

  return (
    <div>
      <PageHeader
        title="Automated Reports"
        sub="AI-assisted investigation reports · SCRB intelligence briefs · PDF export"
        right={<Badge>REPORT ENGINE</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel title="Generate Report">
          <div className="space-y-4">
            <div className="flex gap-2">
              {(["district", "case"] as const).map((t) => (
                <button key={t} onClick={() => setType(t)}
                  className={`flex-1 rounded-lg border px-4 py-3 text-[12px] font-semibold transition-all ${
                    type === t ? "border-cyan/40 bg-cyan/10 text-cyan shadow-glow" : "border-edge text-slate-500"
                  }`}>
                  {t === "district" ? "Intelligence Brief (District/State)" : "Investigation Report (Case)"}
                </button>
              ))}
            </div>

            {type === "district" ? (
              <select value={districtId} onChange={(e) => setDistrictId(Number(e.target.value))}
                className="w-full rounded-lg border border-edge bg-base px-3 py-2 text-[12px] text-slate-300 outline-none focus:border-cyan/50">
                <option value={0}>Karnataka — State-wide</option>
                {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            ) : (
              <input value={caseId} onChange={(e) => setCaseId(e.target.value)}
                placeholder="Case ID (e.g. 101)"
                className="w-full rounded-lg border border-edge bg-base px-3 py-2 font-mono text-[12px] text-slate-300 outline-none focus:border-cyan/50" />
            )}

            <button onClick={generate}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-cyan/40 bg-cyan/10 py-2.5 text-[13px] font-bold text-cyan transition-shadow hover:shadow-glow">
              <FileDown className="h-4 w-4" /> GENERATE PDF
            </button>

            {status && (
              <p className="rounded-lg border border-edge bg-base/50 p-3 text-[11px] leading-relaxed text-slate-400">
                {status}
              </p>
            )}
          </div>
        </Panel>

        <Panel title="Report Contents Preview" right={
          <span className="text-[10px] text-slate-600">click a section to preview</span>
        }>
          <div className="space-y-2">
            {SECTIONS.map((s) => {
              const open = expanded === s.title;
              return (
                <div key={s.title}
                  className={`rounded-lg border transition-colors ${
                    open ? "border-cyan/40 bg-cyan/[0.04]" : "border-edge/60 bg-base/40 hover:border-cyan/30"}`}>
                  <button
                    onClick={() => setExpanded(open ? null : s.title)}
                    className="flex w-full items-start gap-3 p-2.5 text-left"
                  >
                    <FileText className={`mt-0.5 h-4 w-4 shrink-0 ${open ? "text-cyan" : "text-slate-500"}`} />
                    <div className="min-w-0 flex-1">
                      <div className="text-[12px] font-semibold text-slate-200">{s.title}</div>
                      <div className="text-[11px] text-slate-500">{s.desc}</div>
                    </div>
                    <ChevronDown className={`mt-0.5 h-4 w-4 shrink-0 text-slate-600 transition-transform ${open ? "rotate-180 text-cyan" : ""}`} />
                  </button>

                  {open && (
                    <div className="border-t border-edge/60 px-2.5 py-2">
                      <div className="mb-1 text-[9px] uppercase tracking-widest text-slate-600">
                        Sample output in the PDF
                      </div>
                      <pre className="overflow-x-auto whitespace-pre-wrap rounded-md bg-base/70 p-2 font-mono text-[10px] leading-relaxed text-slate-300">
{s.sample}
                      </pre>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </Panel>
      </div>
    </div>
  );
}
