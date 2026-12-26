import type { Live, Order } from "@oroneta/contract";
import { decodeOrder } from "@oroneta/trino";
import { ApiError, setTransport, startSession, theMap, toast, useStore, type LiveHandlers } from "@oroneta/ui";
import { create } from "zustand";
import type { FromEngine, Place, ToEngine } from "./engine/host";
import type { Caught, Watched } from "./radio/desk";

export const SLOW = 1 / 20;
/** An answer that takes long, because the radio had to say it again, is followed faster, and not for ever. */
const PATIENCE = { slowMs: 10_000, then: 1 / 4, endMs: 30_000 };
export interface Letter extends Caught { orderId: number; mine: boolean }
interface State {
  place: Place; ready: boolean; radioUp: boolean; opening: number; failed: string | null;
  paused: boolean;
  /** What the visitor chose. */
  speed: number;
  /** Going slow by itself to follow an order. */
  following: string | null; follow: boolean;
  /** How slow, while it follows. */
  pace: number;
  /** The last orders that went through the air, newest first, with the answer of the drone. */
  letters: Letter[]; replies: Record<number, Caught>;
  kept: number | null;
}
export const useLive = create<State>(() => ({ place: "port", ready: false, radioUp: false, opening: 0, failed: null, paused: false, speed: 1, following: null, follow: true, pace: SLOW, letters: [], replies: {}, kept: null }));
const { getState: get, setState: set } = useLive;
export const speedNow = (s = get()) => (s.paused ? 0 : s.following ? s.pace : s.speed);

let engine: Worker, radio: Worker, handlers: LiveHandlers | null = null, calls = 0;
const waiting = new Map<number, { ok(v: unknown): void; no(e: Error): void }>();
const mine = new Set<number>();
const tell = (m: ToEngine) => engine.postMessage(m);

function sync() {
  const v = document.hidden ? 0 : speedNow(), slow = speedNow() < 1;
  tell({ t: "speed", speed: v });
  radio.postMessage({ t: "watch", on: slow });
  if (theMap.current) theMap.current.slow = slow;
}
useLive.subscribe((s, o) => { if (engine && (s.paused !== o.paused || s.speed !== o.speed || s.following !== o.following || s.pace !== o.pace)) sync(); });
let end = 0, hurry = 0;
useLive.subscribe((s, o) => {
  if (s.following !== o.following) {
    clearTimeout(end); clearTimeout(hurry);
    set({ pace: SLOW });
    if (s.following) { end = window.setTimeout(() => set({ following: null }), PATIENCE.endMs); hurry = window.setTimeout(() => set({ pace: PATIENCE.then }), PATIENCE.slowMs); }
  } else if (s.following && s.pace === SLOW && o.pace !== SLOW) { clearTimeout(hurry); hurry = window.setTimeout(() => set({ pace: PATIENCE.then }), PATIENCE.slowMs); }
});
/** A drone that is flying first gets an order to stop, and the visitor's waits until it does. There is nothing to see on the air meanwhile. */
function braking(c: Caught, id: number) {
  const { following, letters } = get(), snap = useStore.getState().snap, o = following && snap?.orders.find((x) => x.id === following);
  if (!o || "all" in o.to || o.to.drones.length !== 1 || mine.has(id)) return;
  const d = snap!.drones.find((x) => x.id === (o.to as { drones: string[] }).drones[0]);
  if (d && c.from === `D${d.shortId}` && !letters.some((l) => l.orderId === Number(following.slice(2)))) set({ pace: 1 });
}

