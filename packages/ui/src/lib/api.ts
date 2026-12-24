import type { Incident, Live, LogEntry, Order, OrderRequest, Rehearsal, Role, Route, SimEvent } from "@oroneta/contract";
import { t } from "../i18n";

export interface User { email: string; name: string; role: Role }
export interface Session { token: string; user: User }
export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

let token = "";
let onExpired = () => {};
export const setToken = (t: string) => void (token = t);
export const setOnExpired = (f: () => void) => void (onExpired = f);

/** How the panel reaches the engine: a server (Mirador) or a worker of the same page (Oroneta Live). The paths and answers are the same. */
export interface Transport { call<T>(method: string, path: string, body?: unknown): Promise<T>; live(h: LiveHandlers): () => void }
let transport: Transport = { call: http, live: socket };
export const setTransport = (t: Transport) => void (transport = t);
const call = <T,>(method: string, path: string, body?: unknown) => transport.call<T>(method, path, body);
export const connectLive = (h: LiveHandlers) => transport.live(h);

async function http<T>(method: string, path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: { ...(token && { Authorization: `Bearer ${token}` }), ...(body !== undefined && { "Content-Type": "application/json" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(12_000),
    });
  } catch {
    throw new ApiError(t.errors.unreachable, 0);
  }
  const text = await res.text();
  let data: unknown;
  try { data = text ? JSON.parse(text) : undefined; } catch { data = undefined; }
  if (!res.ok) {
    if (res.status === 401 && token) onExpired();
    const said = (data as { error?: unknown } | undefined)?.error;
    throw new ApiError(typeof said === "string" ? said : t.errors.failed, res.status);
  }
  return data as T;
}

export const api = {
  signIn: (email: string, password: string) => call<Session>("POST", "/session", { email, password }),
  rehearse: (o: OrderRequest) => call<Rehearsal>("POST", "/rehearse", o),
  order: (o: OrderRequest) => call<Order>("POST", "/orders", o),
  addRoute: (r: Omit<Route, "id">) => call<Route>("POST", "/routes", r),
  removeRoute: (id: string) => call<void>("DELETE", `/routes/${encodeURIComponent(id)}`),
  decide: (id: string, state: "confirmed" | "dismissed", note?: string) => call<Incident>("POST", `/incidents/${encodeURIComponent(id)}/decision`, { state, ...(note && { note }) }),
  verify: (id: string) => call<Incident>("POST", `/incidents/${encodeURIComponent(id)}/verify`, {}),
  log: (after: number, limit: number) => call<LogEntry[]>("GET", `/log?after=${after}&limit=${limit}`),
  verifyLog: () => call<{ ok: boolean; entries: number; brokenAt?: number }>("GET", "/log/verify"),
  check: () => call<unknown>("GET", "/snapshot"),
  sim: (event: SimEvent) => call<void>("POST", "/sim", { event }),
};

export interface LiveHandlers { message(m: Live): void; up(): void; down(): void; refused(): void }
const SILENCE_MS = 6000;
/** Keeps one live connection. Retries with growing waits, and treats a silent socket as a broken one. */
function socket(h: LiveHandlers): () => void {
  let ws: WebSocket | null = null, tries = 0, closed = false, opened = false;
  let retry = 0, watch = 0;
  const open = () => {
    opened = false;
    const sock = (ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/live?token=${encodeURIComponent(token)}`));
    // A dead link can take minutes to report its own close, so silence ends the connection here.
    const lost = (code = 0) => {
      clearTimeout(watch);
      if (closed || sock !== ws) return;
      ws = null;
      sock.close();
      h.down();
      if (code === 4401 || code === 1008) return h.refused();
      // A refused handshake looks like any other failure to the browser. A plain request tells an ended session from a server that is down.
      if (!opened) api.check().catch(() => {});
      retry = window.setTimeout(open, Math.min(8000, 500 * 2 ** tries++));
    };
    const alive = () => { clearTimeout(watch); watch = window.setTimeout(lost, SILENCE_MS); };
    alive();
    sock.onmessage = (e) => {
      if (closed || sock !== ws) return;
      alive();
      let m: Live;
      try { m = JSON.parse(String(e.data)) as Live; } catch { return; }
      if (!opened) { opened = true; tries = 0; h.up(); }
      h.message(m);
    };
    sock.onclose = (e) => lost(e.code);
  };
  open();
  return () => { closed = true; clearTimeout(retry); clearTimeout(watch); ws?.close(); };
}
