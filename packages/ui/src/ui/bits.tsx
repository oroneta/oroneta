import type { Drone, ModelCode } from "@oroneta/contract";
import { useEffect, useRef, useState, type InputHTMLAttributes, type ReactNode } from "react";
import { t } from "../i18n";
import { MODE_TONE, MODEL_NAME, pct, type Tone } from "../lib/format";
import { DRONE_GLYPH, NOSE } from "../map/glyphs";
import { Icon } from "./Icon";

const BIRD = ["M805.544 457.74C647.731 584.586 504.284 634.297 187 703C302.718 647.783 366.889 616.38 464.626 549.803C345.126 535.379 296.655 506.184 216.489 446.952C445.304 484.924 574.147 491.806 805.544 457.74Z",
  "M604.189 465.549C508.033 407.637 446.118 366.194 391.263 288C404.923 374.519 424.92 416.511 470.895 465.837C515.163 467.802 558.572 467.735 604.189 465.549ZM619.523 474.755C571.718 477.494 526.619 477.96 480.872 476.253C483.261 478.686 485.713 481.144 488.23 483.633L624.296 477.613C622.696 476.656 621.105 475.703 619.523 474.755Z"];
export const Tile = ({ size = 26 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 992 992" aria-hidden="true"><rect width="992" height="992" rx="300" fill="#fff" />{BIRD.map((d) => <path key={d} d={d} fill="#000" />)}</svg>
);
export const Swallow = ({ size = 22 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="170 270 660 450" aria-hidden="true">{BIRD.map((d) => <path key={d} d={d} fill="currentColor" />)}</svg>
);
/** The wordmark fades out letter by letter, as in the original. */
export const Wordmark = () => (
  <span className="wordmark" role="img" aria-label="Oroneta">{[..."ORONETA"].map((l, i) => <span key={i} aria-hidden="true" style={{ opacity: [1, 1, 1, 1, 0.88, 0.7, 0.5][i] }}>{l}</span>)}</span>
);
export const DroneGlyph = ({ model, size }: { model: ModelCode; size?: number }) => {
  const g = DRONE_GLYPH[model], px = size ?? g.px;
  return <svg className="drone-glyph" width={px} height={px} viewBox="-25 -25 50 50" fill="none" stroke="currentColor" strokeWidth={(1.5 * 50) / px} strokeLinejoin="round" strokeLinecap="round" aria-hidden="true"><path d={g.path} /><path d={NOSE} fill="currentColor" stroke="none" /></svg>;
};
export const Pill = ({ tone, children }: { tone: Tone; children: ReactNode }) => <span className={`pill ${tone}`}>{children}</span>;
export const ModePill = ({ d }: { d: Drone }) => (d.pilot ? <Pill tone="info">{t.fleet.byHand}</Pill> : <Pill tone={MODE_TONE[d.mode]}>{t.mode[d.mode]}</Pill>);
export const Battery = ({ value }: { value: number }) => (
  <span className={`battery ${value < 20 ? "bad" : value < 35 ? "warn" : ""}`}><i aria-hidden="true"><b style={{ width: `${Math.max(3, Math.min(100, value))}%` }} /></i>{pct(value)}</span>
);
/** Before a drone has spoken for the first time its figures are not zero, they are unknown. */
export const Charge = ({ d }: { d: Drone }) => (d.link.lastHeard ? <Battery value={d.battery} /> : <span className="battery quiet" title={t.fleet.unknown}>–</span>);
/** A password that can be looked at while it is written: a long one typed twice in the dark is typed wrong. */
export function Password({ value, onChange, ...rest }: { value: string; onChange(v: string): void } & Omit<InputHTMLAttributes<HTMLInputElement>, "value" | "onChange" | "type">) {
  const [on, setOn] = useState(false);
  return <span className="password"><input {...rest} type={on ? "text" : "password"} value={value} onChange={(e) => onChange(e.target.value)} /><button type="button" aria-pressed={on} onClick={() => setOn(!on)}>{on ? t.people.hide : t.people.show}</button></span>;
}
export const Row = ({ label, children }: { label: string; children: ReactNode }) => <div className="row"><dt>{label}</dt><dd>{children}</dd></div>;
export const Empty = ({ title, children }: { title: string; children?: ReactNode }) => <div className="empty"><strong>{title}</strong>{children && <div>{children}</div>}</div>;
export const modelLabel = (m: ModelCode) => `${MODEL_NAME[m]} · ${m}`;

/** keep: only a button inside closes it, for what is shown once. The focus goes to what is marked data-first, or to the first field, and at the end back to what opened it. */
export function Dialog({ title, onClose, children, wide, keep }: { title: string; onClose(): void; children: ReactNode; wide?: boolean; keep?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!, back = document.activeElement as HTMLElement | null;
    if (!d.open) d.showModal();
    d.querySelector<HTMLElement>("[data-first],input,select,textarea")?.focus();
    return () => { d.close(); if (back?.isConnected && back !== document.body) back.focus({ preventScroll: true }); };
  }, []);
  return (
    <dialog ref={ref} className={wide ? "wide" : ""} aria-label={title} onCancel={(e) => { e.preventDefault(); if (!keep) onClose(); }} onClick={(e) => { if (e.target === ref.current && !keep) onClose(); }}>
      <div className="dialog-in">
        <header><h2>{title}</h2>{!keep && <button type="button" className="icon-btn" aria-label={t.common.close} onClick={onClose}><Icon name="close" /></button>}</header>
        {children}
      </div>
    </dialog>
  );
}
