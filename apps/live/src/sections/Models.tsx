import type { ModelCode } from "@oroneta/contract";
import { DroneGlyph, Fig, Row, t, Tabs } from "@oroneta/ui";
import { useState } from "react";
import family1600 from "../assets/family-1600.avif";
import family800 from "../assets/family-800.avif";
import fleet from "../../../../spec/fleet.json";
import { files, Viewer } from "./Viewer";

/* spec/fleet.json carries the calculated figures: the simulator flies with the same ones. */
const grams = (g: number) => (g >= 1000 ? `${(g / 1000).toFixed(2)} kg` : `${g} g`);
const drones = fleet.models.filter((m) => files[m.code]);
const names = Object.fromEntries(fleet.models.map((m) => [m.code, m.name]));

export function Drones() {
  const [on, setOn] = useState("QN060"), m = fleet.models.find((x) => x.code === on);
  const options = { ...Object.fromEntries(drones.map((d) => [d.code, d.name])), all: "All, true size" };
  return (
    <>
      <h2>Five sizes, one flock</h2>
      <p className="lead">They all speak the same radio and obey the same orders, so one site can mix them. The models below are the design files, drawn from the same source as the parts to print.</p>
      <img className="family" src={family1600} srcSet={`${family800} 800w, ${family1600} 1600w`} sizes="(max-width:759px) calc(100vw - 32px), (max-width:1799px) calc(100vw - 160px), 1576px" width={1600} height={608} loading="lazy" decoding="async" alt="The five drones on one floor at the same scale: the Pro behind, and the Mini, the Micro, the Nano and the Plus in front of it" />
      <div className="show">
        <Viewer ids={on === "all" ? drones.map((d) => d.code) : [on]} cell={0.1} names={names} label={on === "all" ? "The drones side by side at the same scale" : `3D model of the ${names[on]}`} />
        <section className="card" aria-live="polite">
          <Tabs value={on} onChange={setOn} options={options} />
          {m ? (
            <>
              <header><DroneGlyph model={m.code as ModelCode} size={34} /><div><h2>{m.name}</h2><small>{m.code} · {m.prop_in}-inch propellers</small></div></header>
              <p>{m.role}. {m.swarm}.</p>
              <div className="figs four"><Fig label="Mass" unit={m.mass_g >= 1000 ? "kg" : "g"}>{m.mass_g >= 1000 ? (m.mass_g / 1000).toFixed(2) : m.mass_g}</Fig><Fig label="Flight" unit="min">{m.flight_min}</Fig><Fig label="Wind limit" unit="m/s">{m.wind_ms}</Fig><Fig label="Charge, 20 to 90 %" unit="min">{m.charge_min_20_90}</Fig></div>
              <dl><Row label="Sees with">{t.list(m.sensors.map((s) => t.sensors[s] ?? s))}</Row><Row label="ARIS radios">{m.radios}</Row><Row label="Sleeps in">Nest {m.nest}</Row></dl>
            </>
          ) : (
            <table className="table figures"><thead><tr><th>Model</th><th>Mass, by design</th><th>Flight, by design</th></tr></thead><tbody>{drones.map((d) => <tr key={d.code}><td>{d.name}<small>{d.prop_in}-inch propellers</small></td><td>{grams(d.mass_g)}</td><td>{d.flight_min} min</td></tr>)}</tbody></table>
          )}
          <p className="quiet">Design figures, hovering and with 20 % of the battery kept. The simulator flies with these same ones.</p>
        </section>
      </div>
    </>
  );
}

const THINGS: { id: string; name: string; text: string; cell: number }[] = [
  { id: "CENTINELA", name: "Centinela", cell: 1, text: "A post of about 5 metres with a 360 camera and two ARIS radios: one for the drones, one for the other towers. A battery keeps it awake when the power fails." },
  { id: "NEST-S", name: "Nest S", cell: 0.1, text: "For the Micro and the Mini, and indoors for the Nano. The drone lands, charges through its feet and waits." },
  { id: "NEST-M", name: "Nest M", cell: 0.1, text: "For the Plus." },
  { id: "NEST-L", name: "Nest L", cell: 0.1, text: "For the Pro." },
  { id: "PLUMA", name: "Pluma", cell: 0.01, text: "Our small ARIS radio, 30 by 30 mm, for the drones where the boards of ARIS do not fit. It speaks the same protocol. Design, revision A." },
];
export function Things() {
  const here = THINGS.filter((x) => files[x.id]), [on, setOn] = useState(here[0]?.id ?? ""), x = here.find((y) => y.id === on);
  if (!x) return null;
  return (
    <>
      <h2>What stays on the ground, and the radio</h2>
      <p className="lead">Towers that see and talk, homes that charge, and the board that makes a small drone part of the flock.</p>
      <div className="show">
        <Viewer ids={[x.id]} cell={x.cell} label={`3D model of the ${x.name}`} />
        <section className="card" aria-live="polite"><Tabs value={on} onChange={setOn} options={Object.fromEntries(here.map((y) => [y.id, y.name]))} /><header><h2>{x.name}</h2></header><p>{x.text}</p></section>
      </div>
    </>
  );
}
