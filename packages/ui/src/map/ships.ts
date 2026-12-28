import type { Vessel } from "@oroneta/contract";
import { bays, beam, hullPaint, outline, PAINT, shipKind } from "../lib/ship";

/** As dark as the picture from above under the map. */
const ink = (c: number, light = 1) => `rgb(${[c >> 16, (c >> 8) & 255, c & 255].map((v) => Math.min(255, Math.round((v * 0.72 + 6) * light))).join()})`;
const drawn = new Map<string, HTMLCanvasElement>();
/** Air around the ship, for its shadow. As a share of its length. */
export const AIR = 0.12;
/** A ship from straight above, bow up, painted once for each step of zoom. */
export const forgetShips = () => drawn.clear();
export function shipPicture(b: Vessel, k: number, dpr: number): HTMLCanvasElement {
  const want = Math.min(8, Math.max(0.25, 2 ** Math.ceil(Math.log2(k * dpr)))), px = Math.min(want, 1500 / b.lengthM), key = `${b.id}/${b.name}/${b.lengthM}/${px}`, have = drawn.get(key);
  if (have) return have;
  const L = b.lengthM, W = beam(L), c = document.createElement("canvas"), g = c.getContext("2d")!, kind = shipKind(b), pad = L * AIR;
  c.width = Math.ceil((W + pad * 2) * px); c.height = Math.ceil((L + pad * 2) * px);
  g.setTransform(px, 0, 0, px, c.width / 2, c.height / 2);
  const hull = (f: number, dx = 0, dy = 0) => { g.beginPath(); outline(L * f, W * f).forEach(([x, y], i) => (i ? g.lineTo(x + dx, dy - y) : g.moveTo(x + dx, dy - y))); g.closePath(); };
  const box = (x: number, z: number, w: number, d: number, color: string) => { g.fillStyle = color; g.fillRect(x - w / 2, z - d / 2, w, d); };
  /** Something that stands on the deck: its shadow falls on what is next to it. */
  const block = (x: number, z: number, w: number, d: number, h: number, color: number) => { g.fillStyle = "rgba(6,9,14,.42)"; g.fillRect(x - w / 2 + h * 0.18, z - d / 2 - h * 0.14, w, d); box(x, z, w, d, ink(color)); g.strokeStyle = "rgba(255,255,255,.16)"; g.lineWidth = Math.max(0.12, 0.7 / px); g.strokeRect(x - w / 2, z - d / 2, w, d); };
  g.save(); g.filter = `blur(${Math.max(1, L * 0.008 * px)}px)`; g.fillStyle = "rgba(4,8,12,.6)"; hull(1, L * 0.022, -L * 0.016); g.fill(); g.restore();
  hull(1); g.fillStyle = ink(hullPaint(b)); g.fill();
  hull(0.955); g.fillStyle = ink(kind === "tanker" ? 0x71463a : kind === "container" ? 0x5b5f5c : kind === "ferry" ? 0xb9b7ae : 0x8f8b80); g.fill();
  if (kind === "container") {
    for (const y of bays(b)) { const top = PAINT[y.paint.at(-1)! % PAINT.length]!; box(y.x, y.z, 2.36, 12.1, ink(top, 0.86 + y.tiers * 0.05)); g.fillStyle = "rgba(6,9,14,.35)"; g.fillRect(y.x + 0.98, y.z - 6.05, 0.2, 12.1); }
    block(0, L * 0.33, W * 0.9, L * 0.045, 16, 0xd9d8d1); box(0, L * 0.33 + L * 0.012, W * 0.7, L * 0.008, ink(0x33404b)); block(0, L * 0.385, W * 0.3, L * 0.03, 10, 0x33506a);
  } else if (kind === "ferry") {
    for (let i = 0; i < 4; i++) block(0, L * 0.05 + i * L * 0.012, W * (0.92 - i * 0.1), L * (0.74 - i * 0.09), 5, [0xcfcec7, 0xdcdbd4, 0xd2d1ca, 0xe0dfd8][i]!);
    block(0, -L * 0.2, W * 0.94, L * 0.035, 5, 0xdcdbd4); box(0, -L * 0.219, W * 0.8, L * 0.006, ink(0x26313b)); block(0, L * 0.2, W * 0.3, L * 0.06, 8, 0x2f5f78);
    for (const s of [-1, 1]) for (let z = -L * 0.12; z < L * 0.3; z += 13) box(s * W * 0.42, z, 2.4, 8, ink(0xb5602f));
  } else if (kind === "tanker") {
    box(0, -L * 0.03, 1.2, L * 0.66, ink(0x9a9a94));
    for (const z of [-0.28, -0.11, 0.06, 0.21]) { const R = W * 0.36, l = g.createRadialGradient(-R * 0.35, z * L + R * 0.3, R * 0.1, 0, z * L, R); l.addColorStop(0, ink(0xe6e3da)); l.addColorStop(1, ink(0x8f8c84)); g.fillStyle = "rgba(6,9,14,.45)"; g.beginPath(); g.arc(R * 0.24, z * L - R * 0.18, R, 0, 7); g.fill(); g.fillStyle = l; g.beginPath(); g.arc(0, z * L, R, 0, 7); g.fill(); }
    block(0, L * 0.36, W * 0.82, L * 0.09, 13, 0xd9d8d1); block(0, L * 0.43, W * 0.25, L * 0.03, 8, 0x4c5a62);
  } else {
    const z = kind === "tug" ? -L * 0.08 : -L * 0.12;
    if (kind === "tug") { g.strokeStyle = ink(0x1c1d20); g.lineWidth = 0.8; hull(1); g.stroke(); box(0, L * 0.2, 1.8, 1.8, ink(0x3d3f43)); } else { block(0, L * 0.22, W * 0.5, L * 0.14, 0.8, 0x5d6a5f); }
    block(0, z, W * 0.62, L * 0.26, 3, 0xd9d8d1); block(0, z - L * 0.03, W * 0.46, L * 0.13, 1.5, 0xe4e3dc); box(0, z - L * 0.085, W * 0.4, L * 0.022, ink(0x26313b));
  }
  hull(0.985); g.strokeStyle = "rgba(226,230,236,.4)"; g.lineWidth = Math.max(0.16, 0.9 / px); g.stroke();
  if (drawn.size > 160) drawn.delete(drawn.keys().next().value!);
  drawn.set(key, c);
  return c;
}
