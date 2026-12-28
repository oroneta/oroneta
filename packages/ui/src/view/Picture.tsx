import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { t } from "../i18n";
import { Icon } from "../ui/Icon";
import { confidence } from "../lib/format";
import { theMap } from "../map/MapView";
import { useStore } from "../store";
import type { Incident } from "@oroneta/contract";
import { toXY } from "../lib/geo";
import type { Box, Eye, Pose, Seen } from "./eye";

/** Without a graphics card one picture of the port stops the whole page for minutes, and nothing can interrupt it. */
let can: boolean | null = null;
const drawable = () => (can ??= (() => {
  const gl = document.createElement("canvas").getContext("webgl2", { failIfMajorPerformanceCaveat: true });
  if (!gl) return false;
  // Not every browser counts drawing by software as a caveat, but its name says it.
  const named = gl.getExtension("WEBGL_debug_renderer_info"), name = String(gl.getParameter(named ? named.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  gl.getExtension("WEBGL_lose_context")?.loseContext();
  return !/swiftshader|llvmpipe|softpipe|software|basic render/i.test(name);
})());

let shared: Promise<Eye> | null = null;
/** The 3D code is large, so it loads the first time a picture is opened. */
const eye = () => (shared ??= (drawable() ? import("./eye").then((m) => { const x = new m.Eye(); x.onLost = () => { shared = null; losses.forEach((f) => f()); theMap.current?.paintAgain(); }; worked = true; return x; }) : Promise.reject(new Error("no graphics card"))).catch((e) => { shared = null; throw e; }));
/** Pictures that are on screen when the browser takes the graphics card away: other programs need it too, and it comes back. */
const losses = new Set<() => void>();
let worked = false;
/** The browser can refuse for a minute or two. Each time it waits a little longer. */
export const againIn = (round: number) => Math.min(20_000, 1500 * 1.6 ** round);

const poseOf = (kind: "drone" | "sentinel", id: string): Pose | null => {
  const s = useStore.getState().snap;
  if (kind === "sentinel") { const x = s?.site.sentinels.find((c) => c.id === id); return x ? { pos: x.pos, alt: x.heightM, heading: 0, fixed: false, self: id } : null; }
  const d = s?.drones.find((c) => c.id === id);
  return d ? { pos: d.pos, alt: d.alt, heading: d.heading, fixed: !s!.models.find((m) => m.code === d.model)?.camera360, self: id } : null;
};

export interface Viewpoint { kind: "drone" | "sentinel"; id: string; clear: boolean }
/** Who can show an incident, the best first: a clear view before a hidden one, then the drone that is on it once it is there, then what can turn. */
export function useViews(i: Incident | undefined): Viewpoint[] {
  const snap = useStore((s) => s.snap), [x, setX] = useState<Eye | null>(null), step = Math.floor((snap?.now ?? 0) / 2000), key = i?.id;
  const [views, setViews] = useState<Viewpoint[]>([]);
  useEffect(() => { let dead = false; if (key) eye().then((e) => { if (!dead) setX(e); }, () => {}); return () => { dead = true; }; }, [key]);
  useEffect(() => {
    if (!snap || !i) return setViews([]);
    if (x) x.update(snap);
    const c = snap.site.centre, to = toXY(i.pos, c), ids = [...new Set([...i.assigned, ...i.sources.map((s) => s.by).reverse()])];
    const all = ids.flatMap((id) => {
      const kind = snap.drones.some((d) => d.id === id) ? ("drone" as const) : ("sentinel" as const), p = poseOf(kind, id);
      if (!p || !pictureFrom(kind, id).ok) return [];
      const q = toXY(p.pos, c), near = Math.hypot(q.x - to.x, q.y - to.y) < 220, there = kind === "drone" && i.assigned.includes(id) && near, clear = x ? x.clear(p, i) : there;
      return [{ kind, id, clear, rank: (clear ? 0 : 4) + (there ? 0 : p.fixed ? 2 : 1) }];
    });
    setViews(all.sort((a, b) => a.rank - b.rank).map(({ rank: _rank, ...v }) => v));
    // Every two seconds is enough: a picture that changes place all the time cannot be read.
  }, [key, x, step, i?.assigned.join(), i?.sources.length]);
  return views;
}

interface Props {
  kind: "drone" | "sentinel"; id: string;
  /** Open looking at this incident. follow: keep it centred, as in the evidence still. */
  incident?: string; follow?: boolean; drag?: boolean; fps?: number;
  onView?(s: Seen): void;
  children?: ReactNode;
}
export function Picture({ kind, id, incident, follow, drag, fps = 30, onView, children }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [seen, setSeen] = useState<Seen | null>(null);
  const [state, setState] = useState<"loading" | "ok" | "failed" | "lost">("loading"), [round, setRound] = useState(0);
  const e = useRef<Eye | null>(null);
  const cb = useRef(onView);
  useEffect(() => { cb.current = onView; });

  useEffect(() => {
    const el = host.current!;
    let off = () => {}, dead = false, again = 0;
    const lost = () => { if (dead) return; off(); e.current = null; setSeen(null); setState("lost"); clearTimeout(again); again = window.setTimeout(() => setRound((n) => n + 1), againIn(round)); };
    losses.add(lost);
    eye().then((x) => {
      if (dead) return;
      e.current = x;
      const aim = () => {
        const i = useStore.getState().snap?.incidents.find((k) => k.id === incident);
        if (i) { x.aim(i); if (follow) x.frameFor(i); }
        return !!i;
      };
      const put = () => { const s = useStore.getState().snap, p = poseOf(kind, id); if (s && p) { x.update(s); x.setPose(p); } };
      put();
      x.yaw = 0; x.pitch = -12; x.fov = 70;
      aim();
      off = useStore.subscribe((s, o) => { if (s.snap !== o.snap) { put(); if (follow) aim(); } });
      x.attach(el, (v) => { setSeen(v); cb.current?.(v); }, fps);
      setState("ok");
    // After a picture that did work, one that does not open is only a matter of time.
    }).catch(() => { if (!dead) { if (worked) lost(); else setState("failed"); } });
    return () => { dead = true; losses.delete(lost); clearTimeout(again); off(); e.current?.detach(el); };
  }, [kind, id, incident, follow, fps, round]);

  const from = useRef<{ x: number; y: number; id: number } | null>(null);
  const turnBy = (dx: number, dy: number) => { const x = e.current; if (x) { x.yaw += dx; x.pitch += dy; } };
  const zoom = (f: number) => { const x = e.current; if (x) x.fov = Math.max(8, Math.min(85, x.fov * f)); };
  const perPx = () => (e.current ? e.current.fov / (host.current?.clientHeight || 1) : 0.1);
  useEffect(() => {
    const el = host.current!;
    if (!drag) return;
    const wheel = (ev: WheelEvent) => { ev.preventDefault(); zoom(Math.exp(ev.deltaY * 0.0015)); };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => el.removeEventListener("wheel", wheel);
  }, [drag]);

  const blind = useStore((s) => (kind === "drone" ? s.snap?.drones.find((d) => d.id === id)?.notSeeing?.text : undefined));
  return (
    <div ref={host} className={`picture ${drag ? "drag" : ""}`} tabIndex={drag ? 0 : undefined} role={drag ? "application" : "img"}
      aria-label={drag ? t.camera.help : t.camera.simulated}
      onPointerDown={drag ? (ev) => { if (ev.target instanceof Element && ev.target.closest("button")) return; ev.currentTarget.setPointerCapture(ev.pointerId); from.current = { x: ev.clientX, y: ev.clientY, id: ev.pointerId }; } : undefined}
      onPointerMove={drag ? (ev) => { const f = from.current; if (!f || f.id !== ev.pointerId) return; turnBy(-(ev.clientX - f.x) * perPx(), (ev.clientY - f.y) * perPx()); f.x = ev.clientX; f.y = ev.clientY; } : undefined}
      onPointerUp={() => (from.current = null)} onPointerCancel={() => (from.current = null)}
      onKeyDown={drag ? (ev) => {
        const k: Record<string, () => void> = { ArrowLeft: () => turnBy(-6, 0), ArrowRight: () => turnBy(6, 0), ArrowUp: () => turnBy(0, 4), ArrowDown: () => turnBy(0, -4), "+": () => zoom(0.85), "-": () => zoom(1.18) };
        const f = k[ev.key]; if (f) { ev.preventDefault(); f(); }
      } : undefined}>
      {state === "loading" && <p className="picture-note">{t.camera.preparing}</p>}
      {state === "lost" && <p className="picture-note" role="status">{t.camera.broken}</p>}
      {state === "failed" && <p className="picture-note">{can === false ? t.camera.noCard : t.camera.failed}</p>}
      {blind && <p className="blind"><Icon name="alert" size={22} />{blind}</p>}
      {!blind && seen?.boxes.map((b) => (
        <div key={b.id} className={`detection ${b.hidden ? "hidden" : ""}`} style={{ transform: `translate(${b.x}px,${b.y}px)`, width: b.w, height: b.h }}>
          <Mark box={b} room={host.current?.clientWidth ?? 0} text={`${t.alert[b.incident.class]} ${confidence(b.incident.confidence)}${b.hidden ? ` · ${t.camera.hidden}` : ""}`} />
        </div>
      ))}
      {drag && seen?.aside.slice(0, 3).map((a, n) => (
        <button key={a.incident.id} type="button" className={`aside ${a.turn < 0 ? "left" : "right"}`} style={{ top: `calc(50% + ${n * 44}px)` }} onClick={() => e.current?.aim(a.incident)}>
          {a.turn < 0 && <span className="flip"><Icon name="arrow" size={14} /></span>}{t.alert[a.incident.class]}{a.turn >= 0 && <Icon name="arrow" size={14} />}
        </button>
      ))}
      {(state === "loading" || state === "ok") && <span className="sim-label">{t.camera.simulated}</span>}
      {children}
    </div>
  );
}
/** The words of a detection, moved as far as needed to stay inside the picture. */
function Mark({ box, room, text }: { box: Box; room: number; text: string }) {
  const ref = useRef<HTMLSpanElement>(null), [w, setW] = useState(0);
  useLayoutEffect(() => { setW(ref.current!.offsetWidth); }, [text]);
  return <span ref={ref} className={box.y < 44 ? "below" : ""} style={{ left: Math.max(4 - box.x, Math.min(-2, room - box.x - w - 6)) }}>{text}</span>;
}
/** Whether something can show a picture now, and if not, why. */
export function pictureFrom(kind: "drone" | "sentinel", id: string): { ok: boolean; why: string } {
  const s = useStore.getState().snap;
  if (kind === "sentinel") {
    const x = s?.site.sentinels.find((c) => c.id === id);
    return x?.online ? (x.camera360 ? { ok: true, why: "" } : { ok: false, why: t.camera.noCamera }) : { ok: false, why: t.camera.towerDown };
  }
  const d = s?.drones.find((c) => c.id === id);
  return d?.video ? { ok: true, why: "" } : { ok: false, why: d ? (d.mode === "nest" ? t.camera.nested(d.name) : t.camera.noVideo(d.name)) : t.camera.gone };
}
