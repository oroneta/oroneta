import type { Drone, Incident, LatLon, LogEntry, OrderOp, RadioHop, Snapshot, StepCheck, StepMove } from "@oroneta/contract";
import { useEffect, useState } from "react";
import { create } from "zustand";
import { api, connectLive, setOnExpired, setOnOneTime, setToken, type Session, type User } from "./lib/api";
import { t } from "./i18n";
import { hourMinute, setZone } from "./lib/format";
import { dist } from "./lib/geo";
import type { Pending } from "./decisions";
import { applyLive } from "./lib/state";
import { chirp } from "./lib/sound";
import { local, tabOnly } from "./lib/storage";

export type Screen = "dashboard" | "operations" | "incidents" | "fleet" | "routes" | "network" | "blackbox" | "simulator" | "people" | "discover";
export type Focus = { kind: "incident" | "sentinel" | "nest" | "vessel"; id: string } | null;
export interface Compose { op: OrderOp | null; pos?: LatLon; alt?: number; radius: number }
export type LayerName = "zones" | "patrol" | "heard" | "routes" | "vessels" | "links" | "radio" | "labels" | "photo";
export interface Toast { id: number; text: string; tone: "ok" | "bad" | "info"; incident?: string; /** It stays until somebody closes it, or until what it says is over. */ key?: string }
/** Two people decided different things at the same time. It stays on the incident until this person has read it. */
export interface Overruled { mine: "confirmed" | "dismissed"; theirs: "confirmed" | "dismissed"; by: string }

interface State {
  user: User | null;
  /** From outside, and after how many minutes without use it ends. */
  outside: { idleMin?: number } | null;
  /** The password was given by an administrator for one time: this person has to choose another. `old`: the one just typed. */
  oneTime: { old?: string } | null;
  /** By the clock of this computer: when the session is over. null: not known, or it has no end. */
  endsAt: number | null;
  /** To go on, the code of the phone is needed too. */
  needsCode: boolean;
  /** Why the last session ended. The sign-in shows it until somebody signs in. */
  ended: string | null;
  conn: "connecting" | "live" | "lost";
  lastAt: number;
  offset: number;
  snap: Snapshot | null;
  log: LogEntry[];
  drones: string[];
  focus: Focus;
  compose: Compose | null;
  sentOrder: string | null;
  /** The drone that this person moves by steps, and the step that is being considered. */
  stepping: { drone: string; show: (StepCheck & { move: StepMove; from: LatLon }) | null; /** The stop that took it over. */ taken?: string } | null;
  layers: Record<LayerName, boolean>;
  camera: { kind: "drone" | "sentinel"; id: string; /** Opens looking at this one, with its decision at hand. */ incident?: string } | null;
  recall: boolean;
  help: boolean;
  toasts: Toast[];
  /** Decisions that wait for their last chance to be undone, and why the last one of an incident did not go. See decisions.ts. */
  pending: Record<string, Pending>;
  unsent: Record<string, string>;
  overruled: Record<string, Overruled>;
  /** Incidents that this person has opened: their alarm no longer needs to stand on every screen. */
  opened: string[];
}

const LAYERS_KEY = "mirador.layers", SESSION_KEY = "mirador.session";
const defaults: State["layers"] = { zones: true, patrol: false, heard: false, routes: true, vessels: true, links: true, radio: false, labels: true, photo: true };
const readJson = <T,>(raw: string | null): T | null => { try { return raw ? (JSON.parse(raw) as T) : null; } catch { return null; } };

const initial: State = {
  user: null, outside: null, oneTime: null, endsAt: null, needsCode: false, ended: null, conn: "connecting", lastAt: 0, offset: 0, snap: null, log: [], drones: [], focus: null, compose: null, sentOrder: null, stepping: null,
  layers: { ...defaults, ...readJson<Partial<State["layers"]>>(local().getItem(LAYERS_KEY)) },
  camera: null, recall: false, help: false, toasts: [], pending: {}, unsent: {}, overruled: {}, opened: [],
};
export const useStore = create<State>(() => initial);
const { getState: get, setState: set } = useStore;

