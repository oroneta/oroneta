import type { Incident } from "@oroneta/contract";
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { ago, clock, compass, confidence, degrees, metres, type Tone } from "../lib/format";
import { agreed, isOpen, queue } from "../lib/state";
import { theMap } from "../map/MapView";
import { go } from "../router";
import { compose, focusOn, nodeName, openCamera, toast, useCanAct, useIsOperator, useNow, useStore } from "../store";
import { Empty, Pill } from "../ui/bits";
import { Icon } from "../ui/Icon";
import { Picture, pictureFrom } from "../view/Picture";

const TONE: Record<Incident["state"], Tone> = { new: "bad", verifying: "warn", confirmed: "ok", dismissed: "idle" };
export const placeOf = (i: Incident) => useStore.getState().snap?.site.zones.find((x) => x.id === i.zone)?.name ?? i.zone;

export function IncidentLine({ i, onOpen, current }: { i: Incident; onOpen(): void; current?: boolean }) {
  const now = useNow(), place = placeOf(i);
  return (
    <button type="button" className={`line incident-line ${i.state}`} aria-current={current || undefined} onClick={onOpen}>
      <span><strong>{t.alert[i.class]}</strong><small>{place ? `${place} · ` : ""}{ago(i.at, now)}</small></span><Pill tone={TONE[i.state]}>{t.incidentState[i.state]}</Pill>
    </button>
  );
}

/** The best place to look from: something with a 360 camera that is on the case, then a tower that reported it, then a small drone. */
function viewpoint(i: Incident) {
  const snap = useStore.getState().snap!, ids = [...i.assigned, ...i.sources.map((s) => s.by).reverse()];
  const all = ids.flatMap((id) => {
    const d = snap.drones.find((x) => x.id === id), kind = d ? ("drone" as const) : ("sentinel" as const);
    return pictureFrom(kind, id).ok ? [{ kind, id, turns: !d || !!snap.models.find((m) => m.code === d.model)?.camera360 }] : [];
  });
  const best = all.find((x) => x.turns) ?? all[0];
  return best ? { kind: best.kind, id: best.id } : null;
}

