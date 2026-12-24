/** The drone of the simulator and the real program on board must decide the same. The firmware is compiled here and driven with the same script. */
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import type { LatLon } from "@oroneta/contract";
import { MODES, TYPE, decodeReply, encodeHome, encodeOrder, encodeRoute, toHex, type OrderBody } from "@oroneta/trino";
import { AirspaceBook } from "../src/airspace.ts";
import { SimDrone } from "../src/ave.ts";
import { Lease, homeWay, track } from "../src/corridors.ts";
import { Frame, type P } from "../src/geo.ts";
import { Rng } from "../src/rng.ts";
import type { SiteFile } from "../src/site.ts";
import { portWorld } from "../src/node.ts";

type Who = "simulator" | "firmware";
type Both<T> = T | Record<Who, T>;
interface Order { order: Record<string, number | string | boolean> & { op: string }; id: number; age?: number; target?: number; dest?: "all" | "group"; auth?: boolean; version?: number; cut?: number; opcode?: number }
type Step = Order | { run: number; mode: Both<string>; replies: Both<number[][]> } | { link: boolean } | { battery: number } | { route: number; points: [number, number][]; alt: number; only?: number }
  /** The HOME that the server makes for a flight from there (the nest) by these points. part: what repeats goes in two orders. */ | { home: number; from?: [number, number]; work: [number, number][]; repeats?: boolean; part?: "there" | "loop"; alt: number; only?: number };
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

const world = portWorld(site), book = new AirspaceBook(world), en = ([n, e]: [number, number]): P => ({ x: e, y: n });
type HomeStep = Extract<Step, { home: number }>;
function reserved(s: HomeStep) {
  const air = book.get(site.drones[0]!, s.alt), t = track(air, s.from ? en(s.from) : air.pad, s.work.map(en), s.repeats ?? false);
  assert.ok(t, "the server has lines for it");
  return t;
}
/** What to send at each step, as bytes. The clock runs with the steps. */
type Sent = { type: number; auth: boolean; all: boolean; bytes: Uint8Array } | Exclude<Step, Order>;
function script(c: Case): Sent[] {
  let ms = 0;
  return c.steps.flatMap((s): Sent[] => {
    if ("run" in s) { ms += s.run * 1000; return [s]; }
    if ("route" in s) return encodeRoute(s.route, s.points.map(([n, e]) => ({ ...ll(n, e), alt: s.alt, holdS: 0 }))).filter((_, i) => s.only === undefined || i === s.only).map((bytes) => ({ type: TYPE.route, auth: true, all: false, bytes }));
    if ("home" in s) {
      const t = reserved(s), toLL = (p: P) => frame.toLatLon(p), end = t.corners.length - 1, w = s.part === "there" ? homeWay(t, toLL, 0, t.loop) : s.part === "loop" ? homeWay(t, toLL, t.loop, end, 0) : homeWay(t, toLL, 0, end, s.repeats ? t.loop : undefined);
      return encodeHome(7, s.home, w!).filter((_, i) => s.only === undefined || i === s.only).map((bytes) => ({ type: TYPE.home, auth: true, all: false, bytes }));
    }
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
/** Where each one was, once a second, in its last script. */
const trail: Record<Who, P[]> = { simulator: [], firmware: [] };
const sort = (r: number[][]) => r.sort((a, b) => a[0]! - b[0]! || a[1]! - b[1]!);

function simulator(c: Case): Seen {
  const d = new SimDrone(world, book, site.drones[0]!, new Rng(1), START * 1000), out: Seen = [], later: { at: number; r: number[] }[] = [];
  let now = START * 1000, link = true, beacon = now;
  trail.simulator = [];
  const drain = () => { for (const o of d.out.splice(0)) if (o.type === TYPE.reply) { const r = decodeReply(o.bytes); later.push({ at: now + o.delayMs, r: [r.orderId, r.result, r.data] }); } };
  for (const s of script(c)) {
    if ("type" in s) { if (link) d.receive(s.type, s.bytes, s.auth, now, 0); drain(); }
    else if ("link" in s) { link = s.link; beacon = now; }
    else if ("battery" in s) d.battery = s.battery;
    else if ("run" in s) {
      for (const end = now + s.run * 1000; now < end;) { now += 200; if (link && now >= beacon) { d.lastHeard = now; beacon += 10_000; } d.step(0.2, now, { x: 0, y: 0 }); drain(); if (d.flying && now % 1000 === 0) trail.simulator.push(d.at); }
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
  trail.firmware = [];
  for (const l of r.stdout.split("\n")) { const [w, ...v] = l.split(" "); if (w === "reply") replies.push(v.map(Number)); else if (w === "at") trail.firmware.push(frame.toXY([Number(v[0]) / 1e7, Number(v[1]) / 1e7])); else if (w === "mode") { out.push({ mode: MODES[Number(v[0])]!, replies: sort(replies) }); replies = []; } }
  return out;
}

const core = fileURLToPath(new URL("../../../firmware/", import.meta.url));
let binary: string | null = null, dir = "", why = "", broken = "";
/* Without the firmware there is nothing to compare. But if it is here and does not compile, that is a failure and not a reason to skip. */
if (!existsSync(join(core, "ave/core/ave.c"))) why = "firmware/ave is not here";
else try {
  dir = mkdtempSync(join(tmpdir(), "ave-"));
  execFileSync(process.env.CC ?? "cc", ["-std=c99", "-O1", "-w", "-o", join(dir, "ave"), fileURLToPath(new URL("./parity/harness.c", import.meta.url)), ...["ave/core", "trino"].flatMap((d) => readdirSync(join(core, d)).filter((f) => f.endsWith(".c")).map((f) => join(core, d, f))), "-lm"], { stdio: "pipe" });
  binary = join(dir, "ave");
} catch (e) { broken = `the firmware does not compile here: ${String((e as { stderr?: Buffer }).stderr ?? e).slice(0, 400)}`; }
process.on("exit", () => { if (dir) rmSync(dir, { recursive: true, force: true }); });

const both = <T,>(v: Both<T>, who: Who): T => (v && typeof v === "object" && !Array.isArray(v) ? (v as Record<Who, T>)[who] : (v as T));
const expected = (c: Case, who: Who): Seen => c.steps.flatMap((s) => ("run" in s ? [{ mode: both(s.mode, who), replies: sort([...both(s.replies, who)]) }] : []));
for (const c of [...cases, ...gaps]) for (const who of ["simulator", "firmware"] as const)
  test(`${who}: ${c.name}`, { skip: who === "firmware" && why ? why : false }, () => { if (who === "firmware") assert.ok(binary, broken); assert.deepEqual(who === "simulator" ? simulator(c) : firmware(binary!, c), expected(c, who));
    /* With a reserved way, both fly only on lines of the server. The simple copter of the firmware cuts its corners by up to 4 m. */
    const homes = c.steps.filter((s) => "home" in s);
    if (!homes.length) return;
    const leases = homes.map((s) => new Lease("d", s.alt, false, reserved(s), 0)), far = Math.max(...trail[who].map((p) => Math.min(...leases.map((l) => l.off(p)))));
    assert.ok(trail[who].length > 20 || !c.steps.some((s) => "run" in s && both(s.mode, who) !== "nest"));
    assert.ok(far < 5, `${far.toFixed(1)} m from every reserved line`);
  });