/** Radio hops go straight to the map; they are too frequent to pass through React. */
const hopListeners = new Set<(h: RadioHop[]) => void>();
export const onHops = (f: (h: RadioHop[]) => void) => { hopListeners.add(f); return () => void hopListeners.delete(f); };

let stopLive = () => {};
export function startSession(s: Session) {
  setToken(s.token);
  clearTimeout(over);
  set({ user: s.user, conn: "connecting", ended: null, endsAt: null, outside: s.remote ? { idleMin: s.idleMin } : null });
  stopLive();
  stopLive = connectLive({
    up: () => { set({ conn: "live" }); if (s.token) void askEnd(); },
    down: () => set({ conn: "lost" }),
    refused: () => signOut(whyEnded()),
    message: (m) => {
      const prev = get().snap;
      const at = { lastAt: Date.now(), ...("now" in m ? { offset: m.now - Date.now() } : m.t === "snapshot" ? { offset: m.data.now - Date.now() } : {}) };
      if (m.t === "snapshot") setZone(m.data.site.timeZone);
      if (m.t === "hops") { hopListeners.forEach((f) => f(m.data)); set(at); return; }
      if (m.t === "log") { set((x) => ({ ...at, log: [...x.log.filter((e) => e.seq !== m.data.seq), m.data].slice(-500) })); return; }
      if (m.t === "incident" && m.data.state === "new" && !prev?.incidents.some((i) => i.id === m.data.id)) {
        chirp();
        toast(m.data.summary.replace(m.data.noPicture ?? "", "").trim() || t.alert[m.data.class], "info", m.data.id);
      }
      if (m.t === "sentinels" || m.t === "snapshot") towers(prev, m.t === "sentinels" ? m.data : m.data.site.sentinels);
      if (m.t === "tick") for (const d of m.drones) {
        const was = prev?.drones.find((x) => x.id === d.id);
        if (d.manualEnded && was?.manual?.by === get().user?.email && !d.manual) { toast(t.steps.ended(d.name, d.manualEnded.why), "info"); if (get().stepping?.drone === d.id) set({ stepping: null }); }
      }
      set({ ...at, snap: applyLive(prev, m) });
    },
  });
}
/** A tower that stops answering is said at once and by its name, for longer than other notices. After that, its incident, the map and Network keep it. */
function towers(prev: Snapshot | null, now: Snapshot["site"]["sentinels"]) {
  for (const s of now) {
    const was = prev?.site.sentinels.find((x) => x.id === s.id), key = `tower:${s.id}`;
    // What was already down when the panel opened has no known hour: Network and its incident tell it.
    if (!s.online && was?.online) toast(t.toast.towerDown(s.name, hourMinute(serverNow())), "bad", undefined, key, 20_000);
    else if (s.online && was?.online === false) { drop(key); toast(t.toast.towerBack(s.name), "ok"); }
  }
}
let over: ReturnType<typeof setTimeout> | undefined;
/** Asks the server how long the session still lasts: another window may have made it longer. */
export async function askEnd() {
  const s = await api.session().catch(() => null);
  if (s && get().user?.email === s.user.email) ends(s.leftMs, s.secondFactor || s.remote);
}
function ends(leftMs: number, needsCode = get().needsCode) {
  const endsAt = Date.now() + leftMs;
  set({ endsAt, needsCode });
  clearTimeout(over);
  // The server ends it too. This one is for a panel that has lost it, so that nobody trusts a screen that is no longer watching.
  over = setTimeout(() => { if (get().endsAt === endsAt) signOut(whyEnded()); }, Math.min(leftMs + 1500, 2 ** 31 - 1));
}
/** The person proves who they are again, and the same session goes on from now. */
export async function staySignedIn(password: string, code?: string) { ends((await api.renew(password, code)).leftMs); }
/** After the end, or a little before it by the clock of this computer. */
function whyEnded(): string {
  const { endsAt, outside } = get(), w = t.session;
  return endsAt !== null && Date.now() > endsAt - 5000 ? w.overTime(hourMinute(serverNow())) : outside ? w.overIdle(outside.idleMin) : w.overOther;
}
const keepSession = (s: Session, keep: boolean) => { tabOnly().setItem(SESSION_KEY, JSON.stringify(s)); if (keep) local().setItem(SESSION_KEY, JSON.stringify(s)); };
export async function signIn(email: string, password: string, keep: boolean, code?: string) {
  const s = await api.signIn(email, password, code);
  keepSession(s, keep && !s.remote);
  if (s.changePassword) { setToken(s.token); set({ user: s.user, oneTime: { old: password }, outside: s.remote ? { idleMin: s.idleMin } : null }); return; }
  startSession(s);
  if (s.recoveryLeft !== undefined) toast(t.signin.recoveryLeft(s.recoveryLeft), "info");
}
/** The own password is there: now the panel opens. */
export function chosePassword() {
  const s = readJson<Session>(tabOnly().getItem(SESSION_KEY) ?? local().getItem(SESSION_KEY));
  set({ oneTime: null });
  if (s) startSession({ ...s, changePassword: undefined });
}
/** From outside a session ends when nobody uses it. A hand on the panel keeps it, told at most once a minute. */
let toldAt = 0;
function used() {
  const { outside, user } = get();
  if (!outside || !user || Date.now() - toldAt < 60_000) return;
  toldAt = Date.now();
  api.active().catch(() => {});
}
if (typeof addEventListener === "function") for (const e of ["pointerdown", "keydown", "wheel"]) addEventListener(e, used, { passive: true });
export function signOut(reason?: string) {
  // Ended here by the person: the server forgets the session too.
  if (!reason && get().user) api.signOut().catch(() => {});
  stopLive();
  stopLive = () => {};
  clearTimeout(over);
  setToken("");
  tabOnly().removeItem(SESSION_KEY);
  local().removeItem(SESSION_KEY);
  set({ ...initial, layers: get().layers, toasts: [], ended: reason ?? null });
  // Nobody may be looking: the screen that goes quiet says so once, aloud.
  if (reason) chirp();
}
setOnExpired(() => signOut(whyEnded()));
setOnOneTime(() => { stopLive(); stopLive = () => {}; if (!get().oneTime) set({ oneTime: {} }); });
export function resume() {
  const s = readJson<Session>(tabOnly().getItem(SESSION_KEY) ?? local().getItem(SESSION_KEY));
  if (s?.token && s.user) startSession(s);
}

