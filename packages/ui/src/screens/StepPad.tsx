import type { Order, StepCheck, StepMove, StepRequest } from "@oroneta/contract";
import { useCallback, useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { api, ApiError } from "../lib/api";
import { duration, metres } from "../lib/format";
import { stepPhase, type StepPhase } from "../lib/state";
import { theMap } from "../map/MapView";
import { takeOver, toast, useCanAct, useNow, useStore } from "../store";
import { Charge } from "../ui/bits";
import { Icon, type IconName } from "../ui/Icon";
import { Picture, pictureFrom } from "../view/Picture";

const w = t.steps;
type Size = NonNullable<StepRequest["size"]>;
/** Where each button is on the pad, as you would look at it from above with the drone looking up. */
const MOVES: { move: StepMove; icon: IconName; at: string; key?: string }[] = [
  { move: "turn_left", icon: "undo", at: "tl" }, { move: "forward", icon: "arrow", at: "f", key: "ArrowUp" }, { move: "turn_right", icon: "undo", at: "tr" }, { move: "up", icon: "up", at: "u", key: "PageUp" },
  { move: "left", icon: "arrow", at: "l", key: "ArrowLeft" }, { move: "right", icon: "arrow", at: "r", key: "ArrowRight" }, { move: "back", icon: "arrow", at: "b", key: "ArrowDown" }, { move: "down", icon: "down", at: "d", key: "PageDown" },
];
const PHASES: StepPhase[] = ["sent", "accepted", "moving", "there"];
/** Close enough to see 5 metres. */
const CLOSE_K = 4;
/** The server takes no step from a position older than STEP.oldMs. The pad says so a second earlier, so that nobody presses in vain. */
const WAIT_S = 7;

/** The ring behind the moves: the nose of the drone is always up, so north goes round. */
const Dial = ({ heading }: { heading: number }) => (
  <svg className="dial" viewBox="-100 -100 200 200" aria-hidden="true"><circle r="97" /><circle r="80" className="in" /><circle r="34" className="in" />
    <path className="cut" d="M24-24 56.500-56.500M24 24 56.500 56.500M-24 24-56.500 56.500M-24-24-56.500-56.500" />
    <g transform={`rotate(${-heading})`}>{Array.from({ length: 36 }, (_, i) => <path key={i} transform={`rotate(${i * 10})`} d={`M0-97V${i % 9 ? -92 : -88}`} />)}{["N", "E", "S", "W"].map((l, i) => <text key={l} className={i ? "" : "north"} transform={`rotate(${i * 90}) translate(0 -84)`} y="0">{l}</text>)}</g></svg>
);
/** One drone, one step at a time. The server checks each step before it goes, so a step needs no question. */
export function StepPad({ id }: { id: string }) {
  const d = useStore((s) => s.snap!.drones.find((x) => x.id === id)), stale = useStore((s) => s.conn === "lost"), canAct = useCanAct(), now = useNow();
  const [size, setSize] = useState<Size>(10), [checks, setChecks] = useState<Record<StepMove, StepCheck> | null>(null);
  const [on, setOn] = useState<StepMove | null>(null), [last, setLast] = useState<{ id: string; hold?: boolean } | null>(null), taken = useStore((s) => s.stepping?.taken);
  const [no, setNo] = useState<{ why: string; move?: StepMove; fits?: Size } | null>(null), [sending, setSending] = useState(false);
  const order = useStore((s) => s.snap!.orders.find((o) => o.id === last?.id)), pad = useRef<HTMLDivElement>(null), lock = useRef(false);
  const phase = last ? stepPhase(order, d?.speed ?? 0) : null;
  const waiting = sending || !!d?.manual?.busy || (!!last && !last.hold && !!phase && phase !== "there" && phase !== "failed");
  const heard = d?.link.lastHeard ?? 0, age = Math.max(0, Math.round((now - heard) / 1000)), old = !waiting && age >= WAIT_S;

  useEffect(() => { pad.current?.focus({ preventScroll: true }); const p = useStore.getState().snap?.drones.find((x) => x.id === id)?.pos; if (p) theMap.current?.show([p], CLOSE_K); }, [id]);
  useEffect(() => { if (d) theMap.current?.reveal(d.pos); }, [d?.pos[0], d?.pos[1]]);
  // The checks belong to one position: ask again with each report, and when a step is over.
  useEffect(() => {
    if (waiting || stale) return;
    let dead = false;
    api.steps(id, size).then((c) => { if (!dead) setChecks(c); }, () => { if (!dead) setChecks(null); });
    return () => { dead = true; };
  }, [id, size, heard, waiting, stale]);
  // Taking over is a stop: the pad follows it like Hold.
  useEffect(() => { if (taken) { setLast({ id: taken, hold: true }); setNo(null); } }, [taken]);
  // A pilot took it with the hand controller: nothing to move from here.
  useEffect(() => { if (d?.pilot) useStore.setState({ stepping: null }); }, [d?.pilot]);
  // What was refused for its old position is over when it speaks again.
  useEffect(() => { setNo((n) => (n?.move ? null : n)); }, [heard]);
  const check = on && !waiting && !old ? checks?.[on] : undefined;
  useEffect(() => { useStore.setState((s) => (s.stepping?.drone === id ? { stepping: { drone: id, show: check && on ? { ...check, move: on, from: checks!.turn_left.pos } : null } } : {})); }, [id, check, on, checks]);
  useEffect(() => { if (phase === "failed") setNo({ why: order?.replies.at(-1)?.result ?? w.noAnswer }); }, [phase, order]);

  const go = useCallback(async (move: StepMove, metresOf: Size) => {
    // One at a time, also for two quick clicks before the first answer.
    if (lock.current || waiting || old || !canAct) return;
    const c = checks?.[move];
    if (c && !c.ok && metresOf === size) return setNo({ why: c.reason ?? "", move, fits: c.fits });
    lock.current = true; setSending(true); setNo(null); setLast(null);
    try { const o = await api.step(id, { move, size: metresOf }); setLast({ id: o.id }); }
    catch (e) { setNo({ why: (e as Error).message, move, fits: e instanceof ApiError ? e.fits : undefined }); }
    lock.current = false; setSending(false);
  }, [checks, waiting, old, canAct, id, size]);
  const order_ = async (op: "HOLD" | "RETURN") => {
    try {
      const o: Order = await api.order({ op, to: { drones: [id] } });
      setNo(null);
      if (op === "HOLD") setLast({ id: o.id, hold: true }); else { useStore.setState({ stepping: null, sentOrder: o.id }); }
    } catch (e) { setNo({ why: (e as Error).message }); }
  };
  const give = async () => {
    try { await api.giveBack(id); toast(w.given(d!.name), "ok"); useStore.setState({ stepping: null }); }
    catch (e) { setNo({ why: (e as Error).message }); }
  };
  const key = (e: React.KeyboardEvent) => {
    const m = MOVES.find((x) => x.key === e.key);
    // Holding a key down is still one step. That includes Enter and Space on a button.
    if (e.repeat && (m || e.key === "Enter" || e.key === " ")) return e.preventDefault();
    if (!m || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return;
    e.preventDefault(); e.stopPropagation();
    void go(m.move, size);
  };
  if (!d) return null;
  const pic = pictureFrom("drone", id), refused = no ?? (check && !check.ok ? { why: check.reason ?? "", move: on!, fits: check.fits } : null);
  const left = d.manual ? Math.max(0, d.manual.until - now) / 1000 : 0;
  const say = sending ? w.sending : last?.hold ? (phase === "sent" ? w.phase.sent : phase === "failed" ? "" : w.holding) : phase && phase !== "failed" ? w.phase[phase as Exclude<StepPhase, "failed">] : d.manual?.busy ? w.onWay : "";
  return (
    <section className="card selected stepper" aria-label={w.title(d.name)}>
      <header><h2>{w.title(d.name)}</h2><button type="button" className="icon-btn" aria-label={t.common.close} onClick={() => useStore.setState({ stepping: null })}><Icon name="close" /></button></header>
      <div className="step-eye">{pic.ok ? <Picture kind="drone" id={id} fps={12} /> : <p className="picture-note">{pic.why}</p>}</div>
      <p className="step-facts"><span>{t.ops.altitudeNow} <b>{metres(d.alt)}</b></span><Charge d={d} /><span className={age > 8 ? "old" : ""}>{age < 2 ? w.fresh : w.age(duration(age))}</span></p>
      <div className="step-size"><span id="step-size">{w.size}</span><div className="tabs" role="group" aria-labelledby="step-size">{([5, 10, 25] as const).map((s) => <button key={s} type="button" aria-pressed={s === size} onClick={() => { setSize(s); setNo(null); setChecks(null); }}>{s} m</button>)}</div></div>
      <div ref={pad} className={`pad ${waiting || old ? "waiting" : ""}`} role="group" tabIndex={0} aria-label={w.pad} onKeyDown={key} onPointerLeave={() => setOn(null)}>
        <Dial heading={d.manual?.heading ?? d.heading} />
        {MOVES.map((m) => {
          const c = checks?.[m.move], off = waiting || old || !canAct;
          return <button key={m.move} type="button" className={`${m.at} ${c && !c.ok ? "unfit" : ""}`} style={{ gridArea: m.at }} aria-disabled={off || (c && !c.ok) || undefined} aria-label={`${w.move[m.move]}, ${w.by(m.move, size)}${c && !c.ok ? `. ${c.reason ?? ""}` : ""}`} title={`${w.move[m.move]}, ${w.by(m.move, size)}`}
            onPointerEnter={() => { setOn(m.move); setNo(null); }} onFocus={() => { setOn(m.move); setNo(null); }} onBlur={() => setOn((o) => (o === m.move ? null : o))} onClick={() => void go(m.move, size)}><Icon name={m.icon} size={22} /><small aria-hidden="true">{w.move[m.move]}</small></button>;
        })}
        <button type="button" className="hold" style={{ gridArea: "h" }} disabled={!canAct} onClick={() => void order_("HOLD")}><Icon name="hold" size={22} /><small>{w.hold}</small></button>
      </div>
      {last && !last.hold && phase !== "failed" && <ol className="step-phases" aria-hidden="true">{PHASES.map((p, i) => <li key={p} className={i < PHASES.indexOf(phase as StepPhase) ? "done" : p === phase ? "now" : ""}>{w.phase[p as Exclude<StepPhase, "failed">]}</li>)}</ol>}
      <div className="step-said">
        <p role="status" className={last && !last.hold ? "sr" : "quiet"}>{say}</p>
        {old ? <p className="quiet" role="status">{w.nextReport(d.name)}</p> : refused?.why ? <p className="bad-text" role="alert">{refused.why}{refused.fits && refused.move && refused.fits < size && <button type="button" disabled={waiting || !canAct} onClick={() => void go(refused.move!, refused.fits!)}>{w.smaller(w.move[refused.move], refused.fits)}</button>}</p>
          : <p className="quiet">{d.manual ? w.until(duration(left > 60 ? Math.ceil(left / 60) * 60 : left)) : !last && !sending ? w.before : ""}</p>}
      </div>
      <footer className="actions"><button type="button" disabled={!canAct} onClick={() => void order_("RETURN")}><Icon name="back" size={16} />{w.back}</button>{d.manual ? <button type="button" className="primary" disabled={!canAct} onClick={() => void give()}>{w.give}</button> : <button type="button" className="primary" disabled={!canAct} title={w.takeText} onClick={() => void takeOver(id)}><Icon name="hold" size={16} />{w.take}</button>}</footer>
    </section>
  );
}
