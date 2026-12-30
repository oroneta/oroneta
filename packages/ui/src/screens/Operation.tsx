import type { Drone, OrderOp, OrderRequest, RadioHop, Rehearsal, Snapshot } from "@oroneta/contract";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { ago, degrees, duration, latency, metres, ORDER_TONE, pct } from "../lib/format";
import { dist } from "../lib/geo";
import { trail } from "../lib/hops";
import { offersFor, RADII, type Offer } from "../lib/offers";
import { airLimit, kept, missing, NEEDS_POINT, orderDrones, orderKey, queue, undecided } from "../lib/state";
import { showSelected } from "../map/actions";
import { MapView, theMap } from "../map/MapView";
import { canStep, clearSelection, compose, flying, focusOn, hold, nodeName, onHops, placeOf, openCamera, selectDrones, stepBy, obeys, takeOver, toast, toggleDrone, useCanAct, useIsOperator, useStore } from "../store";
import { Charge, DroneGlyph, ModePill, Pill, Row, modelLabel } from "../ui/bits";
import { Icon, type IconName } from "../ui/Icon";
import { photoOf } from "../ui/photo";
import type { Seen } from "../view/eye";
import { Hud } from "../view/Hud";
import { Picture, pictureFrom } from "../view/Picture";
import { StepPad } from "./StepPad";
import { AlertBar } from "./Decide";
import { IncidentCard, IncidentLine } from "./Incidents";
import { EventLog, FleetList } from "./Watch";

/** The part of the map that panels leave free. */
const WIDE = 1500;
function useWidth() {
  const [w, setW] = useState(innerWidth);
  useEffect(() => { const f = () => setW(innerWidth); addEventListener("resize", f); return () => removeEventListener("resize", f); }, []);
  return w;
}
/** full: the header and the panels float over the map. */
export function usePad(full = false) {
  const w = useWidth(), wide = useStore((s) => !!s.stepping);
  // The panel, and half the name of a tower that stands at the edge. The step pad needs its full width on a small screen too: `.side:has(.stepper)` in styles.css.
  const right = w < 1100 ? (wide ? 420 : 378) : full && w >= WIDE ? 490 : 424;
  return useMemo(() => (w < 760 ? { top: 24, right: 24, bottom: 30, left: 56 } : full ? { top: 96, right, bottom: 28, left: w < WIDE ? 64 : 420 } : { top: 28, right, bottom: 28, left: 64 }), [w, full, right]);
}

type Trial = { key: string; result?: Rehearsal; error?: string } | null;

export function Operation({ inPage }: { inPage?: boolean } = {}) {
  const drones = useStore((s) => s.drones), order = useStore((s) => s.compose), focus = useStore((s) => s.focus), sent = useStore((s) => s.sentOrder), stepping = useStore((s) => s.stepping?.drone);
  const operator = useIsOperator(), pad = usePad(!inPage), wide = useWidth() >= WIDE && !inPage;
  const incidents = useStore((s) => s.snap!.incidents), open = useMemo(() => queue(incidents), [incidents]), first = open[0] && focus?.id !== open[0].id ? open[0] : undefined;
  const request = useMemo<OrderRequest | null>(() => {
    if (!order || missing(order.op, drones, !!order.pos)) return null;
    const op = order.op!, there = NEEDS_POINT.has(op);
    return { op, to: { drones: [...drones].sort() }, ...(there && { pos: order.pos }), ...((op === "GO" || op === "ORBIT") && order.alt && { alt: order.alt }), ...(op === "ORBIT" && { radius: order.radius }) };
  }, [order, drones]);
  const trial = useRehearsal(request);
  return (
    <>
      <Said />
      <MapView pad={pad} inPage={inPage} orders={operator} rehearsal={trial?.result ?? null} />
      {wide && <aside className="wing" aria-label={t.nav.fleet}><FleetList /><EventLog /></aside>}
      <aside className="side" aria-label={t.ops.detail}>
        {first && <AlertBar i={first} more={open.length - 1} onOpen={() => { focusOn({ kind: "incident", id: first.id }); showSelected(); }} />}
        {order && operator ? <Composer request={request} trial={trial} />
          : stepping && operator && drones.length === 1 && drones[0] === stepping ? <StepPad key={stepping} id={stepping} />
          : sent ? <Tracker id={sent} />
          : drones.length === 1 ? <DroneCard id={drones[0]!} page={!inPage} />
          : drones.length > 1 ? <ManyCard ids={drones} />
          : focus?.kind === "incident" ? <IncidentCard key={focus.id} id={focus.id} onClose={clearSelection} />
          : focus ? <PlaceCard kind={focus.kind as "sentinel" | "nest" | "vessel"} id={focus.id} /> : null}
        <Queue compact={!!(order || sent || drones.length || focus)} wide={wide} first={first?.id} />
      </aside>
    </>
  );
}

