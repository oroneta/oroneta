import { useEffect, useRef, useState, type ReactNode } from "react";
import { t } from "../i18n";
import { Icon } from "../ui/Icon";
import { confidence } from "../lib/format";
import { useStore } from "../store";
import type { Eye, Pose, Seen } from "./eye";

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
const eye = () => (shared ??= (drawable() ? import("./eye").then((m) => new m.Eye()) : Promise.reject(new Error("no graphics card"))).catch((e) => { shared = null; throw e; }));

const poseOf = (kind: "drone" | "sentinel", id: string): Pose | null => {
  const s = useStore.getState().snap;
  if (kind === "sentinel") { const x = s?.site.sentinels.find((c) => c.id === id); return x ? { pos: x.pos, alt: x.heightM, heading: 0, fixed: false, self: id } : null; }
  const d = s?.drones.find((c) => c.id === id);
  return d ? { pos: d.pos, alt: d.alt, heading: d.heading, fixed: !s!.models.find((m) => m.code === d.model)?.camera360, self: id } : null;
};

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
  const [state, setState] = useState<"loading" | "ok" | "failed">("loading");
  const e = useRef<Eye | null>(null);
  const cb = useRef(onView);
  useEffect(() => { cb.current = onView; });

  useEffect(() => {
    const el = host.current!;
    let off = () => {}, dead = false;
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
    }).catch(() => { if (!dead) setState("failed"); });
    return () => { dead = true; off(); e.current?.detach(el); };
  }, [kind, id, incident, follow, fps]);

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
      {state === "failed" && <p className="picture-note">{can === false ? t.camera.noCard : t.camera.failed}</p>}
      {blind && <p className="blind"><Icon name="alert" size={22} />{blind}</p>}
      {!blind && seen?.boxes.map((b) => (
        <div key={b.id} className={`detection ${b.hidden ? "hidden" : ""}`} style={{ transform: `translate(${b.x}px,${b.y}px)`, width: b.w, height: b.h }}>
          <span className={b.y < 44 ? "below" : ""}>{t.alert[b.incident.class]} {confidence(b.incident.confidence)}{b.hidden ? ` · ${t.camera.hidden}` : ""}</span>
        </div>
      ))}
      {drag && seen?.aside.slice(0, 3).map((a, n) => (
        <button key={a.incident.id} type="button" className={`aside ${a.turn < 0 ? "left" : "right"}`} style={{ top: `calc(50% + ${n * 44}px)` }} onClick={() => e.current?.aim(a.incident)}>
          {a.turn < 0 && <span className="flip"><Icon name="arrow" size={14} /></span>}{t.alert[a.incident.class]}{a.turn >= 0 && <Icon name="arrow" size={14} />}
        </button>
      ))}
      {state !== "failed" && <span className="sim-label">{t.camera.simulated}</span>}
      {children}
    </div>
  );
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
