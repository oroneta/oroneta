import type { Drone, OrderOp, OrderRequest, RadioHop, Rehearsal } from "@oroneta/contract";
import { useEffect, useMemo, useState } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { ago, degrees, duration, latency, metres, ORDER_TONE, pct, speed } from "../lib/format";
import { dist } from "../lib/geo";
import { trail } from "../lib/hops";
import { airLimit, kept, missing, NEEDS_POINT, orderDrones, orderKey, queue } from "../lib/state";
import { showSelected } from "../map/actions";
import { MapView, theMap } from "../map/MapView";
import { clearSelection, compose, flying, focusOn, nodeName, onHops, openCamera, selectDrones, toast, toggleDrone, useCanAct, useIsOperator, useStore } from "../store";
import { Charge, DroneGlyph, ModePill, Pill, Row, modelLabel } from "../ui/bits";
import { Icon, type IconName } from "../ui/Icon";
import { pictureFrom } from "../view/Picture";
import { IncidentCard, IncidentLine } from "./Incidents";

/** The part of the map that panels leave free. */
export function usePad() {
  const [w, setW] = useState(innerWidth);
  useEffect(() => { const f = () => setW(innerWidth); addEventListener("resize", f); return () => removeEventListener("resize", f); }, []);
  return useMemo(() => (w < 760 ? { top: 24, right: 24, bottom: 30, left: 56 } : { top: 28, right: w < 1100 ? 336 : 384, bottom: 28, left: 64 }), [w]);
}

type Trial = { key: string; result?: Rehearsal; error?: string } | null;