let toastId = 0;
export function toast(text: string, tone: Toast["tone"] = "info", incident?: string, key?: string, ms = key ? 0 : incident ? 15_000 : 6000) {
  const id = ++toastId;
  // The ones that stay are not pushed out by those that pass.
  set((s) => { const stay = s.toasts.filter((x) => x.key && x.key !== key), pass = s.toasts.filter((x) => !x.key); return { toasts: key ? [...stay, { id, text, tone, incident, key }, ...pass] : [...stay, ...pass.slice(-2), { id, text, tone, incident }] }; });
  if (ms) setTimeout(() => dismissToast(id), ms);
}
const drop = (key: string) => set((s) => ({ toasts: s.toasts.filter((x) => x.key !== key) }));
/** This person knows now that somebody else decided differently. */
export const readOverruled = (id: string) => { drop(`other:${id}`); set((s) => ({ overruled: Object.fromEntries(Object.entries(s.overruled).filter(([k]) => k !== id)) })); };
export const dismissToast = (id: number) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) }));

export const selectDrones = (ids: string[]) => set({ drones: ids, focus: null, stepping: null, sentOrder: null, ...(ids.length ? {} : { compose: null }) });
export const toggleDrone = (id: string) => set((s) => ({ focus: null, drones: s.drones.includes(id) ? s.drones.filter((d) => d !== id) : [...s.drones, id] }));
export const focusOn = (focus: Focus) => set({ focus, drones: [], compose: null, sentOrder: null, stepping: null });
export const clearSelection = () => set({ focus: null, drones: [], compose: null, sentOrder: null, stepping: null });
export const stepBy = (drone: string) => set({ drones: [drone], focus: null, compose: null, sentOrder: null, stepping: { drone, show: null } });
/** Hold needs no question and no rehearsal: the drones stop where they are. */
export async function hold(ids: string[]) {
  const s = get().snap, to = ids.filter((id) => s?.drones.some((d) => d.id === id && flying(d) && obeys(d)));
  if (!to.length) return;
  try {
    const o = await api.order({ op: "HOLD", to: { drones: to } });
    set({ compose: null, stepping: null, sentOrder: o.id });
    if (get().camera) toast(t.steps.holdSent(t.list(to.map((id) => nodeName(s!, id)))), "ok");
  } catch (e) { toast((e as Error).message, "bad"); }
}
/** The drone stops at once, whatever it was doing, and the pad opens to move it. */
export async function takeOver(drone: string) {
  try { const o = await api.take(drone); stepBy(drone); set({ stepping: { drone, show: null, taken: o.id } }); }
  catch (e) { toast((e as Error).message, "bad"); }
}
export const compose = (c: Partial<Compose> | null) => set((s) => ({ compose: c && { op: null, radius: 40, ...s.compose, ...c }, sentOrder: null, ...(c && { stepping: null }) }));
export const toggleLayer = (l: LayerName) => set((s) => {
  const layers = { ...s.layers, [l]: !s.layers[l] };
  local().setItem(LAYERS_KEY, JSON.stringify(layers));
  return { layers };
});
export const markOpened = (id: string) => { if (!get().opened.includes(id)) set((s) => ({ opened: [...s.opened, id].slice(-200) })); };
export const openCamera = (camera: State["camera"]) => set({ camera });