/** Said aloud when it comes: here the alarm bar can already be on screen, or show another one. */
function Said() {
  const incidents = useStore((s) => s.snap!.incidents), known = useRef<Set<string> | null>(null), [said, setSaid] = useState("");
  useEffect(() => {
    const fresh = known.current && incidents.find((i) => undecided(i) && !known.current!.has(i.id));
    known.current = new Set(incidents.filter(undecided).map((i) => i.id));
    if (fresh) setSaid(t.incident.said(t.alert[fresh.class], placeOf(fresh) ?? ""));
  }, [incidents]);
  return <p className="sr" role="alert">{said}</p>;
}
/** Rehearses the order as soon as it is complete, and forgets answers for orders that have changed since. */
function useRehearsal(request: OrderRequest | null): Trial {
  const [trial, setTrial] = useState<Trial>(null);
  const key = request ? orderKey(request) : "";
  useEffect(() => {
    if (!request) { setTrial(null); return; }
    let dead = false;
    const timer = setTimeout(() => {
      api.rehearse(request).then((result) => !dead && setTrial({ key, result }), (e: Error) => !dead && setTrial({ key, error: e.message }));
    }, 180);
    return () => { dead = true; clearTimeout(timer); };
    // The key says everything about the request.
  }, [key]);
  return trial?.key === key ? trial : null;
}

function Queue({ compact, wide, first }: { compact: boolean; wide?: boolean; first?: string }) {
  const incidents = useStore((s) => s.snap!.incidents), focus = useStore((s) => s.focus), hidden = useStore((s) => !!s.snap!.people?.length);
  const open = useMemo(() => queue(incidents), [incidents]);
  const rest = open.filter((i) => i.id !== focus?.id && i.id !== first), empty = open.length > 0 && !rest.length;
  if (compact && !rest.length && !(hidden && !open.length)) return null;
  return (
    <>
      {!empty && <section className="card queue" aria-label={t.ops.queue}>
        <header><h2>{open.length ? first ? t.ops.openMore(rest.length) : t.ops.openCount(open.length) : hidden ? t.ops.unseen : t.ops.calm}</h2>{open.length > 0 && <kbd title={t.ops.next}>N</kbd>}</header>
        {open.length ? <ul>{(compact ? rest.slice(0, 3) : rest).map((i) => <li key={i.id}><IncidentLine i={i} onOpen={() => { focusOn({ kind: "incident", id: i.id }); showSelected(); }} /></li>)}</ul>
          : <p className="quiet">{hidden ? t.ops.unseenText : t.ops.calmText}</p>}
      </section>}
      {!compact && <><Patrols />{!wide && <InTheAir />}</>}
    </>
  );
}
/** What a patrol achieved: "79 % of the last 4 h", "11 of 12 rounds". Amber when it is less than promised. */
export function Kept({ routeId }: { routeId: string }) {
  const w = useStore((s) => s.snap!.patrols?.find((p) => p.routeId === routeId)), now = useStore((s) => s.snap!.now);
  if (!w) return null;
  const k = kept(w, now);
  return <small className={`kept ${k.low ? "low" : ""}`} title={k.low ? t.patrol.low : undefined}>{k.text}{k.more && <span className={w.emptySince === undefined ? "" : "empty"}> · {k.more}</span>}{k.why && <span className="why">{k.why}</span>}</small>;
}
function Patrols() {
  const routes = useStore((s) => s.snap!.routes), watched = useStore((s) => s.snap!.patrols);
  const list = routes.filter((r) => watched?.some((w) => w.routeId === r.id));
  if (!list.length) return null;
  return (
    <section className="card patrols" aria-label={t.patrol.label}>
      <header title={t.patrol.hint}><h2>{t.patrol.label}</h2></header>
      <ul>{list.map((r) => <li key={r.id}><button type="button" className="line" title={t.patrol.show(r.name)} onClick={() => theMap.current?.show(r.points.map((p) => p.pos))}><span><strong>{r.name}</strong><Kept routeId={r.id} /></span></button></li>)}</ul>
    </section>
  );
}
const DroneLine = ({ d, onClick, title, extra }: { d: Drone; onClick(): void; title?: string; extra?: string }) => (
  <button type="button" className="line drone-line" title={title} onClick={onClick}><DroneGlyph model={d.model} size={24} /><span><strong>{d.name}</strong>{extra ? <small>{extra}</small> : <ModePill d={d} />}</span><Charge d={d} /></button>
);
function InTheAir() {
  const all = useStore((s) => s.snap!.drones), operator = useIsOperator();
  const up = all.filter((d) => d.mode !== "nest"), air = useStore((s) => airLimit(s.snap!)), note = useStore((s) => s.snap!.site.maxDronesNote);
  return (
    <section className="card air" aria-label={t.ops.outLabel}>
      <header><h2>{t.ops.out(up.length)}</h2><span className="quiet">{t.ops.of(all.length)}</span></header>
      {air && <p className="quiet" title={note}>{air}</p>}
      {up.length ? <ul>{up.map((d) => <li key={d.id}><DroneLine d={d} onClick={() => selectDrones([d.id])} /></li>)}</ul> : operator && <p className="quiet">{t.ops.howTo}</p>}
    </section>
  );
}

