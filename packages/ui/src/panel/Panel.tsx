import { useEffect, useMemo, useState } from "react";
import { ago, airLimit, Alarm, CameraView, clock, Dialog, Fig, flying, Help, kept, pct, Icon, NavIcon, type IconName, Incidents, openCamera, Operation, queue, Recall, type Screen, SessionEnd, setSound, signOut, soundAsked, soundOn, speed, t, Tile, useCanAct, useIsOperator, useNow, go, showSelected, theMap, firstScreen, usePart, useScreen, useShortcuts, useStore, Wordmark } from "../kit";
import { BlackBox } from "./BlackBox";
import { Dashboard } from "./Dashboard";
import { DronePage } from "./DronePage";
import { Fleet as FleetScreen } from "./Fleet";
import { Network } from "./Network";
import { PanelHostProvider, useHost, type PanelHost } from "./host";
import { People } from "./People";
import { RoutesScreen } from "./Routes";
import { Simulator } from "./Simulator";

const NAV: { id: Screen; icon: IconName; system?: boolean; operator?: boolean }[] = [
  { id: "dashboard", icon: "dashboard" },
  { id: "operations", icon: "map" }, { id: "incidents", icon: "alert" }, { id: "fleet", icon: "fleet" }, { id: "routes", icon: "route" },
  { id: "network", icon: "network", system: true }, { id: "blackbox", icon: "box" }, { id: "simulator", icon: "sim", operator: true }, { id: "people", icon: "user" }, { id: "discover", icon: "look" },
];
const BAR: Screen[] = ["dashboard", "operations", "incidents", "fleet"];
const Fleet = () => { const id = usePart(); return id ? <DronePage key={id} id={id} /> : <FleetScreen />; };
const SCREEN: Record<Screen, () => React.ReactNode> = { dashboard: Dashboard, operations: Operation, incidents: Incidents, fleet: Fleet, routes: RoutesScreen, network: Network, blackbox: BlackBox, simulator: Simulator, people: People, discover: () => useHost().discover };

/** The whole panel of a person who is in: the menu, the header and the screens. */
export function Panel({ host }: { host: PanelHost }) {
  return <PanelHostProvider value={host}><Shell /></PanelHostProvider>;
}
function Shell() {
  const host = useHost();
  const ready = useStore((s) => !!s.snap), wanted = useScreen(), part = usePart(), operator = useIsOperator(), admin = useStore((s) => s.user?.role === "admin");
  const nav = useMemo(() => NAV.filter((n) => (operator || !n.operator) && (host.discover || n.id !== "discover")), [operator, host.discover]);
  const shown = nav.some((n) => n.id === wanted) ? wanted : nav.some((n) => n.id === firstScreen()) ? firstScreen() : "operations", Current = SCREEN[shown];
  const camera = useStore((s) => s.camera), recall = useStore((s) => s.recall), help = useStore((s) => s.help);
  const open = useStore((s) => (s.snap ? queue(s.snap.incidents).length : 0));
  // Somebody who does not manage people only finds the own account there.
  const name = (id: Screen) => (id === "people" && !admin ? t.nav.account : t.nav[id]);
  useShortcuts(nav);
  const [more, setMore] = useState(false), [sound, setOn] = useState(soundOn), [asked, setAsked] = useState(soundAsked);
  const hear = (on: boolean) => { setSound(on); setOn(on); setAsked(true); };
  /** On a phone the bar has room for four screens. The rest are behind More. */
  const inBar = (id: Screen) => BAR.includes(id);
  useEffect(() => setMore(false), [wanted, part]);
  useEffect(() => openCamera(null), [wanted, part]);
  useEffect(() => { document.title = `${open ? `(${open}) ` : ""}${name(shown)} · ${host.title}`; }, [open, shown, host.title]);
  return (
    <div className="shell">
      <a className="skip" href="#content" onClick={(e) => { e.preventDefault(); document.getElementById("content")?.focus(); }}>{t.nav.skip}</a>
      <nav className="sidenav" aria-label={t.nav.main}>
        <div className="brand"><Tile /><Wordmark /></div>
        <ul>
          {nav.map((n) => (
            <li key={n.id} className={inBar(n.id) ? undefined : "rest"}>
              {n.system && <span className="group">{t.nav.system}</span>}
              <a href={`#/${n.id}`} aria-current={n.id === shown ? "page" : undefined} title={name(n.id)} aria-label={n.id === "incidents" && open ? t.nav.open(name(n.id), open) : name(n.id)}>
                <i><NavIcon name={n.icon} /></i><span className="long">{name(n.id)}</span><span className="short" aria-hidden="true">{n.id === "people" ? name(n.id) : t.nav.short[n.id]}</span>
                {n.id === "incidents" && open > 0 && <b className="count" aria-hidden="true">{open}</b>}
              </a>
            </li>
          ))}
          <li className="more"><button type="button" aria-expanded={more} aria-current={inBar(shown) ? undefined : "page"} onClick={() => setMore(true)}><i><Icon name="more" /></i><span className="short">{t.nav.more}</span></button></li>
        </ul>
        <button type="button" className="keys" title={t.nav.shortcuts} onClick={() => useStore.setState({ help: true })}><Icon name="keyboard" /><span className="long">{t.nav.shortcuts}</span></button>
      </nav>
      <div className="body">
        <Header title={name(shown)} mission={shown === "operations"} sound={sound} setSound={hear} />
        <Connection />
        {!camera && <SessionEnd />}
        {ready && !asked && !host.links && <div className="ask-sound" role="region" aria-label={t.top.soundLabel}><Icon name="mute" size={18} /><p>{t.top.askSound}</p><button type="button" onClick={() => hear(false)}>{t.top.askSoundNo}</button><button type="button" className="primary" onClick={() => hear(true)}>{t.top.askSoundYes}</button></div>}
        {ready && shown !== "operations" && <Alarm open={(id) => { if (shown === "incidents") return; go("operations"); const i = useStore.getState().snap?.incidents.find((x) => x.id === id); if (i) requestAnimationFrame(() => (theMap.current ? showSelected() : undefined)); }} />}
        <main id="content" tabIndex={-1} className={shown}>{ready ? <Current /> : host.opening ?? <Opening />}</main>
        {ready && host.foot}
      </div>
      {camera && ready && <CameraView key={camera.kind + camera.id} {...camera} />}
      {camera && <SessionEnd over />}
      {recall && <Recall />}
      {help && <Help screens={Math.min(9, nav.length)} />}
      {more && <Dialog title={t.nav.moreTitle} onClose={() => setMore(false)}><ul className="more-list">{nav.filter((n) => !inBar(n.id)).map((n) => <li key={n.id}><a href={`#/${n.id}`} aria-current={n.id === shown ? "page" : undefined} onClick={() => setMore(false)}><NavIcon name={n.icon} />{name(n.id)}</a></li>)}</ul></Dialog>}
    </div>
  );
}
function Opening() {
  const lost = useStore((s) => s.conn === "lost");
  return <div className="loading"><Tile size={44} /><p role="status">{lost ? t.top.waiting : t.top.opening}</p></div>;
}

