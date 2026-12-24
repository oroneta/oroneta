/* Copies the 3D models that exist in hardware/ and the calculated figures. What is not there yet is left out of the page. */
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const root = new URL("../../../", import.meta.url), here = new URL("../", import.meta.url), at = (p) => new URL(p, root);
const MODELS = {
  ...Object.fromEntries(["QN020", "QN035", "QN050", "QN100", "QN210"].map((c) => [c, `hardware/${c.toLowerCase()}/web/${c}.glb`])),
  CENTINELA: "hardware/centinela/web/CENTINELA.glb",
  ...Object.fromEntries(["XS", "S", "M", "L"].map((s) => [`NEST-${s}`, `hardware/nest/${s.toLowerCase()}/web/NEST-${s}.glb`])),
  PLUMA: "hardware/pluma/renders/pluma.glb",
};
/* Pluma may not show the symbol of ARIS Radio, nor the seal of the ARIS Alliance before it is verified (brand/README.md, "ARIS marking").
   A program cannot see that. Look at both sides of a new model, and then write the start of its sha256 here. Any other file stays out. */
const LOOKED_AT = { PLUMA: ["8986f755efe85c84"] };

rmSync(new URL("public/models/", here), { recursive: true, force: true });
mkdirSync(new URL("public/models/", here), { recursive: true });
const files = {};
for (const [id, path] of Object.entries(MODELS)) {
  if (!existsSync(at(path))) { console.warn(`${id}: not there yet, left out`); continue; }
  const b = readFileSync(at(path)), hash = createHash("sha256").update(b).digest("hex").slice(0, 16);
  if (LOOKED_AT[id] && !LOOKED_AT[id].includes(hash)) { console.warn(`${id}: ${hash} has not been looked at, left out. See scripts/models.mjs`); continue; }
  copyFileSync(at(path), new URL(`public/models/${id}.glb`, here));
  files[id] = b.length;
}
/* The table "Drones" of hardware/CALCULATIONS.md, which calc.py writes. */
const rows = Object.fromEntries(readFileSync(at("hardware/CALCULATIONS.md"), "utf8").split("\n## Drones")[1].split("\n## ")[0].split("\n").filter((l) => l.startsWith("|")).map((l) => l.split("|").slice(1, -1).map((c) => c.replaceAll("*", "").trim())).map(([k, ...v]) => [k, v]).reverse());
const row = (k) => { if (rows[k]?.length !== 5) throw new Error(`hardware/CALCULATIONS.md has no row "${k}"`); return rows[k]; };
const mass = row("Take-off mass"), hover = row("Hover time, 20 % kept"), cruise = row("Cruise time, 20 % kept"), wind = row("Wind limit proposed");
const calculated = Object.fromEntries(["QN020", "QN035", "QN050", "QN100", "QN210"].map((c, i) => [c, { mass: mass[i], hover: hover[i], cruise: cruise[i], wind: wind[i] }]));
mkdirSync(new URL("src/generated/", here), { recursive: true });
writeFileSync(new URL("src/generated/hardware.json", here), JSON.stringify({ files, calculated }, null, 1) + "\n");
/* GPL: whoever receives the WebAssembly must be able to get the sources that are ours. Those of ARIS are at their own address. */
mkdirSync(new URL("public/aris-air-source/", here), { recursive: true });
for (const f of ["radio/src/main.c", "radio/src/air.c", "radio/src/air.h", "apps/live/wasm/line.c", "apps/live/wasm/chunks.c", "apps/live/wasm/build.sh"]) copyFileSync(at(f), new URL(`public/aris-air-source/${f.split("/").pop()}`, here));
console.log(`${Object.keys(files).length} models, ${(Object.values(files).reduce((a, b) => a + b, 0) / 1e6).toFixed(1)} MB, loaded only when they are looked at`);
