import { useId } from "react";
import { t } from "../i18n";
import { compass, degrees } from "../lib/format";
import type { Seen } from "./eye";

const W = 100;
/** Marks over a camera picture. The horizon is that of the view: a drone does not report how much it leans. */
export function Hud({ seen, speed, alt, small }: { seen: Pick<Seen, "heading" | "pitch" | "fov"> | null; speed?: number; alt?: number; small?: boolean }) {
  const horizon = seen ? 50 + (Math.tan((seen.pitch * Math.PI) / 180) / Math.tan((seen.fov * Math.PI) / 360)) * 50 : null;
  return (
    <div className={`hud ${small ? "small" : ""}`} aria-hidden="true">
      <i className="grid" />
      {horizon !== null && horizon > 14 && horizon < 86 && <i className="horizon" style={{ top: `${horizon}%` }}><b /><b /></i>}
      <svg className="cross" viewBox="-30 -30 60 60"><path d="M-26 0H-9M9 0H26M0-26V-9M0 9V26M-3 0H3M0-3V3" /></svg>
      {speed !== undefined && <Tape side="left" label={t.hud.speed} value={speed} unit="m/s" step={small ? 5 : 2} tight={small} />}
      {alt !== undefined && <Tape side="right" label={t.hud.height} value={alt} unit="m" step={small ? 20 : 10} tight={small} />}
      {seen && <Strip heading={seen.heading} fov={seen.fov} />}
    </div>
  );
}
/** A vertical scale that slides behind its figure. */
function Tape({ side, label, value, unit, step, tight }: { side: "left" | "right"; label: string; value: number; unit: string; step: number; tight?: boolean }) {
  const id = useId(), px = tight ? 13 : 24, H = tight ? 92 : 220, first = Math.floor((value - (H / 2 / px) * step) / step), n = Math.ceil(H / px) + 2, right = side === "right";
  return (
    <div className={`tape ${side}`}>
      <small>{label}</small>
      <svg viewBox={`0 0 60 ${H}`} width="60" height={H}><defs><linearGradient id={id} x2="0" y2="1"><stop offset="0" stopColor="#000" /><stop offset=".25" stopColor="#fff" /><stop offset=".75" stopColor="#fff" /><stop offset="1" stopColor="#000" /></linearGradient><mask id={`${id}m`}><rect width="60" height={H} fill={`url(#${id})`} /></mask></defs>
        <g mask={`url(#${id}m)`}>{Array.from({ length: n }, (_, i) => first + i).filter((m) => m >= 0).map((m) => { const y = H / 2 - ((m * step - value) / step) * px, big = m % 2 === 0; return <g key={m} transform={`translate(0 ${y.toFixed(1)})`}><path d={right ? `M0 0H${big ? 12 : 6}` : `M60 0H${big ? 48 : 54}`} />{big && !tight && <text x={right ? 18 : 42} y="4" textAnchor={right ? "start" : "end"}>{m * step}</text>}</g>; })}</g></svg>
      <b>{value < 10 && unit === "m/s" ? value.toFixed(1) : Math.round(value)}<em>{unit}</em></b>
    </div>
  );
}
function Strip({ heading, fov }: { heading: number; fov: number }) {
  const span = Math.max(60, fov * 1.6), marks: { d: number; x: number }[] = [];
  for (let d = 0; d < 360; d += 15) { const x = ((((d - heading) % 360) + 540) % 360) - 180; if (Math.abs(x) < span / 2) marks.push({ d, x: 50 + (x / span) * W }); }
  return <div className="strip">{marks.map((m) => <span key={m.d} style={{ left: `${m.x}%` }} className={m.d % 45 ? "minor" : ""}>{m.d % 45 ? "" : compass(m.d)}</span>)}<b>{degrees(heading)}</b></div>;
}
