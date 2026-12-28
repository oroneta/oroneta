import type { Drone } from "@oroneta/contract";
import { useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { ago, duration, pct } from "../lib/format";
import { flying, nodeName, useNow, useStore } from "../store";
import { photoOf } from "../ui/photo";
import { againIn } from "./Picture";
import type { PartId, PartTone, XRay } from "./xray";

const w = t.xray, ORDER: { id: PartId; side: "l" | "r"; name: string }[] = [
  { id: "battery", side: "l", name: w.battery }, { id: "eye", side: "l", name: w.eye }, { id: "radio", side: "r", name: w.radio }, { id: "motors", side: "r", name: w.motors }, { id: "computer", side: "r", name: w.computer },
];
/** The charge board of the nest speaks for the battery while the drone is on it. */
function charging(d: Drone): { tone?: PartTone; more?: string } {
  const c = d.charge;
  if (!c) return {};
  if (c.fault) return { tone: "warn", more: c.fault };
  return c.state === "charging" ? { more: c.pct === undefined ? t.fleet.charging : w.current(Math.round(c.pct)) } : c.state === "full" ? { more: w.full } : c.state === "waiting" ? { more: w.waiting } : {};
}
/** The radios of the drone itself: one or two, and how long ago each was heard. */
function radios(d: Drone, now: number, two: boolean): string {
  const ways = d.link.ways;
  if (d.link.warning || !two || !ways) return d.link.warning ?? `${t.ops.hops(d.link.hops)} · ${Math.round(d.link.snr)} dB`;
  // The backbone radio first speaks some minutes after a start: until then that is no fault.
  return `${w.flock(ways.bandada ? ago(ways.bandada.at, now) : w.notYet)} · ${w.backbone(ways.troncal ? ago(ways.troncal.at, now) : w.notYet)}`;
}
/** What each part says of itself, only from what the drone reports. */
function parts(d: Drone, now: number, name: (id: string) => string, two: boolean): Record<PartId, { tone: PartTone; value: string; more?: string }> {
  const known = d.link.lastHeard > 0, fresh = known && now - d.link.lastHeard < 10_000, up = flying(d);
  return {
    battery: { tone: !known ? "idle" : d.battery < 20 ? "bad" : d.battery < 35 ? "warn" : "ok", value: known ? pct(d.battery) : "–", ...(known && up && { more: w.spare(duration(Math.max(0, Math.floor(d.spareMin)) * 60)) }), ...charging(d) },
    motors: { tone: up ? "on" : "idle", value: up ? w.turning : w.stopped },
    computer: { tone: d.notSeeing ? "warn" : fresh || d.mode === "nest" ? "on" : "warn", value: known ? w.answered(ago(d.link.lastHeard, now)) : t.fleet.unknown, ...(d.notSeeing ? { more: d.notSeeing.text } : d.eyes && { more: w.eyes[d.eyes] }) },
    radio: { tone: d.link.via ? (!d.link.warning && (fresh || d.mode === "nest") ? "on" : "warn") : "bad", value: d.link.via ? name(d.link.via) : t.fleet.unheard, ...(d.link.via && { more: radios(d, now, two) }) },
    eye: { tone: d.video ? "on" : "idle", value: d.video ? w.video : w.videoOff },
  };
}
/** The 3D model of the drone with its parts lit as they are now. */
export function Inside({ d, through, url }: { d: Drone; through: boolean; url: string }) {
  const host = useRef<HTMLDivElement>(null), wires = useRef<SVGSVGElement>(null), x = useRef<XRay | null>(null), now = useNow(), snap = useStore((s) => s.snap!);
  const [state, setState] = useState<"loading" | "ok" | "failed" | "lost">("loading"), [round, setRound] = useState(0), say = parts(d, now, (id) => nodeName(snap, id), (snap.models.find((m) => m.code === d.model)?.radios ?? 1) > 1), drag = useRef<{ x: number; y: number } | null>(null);
  useEffect(() => {
    let dead = false, again = 0; const el = host.current!; if (!round) setState("loading");
    const lost = () => { if (dead) return; x.current?.destroy(); x.current = null; wire({}); setState("lost"); again = window.setTimeout(() => setRound((n) => n + 1), againIn(round)); };
    const room = () => { const tags = el.querySelector<HTMLElement>(".tags"); return tags && getComputedStyle(tags).position === "absolute" ? tags.offsetWidth + 8 : 0; };
    // The lines follow the model without passing through React.
    const wire = (at: Partial<Record<PartId, { x: number; y: number }>>) => {
      const box = el.getBoundingClientRect();
      for (const p of ORDER) {
        const line = wires.current?.querySelector<SVGPathElement>(`[data-p=${p.id}]`), dot = wires.current?.querySelector<SVGCircleElement>(`[data-d=${p.id}]`), tag = el.querySelector<HTMLElement>(`[data-t=${p.id}]`), q = at[p.id];
        if (!line || !dot || !tag) continue;
        const r = tag.getBoundingClientRect(), on = !!q && r.width > 0; line.style.display = dot.style.display = on ? "" : "none";
        if (!q || !on) continue;
        const tx = (p.side === "l" ? r.right : r.left) - box.left, ty = r.top - box.top + 15, mid = p.side === "l" ? tx + 34 : tx - 34;
        line.setAttribute("d", `M${tx} ${ty}H${mid}L${q.x} ${q.y}`); dot.setAttribute("cx", `${q.x}`); dot.setAttribute("cy", `${q.y}`);
      }
    };
    import("./xray").then(async (m) => { if (dead) return; const v = new m.XRay(el, wire, lost); x.current = v; v.room = room; await v.load(url); if (!dead) setState("ok"); }).catch(() => { if (!dead) { if (round) lost(); else setState("failed"); } });
    return () => { dead = true; clearTimeout(again); x.current?.destroy(); x.current = null; };
  }, [url, round]);
  useEffect(() => { if (state === "ok") x.current?.look(through); }, [through, state]);
  useEffect(() => { const v = x.current; if (!v || state !== "ok") return; v.spin = flying(d); for (const p of ORDER) v.tone(p.id, say[p.id].tone); });
  const KEY: Record<string, [number, number]> = { ArrowLeft: [0.12, 0], ArrowRight: [-0.12, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] };
  return (
    <div ref={host} className={`inside ${state} ${through ? "" : "outside"}`} role="application" tabIndex={0} aria-label={w.label(d.name)}
      onKeyDown={(e) => { const k = KEY[e.key]; if (k) { e.preventDefault(); x.current?.turn(...k); } }}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); drag.current = { x: e.clientX, y: e.clientY }; }} onPointerUp={() => (drag.current = null)} onPointerCancel={() => (drag.current = null)}
      onPointerMove={(e) => { const f = drag.current; if (!f) return; x.current?.turn((e.clientX - f.x) * 0.008, (e.clientY - f.y) * 0.006); f.x = e.clientX; f.y = e.clientY; }}>
      <svg ref={wires} className="wires" aria-hidden="true">{ORDER.map((p) => <g key={p.id} className={say[p.id].tone}><path data-p={p.id} style={{ display: "none" }} /><circle data-d={p.id} r="3.5" style={{ display: "none" }} /></g>)}</svg>
      {state !== "ok" && <><img className="inside-wait" src={photoOf(d.model)} alt="" /><p className="picture-note" role="status">{state === "failed" ? w.failed : state === "lost" ? w.broken : w.loading}</p></>}
      {(["l", "r"] as const).map((s) => <dl key={s} className={`tags ${s}`}>{ORDER.filter((p) => p.side === s).map((p) => <div key={p.id} data-t={p.id} className={say[p.id].tone}><dt>{p.name}</dt><dd>{say[p.id].value}{say[p.id].more && <small>{say[p.id].more}</small>}</dd></div>)}</dl>)}
    </div>
  );
}