export function Operation({ inPage }: { inPage?: boolean } = {}) {
  const drones = useStore((s) => s.drones), order = useStore((s) => s.compose), focus = useStore((s) => s.focus), sent = useStore((s) => s.sentOrder);
  const operator = useIsOperator(), pad = usePad();
  const request = useMemo<OrderRequest | null>(() => {
    if (!order || missing(order.op, drones, !!order.pos)) return null;
    const op = order.op!, there = NEEDS_POINT.has(op);
    return { op, to: { drones: [...drones].sort() }, ...(there && { pos: order.pos }), ...((op === "GO" || op === "ORBIT") && order.alt && { alt: order.alt }), ...(op === "ORBIT" && { radius: order.radius }) };
  }, [order, drones]);
  const trial = useRehearsal(request);
  return (
    <>
      <MapView pad={pad} inPage={inPage} orders={operator} rehearsal={trial?.result ?? null} />
      <aside className="side" aria-label={t.ops.detail}>
        {order && operator ? <Composer request={request} trial={trial} />
          : sent ? <Tracker id={sent} />
          : drones.length === 1 ? <DroneCard id={drones[0]!} />
          : drones.length > 1 ? <ManyCard ids={drones} />
          : focus?.kind === "incident" ? <IncidentCard key={focus.id} id={focus.id} onClose={clearSelection} />
          : focus ? <PlaceCard kind={focus.kind as "sentinel" | "nest" | "vessel"} id={focus.id} /> : null}
        <Queue compact={!!(order || sent || drones.length || focus)} />
      </aside>
    </>
  );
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

function Queue({ compact }: { compact: boolean }) {
  const incidents = useStore((s) => s.snap!.incidents), focus = useStore((s) => s.focus);
  const open = useMemo(() => queue(incidents), [incidents]);
  const rest = open.filter((i) => i.id !== focus?.id);
  if (compact && !rest.length) return null;
  return (
    <>
      <section className="card queue" aria-label={t.ops.queue}>
        <header><h2>{open.length ? t.ops.openCount(open.length) : t.ops.calm}</h2>{open.length > 0 && <kbd title={t.ops.next}>N</kbd>}</header>
        {open.length ? <ul>{(compact ? rest.slice(0, 3) : open).map((i) => <li key={i.id}><IncidentLine i={i} onOpen={() => { focusOn({ kind: "incident", id: i.id }); showSelected(); }} /></li>)}</ul>
          : <p className="quiet">{t.ops.calmText}</p>}
      </section>
      {!compact && <><Patrols /><InTheAir /></>}
    </>
  );
}
/** What a patrol achieved: "79 % of the last 4 h", "11 of 12 rounds". Amber when it is less than promised. */
export function Kept({ routeId }: { routeId: string }) {
  const w = useStore((s) => s.snap!.patrols?.find((p) => p.routeId === routeId)), now = useStore((s) => s.snap!.now);
  if (!w) return null;
  const k = kept(w, now);
  return <small className={`kept ${k.low ? "low" : ""}`} title={k.low ? t.patrol.low : undefined}>{k.text}{k.more && <span className={w.emptySince === undefined ? "" : "empty"}> · {k.more}</span>}</small>;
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

const OPS: { op: OrderOp; icon: IconName; key: string }[] = [
  { op: "GO", icon: "goto", key: "G" }, { op: "HOLD", icon: "hold", key: "W" }, { op: "LOOK", icon: "look", key: "L" }, { op: "ORBIT", icon: "orbit", key: "O" }, { op: "RETURN", icon: "back", key: "R" },
];
const OpButtons = ({ value, disabled }: { value?: OrderOp | null; disabled?: boolean }) => (
  <div className="ops" role="group" aria-label={t.ops.order}>
    {OPS.map((o) => <button key={o.op} type="button" aria-pressed={value === undefined ? undefined : value === o.op} disabled={disabled} title={`${t.op[o.op]} (${o.key})`} onClick={() => compose({ op: o.op })}><Icon name={o.icon} />{t.op[o.op]}</button>)}
  </div>
);
const CloseButton = ({ label = t.common.close, onClick }: { label?: string; onClick(): void }) => <button type="button" className="icon-btn" aria-label={label} onClick={onClick}><Icon name="close" /></button>;

function Composer({ request, trial }: { request: OrderRequest | null; trial: Trial }) {
  const order = useStore((s) => s.compose)!, ids = useStore((s) => s.drones), snap = useStore((s) => s.snap!), canAct = useCanAct();
  const [busy, setBusy] = useState(false);
  const need = missing(order.op, ids, !!order.pos), result = trial?.result;
  const near = useMemo(() => {
    if (ids.length || !order.pos) return [];
    const eta = (d: Drone) => dist(d.pos, order.pos!) / (snap.models.find((m) => m.code === d.model)?.cruise_ms ?? 10);
    return snap.drones.filter((d) => d.link.lastHeard > 0 && d.mode !== "fault" && d.mode !== "lost" && d.spareMin > 0).sort((a, b) => eta(a) - eta(b)).slice(0, 5);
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
      <OpButtons value={order.op} disabled={!canAct} />
      {!ids.length && near.length > 0 && (
        <div className="near"><p>{t.ops.whichDrone}</p>
          {near.map((d) => <DroneLine key={d.id} d={d} extra={t.ops.away(metres(dist(d.pos, order.pos!)))} onClick={() => toggleDrone(d.id)} />)}
        </div>
      )}
      {order.op === "GO" || order.op === "ORBIT" ? (
        <div className="params">
          <label>{t.ops.altitude}<select value={order.alt ?? ""} onChange={(e) => compose({ alt: e.target.value ? Number(e.target.value) : undefined })}><option value="">{t.ops.ownAltitude}</option>{[15, 30, 45, 60, 80, 100, 120].filter((a) => a <= snap.site.maxAltM).map((a) => <option key={a} value={a}>{metres(a)}</option>)}</select></label>
          {order.op === "ORBIT" && <label>{t.ops.radius}<select value={order.radius} onChange={(e) => compose({ radius: Number(e.target.value) })}>{[20, 40, 60, 100].map((r) => <option key={r} value={r}>{metres(r)}</option>)}</select></label>}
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
        </div>
      )}
      <footer className="actions">
        {cannot.length > 0 && cannot.length < ids.length && <button type="button" onClick={() => { const no = new Set(cannot.map((c) => c.drone)); useStore.setState({ drones: ids.filter((i) => !no.has(i)) }); }}>{t.ops.dropCannot}</button>}
        <button type="button" className="primary" disabled={!canAct || !result?.ok || busy} onClick={send}>{busy ? t.ops.sending : t.ops.send}</button>
      </footer>
    </section>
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
              {path.length > 1 && <p className="trail">{path.map((n) => nodeName(snap, n)).join(" → ")}</p>}
            </li>
          );
        })}
      </ul>
      <p className="quiet">{t.ops.swallow}</p>
    </section>
  );
}