/** Hold is first: it is the one that somebody needs in a hurry. */
const OPS: { op: OrderOp; icon: IconName; key: string }[] = [
  { op: "HOLD", icon: "hold", key: "H" }, { op: "GO", icon: "goto", key: "G" }, { op: "LOOK", icon: "look", key: "L" }, { op: "ORBIT", icon: "orbit", key: "O" }, { op: "RETURN", icon: "back", key: "R" },
];
/** Hold goes at once, without a rehearsal: it only stops who is flying. The others open the order. */
function OpButtons({ ids, value, disabled }: { ids: string[]; value?: OrderOp | null; disabled?: boolean }) {
  const up = useStore((s) => s.snap!.drones.some((d) => ids.includes(d.id) && flying(d) && obeys(d)));
  return (
    <div className="ops" role="group" aria-label={t.ops.order}>
      {OPS.map((o) => { const stop = o.op === "HOLD"; return <button key={o.op} type="button" className={stop ? "stop" : undefined} aria-pressed={value === undefined || stop ? undefined : value === o.op} disabled={disabled || (stop && !up)} title={`${t.op[o.op]} (${o.key})`} onClick={() => (stop ? void hold(ids) : compose({ op: o.op }))}><Icon name={o.icon} />{t.op[o.op]}</button>; })}
    </div>
  );
}
const CloseButton = ({ label = t.common.close, onClick }: { label?: string; onClick(): void }) => <button type="button" className="icon-btn" aria-label={label} onClick={onClick}><Icon name="close" /></button>;

