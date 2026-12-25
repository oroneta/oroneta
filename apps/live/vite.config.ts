import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { defineConfig, type Plugin } from "vite";

/** The licence of the font goes wherever the font goes. */
const licence: Plugin = { name: "font-licence", generateBundle() { this.emitFile({ type: "asset", fileName: "PlusJakartaDisplay-OFL.txt", source: readFileSync(new URL("../../packages/ui/src/fonts/OFL.txt", import.meta.url)) }); } };

/* Relative addresses: the same files work at any path of GitHub Pages. Nothing is fetched from anywhere else. */
export default defineConfig({
  base: "./",
  plugins: [react(), licence],
  worker: { format: "es" },
  server: { host: "127.0.0.1", port: 5175, strictPort: true },
  preview: { host: "127.0.0.1", port: 5175, strictPort: true },
  build: { chunkSizeWarningLimit: 700, target: "es2022" },
});
