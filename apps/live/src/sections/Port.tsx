import type { SimEvent } from "@oroneta/contract";
import { api, clearSelection, flying, free, Icon, Operation, queue, selectDrones, t, theMap, Tile, toast, useStore } from "@oroneta/ui";
import { useEffect, useRef, useState } from "react";
import { openPlace, SLOW, speedNow, useLive } from "../client";

const event = (e: SimEvent) => t.sim.find((s) => s.event === e)!;
const SCENES: { id: string; name: string; what: string; event?: SimEvent; crowd?: boolean }[] = [
  { id: "calm", name: "Calm patrol", what: "Nothing is wrong. The drones fly their rounds, and the towers and the drones talk.", event: "reset" },
  { id: "intruder", name: "Intruder", what: "Somebody has gone where they should not. Wait for a camera to see them, then watch who goes to look.", event: "intruder" },
  { id: "fire", name: "Fire", what: "Something is burning. A 360 camera sees smoke, and a drone with a thermal camera checks.", event: "fire" },
  { id: "down", name: event("sentinel_down").title, what: "One tower has gone dark. Its drones find another tower, and somebody flies over to see why.", event: "sentinel_down" },
  { id: "cut", name: event("site_link_down").title, what: "A tower has lost its cable. It is marked “radio only”: orders reach it from tower to tower by radio. Press again to cut them all.", event: "site_link_down" },
  { id: "internet", name: "Internet down", what: "Nobody outside can connect. The port notices nothing: orders never went through the internet.", event: "internet_down" },
  { id: "crowd", name: "60 drones", what: "The same port with 60 drones and three pilots on duty, so that up to 24 may be in the air.", crowd: true },
];
export async function scene(id: string) {
  const s = SCENES.find((x) => x.id === id)!, st = useLive.getState();
  if (s.crowd) return void (st.place !== "crowd" && openPlace("crowd"));
  if (id === "calm" && st.place === "crowd") return openPlace("port");
  if (!st.ready) return;
  try {
    // One thing at a time, so that each can be followed. Cutting more towers adds up.
    if (id !== "cut" || !useStore.getState().snap?.site.sentinels.some((x) => x.online && !x.internet)) await api.sim("reset");
    if (s.event !== "reset") await api.sim(s.event!);
    clearSelection();
    theMap.current?.goHome();
  } catch (e) { toast((e as Error).message, "bad"); }
}

