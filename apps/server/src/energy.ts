/** Energy model shared by the server and the simulated drone. Calculated from fleet.json targets, not measured. */
import type { Model } from "./site.ts";

/** Nobody spends this: what is left after landing. */
export const FLOOR_PCT = 12;
/** On top of the reserve: when it goes below, the drone turns round by itself. */
export const TRIGGER_PCT = 3;

/** Percent of battery per second at an air speed. fleet.json gives the flight time at cruise. */
export const drain = (m: Model, airSpeed: number): number => (100 / (m.flight_min * 60)) * (0.85 + 0.15 * (airSpeed / m.cruise_ms) ** 2);
/** Ground speed that can be kept against the wind. */
export const groundSpeed = (m: Model, windMs: number, want = m.cruise_ms): number => Math.max(1, Math.min(want, m.max_ms - windMs));
export const climbS = (m: Model, alt: number): number => alt / m.climbMs + 3;
/** To come down, as Ave counts it on board (firmware/ave): slower than it often is, and it waits over the nest. */
export const landS = (alt: number): number => alt / 1.5 + 20;

/** Percent for a flight of so many metres, with the wind always against. */
export function flightPct(m: Model, metres: number, windMs: number): number {
  const v = groundSpeed(m, windMs);
  return drain(m, v + windMs) * (metres / v);
}
/** Percent that must be left so many metres from home to come back: way home, landing, 20 % for surprises and the floor. */
export function reserve(m: Model, homeM: number, alt: number, windMs: number): number {
  return (flightPct(m, homeM, windMs) + drain(m, windMs) * landS(alt)) * 1.2 + FLOOR_PCT;
}
