/** Shared UI primitives — Panel, StatCard, Badge, PageHeader, CountUp. */
import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";

export function PageHeader({ title, sub, right }: { title: string; sub?: string; right?: ReactNode }) {
  return (
    <div className="mb-5 flex items-end justify-between">
      <div>
        <h1 className="text-xl font-bold tracking-wide text-slate-100">{title}</h1>
        {sub && <p className="mt-0.5 text-[12px] text-slate-500">{sub}</p>}
      </div>
      {right}
    </div>
  );
}

export function Panel({ title, children, className = "", right }: {
  title?: string; children: ReactNode; className?: string; right?: ReactNode;
}) {
  return (
    <section className={`panel p-4 ${className}`}>
      {(title || right) && (
        <div className="mb-3 flex items-center justify-between">
          {title && <h2 className="panel-title">{title}</h2>}
          {right}
        </div>
      )}
      {children}
    </section>
  );
}

const SEV_STYLES: Record<string, string> = {
  HIGH: "border-danger/40 bg-danger/10 text-danger",
  MEDIUM: "border-warn/40 bg-warn/10 text-warn",
  LOW: "border-ok/40 bg-ok/10 text-ok",
};

export function Badge({ level, children }: { level?: string; children: ReactNode }) {
  const cls = SEV_STYLES[level ?? ""] ?? "border-cyan/40 bg-cyan/10 text-cyan";
  return (
    <span className={`inline-flex items-center rounded-md border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${cls}`}>
      {children}
    </span>
  );
}

export function CountUp({ value, decimals = 0, duration = 900 }: {
  value: number; decimals?: number; duration?: number;
}) {
  const [display, setDisplay] = useState(0);
  const start = useRef<number | null>(null);
  useEffect(() => {
    let raf: number;
    const step = (t: number) => {
      if (start.current === null) start.current = t;
      const p = Math.min(1, (t - start.current) / duration);
      setDisplay(value * (1 - Math.pow(1 - p, 3)));
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value, duration]);
  return <>{display.toLocaleString("en-IN", { maximumFractionDigits: decimals, minimumFractionDigits: decimals })}</>;
}

export function StatCard({ label, value, decimals = 0, delta, icon, accent = false, to, hint }: {
  label: string; value: number; decimals?: number; delta?: number;
  icon?: ReactNode; accent?: boolean;
  /** Route to open on click — card becomes interactive when provided. */
  to?: string;
  /** Small caption shown on hover explaining where the card leads. */
  hint?: string;
}) {
  const navigate = useNavigate();
  const clickable = Boolean(to);

  return (
    <div
      onClick={() => to && navigate(to)}
      role={clickable ? "button" : undefined}
      tabIndex={clickable ? 0 : undefined}
      onKeyDown={(e) => { if (clickable && (e.key === "Enter" || e.key === " ")) navigate(to!); }}
      className={`panel group relative p-4 transition-all duration-300 ease-out
        ${accent ? "border-cyan/30" : ""}
        ${clickable
          ? "cursor-pointer hover:z-20 hover:-translate-y-2 hover:scale-[1.06] hover:border-cyan/50 hover:shadow-[0_12px_40px_-6px_rgba(34,211,238,0.35)] active:scale-[1.02]"
          : "hover:shadow-glow"}`}
    >
      <div className="flex items-center justify-between">
        <span className="panel-title">{label}</span>
        <span className="transition-colors group-hover:text-cyan">{icon}</span>
      </div>
      <div className={`mt-2 font-mono text-2xl font-bold transition-colors ${accent ? "text-cyan text-glow" : "text-slate-100 group-hover:text-cyan"}`}>
        <CountUp value={value} decimals={decimals} />
      </div>
      {delta !== undefined && (
        <div className={`mt-1 font-mono text-[11px] ${delta >= 0 ? "text-danger" : "text-ok"}`}>
          {delta >= 0 ? "▲" : "▼"} {Math.abs(delta)}% vs prev 30d
        </div>
      )}
      {clickable && (
        <div className="pointer-events-none mt-1 flex items-center gap-1 text-[10px] text-slate-600 opacity-0 transition-opacity duration-300 group-hover:text-cyan group-hover:opacity-100">
          {hint ?? "View details"} <span aria-hidden>→</span>
        </div>
      )}
    </div>
  );
}

export const CHART_COLORS = ["#22d3ee", "#3b82f6", "#f43f5e", "#f59e0b", "#34d399", "#a78bfa", "#f472b6", "#94a3b8"];

export const chartTooltipStyle = {
  contentStyle: {
    background: "#0c1322", border: "1px solid #22d3ee55", borderRadius: 8,
    fontSize: 12, fontFamily: "JetBrains Mono, monospace",
    boxShadow: "0 8px 28px rgba(0,0,0,0.6)", padding: "8px 10px",
  },
  // itemStyle zaroori hai — bina iske Recharts series-colour use karta hai,
  // jo dark background par kabhi-kabhi invisible ho jata hai.
  itemStyle: { color: "#e2e8f0" },
  labelStyle: { color: "#22d3ee", fontWeight: 600, marginBottom: 2 },
};

/** Ticking counter for periodic refresh — pages ise useEffect deps mein daalte hain. */
export function useRefreshTick(intervalMs = 45_000): number {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setTick((t) => t + 1), intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);
  return tick;
}