/** The mission in one line: what somebody who comes in asks first. */
function Mission() {
  const s = useStore((x) => x.snap!), now = useNow(), m = t.mission, open = queue(s.incidents).length, watched = s.patrols ?? [], total = s.radio.delivered + s.radio.lost;
  const limit = airLimit(s) ? (s.site.maxDronesPerPilot ?? 0) * (s.site.pilotsOnDuty ?? 1) : 0;
  return (
    <div className="mission">
      <Fig label={m.air} title={airLimit(s) ?? undefined} unit={limit ? `/${limit}` : undefined}>{s.drones.filter(flying).length}</Fig>
      <Fig label={m.alerts} tone={open ? "bad" : ""}>{open}</Fig>
      {watched.length > 0 && <Fig label={m.patrols} unit={`/${watched.length}`} tone={watched.some((w) => kept(w, now).low) ? "warn" : ""}>{watched.filter((w) => !kept(w, now).low).length}</Fig>}
      <Fig label={m.radio} title={t.dashboard.orders}>{total ? pct((s.radio.delivered / total) * 100, 1) : "–"}</Fig>
      <Fig label={m.wind} unit="m/s">{s.windMs.toFixed(1)}</Fig>
      <Fig label={m.time}>{clock(now)}</Fig>
    </div>
  );
}
function Header({ title, mission, sound, setSound }: { title: string; mission?: boolean; sound: boolean; setSound(on: boolean): void }) {
  const user = useStore((s) => s.user), wind = useStore((s) => s.snap?.windMs), site = useStore((s) => s.snap?.site.name), sim = useStore((s) => s.snap?.simulated);
  const canAct = useCanAct(), operator = useIsOperator(), now = useNow(), { mark, links } = useHost();
  return (
    <header className="topbar">
      <div className="crumb">
        <small><a href="#/dashboard" aria-label={t.nav.home}><Icon name="home" size={14} /></a><i>/</i><span>{site ?? "Mirador"}</span>{mark ? <span className="simulated mark" title={mark.hint}>{mark.text}</span> : sim && <span className="simulated" title={t.top.simulatedHint}>{t.top.simulated}</span>}</small>
        <h1>{title}</h1>
      </div>
      {mission && wind !== undefined && <Mission />}
      <div className="facts">
        {wind !== undefined && <span className="wind" title={t.top.wind}><Icon name="wind" size={16} />{speed(wind)}</span>}
        <time title={t.top.time}>{clock(now)}</time>
        <button type="button" className={sound ? "icon-btn" : "muted"} aria-pressed={sound} title={sound ? t.top.soundOn : t.top.soundOff} aria-label={t.top.soundLabel} onClick={() => setSound(!sound)}><Icon name={sound ? "sound" : "mute"} />{!sound && <span>{t.top.muted}</span>}</button>
        {links ?? <><a className="who" href="#/people" title={t.people.you}><Icon name="user" size={16} /><span>{user?.name}</span></a>
        <button type="button" className="icon-btn" aria-label={t.top.signOut} title={t.top.signOut} onClick={() => signOut()}><Icon name="out" /></button></>}
        {operator && <button type="button" className="recall" disabled={!canAct} title="Shift + R" onClick={() => useStore.setState({ recall: true })}><Icon name="back" size={16} />{t.recall.button}</button>}
      </div>
    </header>
  );
}
function Connection() {
  const conn = useStore((s) => s.conn), at = useStore((s) => s.lastAt), ready = useStore((s) => !!s.snap);
  useNow();
  if (conn !== "lost" || !ready) return null;
  return <div className="offline"><strong role="alert">{t.top.lost}</strong> {t.top.lostWhy(ago(at, Date.now()))}</div>;
}

