/** Moving a drone by steps: sizes and directions. The checks are in bandada.ts, the same as for any other order. */
import type { StepMove, StepRequest } from "@oroneta/contract";
import type { P } from "./geo.ts";

export const STEP = {
  sizes: [5, 10, 25] as (5 | 10 | 25)[], size: 10 as const, upM: 5, degrees: 45 as const,
  /** Slow, because somebody is looking at it. */ speedMs: 4,
  /** An order that does not arrive in this time is worth nothing: the person has already looked again. */ ttlS: 30,
  /** With an older report nobody knows where it is. It speaks every 5 s. */ oldMs: 8000,
  timeoutS: 180, /** How long the panel is told why it was taken back. */ sayMs: 600_000,
  /** The nose is turned back when it is further off than this. */ offDeg: 8, aimMs: 4000,
};
export const MOVES: StepMove[] = ["forward", "back", "left", "right", "up", "down", "turn_left", "turn_right"];
/** Degrees from the nose, for the moves on the level. */
export const LEVEL: Partial<Record<StepMove, number>> = { forward: 0, right: 90, back: 180, left: 270 };
/** Degrees that it turns, clockwise. 0: it is not a turn. */
export const turned = (r: StepRequest): number => (r.move === "turn_right" ? 1 : r.move === "turn_left" ? -1 : 0) * (r.degrees ?? STEP.degrees);
export const ahead = (m: number, heading: number): P => { const a = (heading * Math.PI) / 180; return { x: Math.sin(a) * m, y: Math.cos(a) * m }; };
