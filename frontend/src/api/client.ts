/**
 * ═══════════════════════ THE THIN THREAD ═══════════════════════
 * Backend se connection ka EKMATRA point. Poore frontend mein fetch/URL
 * sirf is file mein hai.
 *
 *   Integration ON : frontend/.env  ->  VITE_USE_MOCK=false
 *   Integration OFF: flag hatao / true karo — frontend 100% standalone.
 *
 * Real API error de to bhi mock par silent fallback hota hai,
 * isliye demo kabhi tootta nahi. Is file ko delete karne par sirf
 * api/index.ts ki ek import line badalni hoti hai — aur kuch nahi.
 * ═══════════════════════════════════════════════════════════════
 */

export const USE_MOCK: boolean =
  (import.meta as any).env?.VITE_USE_MOCK !== "false"; // default: mock ON

const BASE = ((import.meta as any).env?.VITE_API_BASE as string) ??
  "http://localhost:8000/api/v1";

// ---------------------------------------------------------------------------
// Session token — in-memory + sessionStorage (tab band hone par clear).
// localStorage deliberately NOT used: police terminals shared hote hain, token
// browser band hone ke baad zinda nahi rehna chahiye.
// ---------------------------------------------------------------------------
let _token: string | null =
  typeof sessionStorage !== "undefined" ? sessionStorage.getItem("ksp_token") : null;

export function setToken(token: string | null): void {
  _token = token;
  if (typeof sessionStorage === "undefined") return;
  if (token) sessionStorage.setItem("ksp_token", token);
  else sessionStorage.removeItem("ksp_token");
}

export const getToken = (): string | null => _token;

/** 401 par app ko logout karne ke liye hook (AuthProvider set karta hai). */
let _onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: (() => void) | null) => { _onUnauthorized = fn; };

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  return _token ? { ...extra, Authorization: `Bearer ${_token}` } : extra;
}

export async function apiGet<T>(path: string, mockFallback: T): Promise<T> {
  if (USE_MOCK) return Promise.resolve(mockFallback);
  try {
    const res = await fetch(`${BASE}${path}`, { headers: authHeaders() });
    if (res.status === 401) { _onUnauthorized?.(); throw new Error("401"); }
    if (!res.ok) throw new Error(`${res.status}`);
    return (await res.json()) as T;
  } catch {
    return mockFallback; // dhaaga toote to bhi UI zinda rahe
  }
}

/** Login — token nahi bhejta, response se token milta hai. */
export async function apiLogin(username: string, password: string): Promise<{
  access_token: string; user: any;
}> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.message || "Login failed");
  }
  return res.json();
}

export async function apiMe(): Promise<any> {
  const res = await fetch(`${BASE}/auth/me`, { headers: authHeaders() });
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json();
}

/** PDF/blob download — mock mode mein null (UI message dikhata hai). */
export async function apiPostBlob(path: string, body: unknown): Promise<Blob | null> {
  if (USE_MOCK) return null;
  try {
    const res = await fetch(`${BASE}${path}`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (res.status === 401) { _onUnauthorized?.(); return null; }
    if (!res.ok) throw new Error(`${res.status}`);
    return await res.blob();
  } catch {
    return null;
  }
}

export async function apiPost<T>(path: string, body: unknown, mockFallback: T): Promise<T> {
  if (USE_MOCK) return Promise.resolve(mockFallback);
  try {
    const res = await fetch(`${BASE}${path}`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (res.status === 401) { _onUnauthorized?.(); throw new Error("401"); }
    if (!res.ok) throw new Error(`${res.status}`);
    return (await res.json()) as T;
  } catch {
    return mockFallback;
  }
}
