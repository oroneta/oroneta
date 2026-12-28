import type { Incident } from "@oroneta/contract";
import { useEffect, useRef, useState, type FormEvent, type RefObject } from "react";
import { decideSoon, undoDecision } from "../decisions";
import { t } from "../i18n";
import { api } from "../lib/api";
import { ago, clock, confidence, duration } from "../lib/format";
import { agreed, canCheck, isOpen, queue, statusOf, undecided } from "../lib/state";
import { focusOn, nodeName, openCamera, placeOf, toast, useCanAct, useIsOperator, useNow, useStore } from "../store";
import { Icon } from "../ui/Icon";

const w = t.incident;
/** Runs one call at a time, and says how it went. */
export function useRun() {
  const [busy, setBusy] = useState(false);
  const run = async (f: () => Promise<unknown>, done: string) => {
    setBusy(true);
    try { await f(); toast(done, "ok"); return true; } catch (e) { toast((e as Error).message, "bad"); return false; } finally { setBusy(false); }
  };
  return [busy, run] as const;
}

/** Who is on it. While a drone is on its way, how long it still takes, counted here. */
export function Attending({ i }: { i: Incident }) {
  const snap = useStore((s) => s.snap!), now = useNow(), who = i.arrives && nodeName(snap, i.arrives.drone), s = i.arrives ? (i.arrives.at - now) / 1000 : 0;
  return <>{!who ? w.attending(i.assigned.map((d) => nodeName(snap, d))) : s > 1 ? w.arriving(who, duration(s)) : w.arrived(who)}</>;
}
const burns = (i: Incident) => i.class === "fire" || i.class === "smoke" || i.class === "hotspot";
/** What a person can do with an incident now: decide, undo, keep the drone there, close, open again. It stays at the bottom of its card, in view. */
export function Decision({ i, camera }: { i: Incident; /** What to open for "Open camera". */ camera?(): void }) {
  const canAct = useCanAct(), operator = useIsOperator(), pending = useStore((s) => s.pending[i.id]), unsent = useStore((s) => s.unsent[i.id]), now = useNow();
  const [note, setNote] = useState<string | null>(null), [busy, run] = useRun(), foot = useRef<HTMLElement>(null), card = useRef<Element | null>(null);
  const phase = !isOpen(i) ? "over" : !undecided(i) ? "going" : pending ? "waits" : "open", was = useRef({ phase, state: pending?.state });
  // The button that was pressed is gone. Who uses the keyboard goes on from here: at the same button after Undo, at the title after a decision.
  useEffect(() => {
    const from = was.current;
    was.current = { phase, state: pending?.state };
    if (from.phase !== phase && phase !== "waits" && document.activeElement === document.body) (phase === "open" && from.phase === "waits" ? foot.current?.querySelector<HTMLElement>(`[data-go="${from.state}"]`) : card.current?.querySelector<HTMLElement>("h2"))?.focus({ preventScroll: true });
    card.current = foot.current?.closest(".incident,.camera") ?? card.current;
  });
  if (phase === "over") return i.state !== "dismissed" || !operator ? null : (
    <footer ref={foot} className="decide again" aria-label={w.decision}>
      {i.quietUntil !== undefined && i.quietUntil > now && <p>{burns(i) ? w.quietFireUntil(clock(i.quietUntil)) : w.quietUntil(clock(i.quietUntil))}</p>}
      <button type="button" disabled={!canAct || busy} onClick={() => void run(() => api.reopen(i.id), w.reopened)}><Icon name="undo" size={16} />{w.reopen}</button>
    </footer>
  );
  if (phase === "going") return <Going i={i} camera={camera} foot={foot} />;
  if (!operator) return null;
  if (pending) return (
    <footer ref={foot} className="decide going" aria-label={w.decision}>
      <Countdown until={pending.until} text={pending.sending ? null : t.decide.going[pending.state]} />
      {!pending.sending && <button type="button" autoFocus onClick={() => undoDecision(i.id)}><Icon name="undo" size={16} />{t.decide.undo}</button>}
    </footer>
  );
  // The one that Oroneta suggests stands out. The other stays at the far side, so that a hurried hand does not take it.
  const yes = i.proposal === "confirm", no = i.proposal === "dismiss", go = (s: "confirmed" | "dismissed") => decideSoon(i.id, s, note?.trim());
  return (
    <footer ref={foot} className="decide" aria-label={w.decision}>
      {unsent && <p className="notice bad" role="alert"><strong>{t.decide.title}</strong> {unsent}</p>}
      {i.noPicture && <p className="notice no-picture" role="note"><Icon name="camera" size={18} /><strong>{i.noPicture}</strong></p>}
      {i.proposal && <p>{w.proposal[yes && !agreed(i) ? "unsure" : i.proposal]}</p>}
      {note !== null && <label>{w.note}<textarea rows={2} maxLength={500} autoFocus value={note} onChange={(e) => setNote(e.target.value)} /></label>}
      <div className="verdicts"><button type="button" data-go="dismissed" className={no ? "primary" : ""} disabled={!canAct} aria-describedby={`quiet-${i.id}`} onClick={() => go("dismissed")}>{w.falseAlarm}</button>{note === null && <button type="button" className="link" onClick={() => setNote("")}>{w.addNote}</button>}<button type="button" data-go="confirmed" className={yes ? "primary" : ""} disabled={!canAct} onClick={() => go("confirmed")}><Icon name="check" size={16} />{w.confirm}</button></div>
      <p id={`quiet-${i.id}`} className="quiet after">{burns(i) ? w.quietFire : w.quiet}</p>
    </footer>
  );
}
function Countdown({ until, text }: { until: number; text: ((s: number) => string) | null }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), 200); return () => clearInterval(id); }, []);
  // The live region says it once: a voice that counts every second would cover everything else.
  return <p><span role="status" className="sr">{text ? text(5) : t.decide.sending}</span><span aria-hidden="true">{text ? text(Math.max(1, Math.ceil((until - now) / 1000))) : t.decide.sending}</span></p>;
}
/** Confirmed and not over. */
function Going({ i, camera, foot }: { i: Incident; camera?(): void; foot: RefObject<HTMLElement | null> }) {
  const snap = useStore((s) => s.snap!), canAct = useCanAct(), operator = useIsOperator(), now = useNow(), [busy, run] = useRun(), [line, setLine] = useState(""), [closing, setClosing] = useState(false), field = useRef<HTMLInputElement>(null);
  useEffect(() => { if (closing) field.current?.focus(); }, [closing]);
  const left = i.stayUntil ? i.stayUntil - now : 0, who = t.list(i.assigned.map((d) => nodeName(snap, d)));
  const close = (e: FormEvent) => { e.preventDefault(); if (line.trim()) void run(() => api.close(i.id, line.trim()), w.closed); };
  return (
    <footer ref={foot} className="decide" aria-label={w.decision}>
      <p role="status">{!who ? w.goesOn : left > 0 ? w.stays(who, duration(Math.ceil(left / 1000))) : w.coming(who)}{!operator && ` ${w.waitsClose}`}</p>
      {operator && <>
        <div className="verdicts">{who ? <button type="button" disabled={!canAct || busy} onClick={() => void run(() => api.verify(i.id), w.keepFor)}>{w.keep}</button> : canCheck(i) && <button type="button" disabled={!canAct || busy} onClick={() => void run(() => api.verify(i.id), w.looking)}>{w.sendBack}</button>}{camera && <button type="button" onClick={camera}><Icon name="camera" size={16} />{w.openCamera}</button>}</div>
        {!closing && <button type="button" className="unfold" onClick={() => setClosing(true)}>{w.close}…</button>}
        <form className={closing ? "" : "folded"} onSubmit={close}><label>{w.happened}<input ref={field} value={line} maxLength={200} placeholder={w.happenedHint} onChange={(e) => setLine(e.target.value)} /></label><button type="submit" disabled={!canAct || busy || !line.trim()}>{busy ? w.closing : w.close}</button></form>
      </>}
    </footer>
  );
}