export function IncidentCard({ id, onClose, wide }: { id: string; onClose?(): void; wide?: boolean }) {
  const i = useStore((s) => s.snap!.incidents.find((x) => x.id === id)), snap = useStore((s) => s.snap!), camera = useStore((s) => s.camera);
  const operator = useIsOperator(), canAct = useCanAct(), now = useNow();
  const [note, setNote] = useState(""), [busy, setBusy] = useState(false);
  if (!i) return <section className="card"><Empty title={t.incident.gone} /></section>;
  const open = isOpen(i), from = open ? viewpoint(i) : null, place = placeOf(i);
  // Whoever decides has to know that there is nothing to look at.
  const blind = i.noPicture && <p className="notice no-picture" role="note"><Icon name="camera" size={18} /><strong>{i.noPicture}</strong></p>;
  const run = async (f: () => Promise<unknown>, done: string) => {
    setBusy(true);
    try { await f(); toast(done, "ok"); } catch (e) { toast((e as Error).message, "bad"); }
    setBusy(false);
  };
  const send = () => { useStore.setState({ focus: null, drones: [] }); compose({ op: "LOOK", ...(!i.directionOnly && { pos: i.pos }) }); go("operations"); };
  return (
    <section className={`card incident selected ${wide ? "wide" : ""}`} aria-label={t.alert[i.class]}>
      <header><div><h2>{t.alert[i.class]}</h2><small>{place ? `${place} · ` : ""}{clock(i.at)} · {ago(i.at, now)}</small></div>{onClose && <button type="button" className="icon-btn" aria-label={t.common.close} onClick={onClose}><Icon name="close" /></button>}</header>
      <p className="status"><Pill tone={TONE[i.state]}>{t.incidentState[i.state]}</Pill><span>{t.incident.confidence(confidence(i.confidence))}</span></p>
      <p>{i.noPicture ? i.summary.replace(i.noPicture, "").trim() : i.summary}</p>
      {i.directionOnly ? <p className="notice">{t.incident.onlyWay(nodeName(snap, i.sources[0]?.by ?? ""), i.bearing === undefined ? null : `${degrees(i.bearing)} ${compass(i.bearing)}`)}</p> : i.errorM ? <p className="quiet">{t.incident.within(metres(i.errorM))}</p> : null}
      {from && !camera && (
        <button type="button" className="still" aria-label={t.incident.openCamera} onClick={() => openCamera({ ...from, look: i.pos })}>
          <Picture kind={from.kind} id={from.id} incident={i.id} follow fps={6} /><span className="still-from">{t.incident.from(nodeName(snap, from.id))}<Icon name="look" size={16} /></span>
        </button>
      )}
      {open && !from && !i.noPicture && <p className="quiet">{t.incident.noView}</p>}
      {i.assigned.length > 0 && open && <p>{t.incident.attending(i.assigned.map((d) => nodeName(snap, d)))}</p>}
      {open && operator && (
        <div className="actions left">
          {!i.directionOnly && <button type="button" className="primary" disabled={!canAct || busy || i.state === "verifying"} onClick={() => run(() => api.verify(i.id), t.incident.looking)}>{i.state === "verifying" ? t.incident.verifying : t.incident.verify}</button>}
          <button type="button" disabled={!canAct} onClick={send}>{t.incident.chosen}</button>
        </div>
      )}
      {open && !operator && blind}
      <h3>{t.incident.reports(i.sources.length)}</h3>
      <ol className="sources">{i.sources.map((s, n) => <li key={n}><time>{clock(s.at)}</time><span>{nodeName(snap, s.by)}<small>{t.sensor[s.sensor]} · {confidence(s.confidence)}</small></span></li>)}
        {i.decidedAt && <li><time>{clock(i.decidedAt)}</time><span>{t.incident.decidedBy(t.incidentState[i.state], i.decidedBy ?? t.incident.person)}{i.note && <small>{i.note}</small>}</span></li>}</ol>
      {open && operator && (
        <fieldset className="decide"><legend>{t.incident.decision}</legend>
          {blind}
          {i.proposal && <p>{t.incident.proposal[i.proposal === "confirm" && !agreed(i) ? "unsure" : i.proposal]}</p>}
          <label>{t.incident.note}<textarea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} /></label>
          <div className="actions"><button type="button" disabled={!canAct || busy} onClick={() => run(() => api.decide(i.id, "dismissed", note.trim()), t.incident.dismissed)}>{t.incident.falseAlarm}</button><button type="button" disabled={!canAct || busy} onClick={() => run(() => api.decide(i.id, "confirmed", note.trim()), t.incident.confirmed)}><Icon name="check" size={16} />{t.incident.confirm}</button></div>
        </fieldset>
      )}
    </section>
  );
}

type Filter = "all" | "open" | "closed";
export function Incidents() {
  const all = useStore((s) => s.snap!.incidents), focus = useStore((s) => s.focus);
  const [filter, setFilter] = useState<Filter>("all");
  const list = useMemo(() => {
    const open = queue(all), closed = all.filter((i) => !isOpen(i)).sort((a, b) => b.at - a.at);
    return filter === "open" ? open : filter === "closed" ? closed : [...open, ...closed];
  }, [all, filter]);
  const id = focus?.kind === "incident" && all.some((i) => i.id === focus.id) ? focus.id : list[0]?.id;
  const toMap = () => { const i = all.find((x) => x.id === id)!; focusOn({ kind: "incident", id: i.id }); go("operations"); setTimeout(() => theMap.current?.show([i.pos]), 60); };
  return (
    <div className="page split">
      <section className="card list" aria-label={t.incident.listLabel}>
        <header className="wrap"><h2>{t.incident.history}</h2><Tabs value={filter} onChange={setFilter} options={{ all: t.incident.all, open: t.incident.open, closed: t.incident.closedTab }} /></header>
        {list.length ? <ul>{list.map((i) => <li key={i.id}><IncidentLine i={i} current={i.id === id} onOpen={() => focusOn({ kind: "incident", id: i.id })} /></li>)}</ul>
          : <Empty title={filter === "open" ? t.incident.emptyOpen : t.incident.empty}><p>{t.incident.emptyText}</p></Empty>}
      </section>
      {id && <div className="detail"><IncidentCard key={id} id={id} wide /><button type="button" onClick={toMap}><Icon name="map" size={16} />{t.incident.toMap}</button></div>}
    </div>
  );
}
export function Tabs<T extends string>({ value, onChange, options }: { value: T; onChange: (v: NoInfer<T>) => void; options: Record<NoInfer<T>, string> }) {
  return <div className="tabs" role="group">{(Object.keys(options) as T[]).map((k) => <button key={k} type="button" aria-pressed={k === value} onClick={() => onChange(k)}>{options[k]}</button>)}</div>;
}
