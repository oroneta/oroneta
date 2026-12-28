import { CameraView, clock, Help, Icon, NavIcon, openCamera, Recall, setGo, setSound, soundOn, speed, Tile, Toasts, useNow, useShortcuts, useStore, Wordmark, type IconName } from "@oroneta/ui";
import { useEffect, useState, type ReactNode } from "react";
import { useLive } from "./client";
import { Drones, Things } from "./sections/Models";
import { How } from "./sections/How";
import { OneOrder } from "./sections/OneOrder";
import { Port } from "./sections/Port";
import { Real } from "./sections/Real";

const SECTIONS: { id: string; icon: IconName; name: string; short: string; body: ReactNode }[] = [
  { id: "port", icon: "map", name: "Live port", short: "Port", body: <Port /> },
  { id: "how", icon: "route", name: "How it works", short: "How", body: <How /> },
  { id: "drones", icon: "fleet", name: "The drones", short: "Drones", body: <Drones /> },
  { id: "things", icon: "box", name: "Tower, nest, radio", short: "Parts", body: <Things /> },
  { id: "order", icon: "network", name: "One order", short: "Order", body: <OneOrder /> },
  { id: "project", icon: "check", name: "The project", short: "Project", body: <Real /> },
];
export const goTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
setGo(() => goTo("port"));
const NONE: never[] = [];

export function App() {
  const [at, setAt] = useState(() => (SECTIONS.some((s) => "#" + s.id === location.hash) ? location.hash.slice(1) : "port"));
  const camera = useStore((s) => s.camera), recall = useStore((s) => s.recall), help = useStore((s) => s.help), ready = useStore((s) => !!s.snap);
  useShortcuts(NONE);
  useEffect(() => {
    if (at !== "port") document.getElementById(at)?.scrollIntoView();
    // The section that crosses the middle of the window is the one being read.
    const root = document.getElementById("content"), seen = new IntersectionObserver((all) => { for (const e of all) if (e.isIntersecting) { setAt(e.target.id); history.replaceState(null, "", "#" + e.target.id); } }, { root, rootMargin: "-45% 0px -54% 0px" });
    for (const s of SECTIONS) seen.observe(document.getElementById(s.id)!);
    return () => seen.disconnect();
    // Only once: after that the page moves by itself.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const now = SECTIONS.find((s) => s.id === at)!;
  useEffect(() => { document.title = `${now.name} · Oroneta Live`; }, [now]);
  return (
    <div className="shell live">
      <a className="skip" href="#content" onClick={(e) => { e.preventDefault(); document.getElementById("content")?.focus(); }}>Skip to content</a>
      <nav className="sidenav" aria-label="Sections">
        <div className="brand"><Tile /><Wordmark /></div>
        <ul>{SECTIONS.map((s) => (
          <li key={s.id}><a href={`#${s.id}`} aria-current={s.id === at ? "true" : undefined} title={s.name} onClick={(e) => { e.preventDefault(); goTo(s.id); }}><i><NavIcon name={s.icon} /></i><span className="long">{s.name}</span><span className="short" aria-hidden="true">{s.short}</span></a></li>
        ))}</ul>
        <button type="button" className="keys" title="Shortcuts" onClick={() => useStore.setState({ help: true })}><Icon name="keyboard" /><span className="long">Shortcuts</span></button>
      </nav>
      <div className="body">
        <Header title={now.name} />
        <main id="content" tabIndex={-1}>{SECTIONS.map((s) => <section key={s.id} id={s.id} aria-label={s.name} className={s.id === "port" ? "port" : "chapter"}>{s.body}</section>)}</main>
      </div>
      {camera && ready && <CameraView key={camera.kind + camera.id} {...camera} />}
      {recall && <Recall />}
      {help && <Help />}
      <Toasts />
    </div>
  );
}
function Header({ title }: { title: string }) {
  const wind = useStore((s) => s.snap?.windMs), site = useStore((s) => s.snap?.site.name), ready = useLive((s) => s.ready), now = useNow();
  const [sound, set] = useState(soundOn);
  return (
    <header className="topbar">
      {/* The menu carries the name. A phone has no menu at the side. */}
      <a className="top-brand" href="#port" aria-label="Oroneta Live, to the top" onClick={(e) => { e.preventDefault(); goTo("port"); }}><Tile size={26} /><strong>Oroneta</strong></a>
      <div className="crumb"><small><span className="simulated" title="Drones, radio waves and port are simulated">Simulated</span><span>{site ?? "Oroneta Live"}</span></small><h1>{title}</h1></div>
      <div className="facts">
        {ready && <><span className="wind" title="Wind"><Icon name="wind" size={16} />{speed(wind ?? 0)}</span><time title="Time at the site">{clock(now)}</time>
          <button type="button" className="icon-btn" aria-pressed={sound} aria-label="Incident sound" title={sound ? "Incident sound is on" : "Turn on incident sound"} onClick={() => { setSound(!sound); set(!sound); }}><Icon name={sound ? "sound" : "mute"} /></button></>}
        <button type="button" className="recall" onClick={() => { openCamera(null); goTo("project"); }}>The project</button>
      </div>
    </header>
  );
}
