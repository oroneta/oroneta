import { flying, free, go, Icon, selectDrones, theMap, toast, useStore } from "@oroneta/ui";
import { useState } from "react";
import { SLOW, speedNow, useLive } from "../client";
import { scene, SCENES, usePicked } from "./scenes";

/** What is wrong right now, in the words of the operator. */
function Trouble() {
  const site = useStore((s) => s.snap?.site), events = useStore((s) => s.snap?.events);
  if (!site) return null;
  const all = [...site.sentinels.filter((x) => !x.online).map((x) => `${x.name} is down`), ...site.sentinels.filter((x) => x.online && !x.internet).map((x) => `${x.name}: radio only`), ...(events?.includes("internet_down") ? ["No access from outside"] : [])];
  return all.length ? <span className="trouble" role="status">{all.length > 2 ? `${all[0]}, and ${all.length - 1} more` : all.join(" · ")}</span> : null;
}
/** What the rings and lines on the map mean, while time goes slowly enough to see them. */
function Slow() {
  const s = useLive();
  return (
    <div className="slow-key" role="note">
      <strong>{s.following ? s.pace === 1 ? "The drone stops first. Then your order goes out" : `Following your order, ${Math.round(1 / s.pace)} times slower` : "20 times slower than real"}</strong>
      {s.following && <button type="button" onClick={() => useLive.setState({ following: null })}>Back to real time</button>}
      <p><span><i className="ring" />A radio speaks</span><span><i className="o" />Order</span><span><i className="r" />Answer</span><span><i className="k" />Receipt</span><span><i className="g" />Position, beacon and hello</span><span><i className="x" />Not heard</span></p>
    </div>
  );
}
/** One on patrol first: it is flying and can be followed. If all are at home, one that is ready to leave. */
function pick() {
  const snap = useStore.getState().snap!, can = snap.drones.filter((x) => free(x) && x.model !== "QN020" && x.link.via);
  const d = can.find((x) => x.mode === "route") ?? can.find(flying) ?? can.sort((x, y) => y.battery - x.battery)[0];
  if (!d) return toast("No drone can take an order at this moment: they are coming home, charging or without a link. Try again in a minute.", "bad");
  go("operations"); selectDrones([d.id]); setTimeout(() => theMap.current?.show([d.pos]), 60);
}
const phone = () => matchMedia("(max-width:759px)").matches;
/** A row of its own under every screen: it never lies over a decision. On a phone it starts folded, and folds again when something has been sent. */
export function TryIt() {
  const s = useLive(), [open, setOpen] = useState(() => !phone()), picked = usePicked((x) => x.id), events = useStore((x) => x.snap?.events), now = s.place === "crowd" && picked === "calm" ? "crowd" : picked;
  const mine = s.letters.find((l) => l.mine), v = s.following ? s.pace : s.speed, slow = !s.paused && speedNow(s) < 1, over = !["calm", "crowd"].includes(now) && !events?.length;
  return (
    <section className={`try ${open ? "open" : ""}`} aria-label="Try it">
      <div className="try-row">
        <button type="button" className="try-fold" aria-expanded={open} onClick={() => setOpen(!open)}><Icon name="sim" size={16} />Try it<Icon name="chevron" size={14} /></button>
        {open && <div className="scene-buttons" role="group" aria-label="What happens in the port">{SCENES.map((x) => <button key={x.id} type="button" aria-pressed={x.id === now} disabled={!s.ready} onClick={() => { void scene(x.id); if (phone()) setOpen(false); }}>{x.name}</button>)}</div>}
        {!open && !slow && <><Trouble /><span className="what">{now === "calm" ? "Send an intruder, start a fire, cut a link" : SCENES.find((x) => x.id === now)!.name}</span></>}
      </div>
      {slow && <Slow />}
      {open && <div className="try-row time">
        <button type="button" aria-label={s.paused ? "Go on" : "Pause"} title={s.paused ? "Go on" : "Pause"} onClick={() => useLive.setState({ paused: !s.paused })}><Icon name={s.paused ? "arrow" : "hold"} size={16} />{s.paused ? "Go on" : "Pause"}</button>
        <div className="tabs" role="group" aria-label="Speed">{([[SLOW, "1/20"], [1, "Real time"], [4, "4x"], [10, "10x"]] as const).map(([x, name]) => <button key={x} type="button" aria-pressed={x === v} onClick={() => useLive.setState({ speed: x, following: null, paused: false })}>{name}</button>)}</div>
        <label className="switch"><input type="checkbox" checked={s.follow} onChange={(e) => useLive.setState({ follow: e.target.checked })} /><i aria-hidden="true" />Slow down to follow my orders</label>
        <button type="button" className="link" onClick={() => { pick(); if (phone()) setOpen(false); }}>Choose a drone for me</button>
        {mine && <a className="link" href="#/network/order">See your last order, byte by byte</a>}
        <Trouble /><span className="what" aria-live="polite">{SCENES.find((x) => x.id === now)!.what}{over && " It is over now: press again to repeat it."}</span>
      </div>}
    </section>
  );
}
