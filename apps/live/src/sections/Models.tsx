import type { ModelCode } from "@oroneta/contract";
import { DroneGlyph, Row, t, Tabs } from "@oroneta/ui";
import { useState } from "react";
import fleet from "../../../../spec/fleet.json";
import hardware from "../generated/hardware.json";
import { files, Viewer } from "./Viewer";

const calculated = hardware.calculated as Record<string, { mass: string; hover: string; cruise: string; wind: string }>;
const grams = (g: number) => (g >= 1000 ? `${(g / 1000).toFixed(1)} kg` : `${g} g`);
const drones = fleet.models.filter((m) => files[m.code]);
const names = Object.fromEntries(fleet.models.map((m) => [m.code, m.name]));

export function Drones() {
  const [on, setOn] = useState("QN050"), m = fleet.models.find((x) => x.code === on), c = m && calculated[m.code]!;
  const options = { ...Object.fromEntries(drones.map((d) => [d.code, d.name])), all: "All, true size" };
  return (
    <>
      <h2>Five sizes, one flock</h2>
      <p className="lead">They all speak the same radio and obey the same orders, so one site can mix them. The models below are the design files, drawn from the same source as the parts to print.</p>
      <div className="show">
        <Viewer ids={on === "all" ? drones.map((d) => d.code) : [on]} cell={0.1} names={names} label={on === "all" ? "The drones side by side at the same scale" : `3D model of the ${names[on]}`} />
        <section className="card" aria-live="polite">
          <Tabs value={on} onChange={setOn} options={options} />
          {m && c ? (
            <>
              <header><DroneGlyph model={m.code as ModelCode} size={34} /><div><h2>{m.name}</h2><small>{m.code} · {m.prop_in}-inch propellers</small></div></header>
              <p>{m.role}. {m.swarm}.</p>
              <table className="table figures"><thead><tr><th /><th>Calculated</th><th>First target</th></tr></thead><tbody>
                <tr><td>Mass</td><td>{c.mass}</td><td>{grams(m.mass_g)}</td></tr><tr><td>Flight time</td><td>{c.hover}</td><td>{m.flight_min} min</td></tr><tr><td>Wind limit</td><td>{c.wind}</td><td>{m.wind_ms} m/s</td></tr></tbody></table>
              <dl><Row label="Sees with">{t.list(m.sensors.map((s) => t.sensors[s] ?? s))}</Row><Row label="ARIS radios">{m.radios}</Row><Row label="Sleeps in">Nest {m.nest}</Row></dl>
            </>
          ) : (
            <table className="table figures"><thead><tr><th>Model</th><th>Mass, calculated</th><th>Flight, calculated</th></tr></thead><tbody>{drones.map((d) => <tr key={d.code}><td>{d.name}<small>{d.prop_in}-inch propellers</small></td><td>{calculated[d.code]!.mass}</td><td>{calculated[d.code]!.hover}</td></tr>)}</tbody></table>
          )}
          <p className="quiet">Calculated from the design files, never measured: hovering with 20 % of the battery kept. None of them has been built. The simulator flies with the targets.</p>
        </section>
      </div>
    </>
  );
}

const THINGS: { id: string; name: string; text: string; cell: number }[] = [
  { id: "CENTINELA", name: "Centinela", cell: 1, text: "A post of about 5 metres with a 360 camera and two ARIS radios: one for the drones, one for the other towers. A battery keeps it awake when the power fails." },
  { id: "NEST-XS", name: "Nest XS", cell: 0.1, text: "Indoor home of the Nano." },
  { id: "NEST-S", name: "Nest S", cell: 0.1, text: "For the Mini and the Micro. The drone lands, charges through its feet and waits." },
  { id: "NEST-M", name: "Nest M", cell: 0.1, text: "For the Plus." },
  { id: "NEST-L", name: "Nest L", cell: 0.1, text: "For the Pro." },
  { id: "PLUMA", name: "Pluma", cell: 0.01, text: "Our small ARIS radio, 30 by 30 mm, for the drones where the boards of ARIS do not fit. It speaks the same protocol. Revision A: designed and checked by tools, never built, and not verified by the ARIS Alliance." },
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
        <section className="card" aria-live="polite"><Tabs value={on} onChange={setOn} options={Object.fromEntries(here.map((y) => [y.id, y.name]))} /><header><h2>{x.name}</h2></header><p>{x.text}</p><p className="quiet">A design. Nobody has built one yet.</p></section>
      </div>
    </>
  );
}
