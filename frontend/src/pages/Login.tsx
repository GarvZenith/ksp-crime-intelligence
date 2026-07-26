import { Lock, ShieldAlert, User as UserIcon } from "lucide-react";
import { useState } from "react";

import { useAuth } from "../auth/AuthContext";

const DEMO_ACCOUNTS = [
  { u: "scrb.admin", role: "SCRB Admin", scope: "State-wide access" },
  { u: "blr.sp", role: "District SP", scope: "Bengaluru City only" },
  { u: "blr.sho", role: "SHO", scope: "Single police station" },
];

export default function Login() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(username.trim(), password);
    } catch (err: any) {
      setError(err?.message || "Sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex h-screen items-center justify-center p-6">
      <div className="w-full max-w-4xl overflow-hidden rounded-2xl border border-edge bg-panel/70 backdrop-blur-md md:flex">
        {/* ---- brand side ---- */}
        <div className="relative hidden flex-1 border-r border-edge p-8 md:block">
          <div className="scanline" />
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-cyan/40 bg-cyan/10 shadow-glow">
              <ShieldAlert className="h-6 w-6 text-cyan" />
            </div>
            <div>
              <div className="text-lg font-bold tracking-wide text-slate-100">
                KSP <span className="text-cyan text-glow">INTEL</span>
              </div>
              <div className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
                Crime Intelligence Platform
              </div>
            </div>
          </div>

          <p className="mt-8 text-[13px] leading-relaxed text-slate-400">
            State Crime Records Bureau · Karnataka State Police
          </p>
          <p className="mt-2 text-[12px] leading-relaxed text-slate-500">
            Authorised personnel only. All access to criminal records is logged
            and auditable under departmental policy.
          </p>

          <div className="mt-8">
            <div className="panel-title mb-2">Demo accounts</div>
            <div className="space-y-1.5">
              {DEMO_ACCOUNTS.map((a) => (
                <button
                  key={a.u}
                  type="button"
                  onClick={() => { setUsername(a.u); setPassword("ksp@2026"); }}
                  className="w-full rounded-lg border border-edge bg-base/50 px-3 py-2 text-left transition-colors hover:border-cyan/40"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[12px] text-cyan">{a.u}</span>
                    <span className="text-[10px] text-slate-500">{a.role}</span>
                  </div>
                  <div className="text-[10px] text-slate-600">{a.scope}</div>
                </button>
              ))}
            </div>
            <p className="mt-2 text-[10px] text-slate-600">
              Click to fill · password <span className="font-mono">ksp@2026</span>
            </p>
          </div>
        </div>

        {/* ---- form side ---- */}
        <div className="flex-1 p-8">
          <h1 className="text-lg font-bold text-slate-100">Officer Sign-In</h1>
          <p className="mt-1 text-[12px] text-slate-500">
            Enter your departmental credentials to continue.
          </p>

          <form onSubmit={submit} className="mt-6 space-y-4">
            <label className="block">
              <span className="panel-title">Username</span>
              <div className="mt-1.5 flex items-center gap-2 rounded-lg border border-edge bg-base px-3 py-2 focus-within:border-cyan/50">
                <UserIcon className="h-4 w-4 shrink-0 text-slate-600" />
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  autoComplete="username"
                  placeholder="e.g. scrb.admin"
                  className="w-full bg-transparent font-mono text-[13px] text-slate-100 placeholder-slate-700 outline-none"
                />
              </div>
            </label>

            <label className="block">
              <span className="panel-title">Password</span>
              <div className="mt-1.5 flex items-center gap-2 rounded-lg border border-edge bg-base px-3 py-2 focus-within:border-cyan/50">
                <Lock className="h-4 w-4 shrink-0 text-slate-600" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  placeholder="••••••••"
                  className="w-full bg-transparent font-mono text-[13px] text-slate-100 placeholder-slate-700 outline-none"
                />
              </div>
            </label>

            {error && (
              <div className="rounded-lg border border-danger/40 bg-danger/10 px-3 py-2 text-[12px] text-danger">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={busy || !username || !password}
              className="w-full rounded-lg border border-cyan/40 bg-cyan/10 py-2.5 text-[13px] font-bold text-cyan transition-shadow hover:shadow-glow disabled:opacity-40"
            >
              {busy ? "AUTHENTICATING…" : "SIGN IN"}
            </button>
          </form>

          <p className="mt-6 border-t border-edge pt-4 text-[10px] leading-relaxed text-slate-600">
            Sessions expire after 8 hours. Tokens are stored per-browser-tab and
            cleared when the tab is closed — shared terminals ke liye.
          </p>
        </div>
      </div>
    </div>
  );
}
