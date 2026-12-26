import type { Drone } from "@oroneta/contract";
import { t } from "../i18n";
import type { Tone } from "./format";

/** Health in words, only from what the drone itself reports. */
export function health(d: Drone, now: number): { tone: Tone; text: string } {
  const f = t.fleet;
  if (d.mode === "fault") return { tone: "bad", text: f.fault };
  if (d.mode === "lost") return { tone: "bad", text: f.lost };
  if (d.besideNest) return { tone: "warn", text: f.beside };
  if (!d.link.lastHeard) return { tone: "idle", text: f.unknown };
  if (d.pilot) return { tone: "info", text: f.pilot };
  if (d.notSeeing) return { tone: "warn", text: f.blind };
  if (d.mode !== "nest" && now - d.link.lastHeard > 10_000) return { tone: "warn", text: f.quiet };
  if (d.charge?.fault) return { tone: "warn", text: d.charge.fault };
  if (d.link.warning) return { tone: "warn", text: d.link.warning };
  if (d.mode === "nest") return d.battery < 35 ? { tone: "info", text: f.charging } : { tone: "ok", text: f.good };
  return d.battery < 20 || d.spareMin <= 0 ? { tone: "warn", text: f.low } : { tone: "ok", text: f.good };
}
