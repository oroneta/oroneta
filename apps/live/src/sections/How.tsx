import { Ground, useStore } from "@oroneta/ui";
import type { ReactNode } from "react";
import { goTo } from "../App";
import { useLive } from "../client";
import { scene } from "./Port";

const see = (id: string) => { goTo("port"); void scene(id); };
const Tower = ({ x, y, name, off }: { x: number; y: number; name: string; off?: boolean }) => <g transform={`translate(${x} ${y})`} className={`node ${off ? "radio" : ""}`}><circle r="17" /><path d="M0 9V-2M0 -7.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0 -5M-6 -10a7 7 0 0 0 0 10M6 -10a7 7 0 0 1 0 10" /><text y="36">{name}</text></g>;
const Drone = ({ x, y, name }: { x: number; y: number; name?: string }) => <g transform={`translate(${x} ${y})`} className="node drone"><path d="M-8 -8L8 8M8 -8L-8 8" />{[[-10, -10], [10, -10], [-10, 10], [10, 10]].map(([a, b]) => <circle key={`${a}${b}`} cx={a} cy={b} r="6" />)}{name && <text y="36">{name}</text>}</g>;
const Box = ({ x, y, w, name, sub }: { x: number; y: number; w: number; name: string; sub?: string }) => <g transform={`translate(${x} ${y})`} className="node box"><rect x={-w / 2} y="-22" width={w} height="44" rx="5" /><text y={sub ? -1 : 5}>{name}</text>{sub && <text y="14" className="sub">{sub}</text>}</g>;

const STEPS: { title: string; text: ReactNode; art: ReactNode; label: string; act?: [string, string] }[] = [
  { title: "The towers see first", label: "Two towers with a 360 camera", text: "Each Centinela is a lamp post with a 360 camera and two radios. It watches all the time, so the drones do not have to.", act: ["Send an intruder", "intruder"],
    art: <><circle className="field" cx="75" cy="60" r="52" /><circle className="field" cx="185" cy="60" r="52" /><Tower x={75} y={60} name="" /><Tower x={185} y={60} name="" /></> },
  { title: "A drone takes a second look", label: "A drone flies to what a tower has seen", text: "Oroneta sends the drone that arrives first and can see best. A Mini checks with its thermal camera. A person decides what it was.", act: ["Start a fire", "fire"],
    art: <><path className="flight" d="M50 90Q110 10 196 52" /><Drone x={150} y={37} /><path className="alarm" d="M210 46l12 12-12 12-12-12z" /><Box x={50} y={92} w={50} name="Nest" /></> },
  { title: "The radio goes round what breaks", label: "An order goes from tower to tower because one has no cable", text: "If a tower loses its cable, the next one says the order again on a second radio, which reaches some kilometres. No internet is needed.", act: ["Cut a cable", "cut"],
    art: <><line className="edge" x1="50" y1="60" x2="130" y2="60" /><path className="hop" d="M147 60h46" /><Tower x={50} y={60} name="" /><Tower x={130} y={60} name="" /><Tower x={212} y={60} name="" off /></> },
  { title: "It always returns", label: "A drone flies back to its nest without a radio link", text: "Each drone knows the no-fly zones, the wind and its battery. If it hears nobody for 30 seconds, it goes back to its nest without asking.", act: ["Switch off a tower", "down"],
    art: <><path className="flight back" d="M200 40Q130 20 60 82" /><Drone x={200} y={40} /><Box x={50} y={92} w={50} name="Nest" /></> },
];
const WAY = "The panel and people outside connect to the server at the site. The server reaches the Centinelas by cable. The Centinelas reach the drones by ARIS radio, and each other too.";
/* Four corners of the port, metres from its centre, behind the four drawings. */
const SPOTS = [{ cx: -500, cy: 330 }, { cx: 0, cy: 420 }, { cx: -150, cy: -60 }, { cx: 150, cy: -480 }];
export function How() {
  const ready = useLive((s) => s.ready), site = useStore((s) => s.snap?.site);
  return (
    <>
      <h2>From the screen to the drone, without the internet</h2>
      <p className="lead">Oroneta watches a place with drones that work together. Orders travel by <a href="https://github.com/aris-radio">ARIS</a>, an open radio protocol that was created for this project. The internet is only for people who connect from outside.</p>
      <figure className="card way">
        <svg className="across" viewBox="0 0 900 250" role="img" aria-label={WAY}>
          <text className="lane" x="120" y="24">People</text><text className="lane" x="330" y="24">At the site</text><text className="lane" x="545" y="24">Centinelas</text><text className="lane" x="790" y="24">Drones</text>
          <path className="wire dash" d="M175 80H275V108" /><path className="wire" d="M175 180H275V152" />
          <path className="wire" d="M385 130H455V80H520M455 130V190H520" />
          <path className="hop" d="M545 100V170" /><path className="hop order" d="M564 78Q660 40 768 72" /><path className="hop order" d="M564 192Q660 215 768 184" />
          <path className="hop thin" d="M790 95V162" />
          <Box x={120} y={80} w={110} name="Outside" sub="by internet" /><Box x={120} y={180} w={110} name="Mirador" sub="control panel" /><Box x={330} y={130} w={110} name="Server" sub="Oroneta" />
          <Tower x={545} y={80} name="" /><Tower x={545} y={190} name="" /><Drone x={790} y={75} /><Drone x={790} y={182} />
          <text className="tag" x="660" y="46">868.3 MHz, orders and positions</text><text className="tag" x="562" y="140" textAnchor="start">869.5 MHz, tower to tower</text>
        </svg>
        {/* The same from top to bottom, for a phone. */}
        <svg className="down" viewBox="0 0 320 560" role="img" aria-label={WAY}>
          <path className="wire dash" d="M85 72V104Q85 116 97 116H140V142" /><path className="wire" d="M235 72V104Q235 116 223 116H180V142" />
          <path className="wire" d="M160 186V222H85V262M160 222H235V262" />
          <path className="hop" d="M105 280H215" /><path className="hop order" d="M85 326V442" /><path className="hop order" d="M235 326V442" /><path className="hop thin" d="M106 466H214" />
          <Box x={85} y={50} w={120} name="Outside" sub="by internet" /><Box x={235} y={50} w={120} name="Mirador" sub="control panel" /><Box x={160} y={164} w={120} name="Server" sub="Oroneta" />
          <Tower x={85} y={280} name="Centinela" /><Tower x={235} y={280} name="Centinela" /><Drone x={85} y={466} name="Drone" /><Drone x={235} y={466} name="Drone" />
          <text className="tag" x="160" y="253">869.5 MHz,</text><text className="tag" x="160" y="269">tower to tower</text><text className="tag" x="160" y="376">868.3 MHz,</text><text className="tag" x="160" y="392">orders and</text><text className="tag" x="160" y="408">positions</text>
          <text className="tag" x="160" y="536">Drones also hear each other</text>
        </svg>
        <figcaption>Solid lines are cables, dashed ones are optional. Violet is ARIS radio. Video has a link of its own, so it never takes time from the orders.</figcaption>
      </figure>
      <ol className="steps">{STEPS.map((s, i) => (
        <li key={s.title} className="card"><svg viewBox="0 0 260 120" role="img" aria-label={s.label}>{site && <Ground site={site} cam={{ ...SPOTS[i]!, k: 0.24 }} size={{ w: 260, h: 120 }} />}{s.art}</svg><h3>{s.title}</h3><p>{s.text}</p>{s.act && <button type="button" disabled={!ready} onClick={() => see(s.act![1])}>{s.act[0]}</button>}</li>
      ))}</ol>
    </>
  );
}
