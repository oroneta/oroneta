import type { StepCheck, StepMove, StepRequest, Incident, Live, LogEntry, Order, OrderRequest, OneTime, Person, Rehearsal, Role, Route, SessionInfo, SignedIn, SimEvent } from "@oroneta/contract";
import { t } from "../i18n";

export interface User { email: string; name: string; role: Role }
/** The page Live has no accounts, so only the first two are always there. */
export type Session = Pick<SignedIn, "token" | "user"> & Partial<SignedIn>;
export class ApiError extends Error {
  /** fits: for a step that does not fit, the largest one that does, in metres. */
  constructor(message: string, readonly status: number, readonly fits?: StepRequest["size"], /** From outside: the code of the second factor is needed too. */ readonly code?: boolean) { super(message); }
}

let token = "";
let onExpired = () => {}, onOneTime = () => {};
export const setToken = (t: string) => void (token = t);
export const setOnExpired = (f: () => void) => void (onExpired = f);
/** The server wants an own password before anything else. */
export const setOnOneTime = (f: () => void) => void (onOneTime = f);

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
    const said = data as { error?: unknown; fits?: StepRequest["size"]; code?: boolean; changePassword?: boolean } | undefined;
    if (res.status === 403 && said?.changePassword) onOneTime();
    throw new ApiError(typeof said?.error === "string" ? said.error : t.errors.failed, res.status, said?.fits, said?.code);
  }
  return data as T;
}

export const api = {
  health: () => call<{ ok: boolean; remote: boolean }>("GET", "/health"),
  signIn: (email: string, password: string, code?: string) => call<SignedIn>("POST", "/session", { email, password, ...(code && { code }) }),
  session: () => call<SessionInfo>("GET", "/session"),
  signOut: () => call<void>("DELETE", "/session"),
  /** The same session, from now: only with the password, and the code if this person has a second factor. */
  renew: (password: string, code?: string) => call<{ expires: number; leftMs: number }>("POST", "/session/renew", { password, ...(code && { code }) }),
  active: () => call<void>("POST", "/session/active", {}),
  password: (old: string, password: string) => call<void>("POST", "/session/password", { old, password }),
  ticket: () => call<{ ticket: string }>("POST", "/live-ticket", {}),
  enrol: (password: string) => call<{ secret: string; uri: string }>("POST", "/totp", { password }),
  confirmCode: (code: string) => call<{ recovery: string[] }>("POST", "/totp/confirm", { code }),
  people: () => call<Person[]>("GET", "/users"),
  addPerson: (p: { email: string; name: string; role: Role; password: string }) => call<OneTime>("POST", "/users", p),
  setRole: (email: string, role: Role, password: string) => call<unknown>("POST", `/users/${encodeURIComponent(email)}/role`, { role, password }),
  resetPassword: (email: string, password: string) => call<OneTime>("POST", `/users/${encodeURIComponent(email)}/password`, { password }),
  disable: (email: string) => call<unknown>("POST", `/users/${encodeURIComponent(email)}/disable`, {}),
  enable: (email: string, password: string) => call<unknown>("POST", `/users/${encodeURIComponent(email)}/enable`, { password }),
  resetCode: (email: string, password: string) => call<void>("DELETE", `/users/${encodeURIComponent(email)}/totp`, { password }),
  endSessions: (email: string) => call<void>("DELETE", `/users/${encodeURIComponent(email)}/sessions`),
  rehearse: (o: OrderRequest) => call<Rehearsal>("POST", "/rehearse", o),
  order: (o: OrderRequest) => call<Order>("POST", "/orders", o),
  steps: (drone: string, size: number) => call<Record<StepMove, StepCheck>>("GET", `/drones/${encodeURIComponent(drone)}/steps?size=${size}`),
  step: (drone: string, s: StepRequest) => call<Order>("POST", `/drones/${encodeURIComponent(drone)}/step`, s),
  /** The drone stops at once, and is yours to move by steps. */
  take: (drone: string) => call<Order>("POST", `/drones/${encodeURIComponent(drone)}/take`, {}),
  giveBack: (drone: string) => call<unknown>("POST", `/drones/${encodeURIComponent(drone)}/give-back`, {}),
  addRoute: (r: Omit<Route, "id">) => call<Route>("POST", "/routes", r),
  removeRoute: (id: string) => call<void>("DELETE", `/routes/${encodeURIComponent(id)}`),
  decide: (id: string, state: "confirmed" | "dismissed", note?: string) => call<Incident>("POST", `/incidents/${encodeURIComponent(id)}/decision`, { state, ...(note && { note }) }),
  close: (id: string, note: string) => call<Incident>("POST", `/incidents/${encodeURIComponent(id)}/close`, { note }),
  reopen: (id: string) => call<Incident>("POST", `/incidents/${encodeURIComponent(id)}/reopen`, {}),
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
  let ws: WebSocket | null = null, tries = 0, closed = false, opened = false, turn = 0;
  let retry = 0, watch = 0;
  // Each connection has its own ticket: the session itself never travels in an address.
  const open = () => {
    opened = false; ws = null;
    const mine = ++turn;
    // A dead link can take minutes to report its own close, so silence ends the connection here.
    const lost = (code = 0) => {
      clearTimeout(watch);
      if (closed || mine !== turn) return;
      turn++;
      ws?.close(); ws = null;
      h.down();
      if (code === 4401 || code === 1008) return h.refused();
      retry = window.setTimeout(open, Math.min(8000, 500 * 2 ** tries++));
    };
    api.ticket().then(({ ticket }) => {
      if (closed || mine !== turn) return;
      const sock = (ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/live?ticket=${encodeURIComponent(ticket)}`));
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
      sock.onclose = (e) => { if (sock === ws) lost(e.code); };
      // An ended session has already been told by the request itself; anything else is tried again.
    }, (e: ApiError) => { if (e.status !== 401 && e.status !== 403) lost(); });
  };
  open();
  return () => { closed = true; clearTimeout(retry); clearTimeout(watch); ws?.close(); };
}
