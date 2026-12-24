import { test } from "node:test";
import { soak } from "../soak.ts";

test("6 hours with something going wrong every 11 minutes, seed 2", async (t) => { t.diagnostic(JSON.stringify(await soak(2, 6, "model", true))); });
