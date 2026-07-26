import {
  Activity, BellRing, BrainCircuit, FileText, LayoutDashboard, LogOut, Map,
  Network, ScanSearch, ShieldAlert, ShieldCheck, Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

import { getAlerts, isMockMode } from "../../api";
import { useAuth } from "../../auth/AuthContext";
import { useRefreshTick } from "../ui/core";

const NAV = [
  { to: "/", icon: LayoutDashboard, label: "Command Dashboard" },
  { to: "/map", icon: Map, label: "Geo Intelligence" },
  { to: "/network", icon: Network, label: "Network Analysis" },
  { to: "/cases", icon: FileText, label: "Case Explorer" },
  { to: "/offenders", icon: Users, label: "Offender Profiles" },
  { to: "/search", icon: ScanSearch, label: "AI Search" },
  { to: "/predictive", icon: BrainCircuit, label: "Predictive Intel" },
  { to: "/alerts", icon: BellRing, label: "Alert Center" },
  { to: "/reports", icon: Activity, label: "Reports" },
  { to: "/audit", icon: ShieldCheck, label: "Audit Trail", adminOnly: true },
];

const ROLE_LABEL: Record<string, string> = {
  SCRB_ADMIN: "SCRB Admin", DISTRICT_SP: "District SP", SHO: "Station SHO",
};

export default function Shell() {
  const { user, logout } = useAuth();
  const nav = NAV.filter((n) => !n.adminOnly || user?.role === "SCRB_ADMIN");

  // Live alert count — hardcoded nahi, backend se aata hai aur khud refresh hota hai
  const tick = useRefreshTick(45_000);
  const [alertCount, setAlertCount] = useState<number | null>(null);
  const [lastSync, setLastSync] = useState<Date>(new Date());

  useEffect(() => {
    getAlerts()
      .then((a) => { setAlertCount(Array.isArray(a) ? a.length : 0); setLastSync(new Date()); })
      .catch(() => setAlertCount(null));
  }, [tick]);

  return (
    <div className="flex h-screen overflow-hidden">
      {/* ---------- sidebar ---------- */}
      <aside className="flex w-60 shrink-0 flex-col border-r border-edge bg-panel/60 backdrop-blur-md">
        <div className="flex items-center gap-3 px-5 py-5">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-cyan/40 bg-cyan/10 shadow-glow">
            <ShieldAlert className="h-5 w-5 text-cyan" />
          </div>
          <div>
            <div className="text-sm font-bold leading-tight tracking-wide text-slate-100">
              KSP <span className="text-cyan text-glow">INTEL</span>
            </div>
            <div className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
              Crime Intelligence
            </div>
          </div>
        </div>
        <div className="glow-line mx-4" />
        <nav className="mt-3 flex-1 space-y-0.5 overflow-y-auto px-3">
          {nav.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] font-medium transition-all ${
                  isActive
                    ? "border border-cyan/30 bg-cyan/10 text-cyan shadow-glow"
                    : "border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        {/* ---- signed-in officer ---- */}
        {user && (
          <div className="border-t border-edge p-3">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cyan/40 bg-cyan/10 font-mono text-[11px] font-bold text-cyan">
                {user.full_name.split(" ").map((w) => w[0]).join("").slice(0, 2)}
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[12px] font-semibold text-slate-200">
                  {user.full_name}
                </div>
                <div className="truncate font-mono text-[10px] text-cyan">
                  {ROLE_LABEL[user.role] ?? user.role}
                </div>
              </div>
              <button
                onClick={logout}
                title="Sign out"
                className="rounded-md border border-edge p-1.5 text-slate-500 transition-colors hover:border-danger/40 hover:text-danger"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="mt-2 rounded-md border border-edge bg-base/50 px-2 py-1 text-[9px] uppercase tracking-wider text-slate-500">
              Scope: {user.scope ?? (user.role === "SCRB_ADMIN" ? "State-wide" :
                user.role === "DISTRICT_SP" ? `District #${user.district_id}` :
                `Station #${user.station_id}`)}
            </div>
          </div>
        )}

        <div className="border-t border-edge p-4 text-[10px] leading-relaxed text-slate-600">
          <div className="flex items-center gap-2">
            <span className={`h-1.5 w-1.5 rounded-full ${isMockMode ? "bg-warn" : "bg-ok"}`} />
            {isMockMode ? "STANDALONE MODE (mock data)" : "LIVE — backend connected"}
          </div>
          <div className="mt-1">SCRB · Strategic Intelligence Hub</div>
        </div>
      </aside>

      {/* ---------- main ---------- */}
      <div className="relative flex min-w-0 flex-1 flex-col">
        <header className="relative flex h-14 shrink-0 items-center justify-between overflow-hidden border-b border-edge bg-panel/40 px-6 backdrop-blur-md">
          <div className="scanline" />
          <div className="text-[11px] font-medium uppercase tracking-[0.25em] text-slate-500">
            Karnataka State Police · State Crime Records Bureau
          </div>
          <div className="flex items-center gap-4 font-mono text-[11px] text-slate-500">
            <NavLink to="/alerts" className="flex items-center gap-1.5 transition-opacity hover:opacity-80">
              {alertCount ? <span className="pulse-dot" /> : <span className="h-2 w-2 rounded-full bg-ok" />}
              <span className={alertCount ? "text-danger" : "text-ok"}>
                {alertCount === null ? "ALERTS —" : `${alertCount} ACTIVE ALERT${alertCount === 1 ? "" : "S"}`}
              </span>
            </NavLink>
            <span title="Auto-refreshes every 45s">
              SYNCED {lastSync.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
            </span>
          </div>
        </header>
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