const settled = (o: Order | undefined) => !o || !["queued", "sent", "partial"].includes(o.status);
let letGo = 0;
function live(m: Live) {
  handlers?.message(m);
  const f = get().following;
  // A little longer than the answer, so that the last transmission is seen too.
  if (f && m.t !== "tick" && !letGo && settled(useStore.getState().snap?.orders.find((o) => o.id === f))) letGo = window.setTimeout(() => { letGo = 0; if (get().following === f) set({ following: null }); }, 2500);
}
function caught(c: Caught) {
  if (!c.plain) return;
  if (c.what === "reply") {
    // version (1), short id (2), order id (4), after the two bytes of the type
    const id = new DataView(c.plain.buffer, c.plain.byteOffset).getUint32(5);
    set((s) => ({ replies: { ...Object.fromEntries(Object.entries(s.replies).slice(-40)), [id]: c } }));
    braking(c, id);
    return;
  }
  let id: number;
  try { id = decodeOrder(c.plain.slice(2)).id; } catch { return; }
  if (get().following && Number(get().following!.slice(2)) === id && get().pace === 1) set({ pace: SLOW });
  set((s) => {
    if (s.letters.some((l) => l.orderId === id)) return s;
    const l: Letter = { ...c, orderId: id, mine: mine.has(id) }, list = [l, ...s.letters];
    // The visitor's own are kept longer than those that Oroneta gives by itself.
    return { letters: [...list.filter((x) => x.mine).slice(0, 8), ...list.filter((x) => !x.mine).slice(0, 8)].sort((a, b) => b.end - a.end || 0) };
  });
}
function watched(w: Watched) {
  const v = speedNow();
  if (!(v > 0 && v < 1)) return;
  // The radio knows a drone by its short number.
  const ids = new Map(useStore.getState().snap?.drones.map((d) => [`D${d.shortId}`, d.id])), id = (n: string) => ids.get(n) ?? n;
  theMap.current?.play({ from: w.from, scale: 1 / v, bursts: w.bursts.map((b) => ({ ...b, from: id(b.from), to: b.to && id(b.to), heard: b.heard.map(id), lost: b.lost.map(id) })) });
}
function fromEngine(m: FromEngine) {
  if (m.t === "live") return live(m.m);
  if (m.t === "answer") { const w = waiting.get(m.id); waiting.delete(m.id); if (m.error !== undefined) w?.no(new ApiError(m.error, m.status!, m.fits)); else w?.ok(m.data); return; }
  if (m.t === "opening") return set({ opening: m.done });
  if (m.t === "ready") { handlers?.up(); sync(); set({ ready: true, place: m.place }); return; }
  set({ failed: m.error });
}

let openedAs: Place = "port";
export function openPlace(place: Place) {
  openedAs = place;
  mine.clear();
  set({ ready: false, opening: 0, place, letters: [], replies: {}, following: null, kept: null });
  useStore.setState({ snap: null, drones: [], focus: null, compose: null, sentOrder: null, camera: null, toasts: [] });
  tell({ t: "open", place, seed: 5 });
}
/** Resolves when the port is open. */
export const opened = () => new Promise<void>((ok) => { if (get().ready) return ok(); const off = useLive.subscribe((s) => { if (s.ready) { off(); ok(); } }); });

export function start() {
  engine = new Worker(new URL("./engine/worker.ts", import.meta.url), { type: "module" });
  radio = new Worker(new URL("./radio/worker.ts", import.meta.url), { type: "module" });
  const fail = (e: ErrorEvent) => set({ failed: e.message || "a worker did not start" });
  engine.onerror = radio.onerror = fail;
  engine.onmessage = (e: MessageEvent<FromEngine>) => fromEngine(e.data);
  radio.onmessage = (e: MessageEvent<{ t: "up" } | { t: "caught"; c: Caught } | { t: "watched"; w: Watched }>) => (e.data.t === "up" ? set({ radioUp: true }) : e.data.t === "caught" ? caught(e.data.c) : watched(e.data.w));
  const wire = new MessageChannel();
  engine.postMessage({ t: "port", port: wire.port1 }, [wire.port1]);
  radio.postMessage({ t: "open", wasm: new URL("aris-air.wasm", document.baseURI).href, port: wire.port2 }, [wire.port2]);
  setTransport({
    call: async <T,>(method: string, path: string, body?: unknown) => {
      const id = ++calls;
      const r = await new Promise<unknown>((ok, no) => { waiting.set(id, { ok, no }); tell({ t: "call", id, method, path, body }); });
      if (/^\/drones\/[^/]+\/(step|take)$/.test(path)) mine.add(Number((r as Order).id.slice(2)));
      if (path === "/orders") {
        const o = r as Order;
        mine.add(Number(o.id.slice(2)));
        set((s) => ({ kept: null, following: s.follow && !useStore.getState().stepping && !s.paused && s.speed >= 1 ? o.id : null }));
      }
      return r as T;
    },
    live: (h) => { handlers = h; return () => { handlers = null; }; },
  });
  // Nobody signs in here: the visitor is an operator of a port that does not exist.
  startSession({ token: "", user: { email: "visitor", name: "Visitor", role: "operator" } });
  document.addEventListener("visibilitychange", sync);
  openPlace(openedAs);
}
export const say = (text: string) => toast(text);
