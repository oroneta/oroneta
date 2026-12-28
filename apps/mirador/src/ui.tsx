import { useLayoutEffect, useRef, useState } from "react";
/** Charts in the way of the original panel: a thin ring with round words inside, and thin bars over dashed lines. */
const arc = (r: number, from: number, to: number) => {
  const at = (a: number) => `${(60 + r * Math.sin((a * Math.PI) / 180)).toFixed(2)} ${(60 - r * Math.cos((a * Math.PI) / 180)).toFixed(2)}`;
  return `M${at(from)}A${r} ${r} 0 ${to - from > 180 ? 1 : 0} 1 ${at(to)}`;
};
const share = (v: number) => Math.min(1, Math.max(0, v));
/** Full ring. */
export const Ring = ({ value, color = "var(--green)" }: { value: number; color?: string }) => (
  <svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="55" fill="none" stroke="#24232b" strokeWidth="8" />{value > 0 && <path d={arc(55, 0, 359.9 * share(value))} fill="none" stroke={color} strokeWidth="8" />}</svg>
);
/** Upper half of a ring. */
export const Gauge = ({ value }: { value: number }) => (
  <svg viewBox="0 0 120 68" aria-hidden="true"><path d={arc(54, -90, 90)} fill="none" stroke="#24232b" strokeWidth="9" />{value > 0 && <path d={arc(54, -90, -90 + 180 * share(value))} fill="none" stroke="var(--violet)" strokeWidth="9" />}</svg>
);

/** The width that an element really has, so that a drawing is made for it and its letters are never stretched. */
export function useSize<T extends HTMLElement>() {
  const ref = useRef<T>(null), [width, setWidth] = useState(0);
  useLayoutEffect(() => { const el = ref.current!, see = new ResizeObserver(() => setWidth(Math.floor(el.clientWidth))); setWidth(Math.floor(el.clientWidth)); see.observe(el); return () => see.disconnect(); }, []);
  return [ref, width] as const;
}
export interface Slot { from: string; to: string; orders: number; alerts: number }
const H = 230, L = 34, B = 24, TOP = 16;
/** Orders and alerts of each hour, side by side. An alert also has a mark on top, so that its colour is not all that tells it. */
export function Hours({ slots, names, label }: { slots: Slot[]; names: { orders: string; alerts: string; hour: string }; label: string }) {
  const [ref, W] = useSize<HTMLDivElement>(), [on, setOn] = useState<number | null>(null);
  const step = Math.ceil(Math.max(4, ...slots.flatMap((s) => [s.orders, s.alerts])) / 4), max = step * 4, one = (W - L) / slots.length, bar = Math.min(18, Math.max(5, one * 0.32));
  const y = (v: number) => TOP + (1 - v / max) * (H - B - TOP), every = Math.max(1, Math.ceil(46 / one)), s = on === null ? null : slots[on]!;
  const column = (x: number, v: number, fill: string) => { const t = y(v), r = Math.min(3, bar / 2, y(0) - t); return v > 0 && <path d={`M${x} ${y(0)}V${t + r}q0 ${-r} ${r} ${-r}h${bar - 2 * r}q${r} 0 ${r} ${r}V${y(0)}Z`} fill={fill} />; };
  return (
    <div className="hours" ref={ref} onPointerLeave={() => setOn(null)}>
      {W > 0 && <svg width={W} height={H} role="img" aria-label={label}>
        {[0, 1, 2, 3, 4].map((n) => <g key={n}><line x1={L} x2={W} y1={y(n * step)} y2={y(n * step)} /><text x={L - 10} y={y(n * step) + 4} textAnchor="end">{n * step}</text></g>)}
        {slots.map((h, i) => { const mid = L + (i + 0.5) * one; return (
          <g key={h.from} onPointerEnter={() => setOn(i)}><rect x={L + i * one} y={TOP} width={one} height={H - TOP} className={on === i ? "on" : ""} />
            {column(mid - bar - 1, h.orders, "var(--violet)")}{column(mid + 1, h.alerts, "var(--red)")}
            {h.alerts > 0 && <path d={`M${mid + 1 + bar / 2} ${y(h.alerts) - 12}l5.5 9h-11z`} fill="var(--red)" />}
            {(slots.length - 1 - i) % every === 0 && <text x={Math.min(mid, W - 16)} y={H - 4} textAnchor="middle">{h.from}</text>}</g>); })}
      </svg>}
      {s && <p className="hour" style={{ left: Math.max(L, Math.min(W - 150, L + (on! + 0.5) * one - 75)) }}><strong>{s.from} to {s.to}</strong><span>{s.orders} {names.orders.toLowerCase()}</span><span className="b">{s.alerts} {names.alerts.toLowerCase()}</span></p>}
      <table className="sr"><caption>{label}</caption><thead><tr><th>{names.hour}</th><th>{names.orders}</th><th>{names.alerts}</th></tr></thead><tbody>{slots.map((h) => <tr key={h.from}><th>{h.from} to {h.to}</th><td>{h.orders}</td><td>{h.alerts}</td></tr>)}</tbody></table>
    </div>
  );
}
