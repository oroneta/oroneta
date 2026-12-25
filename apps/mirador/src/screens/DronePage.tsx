import { useState } from "react";
import { cameraTarget, degrees, DroneEye, duration, Empty, EventLog, Fig, flying, go, homeS, Icon, Inside, ModePill, modelLabel, nodeName, openCamera, photoOf, Row, selectDrones, speed, t, Tabs, theMap, useStore } from "@oroneta/ui";

const w = t.xray;
/** One drone: what is inside, how each part is, what it sees and what it has done. */
export function DronePage({ id }: { id: string }) {
  const snap = useStore((s) => s.snap!), d = snap.drones.find((x) => x.id === id), [view, setView] = useState<"inside" | "outside">("inside");
  if (!d) return <div className="page"><Empty title={t.camera.gone}><button type="button" onClick={() => go("fleet")}>{w.back}</button></Empty></div>;
  const m = snap.models.find((x) => x.code === d.model), route = snap.routes.find((r) => r.id === d.routeId), up = flying(d), home = homeS(d, snap);
  const kg = m && (m.mass_g < 1000 ? `${m.mass_g} g` : `${(m.mass_g / 1000).toLocaleString(t.locale, { maximumFractionDigits: 1 })} kg`);
  return (
    <div className="page drone-page">
      <section className="airframe" aria-label={d.name}>
        <header>
          <a href="#/fleet"><Icon name="back" size={16} />{w.back}</a>
          <div><h2>{d.name}</h2><small>{modelLabel(d.model)} · {d.dic}</small></div><ModePill d={d} />
          <Tabs value={view} onChange={setView} options={{ inside: w.inside, outside: w.outside }} />
        </header>
        <Inside key={d.model} d={d} through={view === "inside"} url={`/models/${d.model}.glb`} />
        {d.notSeeing && <p className="notice" role="alert"><strong>{d.notSeeing.text}</strong></p>}
        <div className="figs">
          <Fig label={t.card.left} unit="min">{d.link.lastHeard ? Math.max(0, Math.floor(d.spareMin)) : "–"}</Fig>
          {up ? <><Fig label={t.card.home}>{home ? duration(home.s) : "–"}</Fig><Fig label={t.card.height} unit="m">{Math.round(d.alt)}</Fig><Fig label={t.card.speed} unit="m/s">{d.speed.toFixed(1)}</Fig><Fig label={t.card.heading}>{degrees(d.heading)}</Fig></> : <Fig label={w.nest}>{nodeName(snap, d.homeNest).replace(/^Nest /, "")}</Fig>}
        </div>
      </section>
      <div className="drone-side">
        <section className="card"><header><h2>{w.live}</h2></header><DroneEye d={d} />
          {(d.duty ?? route?.name) && <dl className="pairs"><Row label={t.card.doing}>{d.duty ?? route?.name}</Row></dl>}
          <div className="actions left"><button type="button" onClick={() => { selectDrones([d.id]); go("operations"); setTimeout(() => theMap.current?.show([d.pos]), 60); }}><Icon name="map" size={16} />{w.map}</button><button type="button" disabled={!d.video} onClick={() => { selectDrones([d.id]); openCamera(cameraTarget()); }}><Icon name="camera" size={16} />{w.camera}</button></div>
        </section>
        {m && <section className="card design"><header><div><h2>{m.name}</h2><small>{w.target}</small></div><img src={photoOf(d.model)} alt="" /></header>
          <dl className="pairs"><Row label={w.prop}>{m.prop_in.toLocaleString(t.locale)} in</Row><Row label={w.mass}>{kg}</Row><Row label={w.flight}>{duration(m.flight_min * 60)}</Row><Row label={w.cruise}>{speed(m.cruise_ms)}</Row><Row label={w.max}>{speed(m.max_ms)}</Row><Row label={w.wind}>{speed(m.wind_ms)}</Row></dl>
          <p className="quiet">{t.list(m.sensors.map((x) => t.sensors[x] ?? x))}</p></section>}
        <EventLog about={d.id} />
      </div>
    </div>
  );
}