/** The most urgent open incident. In Operations it stays on top whatever else is selected. */
export function AlertBar({ i, more, onOpen }: { i: Incident; more: number; onOpen(): void }) {
  const now = useNow(), canAct = useCanAct(), operator = useIsOperator(), place = placeOf(i), [busy, run] = useRun(), s = statusOf(i);
  return (
    <section className={`card alert-bar ${i.state}`} aria-label={w.urgent}>
      <button type="button" className="alert-what" onClick={onOpen}><Icon name="alert" size={26} /><span><strong>{t.alert[i.class]}</strong><small>{[place, ago(i.at, now), i.state === "confirmed" ? s.text : confidence(i.confidence)].filter(Boolean).join(" · ")}</small></span></button>
      {i.assigned.length > 0 && <p><Attending i={i} /></p>}
      {i.noPicture && <p className="no-picture"><Icon name="camera" size={16} />{w.noPicture}</p>}
      <div className="alert-do">{operator && canCheck(i) && <button type="button" disabled={!canAct || busy} onClick={() => void run(() => api.verify(i.id), w.looking)}>{w.verify}</button>}<button type="button" className="primary" onClick={onOpen}>{w.open_}{more > 0 && <kbd title={t.ops.next}>N · {more}</kbd>}</button></div>
    </section>
  );
}
/** The same bar over every other screen, until this person has opened the incident. */
export function Alarm({ open }: { open(id: string): void }) {
  const incidents = useStore((s) => s.snap?.incidents), opened = useStore((s) => s.opened), list = queue(incidents ?? []).filter((i) => undecided(i) && !opened.includes(i.id));
  if (!list[0]) return null;
  return <div className="alarm" role="alert"><AlertBar i={list[0]} more={list.length - 1} onOpen={() => { focusOn({ kind: "incident", id: list[0]!.id }); openCamera(null); open(list[0]!.id); }} /></div>;
}
