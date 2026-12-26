/** Where the picture of a drone arrives, and what is said where it does not. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { bench } from "./helpers.ts";
import { dist } from "../src/geo.ts";
import { VIDEO_RANGE_M } from "../src/video.ts";

test("nests with a cable carry video too, and the panel knows which parts of the patrols have none", async () => {
  const b = await bench({ radio: "model" });
  try {
    const { nests, noPicture, sentinels } = b.app.bandada.site();
    assert.ok(nests.every((n) => n.video));
    /* The three nests that no Centinela reaches. */
    for (const id of ["NI-03", "NI-04"]) { const at = b.app.world.nests.get(id)!.xy; assert.ok(sentinels.every((s) => dist(b.app.world.frame.toXY(s.pos), at) > VIDEO_RANGE_M)); }
    assert.ok(noPicture!.length > 0 && noPicture!.every((x) => x.line.length >= 2 && x.metres >= 10));
    assert.deepEqual([...new Set(noPicture!.map((x) => x.routeId))].sort(), ["RT-02", "RT-03", "RT-05"]);
    for (const x of noPicture!) for (const p of x.line) { const q = b.app.world.frame.toXY(p); assert.ok([...b.app.world.sentinels, ...[...b.app.world.nests.values()].filter((n) => !n.indoor)].every((m) => dist(m.xy, q) >= VIDEO_RANGE_M - 1)); }
  } finally { b.app.close(); }
});
test("an alarm where no video arrives says so, and one with a picture does not", async () => {
  const b = await bench({ radio: "model" });
  try {
    b.app.cielo!.trigger("fire");
    assert.ok(await b.until(() => b.app.bandada.incidents.some((i) => !i.directionOnly && i.state === "verifying"), 200));
    const i = b.app.bandada.incidents.find((x) => !x.directionOnly && x.state === "verifying")!;
    assert.equal(i.noPicture, undefined); assert.doesNotMatch(i.summary, /picture/);
    /* The same place, without any module near it. */
    const at = b.app.world.frame.toXY(i.pos), decide = () => b.app.bandada.decide(i.id, "confirmed", undefined, "test");
    for (const n of b.app.world.nests.values()) if (dist(n.xy, at) < VIDEO_RANGE_M) n.video = false;
    for (const s of b.app.bandada.sentinelList()) if (dist(b.app.world.frame.toXY(s.pos), at) < VIDEO_RANGE_M) s.internet = false;
    decide();
    assert.match(i.noPicture!, /^No live picture there/); assert.ok(b.app.bandada.drones().filter((d) => d.taskId === i.id).every((d) => !d.video));
  } finally { b.app.close(); }
});

test("the panel knows which nests are inside a building", async () => {
  const b = await bench({ radio: "model" });
  try { assert.deepEqual(b.app.bandada.nests().filter((n) => n.indoor).map((n) => [n.id, n.size]), [["NI-10", "S"]]); } finally { b.app.close(); }
});
