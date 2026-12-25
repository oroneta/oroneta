import type { SimEvent } from "@oroneta/contract";
import { useState } from "react";
import { api, go, Icon, type IconName, t, toast, useCanAct, useStore } from "@oroneta/ui";

const w = t.simulator;
const ICON: Partial<Record<SimEvent, IconName>> = { intruder: "user", fire: "bolt", vessel_dark: "look", man_overboard: "alert", sentinel_down: "network", internet_down: "home", site_link_down: "route", gnss_jam: "goto", low_battery: "down", strong_wind: "wind" };
export function Simulator() {
  const canAct = useCanAct(), active = useStore((s) => s.snap!.events ?? []), [busy, setBusy] = useState<SimEvent | null>(null);
  const run = async (event: SimEvent, title?: string) => {
    setBusy(event);
    try { await api.sim(event); toast(title ? w.started(title) : w.resetDone, "ok"); if (title) go("operations"); }
    catch (e) { toast((e as Error).message, "bad"); }
    setBusy(null);
  };
  return (
    <div className="page">
      <p className="lead">{w.lead}</p>
      <ul className="sims">
        {t.sim.map((s) => (
          <li key={s.event} className={`card ${active.includes(s.event) ? "selected" : ""}`}><i className="tile"><Icon name={ICON[s.event] ?? "sim"} size={18} /></i><div><h2>{s.title}</h2><p>{s.what}</p></div><button type="button" disabled={!canAct || busy !== null} onClick={() => run(s.event, s.title)}>{busy === s.event ? w.sending : w.run}</button>{active.includes(s.event) && <span className="pill warn">{w.active}</span>}</li>
        ))}
        <li className="card calm"><i className="tile"><Icon name="check" size={18} /></i><div><h2>{w.reset}</h2><p>{w.resetText}</p></div><button type="button" className="primary" disabled={!canAct || busy !== null} onClick={() => run("reset")}>{busy === "reset" ? w.sending : w.resetButton}</button></li>
      </ul>
    </div>
  );
}
