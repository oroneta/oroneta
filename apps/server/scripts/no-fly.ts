/** Prints the no-fly zones of the site as lines for the settings of a real drone (firmware/ave/drone.example.conf). Without them, the server does not let it take off. */
import { onBoard } from "../src/ave.ts";
import { portWorld } from "../src/node.ts";

const w = portWorld(), zones = onBoard(w), points = zones.reduce((n, z) => n + z.length, 0);
if (zones.length > 16 || points > 96) throw new Error(`A drone takes 16 zones and 96 points. This site has ${zones.length} and ${points}`);
console.log(`no_fly_version = ${w.noFlyVersion}`);
for (const z of zones) console.log(`no_fly = ${z.map((p) => w.frame.toLatLon(p).map((x) => x.toFixed(7)).join(", ")).join(", ")}`);
