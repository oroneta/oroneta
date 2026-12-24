import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The browser only ever talks to its own origin; in development Vite forwards /api to the server.
const server = process.env.ORONETA_SERVER ?? "http://127.0.0.1:4100";
const proxy = { "/api": { target: server, ws: true, changeOrigin: true } };

export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5174, strictPort: true, proxy },
  preview: { host: "127.0.0.1", port: 5174, strictPort: true, proxy },
  build: { chunkSizeWarningLimit: 700 },
});
