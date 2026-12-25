import type { ModelCode } from "@oroneta/contract";
import { useState } from "react";
import { ago, airLimit, Charge, duration, Empty, go, health, Icon, metres, ModePill, nodeName, openCamera, photoOf, Pill, selectDrones, speed, t, Tabs, theMap, useNow, useStore } from "@oroneta/ui";

type Filter = "all" | "out" | "nest" | "care";
export function Fleet() {
  const snap = useStore((s) => s.snap!), now = useNow(), f = t.fleet, air = airLimit(snap);
  const [model, setModel] = useState<ModelCode | null>(null), [filter, setFilter] = useState<Filter>("all"), [text, setText] = useState("");
  const list = snap.drones.filter((d) => (!model || d.model === model)
    && (filter === "all" || (filter === "out" ? d.mode !== "nest" : filter === "nest" ? d.mode === "nest" : ["warn", "bad"].includes(health(d, now).tone)))
    && `${d.name} ${d.dic}`.toLowerCase().includes(text.trim().toLowerCase()));
  const info = snap.models.find((m) => m.code === model);
  return (
    <div className="page">
      <div className="models" role="group" aria-label={f.byModel}>
        {snap.models.map((m) => (
          <button key={m.code} type="button" className="card" aria-pressed={model === m.code} onClick={() => setModel(model === m.code ? null : m.code)}><img src={photoOf(m.code)} alt="" /><span><strong>{m.name}</strong><small>{m.code} · {m.prop_in.toLocaleString(t.locale)} in</small></span><b>{snap.drones.filter((d) => d.model === m.code).length}</b></button>
        ))}
      </div>
      {info && <p className="model-info"><strong>{info.role}.</strong> {info.swarm}. {f.sensors(t.list(info.sensors.map((s) => t.sensors[s] ?? s)))} {f.target(duration(info.flight_min * 60), speed(info.wind_ms))}</p>}
      <section className="card">
        <header className="wrap"><h2>{f.drones(list.length)}</h2>{air && <span className="quiet" title={snap.site.maxDronesNote}>{air}</span>}
          <Tabs value={filter} onChange={setFilter} options={{ all: f.all, out: f.out, nest: f.nest, care: f.care }} />
          <input type="search" placeholder={f.search} aria-label={f.searchLabel} value={text} onChange={(e) => setText(e.target.value)} />
        </header>
        {list.length ? (
          <table className="table fleet">
            <thead><tr><th>{f.cols.drone}</th><th>{f.cols.state}</th><th>{f.cols.battery}</th><th>{f.cols.spare}</th><th>{f.cols.health}</th><th>{f.cols.link}</th><th>{f.cols.altitude}</th><th><span className="sr">{f.cols.actions}</span></th></tr></thead>
            <tbody>{list.map((d) => {
              const h = health(d, now);
              return (
                <tr key={d.id}>
                  <td><span className="cell-drone"><img src={photoOf(d.model)} alt="" loading="lazy" /><span><a href={`#/fleet/${encodeURIComponent(d.id)}`} aria-label={t.card.pageOf(d.name)}><strong>{d.name}</strong></a><small>{d.dic}</small></span></span></td>
                  <td data-l={f.cols.state}><ModePill d={d} /></td>
                  <td data-l={f.cols.battery}><Charge d={d} /></td>
                  <td data-l={f.cols.spare}>{d.link.lastHeard ? `${Math.max(0, Math.floor(d.spareMin))} min` : "–"}</td>
                  <td data-l={f.cols.health}>{h.tone === "ok" ? h.text : <Pill tone={h.tone}>{h.text}</Pill>}</td>
                  <td data-l={f.cols.link}>{d.link.via ? <span>{nodeName(snap, d.link.via)}<small>{t.ops.hops(d.link.hops)} · {ago(d.link.lastHeard, now)}</small></span> : f.unheard}</td>
                  <td data-l={f.cols.altitude}>{d.mode === "nest" ? "–" : metres(d.alt)}</td>
                  <td className="cell-actions"><button type="button" className="icon-btn" title={f.showOnMap(d.name)} aria-label={f.showOnMap(d.name)} onClick={() => { selectDrones([d.id]); go("operations"); setTimeout(() => theMap.current?.show([d.pos]), 60); }}><Icon name="map" /></button><button type="button" className="icon-btn" title={f.cameraOf(d.name)} aria-label={f.cameraOf(d.name)} onClick={() => openCamera({ kind: "drone", id: d.id })}><Icon name="camera" /></button></td>
                </tr>);
            })}</tbody>
          </table>
        ) : <Empty title={f.none}><button type="button" onClick={() => { setModel(null); setFilter("all"); setText(""); }}>{f.clear}</button></Empty>}
      </section>
    </div>
  );
}
