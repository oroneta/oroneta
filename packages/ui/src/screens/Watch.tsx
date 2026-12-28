import { local } from "../lib/storage";
import type { Drone, LogEntry } from "@oroneta/contract";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { clock, metres, MODE_TONE, pct, speed } from "../lib/format";
import { health } from "../lib/health";
import { happenings } from "../lib/log";
import { showSelected } from "../map/actions";
import { focusOn, nodeName, selectDrones, toggleDrone, useNow, useStore } from "../store";
import { DroneGlyph } from "../ui/bits";
import { Icon } from "../ui/Icon";
import { Tabs } from "./Incidents";

const w = t.watch, RANK: Record<Drone["mode"], number> = { fault: 0, lost: 0, observe: 1, hold: 1, route: 2, takeoff: 2, return: 3, landing: 3, nest: 9 };
/** A card that folds down to its title, and stays as it was left. */
function Fold({ id, title, className, tabs, children }: { id: string; title: string; className: string; tabs: ReactNode; children: ReactNode }) {
  const key = `mirador.fold.${id}`, [open, setOpen] = useState(() => local().getItem(key) !== "1");
  return (
    <section className={`card ${className} ${open ? "" : "folded"}`} aria-label={title}>
      <header><h2><button type="button" className="fold" aria-expanded={open} title={open ? w.fold(title.toLowerCase()) : w.unfold(title.toLowerCase())} onClick={() => { setOpen(!open); local().setItem(key, open ? "1" : "0"); }}><Icon name="chevron" size={14} />{title}</button></h2>{open && tabs}</header>
      {open && children}
    </section>
  );
}
/** Every drone in one line, those that need somebody first. */
export function FleetList() {
  const drones = useStore((s) => s.snap!.drones), chosen = useStore((s) => s.drones), now = useNow();
  const [show, setShow] = useState<"out" | "all">("out");
  const list = useMemo(() => drones.filter((d) => show === "all" || d.mode !== "nest").sort((a, b) => RANK[a.mode] - RANK[b.mode] || a.shortId - b.shortId), [drones, show]);
  return (
    <Fold id="fleet" title={t.nav.fleet} className="fleet-list" tabs={<Tabs value={show} onChange={setShow} options={{ out: `${w.out} ${drones.filter((d) => d.mode !== "nest").length}`, all: `${w.all} ${drones.length}` }} />}>
      <div className="cols" aria-hidden="true"><span>{w.drone}</span><span>{w.battery}</span><span>{w.height}</span><span>{w.speed}</span></div>
      <ul>{list.map((d) => {
        const h = health(d, now), tone = h.tone === "bad" || h.tone === "warn" || d.pilot ? h.tone : MODE_TONE[d.mode], home = d.mode === "nest";
        return <li key={d.id}><button type="button" className="fleet-row" aria-pressed={chosen.includes(d.id)} onClick={(e) => { if (e.shiftKey) toggleDrone(d.id); else { selectDrones([d.id]); showSelected(); } }}>
          <DroneGlyph model={d.model} size={22} /><span><strong>{d.name}</strong><small className={tone}>{h.tone === "bad" || h.tone === "warn" || d.pilot ? h.text : t.mode[d.mode]}</small></span>
          <span>{d.link.lastHeard ? pct(d.battery) : "–"}</span><span>{home ? "–" : metres(d.alt)}</span><span>{home ? "–" : speed(d.speed)}</span></button></li>;
      })}</ul>
    </Fold>
  );
}

const MANY = 300;
/** The latest entries of the black box. `about`: only those that name this drone. */
export function EventLog({ about }: { about?: string }) {
  const live = useStore((s) => s.log), snap = useStore((s) => s.snap!), [past, setPast] = useState<LogEntry[]>([]), [kind, setKind] = useState<"all" | "alerts" | "orders">("all");
  useEffect(() => { let dead = false; api.verifyLog().then(({ entries }) => api.log(Math.max(0, entries - MANY), MANY)).then((l) => { if (!dead) setPast(l); }, () => {}); return () => { dead = true; }; }, []);
  const name = (id: string) => nodeName(snap, id), who = about && name(about);
  const list = useMemo(() => happenings([...new Map([...past, ...live].map((e) => [e.seq, e])).values()]
    .filter((e) => about || !/^(live view|sign)/i.test(e.action)), name)
    .filter((h) => !about || h.who.has(about) || h.who.has(who!))
    .filter((h) => kind === "all" || h.kind === kind).slice(0, 40), [past, live, kind, about, who]);
  return (
    <Fold id={about ? "drone-events" : "events"} title={w.events} className="events" tabs={<Tabs value={kind} onChange={setKind} options={{ all: w.all, alerts: w.alerts, orders: w.orders }} />}>
      {list.length ? <ol>{list.map((h) => {
        const inside = <><time>{clock(h.at)}</time><p title={h.text}><strong>{h.title}</strong> <small>{h.text}</small></p>{h.result && <span className={`result ${h.result.tone}`}>{h.result.text}</span>}</>;
        return <li key={h.seq} className={h.kind}>{h.incident && !about ? <button type="button" onClick={() => { focusOn({ kind: "incident", id: h.incident! }); showSelected(); }}>{inside}</button> : <div>{inside}</div>}</li>;
      })}</ol> : <p className="quiet">{w.nothing}</p>}
    </Fold>
  );
}
