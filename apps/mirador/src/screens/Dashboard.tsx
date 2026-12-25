import type { LogEntry, Route } from "@oroneta/contract";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { api, clock, duration, Fig, fit, flying, go, Ground, hasGround, health, Icon, type IconName, MapView, pct, project, queue, t, toXY, useNow, useStore } from "@oroneta/ui";
import drone from "../assets/drone.webp";
import wave from "../assets/wave.webp";
import { Area, Gauge, Ring } from "../ui";

const w = t.dashboard, PAD = { top: 14, right: 14, bottom: 14, left: 52 }, HOUR = 3_600_000, SLICES = 12;
/** The first look at the site, as in the original panel. Orders are given in Operations. */
export function Dashboard() {
  const snap = useStore((s) => s.snap!), user = useStore((s) => s.user), now = useNow();
  const { drones, site, radio: r } = snap, up = drones.filter(flying).length, limit = site.maxDronesPerPilot, open = queue(snap.incidents);
  const known = drones.filter((d) => d.link.lastHeard), battery = known.length ? known.reduce((n, d) => n + d.battery, 0) / known.length : 0, charging = site.nests.filter((n) => n.charging).length;
  const last = Math.max(0, ...snap.incidents.map((i) => i.at)), total = r.delivered + r.lost;
  return (
    <div className="page"><div className="board">
      <Stat icon="fleet" label={w.drones}>{drones.length}</Stat>
      <Stat icon="wind" label={w.up} more={limit ? w.of(limit) : undefined}>{up}</Stat>
      <Stat icon="bolt" label={w.nests} more={w.nestsWord(charging)}>{charging}</Stat>
      <Stat icon="network" label={w.orders}>{total ? pct((r.delivered / total) * 100, 1) : "–"}</Stat>

      <section className="card welcome"><img src={drone} alt="" /><h2>{user?.name}</h2><p>{w.glad}<br />{w.copilot}</p><a className="go" href="#/operations">{w.start}<Icon name="arrow" size={16} /></a></section>
      <section className="card air-now"><h2>{w.air}</h2><p className="quiet">{limit ? w.airText : w.airNone}</p>
        <div className="gauge"><Gauge value={up / (limit || drones.length || 1)} /><i><Icon name="fleet" size={22} /></i></div>
        <div className="scale"><span>0</span><span><strong>{up}</strong>{w.flying}</span><span>{limit || drones.length}</span></div></section>
      <section className="card charge-now"><h2>{w.charge}</h2>
        <div className="two"><div className="cells"><div><small>{w.charging}</small><strong>{w.nestsN(charging)}</strong></div><div><small>{w.care}</small><strong>{w.dronesN(drones.filter((d) => ["warn", "bad"].includes(health(d, now).tone)).length)}</strong></div></div>
          <div className="ring"><Ring value={battery / 100} color={battery < 35 ? "var(--amber)" : undefined} /><p>{w.average}<strong>{known.length ? pct(battery) : "–"}</strong>{w.ready}</p></div></div></section>

      <Activity />
      <section className="card mini-map" aria-label={t.nav.operations}><MapView pad={PAD} orders={false} /></section>

      {open.length ? <section className="calm-card not"><h2>{w.open(open.length)}</h2><p className="quiet">{t.alert[open[0]!.class]}</p><a className="go" style={{ marginTop: "auto" }} href="#/incidents">{w.see}<Icon name="arrow" size={16} /></a></section>
        : <section className="calm-card" style={{ backgroundImage: `linear-gradient(rgba(6,10,60,.18),rgba(6,10,60,.18)),url(${wave})` }}><h2>{w.calm}</h2><p>{w.calmFor}</p><p className="streak">{last ? w.last : w.none}{last > 0 && <strong>{duration((now - last) / 1000)}</strong>}</p><a className="go" href="#/operations">{w.start}<Icon name="arrow" size={16} /></a></section>}
      <section className="card rounds"><h2>{w.patrols}</h2><ul className="thumbs">{snap.routes.slice(0, 3).map((x) => <li key={x.id}><Thumb route={x} /><small>{x.everyMin ? w.every(duration(x.everyMin * 60)) : w.always}</small><strong>{x.name}</strong><button type="button" onClick={() => go("routes")}>{w.goOn}</button></li>)}</ul></section>
    </div></div>
  );
}
const Stat = ({ icon, label, more, children }: { icon: IconName; label: string; more?: string; children: ReactNode }) => <section className="card stat"><Fig label={label} unit={more}>{children}</Fig><Icon name={icon} size={20} /></section>;

/** Orders and alerts, counted from the black box. */
function Activity() {
  const live = useStore((s) => s.log), [past, setPast] = useState<LogEntry[]>([]), minute = Math.floor(useNow() / 60_000);
  useEffect(() => { let dead = false; api.verifyLog().then(({ entries }) => api.log(Math.max(0, entries - 1000), 1000)).then((l) => { if (!dead) setPast(l); }, () => {}); return () => { dead = true; }; }, []);
  const c = useMemo(() => {
    const all = [...new Map([...past, ...live].map((e) => [e.seq, e])).values()], end = (minute + 1) * 60_000;
    const from = Math.min(end - HOUR, Math.max(end - 12 * HOUR, Math.min(...all.map((e) => e.at)))), slice = (end - from) / SLICES;
    const count = (f: (e: LogEntry) => boolean) => { const n = Array<number>(SLICES).fill(0); for (const e of all) if (e.at >= from && f(e)) n[Math.min(SLICES - 1, Math.floor((e.at - from) / slice))]!++; return n; };
    return { any: all.length > 0, hours: duration((end - from) / 1000), orders: count((e) => e.action === "Order given"), alerts: count((e) => /^(New incident|Incident opened|Alert)/i.test(e.action)), labels: Array.from({ length: SLICES }, (_, i) => clock(from + (i + 0.5) * slice).slice(0, 5)) };
  }, [past, live, minute]);
  const sum = (l: number[]) => l.reduce((a, b) => a + b, 0);
  return (
    <section className="card activity"><header><div><h2>{w.activity}</h2><small>{c.any ? w.activityText(c.hours) : w.quiet}</small></div><p className="key"><span>{w.given}</span><span className="b">{w.alerts}</span></p></header>
      <Area label={w.chart(sum(c.orders), sum(c.alerts))} labels={c.labels} series={[{ values: c.alerts, color: "#0075ff" }, { values: c.orders, color: "#664eff" }]} /></section>
  );
}

const SIZE = { w: 300, h: 180 };
function Thumb({ route }: { route: Route }) {
  const site = useStore((s) => s.snap!.site), at = route.points.map((p) => toXY(p.pos, site.centre)), cam = fit(at, SIZE, { top: 26, right: 30, bottom: 26, left: 30 });
  const line = (p: { x: number; y: number }[]) => p.map((q) => { const s = project(q, cam, SIZE); return `${s.x.toFixed(1)},${s.y.toFixed(1)}`; }).join(" ");
  const zone = (kind: string, fill: string) => site.zones.filter((z) => z.kind === kind).map((z) => <polygon key={z.id} points={line(z.polygon.map((p) => toXY(p, site.centre)))} fill={fill} />);
  return <svg viewBox="0 0 300 180" aria-hidden="true">{hasGround(site) ? <Ground site={site} cam={cam} size={SIZE} /> : <>{zone("land", "#0a0a0c")}{zone("water", "#26262a")}{zone("building", "#1d1d21")}</>}{route.loop ? <polygon points={line(at)} fill="none" stroke="#19c887" strokeWidth="2" /> : <polyline points={line(at)} fill="none" stroke="#19c887" strokeWidth="2" />}</svg>;
}
