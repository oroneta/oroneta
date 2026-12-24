/** What the engine needs from Node: files of spec/ and the aris-air process. The browser has its own versions of both (engine.ts). */
import { spawn } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import type { DroneModel } from "@oroneta/contract";
import { App, type AppOptions } from "./app.ts";
import { ArisRadio, type Lines } from "./aris.ts";
import { World, type SiteFile } from "./site.ts";

const spec = (name: string) => JSON.parse(readFileSync(new URL(`../../../spec/${name}`, import.meta.url), "utf8")) as unknown;
/** Each call reads again: nobody shares the object. */
export const portFile = (): SiteFile => spec("port-llevant.json") as SiteFile;
export const fleet = (): DroneModel[] => (spec("fleet.json") as { models: DroneModel[] }).models;
export const portWorld = (file: SiteFile = portFile()): World => new World(file, fleet());

export const ARIS_BINARY = process.env.ORONETA_ARIS_AIR ?? fileURLToPath(new URL("../../../radio/build/aris-air", import.meta.url));
export const arisAvailable = (): boolean => existsSync(ARIS_BINARY);
export function arisProcess(binary = ARIS_BINARY): Lines {
  const child = spawn(binary, [], { stdio: ["pipe", "pipe", "pipe"] });
  child.stderr.resume();
  child.stdin.on("error", () => {});
  return {
    send: (line) => { child.stdin.write(line + "\n"); },
    onLine: (f) => { createInterface({ input: child.stdout }).on("line", f); },
    onFail: (f) => { child.on("error", f); child.on("exit", (code) => f(new Error(`aris-air stopped (code ${code})`))); },
    close: () => { child.stdin.end(); child.kill(); },
  };
}

export interface NodeOptions extends Omit<AppOptions, "radio" | "site" | "models"> { radio: "auto" | "aris" | "model"; /** Another site than the customer's: for the tests. */ site?: SiteFile }
/** auto: the real ARIS code if it is built, and if not the simple model. */
export async function createApp({ radio, site = portFile(), ...o }: NodeOptions): Promise<App> {
  const all = { ...o, site, models: fleet() };
  if (!o.field && radio !== "model" && (radio === "aris" || arisAvailable())) {
    const aris = new ArisRadio(o.seed, arisProcess());
    try { return await App.create({ ...all, radio: aris }); } catch (e) { aris.close(); if (radio === "aris") throw e; console.error(`The ARIS engine did not start, using the simple model: ${String(e)}`); }
  }
  return App.create(all);
}