function Composer({ request, trial }: { request: OrderRequest | null; trial: Trial }) {
  const order = useStore((s) => s.compose)!, ids = useStore((s) => s.drones), snap = useStore((s) => s.snap!), canAct = useCanAct();
  const [busy, setBusy] = useState(false);
  const need = missing(order.op, ids, !!order.pos), result = trial?.result;
  const near = useMemo(() => {
    if (ids.length || !order.pos) return [];
    const eta = (d: Drone) => dist(d.pos, order.pos!) / (snap.models.find((m) => m.code === d.model)?.cruise_ms ?? 10);
    return snap.drones.filter((d) => d.link.lastHeard > 0 && d.mode !== "fault" && d.mode !== "lost" && obeys(d) && d.spareMin > 0).sort((a, b) => eta(a) - eta(b)).slice(0, 5);
  }, [ids, order.pos, snap]);
  const cannot = result?.perDrone.filter((r) => !r.ok) ?? [];
  const send = async () => {
    if (!request) return;
    setBusy(true);
    try { const o = await api.order(request); useStore.setState({ compose: null, sentOrder: o.id }); }
    catch (e) { toast((e as Error).message, "bad"); }
    setBusy(false);
  };
  return (
    <section className="card composer selected" aria-label={t.ops.newOrder}>
      <header><h2>{t.ops.newOrder}</h2><CloseButton label={t.ops.cancelOrder} onClick={() => compose(null)} /></header>
      {ids.length > 0 && <div className="chips">{ids.map((id) => <button key={id} type="button" className="chip" aria-label={t.ops.remove(nodeName(snap, id))} onClick={() => toggleDrone(id)}>{nodeName(snap, id)}<Icon name="close" size={12} /></button>)}</div>}
      <OpButtons ids={ids} value={order.op} disabled={!canAct} />
      {!ids.length && near.length > 0 && (
        <div className="near"><p>{t.ops.whichDrone}</p>
          {near.map((d) => <DroneLine key={d.id} d={d} extra={t.ops.away(metres(dist(d.pos, order.pos!)))} onClick={() => toggleDrone(d.id)} />)}
        </div>
      )}
      {order.op === "GO" || order.op === "ORBIT" ? (
        <div className="params">
          <label>{t.ops.altitude}<select value={order.alt ?? ""} onChange={(e) => compose({ alt: e.target.value ? Number(e.target.value) : undefined })}><option value="">{t.ops.ownAltitude}</option>{[15, 30, 45, 60, 80, 100, 120].filter((a) => a <= snap.site.maxAltM).map((a) => <option key={a} value={a}>{metres(a)}</option>)}</select></label>
          {order.op === "ORBIT" && <label>{t.ops.radius}<select value={order.radius} onChange={(e) => compose({ radius: Number(e.target.value) })}>{RADII.map((r) => <option key={r} value={r}>{metres(r)}</option>)}</select></label>}
        </div>
      ) : null}
      {need ? <p className="hint">{need}</p> : (
        <div className="trial" aria-live="polite">
          <h3>{t.ops.rehearsal}</h3>
          {trial?.error ? <p className="bad-text">{trial.error}</p> : !result ? <p className="quiet">{t.ops.working}</p> : (
            <ul>{result.perDrone.map((r) => (
              <li key={r.drone} className={r.ok ? "" : "no"}>
                <strong>{nodeName(snap, r.drone)}</strong>
                {r.ok ? <span>{t.ops.arrives(metres(r.distanceM), duration(r.etaS))}<small>{t.ops.uses(pct(r.batteryUse), pct(r.batteryLeft))}</small></span> : <span>{r.reasons.join(" ") || t.ops.cannot}</span>}
              </li>))}</ul>
          )}
          {result && !result.ok && ids.length === 1 && request?.pos && <Offers request={request} />}
        </div>
      )}
      <footer className="actions">
        {cannot.length > 0 && cannot.length < ids.length && <button type="button" onClick={() => { const no = new Set(cannot.map((c) => c.drone)); useStore.setState({ drones: ids.filter((i) => !no.has(i)) }); }}>{t.ops.dropCannot}</button>}
        <button type="button" className="primary" disabled={!canAct || !result?.ok || busy} onClick={send}>{busy ? t.ops.sending : t.ops.send}</button>
      </footer>
    </section>
  );
}

/** The drone cannot do that: what can be done instead, already rehearsed, one click away. */
function Offers({ request }: { request: OrderRequest }) {
  const [found, setFound] = useState<Offer[] | null>(null), snap = useStore((s) => s.snap!), key = orderKey(request);
  useEffect(() => {
    let dead = false;
    setFound(null);
    offersFor(request, useStore.getState().snap!, api.rehearse, () => dead).then((o) => { if (!dead) setFound(o); }, () => { if (!dead) setFound([]); });
    return () => { dead = true; };
    // The key says everything about the request.
  }, [key]);
  if (!found) return <p className="quiet">{t.ops.looking}</p>;
  if (!found.length) return <p>{t.ops.nothing}</p>;
  const take = (o: Offer) => { if (o.kind === "radius") compose({ radius: o.radius }); else if (o.kind === "point") compose({ pos: o.pos }); else { useStore.setState({ drones: [o.drone] }); } };
  return (
    <div className="offers"><p>{t.ops.instead}</p>
      {found.map((o) => <button key={o.kind} type="button" onClick={() => take(o)}>{o.kind === "radius" ? t.ops.offerRadius(metres(o.radius)) : o.kind === "point" ? t.ops.offerPoint(metres(o.awayM)) : t.ops.offerDrone(nodeName(snap, o.drone), metres(o.awayM))}</button>)}
    </div>
  );
}

