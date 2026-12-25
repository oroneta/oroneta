/* Paints the port from above, and writes where its corners are. A real customer gets the same folder with a real aerial photo: see packages/ui/src/map/aerial.ts. Needs avifenc. */
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { inChrome, root } from "./chrome.mjs";

const site = JSON.parse(readFileSync(`${root}spec/port-llevant.json`, "utf8")), out = `${root}packages/ui/src/assets/site`;
const [la, lo] = site.centre, K = 111320 * Math.cos((la * Math.PI) / 180), ll = (x, y) => [+(la + y / 111320).toFixed(7), +(lo + x / K).toFixed(7)];
const PICTURES = [{ name: "far", area: [-5000, -3200, 5000, 3200], scale: 0.24, q: 46 }, { name: "wide", area: [-1700, -1050, 1700, 1050], scale: 1, q: 44, minK: 0.2 }, { name: "near", area: [-1250, -720, 560, 720], scale: 2.2, q: 44, minK: 1.1 }];
mkdirSync(out, { recursive: true });
await inChrome("aerial.html", async (picture) => {
  const pictures = [];
  for (const { name, area: [x0, y0, x1, y1], scale, q, minK } of PICTURES) {
    const png = `${out}/${name}.png`;
    writeFileSync(png, await picture(x0, y0, x1, y1, scale));
    if (process.env.KEEP) writeFileSync(`${process.env.KEEP}/${name}.png`, readFileSync(png));
    execFileSync("avifenc", ["-q", String(q), "-s", "4", png, `${out}/${name}.avif`], { stdio: "ignore" }); rmSync(png);
    pictures.push({ file: `${name}.avif`, corners: { nw: ll(x0, y1), ne: ll(x1, y1), sw: ll(x0, y0) }, ...(minK && { minK }) });
  }
  // The same ground without cars, trees and cranes, for the camera view, and where those stand.
  const [x0, y0, x1, y1] = PICTURES[2].area, png = `${out}/ground.png`, { picture: bare, things } = await picture(x0, y0, x1, y1, 2.2, true);
  writeFileSync(png, Buffer.from(bare.slice(bare.indexOf(",") + 1), "base64"));
  execFileSync("avifenc", ["-q", "42", "-s", "4", png, `${out}/ground.avif`], { stdio: "ignore" }); rmSync(png);
  writeFileSync(`${out}/things.json`, JSON.stringify(things) + "\n");
  writeFileSync(`${out}/aerial.json`, JSON.stringify({ site: site.id, credit: "Port de Llevant from above, drawn by Oroneta", pictures, ground: { file: "ground.avif", corners: pictures[2].corners } }, null, 1) + "\n");
});
