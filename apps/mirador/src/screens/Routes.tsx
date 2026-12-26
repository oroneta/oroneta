import type { LatLon, ModelCode, Route } from "@oroneta/contract";
import { useMemo, useState } from "react";
import { api, Dialog, dist, DroneGlyph, duration, Empty, go, Icon, Kept, MapView, metres, MODEL_NAME, nodeName, obeys, t, theMap, toast, useCanAct, useIsOperator, usePad, useStore } from "@oroneta/ui";

const w = t.routes;
const length = (p: LatLon[], loop: boolean) => p.reduce((s, x, i) => s + (i ? dist(p[i - 1]!, x) : 0), 0) + (loop && p.length > 2 ? dist(p.at(-1)!, p[0]!) : 0);
type Point = Route["points"][number];
interface Draft { /** The route that this one takes the place of. */ old?: string; name: string; points: Point[]; loop: boolean; alt: number; holdS: number; drones: string[]; everyMin: number; unpredictable: boolean; models: ModelCode[] }
const blank: Draft = { name: "", points: [], loop: true, alt: 45, holdS: 0, drones: [], everyMin: 30, unpredictable: false, models: [] };
const draftOf = (r: Route): Draft => ({ old: r.id, name: r.name, points: r.points, loop: r.loop, alt: r.points.at(-1)?.alt ?? 45, holdS: r.points.at(-1)?.holdS ?? 0, drones: r.drones, everyMin: r.everyMin ?? 0, unpredictable: !!r.unpredictable, models: r.models ?? [] });
const same = (p: Point[], k: "alt" | "holdS") => p.every((x) => x[k] === p[0]![k]);
const flip = <T,>(list: T[], x: T) => (list.includes(x) ? list.filter((y) => y !== x) : [...list, x]);
/** The usual choices, and the one that the route already has. */
const choices = (list: number[], now: number) => [...new Set([...list, now])].sort((a, b) => a - b);