/** Follows an order that has been sent: status, the radio path the server reported and each answer. */
function Tracker({ id }: { id: string }) {
  const order = useStore((s) => s.snap!.orders.find((o) => o.id === id)), snap = useStore((s) => s.snap!);
  const [hops, setHops] = useState<RadioHop[]>([]);
  useEffect(() => { setHops([]); return onHops((h) => { const mine = h.filter((x) => x.kind === "order" && x.ok); if (mine.length) setHops((o) => [...o, ...mine].slice(-300)); }); }, [id]);
  if (!order) return <section className="card selected"><p className="quiet">{t.ops.sending}</p></section>;
  const to = orderDrones(order, snap.drones.map((d) => d.id)), answers = new Map(order.replies.map((r) => [r.drone, r]));
  return (
    <section className="card tracker selected" aria-label={t.ops.sent}>
      <header><h2>{t.op[order.op]} · {to.length === 1 ? nodeName(snap, to[0]!) : t.ops.to(to.length)}</h2><CloseButton onClick={() => useStore.setState({ sentOrder: null })} /></header>
      <p className="status"><Pill tone={ORDER_TONE[order.status]}>{t.orderStatus[order.status]}</Pill><span className="quiet">{t.ops.answered(answers.size, to.length)} · {ago(order.at, snap.now)}</span></p>
      <ul className="answers">
        {[...to].sort((a, b) => Number(answers.has(a)) - Number(answers.has(b))).map((d) => {
          const r = answers.get(d), path = to.length <= 4 ? trail(hops, d) : [];
          return (
            <li key={d}>
              <div><strong>{nodeName(snap, d)}</strong>{r ? <span>{r.result}<small>{r.latencyMs > 0 && `${latency(r.latencyMs)} · `}{t.ops.hops(r.hops)}</small></span> : <span className="quiet">{order.status === "expired" ? t.ops.noAnswer : t.ops.waiting}</span>}</div>
              {path.length > 1 && <p className="trail">{path.map((n, i) => <span key={n}>{i > 0 && <Icon name="arrow" size={11} />}{nodeName(snap, n)}</span>)}</p>}
            </li>
          );
        })}
      </ul>
      <p className="quiet">{t.ops.swallow}</p>
    </section>
  );
}

