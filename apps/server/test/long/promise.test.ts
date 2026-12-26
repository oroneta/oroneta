/** What a customer may be promised with the 18 drones of the port, and with one Mini more, with an intruder, a fire or a Centinela down every 30 minutes. The figures are in the README.
 * Each day has to keep what is promised for one day. At 35 C that is 90 %: the mean of 30 days was 95.5 %, and 12 of them were under 95 %. With one Mini more none was. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { biggerPort } from "../fleet.ts";
import { shift } from "../shift.ts";
import { TOO_CLOSE_M } from "../../src/separation.ts";

const days: Record<string, { done: number; missed: number }> = {};
for (const [hot, quays, gapMin, kept, more] of [[false, 97, 5, 0.95, 0], [true, 90, 15, 0, 0], [true, 95, 5, 0, 1]] as const) for (const seed of [1, 2])
  test(`8 hours at ${hot ? 35 : 20} C with an incident every 30 minutes${more ? ", one Mini more" : ""} (seed ${seed})`, async () => {
    const r = await shift(seed, 8, 30, hot, "model", biggerPort(more ? { "NI-08": more } : {}));
    assert.ok(r.quays >= quays && r.quaysGapMin <= gapMin, `quays ${r.quays} %, ${r.quaysGapMin} min`);
    /* One round of 16 is already 6 % of a day. So a patrol has to keep its rounds over both days: in ten days, 5 of 1039 were missed. */
    for (const [id, x] of Object.entries(r.rounds)) {
      const sum = (days[`${hot} ${more} ${id}`] ??= { done: 0, missed: 0 }); sum.done += x.done; sum.missed += x.missed;
      if (seed === 2) assert.ok(sum.done / (sum.done + sum.missed) >= kept, `${id}, both days: ${JSON.stringify(sum)}`);
    }
    assert.ok(r.checks >= 14 && r.sep >= TOO_CLOSE_M, JSON.stringify(r));
  });
