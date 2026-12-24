import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

/* Relative addresses: the same files work at any path of GitHub Pages. Nothing is fetched from anywhere else. */
export default defineConfig({
  base: "./",
  plugins: [react()],
  worker: { format: "es" },
  server: { host: "127.0.0.1", port: 5175, strictPort: true },
  preview: { host: "127.0.0.1", port: 5175, strictPort: true },
  build: { chunkSizeWarningLimit: 700, target: "es2022" },
});
