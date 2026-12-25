/* Copies the 3D models that exist in hardware/. What is not there yet is left out of the page. */
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const root = new URL("../../../", import.meta.url), here = new URL("../", import.meta.url), at = (p) => new URL(p, root);
const MODELS = {
  ...Object.fromEntries(["QN020", "QN035", "QN060", "QN100", "QN210"].map((c) => [c, `hardware/${c.toLowerCase()}/web/${c}.glb`])),
  CENTINELA: "hardware/centinela/web/CENTINELA.glb",
  ...Object.fromEntries(["XS", "S", "M", "L"].map((s) => [`NEST-${s}`, `hardware/nest/${s.toLowerCase()}/web/NEST-${s}.glb`])),
  PLUMA: "hardware/pluma/renders/pluma.glb",
};
/* Pluma may not show the symbol of ARIS Radio, nor the seal of the ARIS Alliance before it is verified (brand/README.md, "ARIS marking").
   A program cannot see that. Look at both sides of a new model, and then write the start of its sha256 here. Any other file stays out. */
const LOOKED_AT = { PLUMA: ["8986f755efe85c84"] };
/* The model, the picture and the figures of one drone are three files that change at different moments. The page shows them side by side, so they
   go together or the build stops. Look at the drone on the page, compare it with its figures, and then write its new mark here. */
const TOGETHER = { QN020: ["97ea528ddf3ffae7"], QN035: ["77af60925cadbad0"], QN060: ["b933819584b7ddc9"], QN100: ["667394b8b27c907c"], QN210: ["a8689f69d299958f"] };

const apart = [];
const sha = (...parts) => { const h = createHash("sha256"); for (const x of parts) h.update(x); return h.digest("hex").slice(0, 16); };
for (const m of JSON.parse(readFileSync(at("spec/fleet.json"), "utf8")).models) {
  const glb = at(MODELS[m.code]), own = at(`hardware/${m.code.toLowerCase()}/model.json`), cad = JSON.parse(readFileSync(own, "utf8")).mass_total;
  const mark = sha(readFileSync(glb), readFileSync(at(`packages/ui/src/assets/drones/${m.code}.webp`)), JSON.stringify([m.name, m.prop_in, m.mass_g, m.flight_min, m.wind_ms, m.nest, m.sensors]));
  if (Math.abs(cad - m.mass_g) > 1) apart.push(`${m.code}: the model weighs ${cad} g and spec/fleet.json says ${m.mass_g} g`);
  else if (!TOGETHER[m.code]?.includes(mark)) apart.push(`${m.code}: its model, picture or figures have changed. Look at them together, then write ${mark}`);
}
if (apart.length) {
  console.error(`${apart.join("\n")}\nSee TOGETHER in apps/live/scripts/models.mjs`);
  // To work on the page it is only a warning. What is for the public stops here, before anything is written.
  if (process.argv.includes("--public")) process.exit(1);
}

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
mkdirSync(new URL("src/generated/", here), { recursive: true });
writeFileSync(new URL("src/generated/hardware.json", here), JSON.stringify({ files }, null, 1) + "\n");
/* GPL: whoever receives the WebAssembly must be able to get the sources that are ours. Those of ARIS are at their own address. */
mkdirSync(new URL("public/aris-air-source/", here), { recursive: true });
for (const f of ["radio/src/main.c", "radio/src/air.c", "radio/src/air.h", "apps/live/wasm/line.c", "apps/live/wasm/chunks.c", "apps/live/wasm/build.sh", "apps/live/wasm/ARIS-COMMIT"]) copyFileSync(at(f), new URL(`public/aris-air-source/${f.split("/").pop()}`, here));
console.log(`${Object.keys(files).length} models, ${(Object.values(files).reduce((a, b) => a + b, 0) / 1e6).toFixed(1)} MB, loaded only when they are looked at`);
