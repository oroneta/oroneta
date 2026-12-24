/** The drone of the simulator and the real program on board must decide the same. The firmware is compiled here and driven with the same script. */
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import type { LatLon } from "@oroneta/contract";
import { MODES, TYPE, decodeReply, encodeOrder, encodeRoute, toHex, type OrderBody } from "@oroneta/trino";
import { AirspaceBook } from "../src/airspace.ts";
import { SimDrone } from "../src/ave.ts";
import { Frame } from "../src/geo.ts";
import { Rng } from "../src/rng.ts";
import type { SiteFile } from "../src/site.ts";
import { portWorld } from "../src/node.ts";

type Who = "simulator" | "firmware";
type Both<T> = T | Record<Who, T>;
interface Order { order: Record<string, number | string | boolean> & { op: string }; id: number; age?: number; target?: number; dest?: "all" | "group"; auth?: boolean; version?: number; cut?: number; opcode?: number }
type Step = Order | { run: number; mode: Both<string>; replies: Both<number[][]> } | { link: boolean } | { battery: number } | { route: number; points: [number, number][]; alt: number; only?: number };
interface Case { name: string; steps: Step[] }
const { cases, gaps } = JSON.parse(readFileSync(new URL("./parity/cases.json", import.meta.url), "utf8")) as { cases: Case[]; gaps: Case[] };

/** Same nest, limits and clock as the bench of the firmware. */
const NEST: LatLon = [39.45, -0.32], START = 1_790_000_003, frame = new Frame(NEST), ll = (n: number, e: number) => { const [lat, lon] = frame.toLatLon({ x: e, y: n }); return { lat, lon }; };
const box = (n0: number, e0: number, n1: number, e1: number): LatLon[] => [[n0, e0], [n1, e0], [n1, e1], [n0, e1]].map(([n, e]) => frame.toLatLon({ x: e!, y: n! }));
const site: SiteFile = {
  id: "bench", name: "Bench", centre: NEST, maxAltM: 120, maxDronesPerPilot: 1, maxDronesNote: "", pilotsOnDuty: 1, timeZone: "UTC", radioRegions: { bandada: "EU868", troncal: "EU869" },
  zones: [{ id: "f", name: "Limit", kind: "geofence", polygon: box(-1000, -1000, 1000, 1000) }, { id: "n", name: "Tanks", kind: "no_fly", polygon: box(-40, 460, 40, 540) }],
  sentinels: [], nests: [{ id: "N", name: "N", pos: NEST, size: "S", bays: 1, exit: "n" }], routes: [], vessels: [],
  drones: [{ id: "d", shortId: 7, dic: "X", name: "D", model: "QN050", nest: "N", bay: 0, layerM: 36, battery: 95 }],
};

/** What to send at each step, as bytes. The clock runs with the steps. */
type Sent = { type: number; auth: boolean; all: boolean; bytes: Uint8Array } | Exclude<Step, Order>;
function script(c: Case): Sent[] {
  let ms = 0;
  return c.steps.flatMap((s): Sent[] => {
    if ("run" in s) { ms += s.run * 1000; return [s]; }
    if ("route" in s) return encodeRoute(s.route, s.points.map(([n, e]) => ({ ...ll(n, e), alt: s.alt, holdS: 0 }))).filter((_, i) => s.only === undefined || i === s.only).map((bytes) => ({ type: TYPE.route, auth: true, all: false, bytes }));
    if (!("order" in s)) return [s];
    const o = s.order, body = { speed: 0, messageId: 0, ...o, ...("n" in o ? ll(o.n as number, o.e as number) : {}) } as unknown as OrderBody;
    let bytes = encodeOrder({ ...body, id: s.id, issuedAt: START + Math.floor(ms / 1000) - (s.age ?? 0), ttlS: 60, dest: s.dest ?? "one", target: s.dest === "all" ? 0 : (s.target ?? 7) });
    if (s.version) bytes[0] = s.version;
    if (s.opcode) bytes[1] = s.opcode;
    if (s.cut) bytes = bytes.slice(0, -s.cut);
    return [{ type: TYPE.order, auth: s.auth ?? true, all: s.dest === "all", bytes }];
  });
}
type Seen = { mode: string; replies: number[][] }[];
const sort = (r: number[][]) => r.sort((a, b) => a[0]! - b[0]! || a[1]! - b[1]!);

