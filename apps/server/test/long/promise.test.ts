/** What a customer may be promised with the 18 drones of the port, with an intruder, a fire or a Centinela down every 30 minutes. The figures are in the README. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { shift } from "../shift.ts";

for (const [hot, quays, gapMin, kept] of [[false, 97, 5, 0.95], [true, 95, 10, 0]] as const) for (const seed of [1, 2])
  test(`8 hours at ${hot ? 35 : 20} C with an incident every 30 minutes (seed ${seed})`, async () => {
    const r = await shift(seed, 8, 30, hot);
    assert.ok(r.quays >= quays && r.quaysGapMin <= gapMin, `quays ${r.quays} %, ${r.quaysGapMin} min`);
    for (const [id, x] of Object.entries(r.rounds)) assert.ok(x.done / (x.done + x.missed) >= kept, `${id}: ${JSON.stringify(x)}`);
    assert.ok(r.checks >= 14 && r.sep >= 5, JSON.stringify(r));
  });
