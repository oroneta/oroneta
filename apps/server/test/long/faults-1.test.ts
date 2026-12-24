import { test } from "node:test";
import { soak } from "../soak.ts";

test("6 hours with something going wrong every 11 minutes, seed 1", async (t) => { t.diagnostic(JSON.stringify(await soak(1, 6, "model", true))); });
