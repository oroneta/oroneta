import type { Drone, LatLon, LogEntry, OrderOp, RadioHop, Snapshot } from "@oroneta/contract";
import { useEffect, useState } from "react";
import { create } from "zustand";
import { api, connectLive, setOnExpired, setToken, type Session, type User } from "./lib/api";
import { t } from "./i18n";
import { setZone } from "./lib/format";
import { applyLive } from "./lib/state";
import { chirp } from "./lib/sound";

export type Screen = "operations" | "incidents" | "fleet" | "routes" | "network" | "blackbox" | "simulator";
export type Focus = { kind: "incident" | "sentinel" | "nest" | "vessel"; id: string } | null;
export interface Compose { op: OrderOp | null; pos?: LatLon; alt?: number; radius: number }
export type LayerName = "zones" | "patrol" | "heard" | "routes" | "vessels" | "links" | "radio" | "labels";
export interface Toast { id: number; text: string; tone: "ok" | "bad" | "info"; incident?: string }

interface State {
  user: User | null;
  conn: "connecting" | "live" | "lost";
  lastAt: number;
  offset: number;
  snap: Snapshot | null;
  log: LogEntry[];
  drones: string[];
  focus: Focus;
  compose: Compose | null;
  sentOrder: string | null;
  layers: Record<LayerName, boolean>;
  camera: { kind: "drone" | "sentinel"; id: string; look?: LatLon } | null;
  recall: boolean;
  help: boolean;
  toasts: Toast[];
}

const LAYERS_KEY = "mirador.layers", SESSION_KEY = "mirador.session";
const defaults: State["layers"] = { zones: true, patrol: false, heard: false, routes: true, vessels: true, links: true, radio: false, labels: true };
const readJson = <T,>(raw: string | null): T | null => { try { return raw ? (JSON.parse(raw) as T) : null; } catch { return null; } };

const initial: State = {
  user: null, conn: "connecting", lastAt: 0, offset: 0, snap: null, log: [], drones: [], focus: null, compose: null, sentOrder: null,
  layers: { ...defaults, ...readJson<Partial<State["layers"]>>(localStorage.getItem(LAYERS_KEY)) },
  camera: null, recall: false, help: false, toasts: [],
};
export const useStore = create<State>(() => initial);
const { getState: get, setState: set } = useStore;

/** Radio hops go straight to the map; they are too frequent to pass through React. */
const hopListeners = new Set<(h: RadioHop[]) => void>();
export const onHops = (f: (h: RadioHop[]) => void) => { hopListeners.add(f); return () => void hopListeners.delete(f); };

let stopLive = () => {};
export function startSession(s: Session) {
  setToken(s.token);
  set({ user: s.user, conn: "connecting" });
  stopLive();
  stopLive = connectLive({
    up: () => set({ conn: "live" }),
    down: () => set({ conn: "lost" }),
    refused: () => signOut(t.errors.expired),
    message: (m) => {
      const prev = get().snap;
      const at = { lastAt: Date.now(), ...("now" in m ? { offset: m.now - Date.now() } : m.t === "snapshot" ? { offset: m.data.now - Date.now() } : {}) };
      if (m.t === "snapshot") setZone(m.data.site.timeZone);
      if (m.t === "hops") { hopListeners.forEach((f) => f(m.data)); set(at); return; }
      if (m.t === "log") { set((x) => ({ ...at, log: [...x.log.filter((e) => e.seq !== m.data.seq), m.data].slice(-500) })); return; }
      if (m.t === "incident" && m.data.state === "new" && !prev?.incidents.some((i) => i.id === m.data.id)) {
        chirp();
        toast(m.data.summary || t.alert[m.data.class], "info", m.data.id);
      }
      set({ ...at, snap: applyLive(prev, m) });
    },
  });
}
export async function signIn(email: string, password: string, keep: boolean) {
  const s = await api.signIn(email, password);
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(s));
  if (keep) localStorage.setItem(SESSION_KEY, JSON.stringify(s));
  startSession(s);
}
export function signOut(reason?: string) {
  stopLive();
  stopLive = () => {};
  setToken("");
  sessionStorage.removeItem(SESSION_KEY);
  localStorage.removeItem(SESSION_KEY);
  set({ ...initial, layers: get().layers, toasts: [] });
  if (reason) toast(reason, "info");
}
setOnExpired(() => signOut(t.errors.expired));
export function resume() {
  const s = readJson<Session>(sessionStorage.getItem(SESSION_KEY) ?? localStorage.getItem(SESSION_KEY));
  if (s?.token && s.user) startSession(s);
}

let toastId = 0;
export function toast(text: string, tone: Toast["tone"] = "info", incident?: string) {
  const id = ++toastId;
  set((s) => ({ toasts: [...s.toasts.slice(-2), { id, text, tone, incident }] }));
  setTimeout(() => dismissToast(id), incident ? 15_000 : 6000);
}
export const dismissToast = (id: number) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) }));

export const selectDrones = (ids: string[]) => set({ drones: ids, focus: null, ...(ids.length ? {} : { compose: null }) });
export const toggleDrone = (id: string) => set((s) => ({ focus: null, drones: s.drones.includes(id) ? s.drones.filter((d) => d !== id) : [...s.drones, id] }));
export const focusOn = (focus: Focus) => set({ focus, drones: [], compose: null, sentOrder: null });
export const clearSelection = () => set({ focus: null, drones: [], compose: null, sentOrder: null });
export const compose = (c: Partial<Compose> | null) => set((s) => ({ compose: c && { op: null, radius: 40, ...s.compose, ...c }, sentOrder: null }));
export const toggleLayer = (l: LayerName) => set((s) => {
  const layers = { ...s.layers, [l]: !s.layers[l] };
  localStorage.setItem(LAYERS_KEY, JSON.stringify(layers));
  return { layers };
});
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
export const nodeName = (s: Snapshot, id: string): string =>
  s.drones.find((d) => d.id === id)?.name ?? s.site.sentinels.find((x) => x.id === id)?.name ?? s.site.nests.find((x) => x.id === id)?.name ?? id;
export const flying = (d: Drone) => d.mode !== "nest" && d.mode !== "fault";