function DroneCard({ id }: { id: string }) {
  const snap = useStore((s) => s.snap!), d = snap.drones.find((x) => x.id === id), operator = useIsOperator(), canAct = useCanAct();
  if (!d) return null;
  const quiet = snap.now - d.link.lastHeard, pic = pictureFrom("drone", d.id), route = snap.routes.find((r) => r.id === d.routeId);
  return (
    <section className="card selected drone-card" aria-label={d.name}>
      <header><DroneGlyph model={d.model} size={34} /><div><h2>{d.name}</h2><small>{modelLabel(d.model)} · {d.dic}</small></div><CloseButton onClick={clearSelection} /></header>
      <p className="status"><ModePill d={d} /><Charge d={d} /></p>
      {d.duty && d.duty !== route?.name && <p>{d.duty}</p>}
      {d.link.lastHeard > 0 && quiet > 10_000 && d.mode !== "nest" && <p className="notice">{t.ops.silent(d.name, duration(quiet / 1000))}</p>}
      <dl>
        {d.mode !== "nest" && <><Row label={t.ops.altitudeNow}>{metres(d.alt)}</Row><Row label={t.ops.speed}>{speed(d.speed)}</Row><Row label={t.ops.heading}>{degrees(d.heading)}</Row></>}
        <Row label={t.ops.spare}>{!d.link.lastHeard ? t.fleet.unknown : d.spareMin > 0 ? `${Math.floor(d.spareMin)} min` : t.ops.spareNone}</Row>
        {route && <Row label={t.ops.route}>{route.name}</Row>}
        <Row label={t.ops.nest}>{nodeName(snap, d.homeNest).replace(/^Nest /, "")}</Row>
        <Row label={t.ops.heardBy}>{d.link.via ? `${nodeName(snap, d.link.via)} · ${t.ops.hops(d.link.hops)}` : t.common.nobody}</Row>
      </dl>
      {operator && <OpButtons disabled={!canAct} />}
      <div className="actions left"><button type="button" onClick={() => openCamera({ kind: "drone", id })}><Icon name="camera" size={16} />{pic.ok ? t.ops.camera : t.ops.noVideo}</button><button type="button" onClick={showSelected}><Icon name="frame" size={16} />{t.ops.centre}</button></div>
    </section>
  );
}
function ManyCard({ ids }: { ids: string[] }) {
  const all = useStore((s) => s.snap!.drones), operator = useIsOperator(), canAct = useCanAct();
  const list = all.filter((d) => ids.includes(d.id));
  return (
    <section className="card selected" aria-label={t.ops.chosen(list.length)}>
      <header><h2>{t.ops.chosen(list.length)}</h2><CloseButton label={t.ops.dropAll} onClick={clearSelection} /></header>
      {operator && <OpButtons disabled={!canAct} />}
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
        <header><div><h2>{n.name}</h2><small>{n.id} · {t.ops.size(n.size)}</small></div>{close}</header>
        <p className="status"><Pill tone={n.online ? "ok" : "bad"}>{n.online ? t.ops.working_ : t.ops.offline}</Pill>{n.charging && <Pill tone="info">{t.ops.charging}</Pill>}</p>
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