/** Straight to its nest at cruising speed: what the way home takes at least. */
export const homeS = (d: Drone, s: Snapshot) => { const n = s.site.nests.find((x) => x.id === d.homeNest), m = s.models.find((x) => x.code === d.model); return n && m ? { m: dist(d.pos, n.pos), s: dist(d.pos, n.pos) / m.cruise_ms } : null; };
export const Fig = ({ label, children, unit, tone, title }: { label: string; children: ReactNode; unit?: string; tone?: string; title?: string }) => <div className={`fig ${tone ?? ""}`} title={title}><small>{label}</small><b>{children}{unit && <em>{unit}</em>}</b></div>;
export function DroneFigures({ d }: { d: Drone }) {
  const snap = useStore((s) => s.snap!), home = homeS(d, snap), known = d.link.lastHeard > 0, out = d.mode !== "nest", c = t.card;
  return (
    <div className="figs">
      <Fig label={c.battery} unit="%" tone={known && d.battery < 20 ? "bad" : known && d.battery < 35 ? "warn" : ""}>{known ? Math.round(d.battery) : "–"}</Fig>
      <Fig label={c.left} unit="min" tone={known && out && d.spareMin <= 0 ? "bad" : ""}>{known ? Math.max(0, Math.floor(d.spareMin)) : "–"}</Fig>
      {out && home ? <Fig label={c.home}>{duration(home.s)}</Fig> : <Fig label={t.ops.nest} tone="word">{nodeName(snap, d.homeNest).replace(/^Nest /, "")}</Fig>}
      <Fig label={c.signal} unit="dB" title={c.snr}>{d.link.via ? Math.round(d.link.snr) : "–"}</Fig>
    </div>
  );
}
/** The live picture of a drone with its marks. */
export function DroneEye({ d, small = true }: { d: Drone; small?: boolean }) {
  const pic = pictureFrom("drone", d.id), camera = useStore((s) => s.camera), [seen, setSeen] = useState<Seen | null>(null), onView = useCallback((v: Seen) => setSeen(v), []);
  return (
    <div className="eye">
      {pic.ok && !camera ? <Picture kind="drone" id={d.id} fps={15} onView={onView}><Hud seen={seen} speed={d.speed} alt={d.alt} small={small} /></Picture> : <p className="picture-note"><Icon name="camera" size={22} />{pic.why}</p>}
      {pic.ok && <button type="button" className="eye-open" aria-label={t.xray.camera} title={`${t.xray.camera} (C)`} onClick={() => openCamera({ kind: "drone", id: d.id })}><Icon name="frame" size={16} /></button>}
    </div>
  );
}
function DroneCard({ id, page }: { id: string; page?: boolean }) {
  const snap = useStore((s) => s.snap!), d = snap.drones.find((x) => x.id === id), operator = useIsOperator(), canAct = useCanAct(), me = useStore((s) => s.user?.email), [taking, setTaking] = useState(false);
  if (!d) return null;
  const mine = d.manual?.by === me, quiet = snap.now - d.link.lastHeard, route = snap.routes.find((r) => r.id === d.routeId), doing = d.duty ?? route?.name;
  return (
    <section className="card selected drone-card" aria-label={d.name}>
      <header><div><h2>{d.name}</h2><small>{modelLabel(d.model)}</small><ModePill d={d} /></div><img src={photoOf(d.model)} alt={t.card.photo(modelLabel(d.model))} /><CloseButton onClick={clearSelection} /></header>
      {d.pilot && <p className="notice" role="status"><strong>{t.ops.pilot(d.name, duration(Math.max(0, snap.now - d.pilot.since) / 1000))}</strong></p>}
      {d.besideNest && <p className="notice" role="alert"><strong>{t.ops.beside(d.name, nodeName(snap, d.homeNest), ago(d.besideNest.since, snap.now))}</strong></p>}
      {d.notSeeing && <p className="notice" role="alert"><strong>{d.notSeeing.text}</strong></p>}
      {[d.link.warning, d.charge?.fault].map((x) => x && <p key={x} className="notice">{x}</p>)}
      {d.manual && <p className="notice">{mine ? t.steps.mine : t.steps.other(nodeName(snap, d.manual.by))}</p>}
      {d.manualEnded && !d.manual && <p className="notice">{d.manualEnded.why}</p>}
      {d.link.lastHeard > 0 && quiet > 10_000 && d.mode !== "nest" && <p className="notice">{t.ops.silent(d.name, duration(quiet / 1000))}</p>}
      <DroneFigures d={d} />
      {d.mode !== "nest" && <DroneEye d={d} />}
      {operator && obeys(d) && <OpButtons ids={[id]} disabled={!canAct} />}
      <div className="actions left">{operator && canStep(d) && !d.manual && <button type="button" className="primary" disabled={!canAct || taking} title={`${t.steps.takeText} (T)`} onClick={() => { setTaking(true); void takeOver(id).finally(() => setTaking(false)); }}><Icon name="hold" size={16} />{t.steps.take}</button>}{operator && canStep(d) && <button type="button" disabled={!canAct || (!!d.manual && !mine)} title="M" onClick={() => stepBy(id)}><Icon name="pad" size={16} />{t.steps.open}</button>}<button type="button" onClick={showSelected}><Icon name="frame" size={16} />{t.ops.centre}</button>{page && <button type="button" onClick={() => { location.hash = `/fleet/${encodeURIComponent(d.id)}`; }}><Icon name="fleet" size={16} />{t.card.page}</button>}</div>
      <dl className="pairs">
        {doing && <Row label={t.card.doing}>{doing}</Row>}
        <Row label={t.card.via}>{d.link.via ? `${nodeName(snap, d.link.via)} · ${t.ops.hops(d.link.hops)}` : t.common.nobody}</Row>
      </dl>
    </section>
  );
}
function ManyCard({ ids }: { ids: string[] }) {
  const all = useStore((s) => s.snap!.drones), operator = useIsOperator(), canAct = useCanAct();
  const list = all.filter((d) => ids.includes(d.id)), byHand = list.filter((d) => d.pilot).length;
  return (
    <section className="card selected" aria-label={t.ops.chosen(list.length)}>
      <header><h2>{t.ops.chosen(list.length)}</h2><CloseButton label={t.ops.dropAll} onClick={clearSelection} /></header>
      {byHand > 0 && <p className="notice">{t.ops.pilots(byHand)}</p>}
      {operator && list.some(obeys) && <OpButtons ids={ids} disabled={!canAct} />}
      <ul className="many">{list.map((d) => <li key={d.id}><DroneLine d={d} title={t.ops.dropOne} onClick={() => toggleDrone(d.id)} /></li>)}</ul>
    </section>
  );
}
function PlaceCard({ kind, id }: { kind: "sentinel" | "nest" | "vessel"; id: string }) {
  const snap = useStore((s) => s.snap!), close = <CloseButton onClick={clearSelection} />;
  if (kind === "sentinel") {
    const x = snap.site.sentinels.find((s) => s.id === id);
    if (!x) return null;
    const heard = snap.drones.filter((d) => d.link.via === id && flying(d));
    return (
      <section className="card selected" aria-label={x.name}>
        <header><div><h2>{x.name}</h2><small>{x.id} · {t.ops.tall(metres(x.heightM))}</small></div>{close}</header>
        <p className="status"><Pill tone={x.online ? "ok" : "bad"}>{x.online ? t.ops.working_ : t.ops.down}</Pill>{x.online && <Pill tone={x.internet ? "idle" : "warn"}>{x.internet ? t.ops.network : t.ops.noNetwork}</Pill>}</p>
        {x.online && !x.internet && <p className="notice">{t.ops.byRadio}</p>}
        <dl><Row label={t.ops.airtime}>{pct(x.dutyPct, 2)}</Row><Row label={t.ops.hears}>{t.list(x.neighbours.map((n) => nodeName(snap, n).replace("Centinela ", ""))) || t.ops.noTower}</Row><Row label={t.ops.serves}>{t.list(heard.map((d) => d.name)) || t.common.nobody}</Row></dl>
        <div className="actions left"><button type="button" disabled={!pictureFrom("sentinel", id).ok} onClick={() => openCamera({ kind: "sentinel", id })}><Icon name="camera" size={16} />{t.ops.camera360}</button></div>
      </section>
    );
  }
  if (kind === "nest") {
    const n = snap.site.nests.find((s) => s.id === id);
    if (!n) return null;
    const inside = new Set(n.occupants ?? (n.occupant ? [n.occupant] : [])), here = snap.drones.filter((d) => inside.has(d.id));
    return (
      <section className="card selected" aria-label={n.name}>
        <header><div><h2>{n.name}</h2><small>{n.id} · {t.ops.size(n.size)}{n.indoor && ` · ${t.ops.indoor}`}</small></div>{close}</header>
        <p className="status"><Pill tone={n.online ? "ok" : "bad"}>{n.online ? t.ops.working_ : t.ops.offline}</Pill>{n.charging && <Pill tone="info">{t.ops.charging}</Pill>}{n.video && <Pill tone="idle">{t.ops.videoHere}</Pill>}</p>
        {n.shells && <dl>{n.shells.map((s, i) => <Row key={i} label={n.shells!.length > 1 ? `${t.ops.shell} ${i + 1}` : t.ops.shell}><Pill tone={s === null || s === "stuck" ? "warn" : s === "closed" ? "idle" : "info"}>{s === null ? t.ops.shellUnknown : t.ops.shells[s]}</Pill></Row>)}</dl>}
        {!n.places && n.shells?.includes("stuck") && <p className="notice">{t.ops.shellStuck}</p>}
        {n.places?.filter((p) => p.why || !p.online).map((p) => <p key={p.bay} className="notice">{t.ops.place(p.bay + 1)}: {p.why ?? t.ops.offline}</p>)}
        {here.length ? <ul className="many">{here.map((d) => <li key={d.id}><DroneLine d={d} onClick={() => selectDrones([d.id])} /></li>)}</ul> : <p className="quiet">{t.ops.nobodyHome}</p>}
      </section>
    );
  }
  const b = snap.vessels.find((s) => s.id === id);
  if (!b) return null;
  return (
    <section className="card selected" aria-label={b.name}>
      <header><div><h2>{b.name}</h2><small>{b.id}</small></div>{close}</header>
      <dl><Row label={t.ops.length}>{metres(b.lengthM)}</Row><Row label={t.ops.heading}>{degrees(b.heading)}</Row></dl>
    </section>
  );
}
