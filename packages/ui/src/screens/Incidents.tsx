import type { Incident } from "@oroneta/contract";
import { useEffect, useMemo, useRef, useState } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { ago, compass, confidence, degrees, metres, when } from "../lib/format";
import { canCheck, isOpen, queue, statusOf, undecided } from "../lib/state";
import { theMap } from "../map/MapView";
import { go } from "../router";
import { compose, focusOn, markOpened, nodeName, openCamera, placeOf, readOverruled, useCanAct, useIsOperator, useNow, useStore } from "../store";
import { Empty, Pill } from "../ui/bits";
import { Icon } from "../ui/Icon";
import { Picture, useViews } from "../view/Picture";
import { Attending, Decision, useRun } from "./Decide";

export function IncidentLine({ i, onOpen, current }: { i: Incident; onOpen(): void; current?: boolean }) {
  const now = useNow(), place = placeOf(i), s = statusOf(i);
  return (
    <button type="button" className={`line incident-line ${i.state}`} aria-current={current || undefined} onClick={onOpen}>
      <span><strong>{t.alert[i.class]}</strong><small><time>{when(i.at, now)}</time>{place ? ` · ${place}` : ""} · {ago(i.at, now)}</small></span><Pill tone={s.tone}>{s.text}</Pill>
    </button>
  );
}

export function IncidentCard({ id, onClose, wide }: { id: string; onClose?(): void; wide?: boolean }) {
  const i = useStore((s) => s.snap!.incidents.find((x) => x.id === id)), snap = useStore((s) => s.snap!), camera = useStore((s) => s.camera);
  const operator = useIsOperator(), canAct = useCanAct(), now = useNow(), open = !!i && isOpen(i), overruled = useStore((s) => s.overruled[id]), views = useViews(open ? i : undefined);
  const [picked, setPicked] = useState<string | null>(null), [busy, run] = useRun(), kept = useRef<string | null>(null);
  // Somebody has seen it: the alarm no longer has to stand on every screen.
  useEffect(() => { if (i) markOpened(id); }, [id, !!i]);
  if (!i) return <section className="card"><Empty title={t.incident.gone} /></section>;
  // The picture stays where it is while it is as good as the best one.
  const stay = views.find((v) => v.id === kept.current), best = stay && (stay.clear || !views[0]?.clear) ? stay : views[0], from = views.find((v) => v.id === picked) ?? best, place = placeOf(i), s = statusOf(i);
  kept.current = best?.id ?? null;
  const send = () => { useStore.setState({ focus: null, drones: [] }); compose({ op: "LOOK", ...(!i.directionOnly && { pos: i.pos }) }); go("operations"); };
  const person = (by?: string) => (by ? nodeName(snap, by) : t.incident.person);
  const see = from ? () => openCamera({ kind: from.kind, id: from.id, incident: i.id }) : undefined;
  // As it happened: who saw it, in the order in which they did, and then what people decided.
  const story = [...i.sources.map((x) => ({ at: x.first ?? x.at, who: nodeName(snap, x.by), what: `${t.sensor[x.sensor]} · ${confidence(x.confidence)}`, more: x.first !== undefined && x.at - x.first > 1000 ? t.incident.first(when(x.first, now), when(x.at, now)) : "" })),
    ...(i.history ?? []).map((h) => ({ at: h.at, who: h.what === "reopened" ? t.incident.reopenedBy(person(h.by)) : t.incident.decidedBy(t.incidentState.dismissed, person(h.by)), what: h.note ?? "", more: "" })),
    ...(i.decidedAt ? [{ at: i.decidedAt, who: t.incident.decidedBy(t.incidentState[i.state], person(i.decidedBy)), what: i.note ?? "", more: "" }] : []),
    ...(i.closedAt ? [{ at: i.closedAt, who: t.incident.closedBy(person(i.closedBy)), what: i.outcome ?? "", more: "" }] : [])].sort((a, b) => a.at - b.at);
  return (
    <section className={`card incident selected ${wide ? "wide" : ""}`} aria-label={t.alert[i.class]}>
      <header><div><h2 tabIndex={-1}>{t.alert[i.class]}</h2><small>{place ? `${place} · ` : ""}{when(i.at, now)} · {ago(i.at, now)}</small></div>{onClose && <button type="button" className="icon-btn" aria-label={t.common.close} onClick={onClose}><Icon name="close" /></button>}</header>
      {overruled && <div className="notice bad overruled" role="alert"><p><strong>{t.decide.differ(overruled.by, overruled.theirs, overruled.mine)}</strong></p><button type="button" onClick={() => readOverruled(id)}>{t.decide.read}</button></div>}
      <p className="status"><Pill tone={s.tone}>{s.text}</Pill><span>{t.incident.confidence(confidence(i.confidence))}</span></p>
      {i.outcome && <p><strong>{i.outcome}</strong></p>}
      <p>{i.noPicture ? i.summary.replace(i.noPicture, "").trim() : i.summary}</p>
      {i.directionOnly ? <p className="notice">{t.incident.onlyWay(nodeName(snap, i.sources[0]?.by ?? ""), i.bearing === undefined ? null : `${degrees(i.bearing)} ${compass(i.bearing)}`)}</p> : i.errorM ? <p className="quiet">{t.incident.within(metres(i.errorM))}</p> : null}
      {from && !camera && <>
        <button type="button" className="still" aria-label={t.incident.openCamera} onClick={see}>
          <Picture kind={from.kind} id={from.id} incident={i.id} follow fps={6} /><span className="still-from">{t.incident.from(nodeName(snap, from.id))}<Icon name="look" size={16} /></span>
        </button>
        {views.length > 1 && <div className="tabs views" role="group" aria-label={t.incident.view}>{views.slice(0, 4).sort((a, b) => a.id.localeCompare(b.id)).map((v) => <button key={v.id} type="button" aria-pressed={v.id === from.id} onClick={() => setPicked(v.id)}>{nodeName(snap, v.id).replace("Centinela ", "")}</button>)}</div>}
      </>}
      {open && !from && !i.noPicture && <p className="quiet">{t.incident.noView}</p>}
      {i.assigned.length > 0 && undecided(i) && <p><Attending i={i} /></p>}
      {undecided(i) && operator && (
        <div className="actions left">
          {canCheck(i) && <button type="button" className={i.proposal ? "" : "primary"} disabled={!canAct || busy} onClick={() => void run(() => api.verify(i.id), t.incident.looking)}>{t.incident.verify}</button>}
          <button type="button" disabled={!canAct} onClick={send}>{t.incident.chosen}</button>
        </div>
      )}
      {open && !operator && i.noPicture && <p className="notice no-picture" role="note"><Icon name="camera" size={18} /><strong>{i.noPicture}</strong></p>}
      <details className="reports" open={!open}><summary>{t.incident.reports(i.sources.length)}<Icon name="chevron" size={14} /></summary>
        <ol className="sources">{story.map((x, n) => <li key={n}><time>{when(x.at, now)}</time><span>{x.who}{x.what && <small>{x.what}</small>}{x.more && <small>{x.more}</small>}</span></li>)}</ol></details>
      <Decision i={i} camera={see} />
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