export const canOperate = (u: User | null) => u?.role === "operator" || u?.role === "admin";
/** True when this person may send orders and the server is there to take them. */
export const useCanAct = () => useStore((s) => canOperate(s.user) && s.conn === "live");
export const useIsOperator = () => useStore((s) => canOperate(s.user));
export const serverNow = () => Date.now() + get().offset;
/** Server time, once a second. It stops with the last data when the link is lost. */
export function useNow(ms = 1000) {
  const [now, setNow] = useState(serverNow);
  useEffect(() => { const id = setInterval(() => setNow(serverNow()), ms); return () => clearInterval(id); }, [ms]);
  return now;
}
/** How the black box signs what nobody in particular did. */
const ACTOR: Record<string, string> = { Bandada: "Oroneta", server: "Server" };
/** The zone. Outside all of them, the nearest tower: two alerts without a place cannot be told apart. */
export function placeOf(i: Incident): string | undefined {
  const site = get().snap?.site, zone = site?.zones.find((x) => x.id === i.zone)?.name ?? i.zone;
  if (zone || !site?.sentinels.length) return zone;
  const near = site.sentinels.map((s) => ({ s, m: dist(s.pos, i.pos) })).sort((a, b) => a.m - b.m)[0]!;
  return near.m < 15 ? near.s.name : t.incident.near(near.s.name);
}
export const nodeName = (s: Snapshot, id: string): string =>
  ACTOR[id] ?? s.staff?.[id] ?? s.drones.find((d) => d.id === id)?.name ?? s.site.sentinels.find((x) => x.id === id)?.name ?? s.site.nests.find((x) => x.id === id)?.name ?? id;
/** Somebody may move it by steps: it is in the air and on nobody else's way home. */
export const canStep = (d: Drone) => flying(d) && !d.pilot && d.mode !== "lost" && d.mode !== "landing";
/** It takes orders from here: nobody has it on a hand controller, and it is not waiting beside its nest for somebody to put it back. */
export const obeys = (d: Drone) => !d.pilot && !d.besideNest;
export const flying = (d: Drone) => d.mode !== "nest" && d.mode !== "fault";
