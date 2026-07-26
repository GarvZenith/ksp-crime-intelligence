import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { apiLogin, apiMe, getToken, setToken, setUnauthorizedHandler } from "../api/client";
import { isMockMode } from "../api";

export interface AuthUser {
  username: string;
  full_name: string;
  role: "SCRB_ADMIN" | "DISTRICT_SP" | "SHO";
  district_id: number | null;
  station_id: number | null;
  scope?: string;
}

interface AuthState {
  user: AuthUser | null;
  loading: boolean;
  login: (u: string, p: string) => Promise<void>;
  logout: () => void;
}

/** Standalone (mock) mode ka demo user — backend ke bina bhi UI chalta rahe. */
const MOCK_USER: AuthUser = {
  username: "scrb.admin", full_name: "Dr. Anitha Rao", role: "SCRB_ADMIN",
  district_id: null, station_id: null, scope: "State-wide (Karnataka)",
};

const Ctx = createContext<AuthState>({
  user: null, loading: true, login: async () => {}, logout: () => {},
});

export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Backend 401 de to session turant clear ho jaye
    setUnauthorizedHandler(() => { setToken(null); setUser(null); });

    if (isMockMode) {           // standalone demo — login bypass
      setUser(MOCK_USER);
      setLoading(false);
      return;
    }
    if (!getToken()) { setLoading(false); return; }

    // Page refresh ke baad session restore
    apiMe()
      .then((u) => setUser(u as AuthUser))
      .catch(() => { setToken(null); setUser(null); })
      .finally(() => setLoading(false));

    return () => setUnauthorizedHandler(null);
  }, []);

  const value = useMemo<AuthState>(() => ({
    user,
    loading,
    login: async (username: string, password: string) => {
      const res = await apiLogin(username, password);
      setToken(res.access_token);
      setUser(res.user as AuthUser);
    },
    logout: () => { setToken(null); setUser(null); },
  }), [user, loading]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
