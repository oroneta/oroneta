/** How many drones fit in the air. `pnpm --filter @oroneta/server stress [drones in the air] [minutes] [model|aris] [width m] [depth m]` */
import { bench } from "../test/helpers.ts";
import { bigSite } from "../src/big-site.ts";

export async function stress(up: number, minutes: number, radio: "model" | "aris", widthM: number, depthM: number, seed = 1) {
  const site = bigSite({ up, perUp: up > 80 && radio === "aris" ? 2 : 2.5, widthM, depthM }), t0 = process.cpuUsage(), w0 = performance.now(), b = await bench({ site, radio, seed }), started = process.cpuUsage(t0);
  const flying = () => b.app.cielo!.drones.filter((d) => d.flying).length, mode = new Map<string, number>();
  let peak = 0, sum = 0, n = 0, done = 0, worstTickMs = 0;
  try {
    const cpu = process.cpuUsage(), wall = performance.now();
    for (let s = 0; s < minutes * 60; s++) {
      const t = process.cpuUsage();
      await b.run(1);
      worstTickMs = Math.max(worstTickMs, (process.cpuUsage(t).user + process.cpuUsage(t).system) / 1000);
      const f = flying();
      peak = Math.max(peak, f);
      if (s >= 300) { sum += f; n++; for (const d of b.app.cielo!.drones) if (d.flying) mode.set(d.mode, (mode.get(d.mode) ?? 0) + 1); }
    }
    done = b.log.filter((e) => e.action === "Order done" || e.action === "Order accepted").length;
    const used = process.cpuUsage(cpu), hours = minutes / 60, landings = b.app.cielo!.drones.filter((d) => d.landedWith !== null);
    return {
      up, fleet: site.drones.length, km2: (widthM * depthM) / 1e6, radio: b.app.field.radio().engine, minutes, inTheAir: { mean: Math.round((sum / n) * 10) / 10, peak }, closestM: Math.round(b.worst.sep * 100) / 100, pair: b.worst.pair, near: b.worst.near,
      piecesPerHour: Math.round(b.log.filter((e) => e.action === "Order given" && e.detail.op === "ROUTE").length / hours), accepted: done, noLines: b.app.bandada.noLines, handovers: b.app.bandada.handovers.length, away: b.log.filter((e) => e.action === "Drone away from its lines" || e.action === "Drone in the air without reserved lines").length,
      time: Object.fromEntries([...mode].map(([m, v]) => [m, `${Math.round((100 * v) / sum)} %`])), lowestBattery: Math.round(b.worst.battery), landed: landings.length,
      cpuPctOfOneCore: Math.round(((used.user + used.system) / 1000 / (minutes * 60_000)) * 1000) / 10, worstSecondCpuMs: Math.round(worstTickMs), wallS: Math.round((performance.now() - wall) / 1000), startS: Math.round((started.user + started.system) / 1e5) / 10, startWallS: Math.round((wall - w0) / 100) / 10, radioLoad: b.app.field.radio().airtimePct,
    };
  } finally { b.app.close(); }
}
if (import.meta.main) {
  const [up = "60", minutes = "30", radio = "model", w = "6000", d = "4000", seed = "1"] = process.argv.slice(2);
  console.log(JSON.stringify(await stress(Number(up), Number(minutes), radio as "model", Number(w), Number(d), Number(seed)), null, 1));
}