export function RoutesScreen() {
  const snap = useStore((s) => s.snap!), operator = useIsOperator(), canAct = useCanAct(), pad = usePad();
  const [draft, setDraft] = useState<Draft | null>(null), [open, setOpen] = useState<string | null>(null), [drop, setDrop] = useState<Route | null>(null), [busy, setBusy] = useState(false);
  const change = (d: Partial<Draft>) => setDraft((o) => o && { ...o, ...d });
  const every = (d: Partial<Pick<Point, "alt" | "holdS">>) => setDraft((o) => o && { ...o, ...d, points: o.points.map((p) => ({ ...p, ...d })) });
  const points = useMemo(() => draft?.points.map((p) => p.pos), [draft?.points]), loop = draft?.loop;
  const mapDraft = useMemo(() => points ? {
    points, loop: !!loop,
    // Trino carries at most 96 points in a route.
    add: (p: LatLon) => setDraft((o) => o && (o.points.length >= 96 ? o : { ...o, points: [...o.points, { pos: p, alt: o.alt, holdS: o.holdS }] })),
    move: (i: number, p: LatLon) => setDraft((o) => o && { ...o, points: o.points.map((q, n) => (n === i ? { ...q, pos: p } : q)) }),
  } : null, [points, loop]);
  const need = !draft ? null : draft.points.length < 2 ? w.needPoints : !draft.name.trim() ? w.needName : null;
  const misfit = draft?.models.length ? snap.drones.find((d) => draft.drones.includes(d.id) && !draft.models.includes(d.model)) : undefined;
  const save = async () => {
    if (!draft || need) return;
    setBusy(true);
    try {
      const r = await api.addRoute({ name: draft.name.trim(), loop: draft.loop, drones: draft.drones, points: draft.points, ...(draft.everyMin && { everyMin: draft.everyMin }), ...(draft.unpredictable && { unpredictable: true }), ...(draft.models.length && { models: draft.models }) });
      // The server has no way to change a route, so the new one is in place before the old one goes.
      if (draft.old) { await api.removeRoute(draft.old); forget(draft.old); }
      setDraft(null); setOpen(r.id); toast((draft.old ? w.changed : w.saved)(r.name), "ok");
    } catch (e) { toast((e as Error).message, "bad"); }
    setBusy(false);
  };
  const fly = async (r: Route, drones: string[]) => {
    try { const o = await api.order({ op: "ROUTE", to: { drones }, routeId: r.id }); useStore.setState({ drones: [], focus: null, compose: null, sentOrder: o.id }); go("operations"); }
    catch (e) { toast((e as Error).message, "bad"); }
  };
  const forget = (id: string) => useStore.setState((s) => ({ snap: s.snap && { ...s.snap, routes: s.snap.routes.filter((x) => x.id !== id) } }));
  const remove = async (r: Route) => {
    try { await api.removeRoute(r.id); forget(r.id); toast(w.removed(r.name), "ok"); }
    catch (e) { toast((e as Error).message, "bad"); }
    setDrop(null);
  };
  return (
    <>
      <MapView pad={pad} orders={false} draft={mapDraft} onlyRoute={draft ? null : open} />
      <aside className="side" aria-label={w.label}>
        {draft ? (
          <section className="card selected route-form" aria-label={draft.old ? w.editTitle : w.newTitle}>
            <header><h2>{draft.old ? w.editTitle : w.newTitle}</h2><button type="button" className="icon-btn" aria-label={w.discard} onClick={() => setDraft(null)}><Icon name="close" /></button></header>
            <label>{w.name}<input value={draft.name} maxLength={60} onChange={(e) => change({ name: e.target.value })} placeholder={w.nameHint} /></label>
            <div className="status spread"><span>{w.points(draft.points.length)} · {metres(length(points!, draft.loop))}</span><button type="button" disabled={!draft.points.length} onClick={() => change({ points: draft.points.slice(0, -1) })}><Icon name="undo" size={16} />{w.undo}</button></div>
            <div className="params">
              <label>{w.altitude}<select value={same(draft.points, "alt") ? draft.alt : ""} onChange={(e) => every({ alt: Number(e.target.value) })}>{!same(draft.points, "alt") && <option value="" disabled>{w.mixed}</option>}{choices([15, 30, 45, 60, 80, 100, 120], draft.alt).filter((a) => a <= snap.site.maxAltM).map((a) => <option key={a} value={a}>{metres(a)}</option>)}</select></label>
              <label>{w.stop}<select value={same(draft.points, "holdS") ? draft.holdS : ""} onChange={(e) => every({ holdS: Number(e.target.value) })}>{!same(draft.points, "holdS") && <option value="" disabled>{w.mixed}</option>}{choices([0, 5, 15, 30, 60], draft.holdS).map((a) => <option key={a} value={a}>{a ? duration(a) : w.noStop}</option>)}</select></label>
              <label>{w.repeat}<select value={draft.everyMin} onChange={(e) => change({ everyMin: Number(e.target.value) })}><option value={0}>{w.always}</option>{choices([15, 20, 30, 60, 120], draft.everyMin || 30).map((m) => <option key={m} value={m}>{w.every(duration(m * 60))}</option>)}</select></label>
              <label className="switch"><input type="checkbox" checked={draft.loop} onChange={(e) => change({ loop: e.target.checked })} /><i aria-hidden="true" />{w.loop}</label>
            </div>
            <label className="switch"><input type="checkbox" checked={draft.unpredictable} onChange={(e) => change({ unpredictable: e.target.checked })} /><i aria-hidden="true" /><span>{w.shuffle}<small>{w.shuffleText}</small></span></label>
            <fieldset className="assign"><legend>{w.models}</legend>{snap.models.map((m) => <label key={m.code}><input type="checkbox" checked={draft.models.includes(m.code)} onChange={() => change({ models: flip(draft.models, m.code) })} /><DroneGlyph model={m.code} size={20} />{MODEL_NAME[m.code]}</label>)}</fieldset>
            {!draft.models.length && <p className="quiet">{w.modelsAny}</p>}
            <fieldset className="assign"><legend>{w.drones}</legend>{snap.drones.map((d) => <label key={d.id}><input type="checkbox" checked={draft.drones.includes(d.id)} onChange={() => change({ drones: flip(draft.drones, d.id) })} /><DroneGlyph model={d.model} size={20} />{d.name}</label>)}</fieldset>
            <p className="hint">{need ?? (misfit ? w.wrongModel(misfit.name) : draft.old ? w.editText : w.starts)}</p>
            <footer className="actions"><button type="button" className="primary" disabled={!!need || !!misfit || !canAct || busy} onClick={save}>{busy ? w.saving : w.save}</button></footer>
          </section>
        ) : (
          <section className="card" aria-label={w.label}>
            <header><h2>{w.count(snap.routes.length)}</h2>{operator && <button type="button" className="primary" disabled={!canAct} onClick={() => { setOpen(null); setDraft(blank); }}><Icon name="plus" size={16} />{w.new}</button>}</header>
            {snap.routes.length ? <ul className="route-list">{snap.routes.map((r) => {
              const on = snap.drones.filter((d) => d.routeId === r.id), who = r.drones.length ? r.drones : on.map((d) => d.id), pts = r.points.map((p) => p.pos), dark = (snap.site.noPicture ?? []).reduce((m, x) => m + (x.routeId === r.id ? x.metres : 0), 0);
              return (
                <li key={r.id} className={open === r.id ? "open" : ""}>
                  <button type="button" className="line" aria-expanded={open === r.id} onClick={() => { const next = open === r.id ? null : r.id; setOpen(next); if (next) theMap.current?.show(pts); }}><span><strong>{r.name}</strong><small>{metres(length(pts, r.loop))} · {r.everyMin ? w.every(duration(r.everyMin * 60)) : w.always}</small><Kept routeId={r.id} /></span>{on.length > 0 && <span className="pill ok">{on.map((d) => d.name).join(", ")}</span>}</button>
                  {open === r.id && <div className="route-more"><p>{w.points(r.points.length)}{r.loop ? `, ${w.closedLoop}` : ""}. {r.unpredictable && `${w.unpredictable} `}{!!r.models?.length && `${w.onlyModels(t.list(r.models.map((m) => MODEL_NAME[m])))} `}{who.length ? w.flownBy(who.map((d) => nodeName(snap, d))) : w.unassigned}</p>
                    {dark > 0 && <p>{w.noPicture(metres(dark))}</p>}
                    {operator && <RouteFly route={r} preset={who} fly={fly} edit={() => { setOpen(null); setDraft(draftOf(r)); }} drop={() => setDrop(r)} />}</div>}
                </li>);
            })}</ul> : <Empty title={w.empty}><p>{operator ? w.emptyOperator : w.emptyViewer}</p></Empty>}
          </section>
        )}
      </aside>
      {drop && <Dialog title={w.removeTitle(drop.name)} onClose={() => setDrop(null)}><p>{w.removeText}</p><footer className="actions"><button type="button" autoFocus onClick={() => setDrop(null)}>{t.common.cancel}</button><button type="button" className="danger" disabled={!canAct} onClick={() => remove(drop)}>{w.removeYes}</button></footer></Dialog>}
    </>
  );
}
function RouteFly({ route, preset, fly, edit, drop }: { route: Route; preset: string[]; fly(r: Route, d: string[]): void; edit(): void; drop(): void }) {
  const drones = useStore((s) => s.snap!.drones), canAct = useCanAct(), [who, setWho] = useState(preset[0] ?? "");
  const fit = drones.filter((d) => d.mode !== "fault" && d.mode !== "lost" && obeys(d) && (!route.models?.length || route.models.includes(d.model)));
  return (
    <div className="route-fly">
      <label>{w.drone}<select value={who} onChange={(e) => setWho(e.target.value)}><option value="">{w.choose}</option>{fit.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
      <button type="button" className="primary" disabled={!who || !canAct} onClick={() => fly(route, [who])}>{w.fly}</button>
      <button type="button" disabled={!canAct} onClick={edit}>{w.edit}</button>
      <button type="button" className="icon-btn" aria-label={w.remove(route.name)} title={w.remove(route.name)} disabled={!canAct} onClick={drop}><Icon name="trash" /></button>
    </div>
  );
}