function simulator(c: Case): Seen {
  const world = portWorld(site), d = new SimDrone(world, new AirspaceBook(world), site.drones[0]!, new Rng(1), START * 1000), out: Seen = [], later: { at: number; r: number[] }[] = [];
  let now = START * 1000, link = true, beacon = now;
  const drain = () => { for (const o of d.out.splice(0)) if (o.type === TYPE.reply) { const r = decodeReply(o.bytes); later.push({ at: now + o.delayMs, r: [r.orderId, r.result, r.data] }); } };
  for (const s of script(c)) {
    if ("type" in s) { if (link) d.receive(s.type, s.bytes, s.auth, now, 0); drain(); }
    else if ("link" in s) { link = s.link; beacon = now; }
    else if ("battery" in s) d.battery = s.battery;
    else if ("run" in s) {
      for (const end = now + s.run * 1000; now < end;) { now += 200; if (link && now >= beacon) { d.lastHeard = now; beacon += 10_000; } d.step(0.2, now, { x: 0, y: 0 }); drain(); }
      const due = later.filter((x) => x.at <= now);
      for (const x of due) later.splice(later.indexOf(x), 1);
      out.push({ mode: d.mode, replies: sort(due.map((x) => x.r)) });
    }
  }
  return out;
}
function firmware(binary: string, c: Case): Seen {
  const text = script(c).map((s) => ("type" in s ? `tell ${s.type} ${Number(s.auth)} ${Number(s.all)} ${toHex(s.bytes)}` : "link" in s ? `link ${Number(s.link)}` : "battery" in s ? `battery ${s.battery}` : "run" in s ? `run ${s.run * 1000}` : "")).join("\n");
  const r = spawnSync(binary, { input: `time\n${text}\n`, encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, new RegExp(`^time ${START}$`, "m"), "both clocks start together");
  assert.doesNotMatch(r.stdout, /FAIL/);
  const out: Seen = [];
  let replies: number[][] = [];
  for (const l of r.stdout.split("\n")) { const [w, ...v] = l.split(" "); if (w === "reply") replies.push(v.map(Number)); else if (w === "mode") { out.push({ mode: MODES[Number(v[0])]!, replies: sort(replies) }); replies = []; } }
  return out;
}

const core = fileURLToPath(new URL("../../../firmware/", import.meta.url));
let binary: string | null = null, dir = "", why = "";
try {
  if (!existsSync(join(core, "ave/core/ave.c"))) throw new Error("firmware/ave is not here");
  dir = mkdtempSync(join(tmpdir(), "ave-"));
  execFileSync(process.env.CC ?? "cc", ["-std=c99", "-O1", "-w", "-o", join(dir, "ave"), fileURLToPath(new URL("./parity/harness.c", import.meta.url)), ...["ave/core/ave.c", "ave/core/geo.c", "ave/core/mav.c", "ave/core/conf.c", "trino/trino.c", "trino/aris_host.c"].map((f) => join(core, f)), "-lm"], { stdio: "pipe" });
  binary = join(dir, "ave");
} catch (e) { why = `the firmware does not compile here: ${String((e as { stderr?: Buffer }).stderr ?? e).slice(0, 400)}`; }
process.on("exit", () => { if (dir) rmSync(dir, { recursive: true, force: true }); });

const both = <T,>(v: Both<T>, who: Who): T => (v && typeof v === "object" && !Array.isArray(v) ? (v as Record<Who, T>)[who] : (v as T));
const expected = (c: Case, who: Who): Seen => c.steps.flatMap((s) => ("run" in s ? [{ mode: both(s.mode, who), replies: sort([...both(s.replies, who)]) }] : []));
for (const c of [...cases, ...gaps]) for (const who of ["simulator", "firmware"] as const)
  test(`${who}: ${c.name}`, { skip: who === "firmware" && !binary ? why : false }, () => { assert.deepEqual(who === "simulator" ? simulator(c) : firmware(binary!, c), expected(c, who)); });
