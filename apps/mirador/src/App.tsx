import { useEffect, useMemo, useState } from "react";
import { ago, CameraView, clock, Help, Icon, type IconName, Incidents, openCamera, Operation, queue, Recall, type Screen, setSound, signOut, soundOn, speed, t, Tile, Toasts, useCanAct, useIsOperator, useNow, useScreen, useShortcuts, useStore, Wordmark } from "@oroneta/ui";
import { BlackBox } from "./screens/BlackBox";
import { Fleet } from "./screens/Fleet";
import { Network } from "./screens/Network";
import { RoutesScreen } from "./screens/Routes";
import { SignIn } from "./screens/SignIn";
import { Simulator } from "./screens/Simulator";

const NAV: { id: Screen; icon: IconName; system?: boolean; operator?: boolean }[] = [
  { id: "operations", icon: "map" }, { id: "incidents", icon: "alert" }, { id: "fleet", icon: "fleet" }, { id: "routes", icon: "route" },
  { id: "network", icon: "network", system: true }, { id: "blackbox", icon: "box" }, { id: "simulator", icon: "sim", operator: true },
];
const SCREEN: Record<Screen, () => React.ReactNode> = { operations: Operation, incidents: Incidents, fleet: Fleet, routes: RoutesScreen, network: Network, blackbox: BlackBox, simulator: Simulator };

export function App() {
  const user = useStore((s) => s.user);
  return <>{user ? <Shell /> : <SignIn />}<Toasts /></>;
}

function Shell() {
  const ready = useStore((s) => !!s.snap), wanted = useScreen(), operator = useIsOperator();
  const nav = useMemo(() => NAV.filter((n) => operator || !n.operator), [operator]);
  const shown = nav.some((n) => n.id === wanted) ? wanted : "operations", Current = SCREEN[shown];
  const camera = useStore((s) => s.camera), recall = useStore((s) => s.recall), help = useStore((s) => s.help);
  const open = useStore((s) => (s.snap ? queue(s.snap.incidents).length : 0));
  useShortcuts(nav);
  useEffect(() => openCamera(null), [wanted]);
  useEffect(() => { document.title = `${open ? `(${open}) ` : ""}${t.nav[shown]} · Mirador`; }, [open, shown]);
  return (
    <div className="shell">
      <a className="skip" href="#content" onClick={(e) => { e.preventDefault(); document.getElementById("content")?.focus(); }}>{t.nav.skip}</a>
      <nav className="sidenav" aria-label={t.nav.main}>
        <div className="brand"><Tile /><Wordmark /></div>
        <ul>
          {nav.map((n) => (
            <li key={n.id}>
              {n.system && <span className="group">{t.nav.system}</span>}
              <a href={`#/${n.id}`} aria-current={n.id === shown ? "page" : undefined} title={t.nav[n.id]}>
                <i><Icon name={n.icon} /></i><span className="long">{t.nav[n.id]}</span><span className="short" aria-hidden="true">{t.nav.short[n.id]}</span>
                {n.id === "incidents" && open > 0 && <b className="count" aria-label={t.nav.open(open)}>{open}</b>}
              </a>
            </li>
          ))}
        </ul>
        <button type="button" className="keys" title={t.nav.shortcuts} onClick={() => useStore.setState({ help: true })}><Icon name="keyboard" /><span className="long">{t.nav.shortcuts}</span></button>
      </nav>
      <div className="body">
        <Header title={t.nav[shown]} />
        <Connection />
        <main id="content" tabIndex={-1} className={shown}>{ready ? <Current /> : <Opening />}</main>
      </div>
      {camera && ready && <CameraView key={camera.kind + camera.id} {...camera} />}
      {recall && <Recall />}
      {help && <Help />}
    </div>
  );
}
function Opening() {
  const lost = useStore((s) => s.conn === "lost");
  return <div className="loading"><Tile size={44} /><p role="status">{lost ? t.top.waiting : t.top.opening}</p></div>;
}

function Header({ title }: { title: string }) {
  const user = useStore((s) => s.user), wind = useStore((s) => s.snap?.windMs), site = useStore((s) => s.snap?.site.name), sim = useStore((s) => s.snap?.simulated);
  const canAct = useCanAct(), operator = useIsOperator(), now = useNow();
  const [sound, set] = useState(soundOn);
  return (
    <header className="topbar">
      <div className="crumb">
        <small><a href="#/operations" aria-label={t.nav.home}><Icon name="home" size={14} /></a><i>/</i><span>{site ?? "Mirador"}</span>{sim && <span className="simulated" title={t.top.simulatedHint}>{t.top.simulated}</span>}</small>
        <h1>{title}</h1>
      </div>
      <div className="facts">
        {wind !== undefined && <span className="wind" title={t.top.wind}><Icon name="wind" size={16} />{speed(wind)}</span>}
        <time title={t.top.time}>{clock(now)}</time>
        <button type="button" className="icon-btn" aria-pressed={sound} title={sound ? t.top.soundOn : t.top.soundOff} aria-label={t.top.soundLabel} onClick={() => { setSound(!sound); set(!sound); }}><Icon name={sound ? "sound" : "mute"} /></button>
        <span className="who"><Icon name="user" size={16} /><span>{user?.name}</span></span>
        <button type="button" className="icon-btn" aria-label={t.top.signOut} title={t.top.signOut} onClick={() => signOut()}><Icon name="out" /></button>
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

