import { randomBytes } from "node:crypto";
import { appendFileSync, chmodSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { parseEnv } from "node:util";
import { serve } from "./serve.ts";

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const envFile = process.env.ORONETA_ENV ?? here("../.env");
const env: Record<string, string | undefined> = { ...(existsSync(envFile) ? parseEnv(readFileSync(envFile, "utf8")) : {}), ...process.env };

/** Secrets that are missing are made up once and kept in .env, readable only by its owner. */
const made: string[] = [];
const secret = (name: string, bytes: number): string => {
  const old = env[name];
  if (old) { if (old.length < 12) throw new Error(`${name} is too short: use 12 characters or more`); return old; }
  const v = randomBytes(bytes).toString("base64url");
  made.push(`${name}=${v}`);
  return v;
};
const number = (name: string, or: number, min: number, max: number): number => { const v = Number(env[name] ?? or); if (!(v >= min && v <= max)) throw new Error(`${name} must be between ${min} and ${max}`); return v; };

const db = env.ORONETA_DB ?? here("../data/oroneta.db");
if (db !== ":memory:") mkdirSync(dirname(db), { recursive: true });
const radio = env.ORONETA_RADIO ?? "auto";
if (radio !== "auto" && radio !== "aris" && radio !== "model") throw new Error("ORONETA_RADIO must be auto, aris or model");

const users = [
  { email: "admin@llevant.example", name: "Port administrator", role: "admin" as const, password: secret("ORONETA_ADMIN_PASSWORD", 15) },
  { email: "operator@llevant.example", name: "Control room", role: "operator" as const, password: secret("ORONETA_OPERATOR_PASSWORD", 15) },
  { email: "viewer@llevant.example", name: "Harbour office", role: "viewer" as const, password: secret("ORONETA_VIEWER_PASSWORD", 15) },
];
const sealKey = secret("ORONETA_SEAL_KEY", 32), totpKey = secret("ORONETA_TOTP_KEY", 32);
/* Real Centinelas: ORONETA_CENTINELAS={"CN-01":"token", ...}. Without it, the simulator. */
const centinelas = env.ORONETA_CENTINELAS ? (JSON.parse(env.ORONETA_CENTINELAS) as Record<string, string>) : undefined;
if (centinelas && Object.values(centinelas).some((t) => typeof t !== "string" || t.length < 24)) throw new Error("Every Centinela needs a token of 24 characters or more");
/* Real Nests: ORONETA_NESTS={"NI-01":"token", "NI-06/2":"token", ...}. They charge without it. */
const nests = env.ORONETA_NESTS ? (JSON.parse(env.ORONETA_NESTS) as Record<string, string>) : undefined;
if (nests && (!centinelas || Object.values(nests).some((t) => typeof t !== "string" || t.length < 24))) throw new Error("Real nests need real Centinelas, and a token of 24 characters or more each");
if (made.length) { mkdirSync(dirname(envFile), { recursive: true }); appendFileSync(envFile, `${made.join("\n")}\n`, { mode: 0o600 }); chmodSync(envFile, 0o600); }

const host = env.ORONETA_HOST ?? "127.0.0.1";
const r = await serve({
  host, port: number("ORONETA_PORT", 4100, 0, 65535), db, sealKey, totpKey,
  ...(env.ORONETA_REMOTE_PORT ? { remotePort: number("ORONETA_REMOTE_PORT", 0, 1, 65535) } : {}), remoteSessionHours: number("ORONETA_REMOTE_SESSION_HOURS", 8, 0.1, 24), remoteIdleMin: number("ORONETA_REMOTE_IDLE_MIN", 30, 1, 480), radio, users, speed: number("ORONETA_SPEED", 1, 0.1, 50), seed: number("ORONETA_SEED", 7, 0, 2 ** 31),
  sessionHours: number("ORONETA_SESSION_HOURS", 12, 0.1, 720), origins: (env.ORONETA_ORIGINS ?? "").split(",").map((x) => x.trim()).filter(Boolean), dist: env.ORONETA_DIST ?? here("../../mirador/dist"), ...(centinelas ? { centinelas } : {}), ...(nests ? { nests } : {}),
});
console.log(`Oroneta is listening on http://${host}:${r.port} (radio: ${r.app.field.radio().engine})`);
if (r.remotePort) console.log(`The door for the remote proxy is on http://127.0.0.1:${r.remotePort}`);
if (made.length) console.log(`First start: the demo passwords are in ${envFile}. Users: ${users.map((u) => u.email).join(", ")}`);
for (const sig of ["SIGINT", "SIGTERM"] as const) process.once(sig, () => { void r.stop().then(() => process.exit(0)); });