export function Port() {
  const ready = useStore((s) => !!s.snap), { opening, failed, place } = useLive(), events = useStore((s) => s.snap?.events);
  const [picked, setPicked] = useState("calm");
  const now = place === "crowd" && picked === "calm" ? "crowd" : picked, what = SCENES.find((s) => s.id === now)!.what;
  const over = ready && !["calm", "crowd"].includes(now) && !events?.length;
  // On a phone the stage is taller than what is left of the window. When there is something to decide, its foot, with the buttons, comes into view.
  const stage = useRef<HTMLDivElement>(null), focus = useStore((s) => s.focus), alert = useStore((s) => (s.snap ? queue(s.snap.incidents)[0]?.id : undefined));
  useEffect(() => {
    if (!(focus || alert) || !matchMedia("(max-width:759px)").matches) return;
    const id = setTimeout(() => { const r = stage.current?.getBoundingClientRect(); if (r && r.top < innerHeight * 0.6 && r.bottom > innerHeight * 0.5) stage.current!.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }, 80);
    return () => clearTimeout(id);
  }, [focus, alert]);
  return (
    <>
      <div className="scenes">
        <p className="pitch"><strong>Drones and towers that watch a port together.</strong> <span className="use">A camera sees it, a drone checks it, a person decides.</span> <span>Try it: <button type="button" className="link" disabled={!ready} onClick={() => { setPicked("intruder"); void scene("intruder"); }}>send an intruder</button></span></p>
        <div className="scene-buttons" role="group" aria-label="Scenario">{SCENES.map((s) => <button key={s.id} type="button" aria-pressed={s.id === now} disabled={!ready} onClick={() => { setPicked(s.crowd ? "crowd" : s.id); void scene(s.id); }}>{s.name}</button>)}</div>
        <p className="what" aria-live="polite">{what}{over && " It is over now: press again to repeat it."}</p>
      </div>
      <div className="stage operations" ref={stage}>
        {failed ? <div className="loading"><Tile size={44} /><p role="alert">The simulation could not go on in this browser: {failed}</p><button type="button" onClick={() => location.reload()}>Start again</button></div>
          : ready ? <><Operation inPage /><Slow /></> : <Opening done={opening} />}
      </div>
      <Controls />
    </>
  );
}
/** The seconds before the port is there. The patrols are flown for real, only quicker, so that part can be counted. */
function Opening({ done }: { done: number }) {
  const radio = useLive((s) => s.radioUp), at = !radio ? 0 : !done ? 1 : 2;
  return (
    <div className="loading opening"><Tile size={44} />
      <ol>{["Loading the radio, the real ARIS code", "Starting the port, its towers and its drones", "Flying the first patrols"].map((x, i) => <li key={x} className={i < at ? "done" : i === at ? "now" : ""} aria-current={i === at ? "step" : undefined}>{x}{i === 2 && at === 2 ? `, ${done} %` : ""}</li>)}</ol>
      <progress max={100} value={at === 2 ? done : 0} aria-label="First patrols" />
    </div>
  );
}
/** What is wrong right now, in the words of the operator. */
function Trouble() {
  const site = useStore((s) => s.snap?.site), events = useStore((s) => s.snap?.events);
  if (!site) return null;
  const all = [...site.sentinels.filter((x) => !x.online).map((x) => `${x.name} is down`), ...site.sentinels.filter((x) => x.online && !x.internet).map((x) => `${x.name}: radio only`), ...(events?.includes("internet_down") ? ["No access from outside"] : [])];
  return all.length ? <span className="trouble" role="status">{all.length > 2 ? `${all[0]}, and ${all.length - 1} more` : all.join(" · ")}</span> : null;
}
/** What the rings and lines mean, only while they can be seen. */
function Slow() {
  const s = useLive();
  if ((!s.following && speedNow(s) >= 1) || s.paused) return null;
  return (
    <div className="slow-key" role="note">
      <strong>{s.following ? s.pace === 1 ? "The drone stops first. Then your order goes out" : `Following your order, ${Math.round(1 / s.pace)} times slower` : "20 times slower than real"}</strong>
      <span><i className="ring" />A radio speaks: everybody in range hears it</span><span><i className="o" />Order</span><span><i className="r" />Answer</span><span><i className="k" />Receipt</span><span><i className="g" />Position, beacon and hello</span><span><i className="x" />Not heard</span>
      {s.following && <button type="button" onClick={() => useLive.setState({ following: null })}>Back to real time</button>}
    </div>
  );
}
function Controls() {
  const s = useLive(), radio = useStore((x) => x.snap?.radio);
  const v = s.following ? s.pace : s.speed;
  /* One on patrol first: it is flying and can be followed. If all are at home, one that is ready to leave. */
  const pick = () => {
    const snap = useStore.getState().snap!, can = snap.drones.filter((x) => free(x) && x.model !== "QN020" && x.link.via);
    const d = can.find((x) => x.mode === "route") ?? can.find(flying) ?? can.sort((x, y) => y.battery - x.battery)[0];
    if (!d) return toast("No drone can take an order at this moment: they are coming home, charging or without a link. Try again in a minute.", "bad");
    selectDrones([d.id]); theMap.current?.show([d.pos]);
  };
  return (
    <div className="controls">
      <button type="button" disabled={!s.ready} onClick={() => useLive.setState({ paused: !s.paused })}><Icon name={s.paused ? "arrow" : "hold"} size={16} />{s.paused ? "Go on" : "Pause"}</button>
      <div className="tabs" role="group" aria-label="Speed">{([[SLOW, "1/20"], [1, "Real time"], [4, "4x"], [10, "10x"]] as const).map(([x, name]) => <button key={x} type="button" aria-pressed={x === v} disabled={!s.ready} onClick={() => useLive.setState({ speed: x, following: null, paused: false })}>{name}</button>)}</div>
      <label className="switch"><input type="checkbox" checked={s.follow} onChange={(e) => useLive.setState({ follow: e.target.checked })} /><i aria-hidden="true" />Slow down to follow my orders</label>
      <button type="button" className="link" disabled={!s.ready} onClick={pick}>Choose a drone for me</button>
      <Trouble />
      {radio && <span className="quiet radio-count">{radio.engine === "aris" ? "ARIS radio" : "Simple radio model"} · {radio.delivered.toLocaleString("en-GB")} delivered with receipt, {radio.lost} lost</span>}
    </div>
  );
}
