/* The pictures of the five drones in the panel, from the same 3D models that are printed. Run it again when a model changes. Needs cwebp. */
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { inChrome, root } from "./chrome.mjs";

const out = `${root}packages/ui/src/assets/drones`;
mkdirSync(out, { recursive: true });
await inChrome("drones.html", async (picture) => {
  for (const code of ["QN020", "QN035", "QN060", "QN100", "QN210"]) {
    const glb = `hardware/${code.toLowerCase()}/web/${code}.glb`, png = `${out}/${code}.png`, photo = `${root}hardware/${code.toLowerCase()}/web/${code}_photo.png`;
    // The newer models come with a photo of their own, 1600 x 1000: the same framing as the others.
    if (existsSync(photo)) { execFileSync("cwebp", ["-quiet", "-q", "84", "-crop", "0", "58", "1600", "933", "-resize", "900", "0", photo, "-o", `${out}/${code}.webp`]); console.log(code, "photo"); continue; }
    if (!existsSync(root + glb)) { console.warn(`${code}: no model yet`); continue; }
    writeFileSync(png, await picture("/" + glb));
    execFileSync("cwebp", ["-quiet", "-q", "84", "-resize", "900", "0", png, "-o", `${out}/${code}.webp`]);
    rmSync(png); console.log(code);
  }
});
