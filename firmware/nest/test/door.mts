// SPDX-License-Identifier: MIT
/**
 * The program of the Nest, with its pretend deck, against the real server: node nest/test/door.mts build/test_nest
 * The WebSocket is that of node; every message is written by nest/core and read by apps/server, and the other way round. Token and database live only in this run.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createRequire } from "node:module";
import { createInterface } from "node:readline";
import { serve } from "../../../apps/server/src/serve.ts";
import { TYPE, encodeState, toHex } from "../../../packages/trino/src/index.ts";

const { WebSocket } = createRequire(new URL("../../../apps/server/package.json", import.meta.url))("ws");
const secret = randomBytes(24).toString("base64url"), tower = randomBytes(24).toString("base64url");
const g = await serve({ host: "127.0.0.1", port: 0, db: ":memory:", sealKey: "k".repeat(32), speed: 1, seed: 3, radio: "model", sessionHours: 1, origins: [], dist: "/nonexistent", users: [{ email: "a@test.example", name: "a", role: "admin", password: randomBytes(12).toString("hex") }], centinelas: { "CN-06": tower }, nests: { "NI-06/2": secret }, auto: true } as never);
const deck = spawn(process.argv[2]!, ["door"], { stdio: ["pipe", "pipe", "inherit"] }), said: string[] = [];
const place = () => g.app.bandada.nests().find((n: { id: string }) => n.id === "NI-06")!.places![0]!;
const open = async (path: string, token: string) => { const w = new WebSocket(`ws://127.0.0.1:${g.port}${path}`, { headers: { authorization: `Bearer ${token}` } }); await new Promise((ok, no) => { w.on("open", ok); w.on("error", no); }); return w; };
const wait = async (what: () => boolean, name: string) => { for (let i = 0; i < 600 && !what(); i++) await new Promise((r) => setTimeout(r, 25)); assert.ok(what(), name); console.log(`ok   ${name}`); };
let bad = 0;
try {
  const ws = await open("/api/nest", secret), radio = await open("/api/centinela", tower);
  ws.on("message", (m: Buffer) => { deck.stdin.write(`${m}\n`); });
  createInterface({ input: deck.stdout }).on("line", (l) => { said.push(l); if (l[0] === "{") ws.send(l); });
  await wait(() => place().online && !place().charging && !place().fault, "the server sees an empty nest");
  const d = g.app.world.drones.find((x) => x.nest === "NI-06" && x.bay === 1)!, [lat, lon] = g.app.world.frame.toLatLon({ x: -300, y: 300 });
  radio.send(JSON.stringify({ t: "rx", type: TYPE.state, hex: toHex(encodeState({ shortId: d.shortId, mode: "return", battery: 40, lat, lon, alt: 40, speed: 8, direction: 0 })), hops: 1, snr: 9, layer: "bandada", ms: 20, at: Date.now(), auth: true }));
  await wait(() => said.includes("!light") && said.includes("!taken"), "its drone flies home: the server says it, and the landing light goes on");
  /* The same Nest on a post: nobody comes down before its shell is open. It closes over a drone that stands well, and opens before one leaves */
  const shell = () => g.app.bandada.nests().find((n: { id: string }) => n.id === "NI-06")!.shells![1];
  assert.equal(shell(), null);
  deck.stdin.write("!shell\n!middle\n");
  await wait(() => shell() === "opening", "it has a shell, and it opens because a drone comes");
  await wait(() => shell() === "open", "the server sees it open");
  deck.stdin.write("!land\n");
  await wait(() => place().charging && (place().amps ?? 0) > 7, "it sees it charge, with drone and amperes");
  assert.equal(place().shortId, 7);
  assert.equal(place().why, undefined);
  const slow = async (what: () => boolean, name: string) => { for (let i = 0; i < 12 && !what(); i++) await new Promise((r) => setTimeout(r, 1000)); assert.ok(what(), name); console.log(`ok   ${name}`); };
  await slow(() => shell() === "closed", "nobody else is on the way: it closes, and goes on charging");
  g.app.bandada.shells!.leave("NI-06", 1, d.shortId, g.app.now);
  await wait(() => shell() === "open", "the drone has to leave: open");
  ws.send("rubbish");
  deck.stdin.write('{"t":"charge","amps":99}\n');
  await wait(() => said.includes("!dropped"), "an order that does not exist is dropped");
  deck.stdin.write("!break\n");
  await wait(() => !place().charging, "a broken strip: dark, and the server sees it");
  await wait(() => place().why !== undefined, `and why: ${place().why ?? "it comes"}`);
} catch (e) { bad = 1; console.error(e); } finally { deck.kill(); await g.stop(); }
process.exit(bad);
