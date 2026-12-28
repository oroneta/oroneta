import { useMemo, type ReactNode } from "react";
import { useSize } from "./charts";
import { useHost } from "./host";
import { DUTY_LIMIT, Fig, fit, flying, focusOn, go, Ground, Icon, latency, nodeName, pct, Pill, project, remoteAccess, t, Tabs, toXY, usePart, useStore, whole } from "../kit";

const w = t.network, short = (n: string) => n.replace("Centinela ", "");
export function Network() {
  const more = useHost().network, second = usePart() === more?.id;
  if (!more) return <Now />;
  const tabs = <Tabs value={second ? "more" : "now"} onChange={(x) => go("network", x === "more" ? more.id : undefined)} options={{ now: t.nav.network, more: more.name }} />;
  return second ? <div className="page">{tabs}{more.body}</div> : <Now tabs={tabs} />;
}
function Now({ tabs }: { tabs?: ReactNode }) {
  const snap = useStore((s) => s.snap!), { sentinels, radioRegions } = snap.site, r = snap.radio;
  // Drawn at the size it is shown, so that the names are as large as all others.
  const [box, W] = useSize<HTMLElement>(), H = Math.round(Math.max(300, Math.min(560, W * 0.56))), side = W < 520 ? 54 : 100;
  const { at, cam } = useMemo(() => {
    const p = sentinels.map((s) => toXY(s.pos, snap.site.centre)), size = { w: W, h: H }, cam = fit(p, size, { top: 40, right: side, bottom: 66, left: side });
    return { cam, at: new Map(sentinels.map((s, i) => [s.id, project(p[i]!, cam, size)])) };
  }, [sentinels, snap.site.centre, W, H, side]);
  const remote = remoteAccess(snap), total = r.delivered + r.lost, net = sentinels.filter((s) => s.online && s.internet).length, down = sentinels.filter((s) => !s.online).length, byRadio = sentinels.length - net - down, byId = new Map(sentinels.map((s) => [s.id, s]));
  const edges = sentinels.flatMap((a) => a.neighbours.filter((n) => byId.has(n) && (a.id < n || !byId.get(n)!.neighbours.includes(a.id))).map((n) => [a.id, n] as const));
  const limit = DUTY_LIMIT[radioRegions?.bandada ?? "EU868"]?.limit;
  return (
    <div className="page">
      {tabs}
      <section className="card facts-row" aria-label={w.now}>
        <div><Icon name="network" size={20} /><Fig label={w.online}>{net ? w.towers(net, sentinels.length) : w.none}</Fig><span>{!net ? w.noneText : net === sentinels.length ? w.allOnline : [byRadio && w.radioOnly(byRadio), down && w.isDown(down)].filter(Boolean).join(" ")}</span></div>
        <div><Icon name="home" size={20} /><Fig label={w.internet}>{remote ? w.internetOn : w.internetOff}</Fig><span>{remote ? w.internetOnText : w.internetOffText}</span></div>
        <div><Icon name="check" size={20} /><Fig label={w.delivered}>{total ? pct((r.delivered / total) * 100, 1) : w.nothing}</Fig><span>{total ? w.deliveredText(whole(r.delivered), whole(r.lost)) : w.nothingText}</span></div>
        <div><Icon name="bolt" size={20} /><Fig label={w.latency}>{r.p50Ms ? latency(r.p50Ms) : w.noData}</Fig><span>{r.p95Ms ? w.latencyText(latency(r.p95Ms)) : w.latencyNone}</span></div>
        <div><Icon name="sim" size={20} /><Fig label={w.engine}>{r.engine === "aris" ? w.aris : w.model}</Fig><span>{r.engine === "aris" ? w.arisText : w.modelText}</span></div>
      </section>
      <div className="split even">
        <section className="card topology" aria-label={w.whoLabel}>
          <header><h2>{w.who}</h2></header>
          <figure ref={box}>{W > 0 && <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={sentinels.map((s) => (s.online ? w.hears(s.name, t.list(s.neighbours.map((n) => nodeName(snap, n)))) : w.off(s.name))).join(". ")}>
            <Ground site={snap.site} cam={cam} size={{ w: W, h: H }} />
            {edges.map(([a, b]) => { const p = at.get(a)!, q = at.get(b)!; return <line key={a + b} x1={p.x} y1={p.y} x2={q.x} y2={q.y} className={byId.get(a)!.online && byId.get(b)!.online ? "edge" : "edge off"} />; })}
            {sentinels.map((s) => { const p = at.get(s.id)!, n = snap.drones.filter((d) => d.link.via === s.id && flying(d)).length; return (
              <g key={s.id} transform={`translate(${p.x} ${p.y})`} className={`node ${s.online ? (s.internet ? "" : "radio") : "off"}`}>
                <circle r="17" /><path d="M0 9V-2M0 -7.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5M-6 -10a7 7 0 0 0 0 10M6 -10a7 7 0 0 1 0 10" />
                <text y="33">{short(s.name)}</text><text y="48" className="sub">{!s.online ? w.down : !s.internet ? w.offNetwork : n && W >= 520 ? w.serves(n) : ""}</text>
              </g>); })}
          </svg>}</figure>
          <p className="legend"><span><i className="a" />{w.keyNetwork}</span><span><i className="b" />{w.keyRadio}</span><span><i className="c" />{w.keyDown}</span></p>
        </section>
        <section className="card airtime" aria-label={w.airtime}>
          <header><h2>{w.airtime}</h2></header>
          <p className="quiet">{w.airtimeText}</p>
          <Meter label={w.troncal} region={radioRegions?.troncal ?? "EU869"} value={r.airtimePct.troncal} />
          <Meter label={w.bandada} region={radioRegions?.bandada ?? "EU868"} value={r.airtimePct.bandada} />
          <h3>{w.perTower}</h3><p className="quiet">{w.perTowerText}</p>
          <table className="table"><thead><tr><th>{w.tower}</th><th>{w.state}</th><th>{w.sends}{limit && <small>{w.limit(pct(limit))}</small>}</th></tr></thead>
            <tbody>{sentinels.map((s) => <tr key={s.id}><td><button type="button" className="link" onClick={() => { focusOn({ kind: "sentinel", id: s.id }); go("operations"); }}>{short(s.name)}</button></td><td data-l={w.state}><Pill tone={!s.online ? "bad" : s.internet ? "ok" : "warn"}>{!s.online ? w.keyDown : s.internet ? w.keyNetwork : w.keyRadio}</Pill></td><td data-l={w.sends} className={limit && s.dutyPct > limit ? "over" : ""}>{pct(s.dutyPct, 2)}</td></tr>)}</tbody></table>
        </section>
      </div>
    </div>
  );
}
function Meter({ label, region, value }: { label: string; region: string; value: number }) {
  const known = DUTY_LIMIT[region];
  return (
    <div className="meter"><div><span>{label}<small>{known ? `${region} · ${known.radio}` : region}</small></span><strong>{pct(value, 1)}<small>{w.busy}</small></strong></div>
      <div className="bar" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={value}><i className={value > 60 ? "hot" : ""} style={{ width: `${Math.min(100, value)}%` }} /></div></div>
  );
}
