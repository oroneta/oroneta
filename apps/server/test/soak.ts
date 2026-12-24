import assert from "node:assert/strict";
import type { SimEvent } from "@oroneta/contract";
import { CHARGE_MIN } from "../src/site.ts";
import { bench, open } from "./helpers.ts";

const EVENTS: SimEvent[] = ["intruder", "fire", "vessel_dark", "man_overboard", "sentinel_down", "internet_down", "site_link_down", "gnss_jam", "low_battery", "strong_wind"];
const continuous = ["RT-01", "RT-02", "RT-03", "RT-05"];

/** Hours of work at the port, with every drone watched at each step. chargeMin: another time to charge than the calculated one. */
export async function soak(seed: number, hours: number, radio: "model" | "aris", events: boolean, chargeMin?: number) {
  const usual = { ...CHARGE_MIN };
  if (chargeMin) for (const m of Object.keys(CHARGE_MIN) as (keyof typeof CHARGE_MIN)[]) CHARGE_MIN[m] = chargeMin;
  const b = await bench({ seed, radio }), covered = new Map(continuous.map((r) => [r, 0]));
  let samples = 0, most = 0;
  try {
    for (let m = 0; m < hours * 60; m++) {
      if (events && m % 11 === 10) b.app.cielo!.trigger(EVENTS[Math.floor(m / 11) % EVENTS.length]!);
      for (let k = 0; k < 6; k++) {
        await b.run(10);
        if (m >= 2) { samples++; for (const r of continuous) if (b.app.bandada.dutyCrew(r).some((id) => ["route", "hold"].includes(b.app.bandada.known.get(id)!.state?.mode ?? ""))) covered.set(r, covered.get(r)! + 1); }
        most = Math.max(most, b.app.cielo!.drones.filter((d) => d.flying && d.spec.model !== "QN020").length);
      }
      for (const i of open(b)) if (i.proposal) b.app.bandada.decide(i.id, i.proposal === "confirm" ? "confirmed" : "dismissed", undefined, "test");
    }
    assert.equal(b.app.field.radio().engine, radio);
    assert.ok(b.worst.sep >= 5, `closest pass ${b.worst.sep.toFixed(2)} m: ${b.worst.pair}`);
    assert.ok(b.worst.battery > 5, `lowest battery in the air ${b.worst.battery.toFixed(1)} %`);
    assert.ok(b.app.cielo!.drones.every((d) => d.mode !== "fault"));
    assert.ok(most <= 10, `${most} drones in the air`);
    return { ...b.worst, most, handovers: b.app.bandada.handovers.length, covered: continuous.map((r) => Math.round((100 * covered.get(r)!) / samples)), oldestMin: Math.round(b.app.bandada.coverage.oldestS(b.app.now) / 60) };
  } finally { Object.assign(CHARGE_MIN, usual); b.app.close(); }
}
