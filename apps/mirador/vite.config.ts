import react from "@vitejs/plugin-react";
import { existsSync, readFileSync } from "node:fs";
import { defineConfig, type Plugin } from "vite";

/** The licence of the font goes wherever the font goes. */
const licence: Plugin = { name: "font-licence", generateBundle() { this.emitFile({ type: "asset", fileName: "PlusJakartaDisplay-OFL.txt", source: readFileSync(new URL("../../packages/ui/src/fonts/OFL.txt", import.meta.url)) }); } };

/** The 3D models of the drones, straight from hardware/. The browser asks for one when somebody opens the page of a drone. */
const model = (code: string) => new URL(`../../hardware/${code.toLowerCase()}/web/${code}.glb`, import.meta.url);
const models: Plugin = {
  name: "drone-models",
  configureServer(s) { s.middlewares.use("/models", (q, r, next) => { const code = /^\/(QN\d{3})\.glb/.exec(q.url ?? "")?.[1]; if (!code || !existsSync(model(code))) return next(); r.setHeader("content-type", "model/gltf-binary"); r.end(readFileSync(model(code))); }); },
  generateBundle() { for (const code of ["QN020", "QN035", "QN050", "QN100", "QN210"]) if (existsSync(model(code))) this.emitFile({ type: "asset", fileName: `models/${code}.glb`, source: readFileSync(model(code)) }); },
};

// The browser only ever talks to its own origin; in development Vite forwards /api to the server.
const server = process.env.ORONETA_SERVER ?? "http://127.0.0.1:4100";
const proxy = { "/api": { target: server, ws: true, changeOrigin: true } };

export default defineConfig({
  plugins: [react(), licence, models],
  server: { host: "127.0.0.1", port: 5174, strictPort: true, proxy },
  preview: { host: "127.0.0.1", port: 5174, strictPort: true, proxy },
  build: { chunkSizeWarningLimit: 700 },
});
