import type { LatLon, Rehearsal } from "@oroneta/contract";
import { useEffect, useRef, useState } from "react";
import type { Padding } from "../lib/geo";
import { compose, focusOn, onHops, selectDrones, toggleDrone, toggleLayer, useStore, type LayerName } from "../store";
import { t } from "../i18n";
import { Icon } from "../ui/Icon";
import { aerialCredit, setAerial } from "./aerial";
import { about, things, urlOf } from "../assets/site";
import { PortMap, type Hit } from "./engine";

setAerial(about, urlOf, things);
export const theMap: { current: PortMap | null } = { current: null };

interface Props {
  pad: Padding;
  rehearsal?: Rehearsal | null;
  draft?: { points: LatLon[]; loop: boolean; add(p: LatLon): void; move(i: number, p: LatLon): void } | null;
  onlyRoute?: string | null;
  /** Off for viewers: the map then only selects. */
  orders?: boolean;
  /** The map is part of a page that scrolls. */
  inPage?: boolean;
}
const LAYERS: LayerName[] = ["photo", "zones", "routes", "vessels", "links", "patrol", "heard", "radio", "labels"];

export function MapView({ pad, rehearsal = null, draft = null, onlyRoute = null, orders = true, inPage = false }: Props) {
  const host = useRef<HTMLDivElement>(null), a = useRef<HTMLCanvasElement>(null), b = useRef<HTMLCanvasElement>(null);
  const engine = useRef<PortMap | null>(null);
  const [menu, setMenu] = useState(false);
  const [lasso, setLasso] = useState(false);
  const snap = useStore((s) => s.snap), layers = useStore((s) => s.layers), selected = useStore((s) => s.drones);
  const focus = useStore((s) => s.focus), stale = useStore((s) => s.conn === "lost"), order = useStore((s) => s.compose), stepping = useStore((s) => s.stepping);

  const pick = (h: Hit, add: boolean) => {
    if (h.kind === "drone") return add ? toggleDrone(h.id) : selectDrones([h.id]);
    // With an order open, anything on the ground is also a place to send it to.
    const st = useStore.getState();
    if (st.compose && orders) {
      const s = st.snap!;
      const at = h.kind === "incident" ? s.incidents : h.kind === "sentinel" ? s.site.sentinels : h.kind === "nest" ? s.site.nests : s.vessels;
      const found = at.find((x) => x.id === h.id);
      if (found && !("directionOnly" in found && found.directionOnly)) return compose({ pos: found.pos });
    }
    focusOn({ kind: h.kind, id: h.id });
  };
  const events = {
    pick,
    ground: (p: LatLon, add: boolean) => {
      if (draft) return draft.add(p);
      const st = useStore.getState();
      if (!orders) return focusOn(null);
      if (st.drones.length || st.compose) { if (!add) compose({ pos: p, op: st.compose?.op ?? "GO" }); return; }
      if (st.focus) return focusOn(null);
      compose({ pos: p, op: "GO" });
    },
    lasso: (ids: string[]) => { if (ids.length) selectDrones(ids); },
    moveDraft: (i: number, p: LatLon) => draft?.move(i, p),
    hover: () => {},
  };

  useEffect(() => {
    const m = new PortMap(host.current!, a.current!, b.current!, events);
    m.pad = pad;
    m.inPage = inPage;
    engine.current = theMap.current = m;
    const off = onHops((h) => m.addHops(h));
    return () => { off(); m.destroy(); if (theMap.current === m) theMap.current = null; };
    // The engine lives as long as the canvas; later props reach it through the effects below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => { engine.current?.setEvents(events); });
  useEffect(() => { engine.current?.setPad(pad); }, [pad]);
  useEffect(() => { if (engine.current) engine.current.lassoMode = lasso; }, [lasso]);
  useEffect(() => {
    if (snap) engine.current?.setView({
      snap, layers, selected, focus, stale, rehearsal, onlyRoute, draft: draft?.points ?? null, draftLoop: draft?.loop ?? false,
      pin: order?.pos ?? null, orbit: order?.op === "ORBIT" ? order.radius : null, step: draft ? null : stepping,
    });
  }, [snap, layers, selected, focus, stale, rehearsal, onlyRoute, draft, order, stepping]);

  const key = (e: React.KeyboardEvent) => {
    const m = engine.current!, step = 80;
    const act: Record<string, () => void> = {
      ArrowLeft: () => m.pan(-step, 0), ArrowRight: () => m.pan(step, 0), ArrowUp: () => m.pan(0, step), ArrowDown: () => m.pan(0, -step),
      "+": () => m.zoom(1.5), "-": () => m.zoom(1 / 1.5), "0": () => m.goHome(),
    };
    const f = act[e.key];
    if (f) { e.preventDefault(); f(); }
  };
  return (
    <div className={`map ${inPage ? "in-page" : ""}`} ref={host}>
      <canvas ref={a} aria-hidden="true" />
      <canvas ref={b} tabIndex={0} role="application" onKeyDown={key}
        aria-label={t.map.label} />
      {layers.photo && snap && aerialCredit(snap.site.id) && <small className="map-credit">{aerialCredit(snap.site.id)}</small>}
      <div className="map-tools">
        <div className="zoom">
          <button type="button" aria-label={t.map.zoomIn} onClick={() => engine.current?.zoom(1.5)}><Icon name="plus" /></button>
          <button type="button" aria-label={t.map.zoomOut} onClick={() => engine.current?.zoom(1 / 1.5)}><Icon name="minus" /></button>
        </div>
        <button type="button" className="tool" title={t.map.home} aria-label={t.map.home} onClick={() => engine.current?.goHome()}><Icon name="frame" /></button>
        {!draft && <button type="button" className="tool" aria-pressed={lasso} title={t.map.lassoHint} aria-label={t.map.lasso} onClick={() => setLasso(!lasso)}><Icon name="select" /></button>}
        <button type="button" className="tool" aria-expanded={menu} title={t.map.layers} aria-label={t.map.layersLabel} onKeyDown={(e) => { if (menu && e.key === "Escape") { e.stopPropagation(); setMenu(false); } }} onClick={() => setMenu(!menu)}><Icon name="layers" /></button>
        {menu && (
          <fieldset className="layers" onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setMenu(false); } }}>
            <legend>{t.map.layers}</legend><button type="button" className="icon-btn" aria-label={t.common.close} onClick={() => setMenu(false)}><Icon name="close" /></button>
            {LAYERS.map((l) => (
              <label key={l} title={t.map.layer[l]![1]}><input type="checkbox" checked={layers[l]} onChange={() => toggleLayer(l)} />{t.map.layer[l]![0]}</label>
            ))}
            {layers.routes && !!snap?.site.noPicture?.length && <p>{t.map.routesKey}</p>}
            {layers.patrol && <p>{t.map.patrolKey}</p>}
            {layers.heard && <p>{t.map.heardKey}</p>}
          </fieldset>
        )}
      </div>
    </div>
  );
}
