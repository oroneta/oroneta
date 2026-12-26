/** The first sale: 3 Centinelas, 5 Mini and 2 Plus in 5 nests. The figures of 30 days are in the README; here, one shift of each case. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type { SiteFile } from "../src/site.ts";
import { dist } from "../src/geo.ts";
import { portWorld } from "../src/node.ts";
import { stage1 } from "../scripts/build-stage1.ts";
import { FENCE, guard, type Guard } from "./guard.ts";
import { TOO_CLOSE_M } from "../src/separation.ts";

const site = JSON.parse(readFileSync(new URL("../../../spec/port-llevant-stage1.json", import.meta.url), "utf8")) as SiteFile;
const fast = (g: Guard) => { const a = g.alarms.filter((x) => !x.joined); return { n: a.length, share: a.filter((x) => x.s !== null && x.s <= 120).length / a.length }; };
const kept = (g: Guard) => Object.values(g.rounds).map((r) => r.done / (r.done + r.missed));

test("The file is what the script draws, and it has what the offer says", () => {
  const file = site;
  assert.deepEqual({ ...file, _: "" }, { ...JSON.parse(JSON.stringify(stage1())), _: "" });
  assert.equal(file.sentinels.length, 3);
  assert.deepEqual(file.nests.map((n) => n.size).sort(), ["M", "M", "S", "S", "S"]);
  assert.deepEqual(["QN060", "QN100"].map((m) => file.drones.filter((d) => d.model === m).length), [5, 2]);
});
test("Every place of the fence has a Centinela within 800 m", () => {
  const w = portWorld(site);
  for (const [i, b] of FENCE.entries()) { const a = FENCE[i - 1]; if (a) for (let t = 0; t <= 1; t += 0.05) { const p = { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t }; assert.ok(Math.min(...w.sentinels.map((s) => dist(s.xy, p))) < 800, JSON.stringify(p)); } }
});
for (const [name, o] of Object.entries({ "20 C": {}, "35 C": { hot: true }, "a Centinela down": { towerDown: "CN-02" }, "a Mini out of service": { dronesOut: ["mini-2"] } }))
  test(`8 hours with an alarm every 30 minutes: ${name}`, async () => {
    const g = await guard({ seed: 1, hours: 8, everyMin: 30, site, ...o }), { n, share } = fast(g);
    assert.ok(n >= 8 && share >= 0.8, `${n} alarms, ${share} in 2 minutes`);
    assert.ok(kept(g).every((x) => x >= 0.9), JSON.stringify(g.rounds));
    assert.ok(g.sep >= TOO_CLOSE_M && g.battery > 10, JSON.stringify([g.sep, g.battery]));
  });
