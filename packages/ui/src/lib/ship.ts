import type { Vessel } from "@oroneta/contract";

export type ShipKind = "container" | "ferry" | "tanker" | "tug" | "boat";
type Known = Pick<Vessel, "id" | "name" | "lengthM">;
/** What a ship looks like. The site only gives a name and a length, so this is a guess for the drawing and nothing else. The map and the camera draw the same ship. */
export const shipKind = (v: Known): ShipKind =>
  /ferry|costa/i.test(v.name) ? "ferry" : /gas|tank|oil/i.test(v.name) ? "tanker" : v.lengthM > 90 ? "container" : /tug/i.test(v.name) ? "tug" : "boat";
/** Half of the outline of a hull, bow up, for a length of 1: [across as a share of half the width, along]. */
export const HULL: [number, number][] = [[0, 0.5], [0.22, 0.478], [0.5, 0.435], [0.78, 0.375], [0.95, 0.3], [1, 0.2], [1, -0.4], [0.94, -0.47], [0.84, -0.5]];
export const outline = (L: number, W: number): [number, number][] => [...HULL, ...HULL.slice(1).reverse().map(([x, y]) => [-x, y] as [number, number])].map(([x, y]) => [(x * W) / 2, y * L]);
export const beam = (L: number) => Math.max(3.2, L > 90 ? L * 0.145 : L * 0.27);
/** A repeatable pseudo-random sequence, so that things look the same every time. */
export const seeded = (n: number) => () => { n = (n * 16807) % 2147483647; return n / 2147483647; };
export const seedOf = (id: string) => ([...id].reduce((s, c) => s * 31 + c.charCodeAt(0), 7) % 99991) + 1;
/** Weathered container paint, the same as in the picture from above. */
export const PAINT = [0x7e342a, 0x944a2a, 0x2c4e70, 0x34607e, 0x465c48, 0x98948c, 0xb2aea6, 0x582c30, 0x3e4048, 0xa67a38, 0x243654];
export function hullPaint(v: Known): number {
  const kind = shipKind(v), r = seeded(seedOf(v.id + v.name))();
  return kind === "ferry" ? 0xd4d3cc : kind === "tanker" ? 0x6d3029 : kind === "tug" ? 0x2f4a5c : kind === "boat" ? [0xcfcdc4, 0x3f6478, 0xb8b2a2][Math.floor(r * 3)]! : [0x27384a, 0x2f3338, 0x5a2d2a][Math.floor(r * 3)]!;
}
/** The container bays of a ship: places in metres, x across from the middle and z from the middle to the stern, and what is on top. */
export function bays(v: Known): { x: number; z: number; tiers: number; paint: number[]; edge: boolean }[] {
  const L = v.lengthM, W = beam(L), r = seeded(seedOf(v.id + v.name) + 9), house = L * 0.33, across = Math.floor((W * 0.94) / 2.5), out: ReturnType<typeof bays> = [];
  for (let z = -L * 0.38; z < L * 0.46; z += 13.2) {
    if (Math.abs(z - house) < L * 0.075) continue;
    const wide = z < -L * 0.3 ? across - 4 : z < -L * 0.22 ? across - 2 : across, most = Math.min(6, 2 + Math.floor((z + L * 0.4) / 18));
    for (let j = 0; j < wide; j++) {
      const tiers = Math.max(1, most - (r() > 0.72 ? 1 : 0));
      out.push({ x: (j - (wide - 1) / 2) * 2.5, z, tiers, paint: Array.from({ length: tiers }, () => Math.floor(r() * 97)), edge: j === 0 || j === wide - 1 });
    }
  }
  return out;
}
