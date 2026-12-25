/** Charts in the way of the original panel: a thin ring with round words inside, and soft areas over dashed lines. */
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

/** A smooth line that never goes past its own points, so it cannot show less than nothing. */
function smooth(p: [number, number][]) {
  const m = p.map((q, i) => {
    const a = p[i - 1], b = p[i + 1];
    if (!a || !b) return 0;
    const l = (q[1] - a[1]) / (q[0] - a[0]), r = (b[1] - q[1]) / (b[0] - q[0]);
    return l * r <= 0 ? 0 : (2 * l * r) / (l + r);
  });
  return p.map((q, i) => { if (!i) return `M${q[0]} ${q[1]}`; const a = p[i - 1]!, h = (q[0] - a[0]) / 3; return `C${a[0] + h} ${a[1] + m[i - 1]! * h} ${q[0] - h} ${q[1] - m[i]! * h} ${q[0]} ${q[1]}`; }).join("");
}
export function Area({ series, labels, label }: { series: { values: number[]; color: string }[]; labels: string[]; label: string }) {
  const W = 700, H = 230, L = 34, B = 24, top = Math.max(4, ...series.flatMap((s) => s.values)), step = Math.ceil(top / 4), max = step * 4;
  const x = (i: number) => L + (i * (W - L - 8)) / Math.max(1, labels.length - 1), y = (v: number) => 8 + (1 - v / max) * (H - B - 8);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={label}>
      <defs>{series.map((s, n) => <linearGradient key={n} id={`area-${n}`} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor={s.color} stopOpacity=".62" /><stop offset="1" stopColor={s.color} stopOpacity=".04" /></linearGradient>)}</defs>
      {[0, 1, 2, 3, 4].map((n) => <g key={n}><line x1={L} x2={W - 8} y1={y(n * step)} y2={y(n * step)} stroke="#56555f" strokeDasharray="5 5" /><text x={L - 10} y={y(n * step) + 3} textAnchor="end">{n * step}</text></g>)}
      {series.map((s, n) => { const line = smooth(s.values.map((v, i) => [x(i), y(v)])); return <g key={n}><path d={`${line}L${x(s.values.length - 1)} ${y(0)}L${x(0)} ${y(0)}Z`} fill={`url(#area-${n})`} /><path d={line} fill="none" stroke={s.color} strokeWidth="2.6" vectorEffect="non-scaling-stroke" /></g>; })}
      {labels.map((l, i) => <text key={i} x={x(i)} y={H - 4} textAnchor="middle">{l}</text>)}
    </svg>
  );
}
