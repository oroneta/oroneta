import { test } from "node:test";
import { arisAvailable } from "../../src/node.ts";
import { soak } from "../soak.ts";

test("4 hours with incidents over the real ARIS code", { skip: arisAvailable() ? false : "radio/build/aris-air is not built" }, async (t) => { t.diagnostic(JSON.stringify(await soak(4, 4, "aris", true))); });
