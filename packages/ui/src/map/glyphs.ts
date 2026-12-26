import type { ModelCode } from "@oroneta/contract";

/** Top views, nose up, in a box from -24 to 24. Drawn from one source on the map and in lists. They continue the icon of the first Oroneta. */
const c = (x: number, y: number, r: number) => `M${x + r} ${y}a${r} ${r} 0 1 0 ${-2 * r} 0a${r} ${r} 0 1 0 ${2 * r} 0`;
const four = (x: number, y: number, r: number) => c(-x, -y, r) + c(x, -y, r) + c(-x, y, r) + c(x, y, r);
const arms = (x0: number, y0: number, x1: number, y1: number) =>
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => `M${a! * x0} ${b! * y0}L${a! * x1} ${b! * y1}`).join("");

export const DRONE_GLYPH: Record<ModelCode, { path: string; px: number }> = {
  // Four rings that touch, a head with one eye, a long back and two small fins.
  QN020: { px: 20, path: four(13.2, 9, 8.7) + "M-3 -18H3L4.4 -14V15L1.6 19.8H-1.6L-4.4 15V-14Z" + "M-4.4 -3.8H4.4M3.2 15.8L4.4 20.6M-3.2 15.8L-4.4 20.6" + c(0, -11.2, 1.9) },
  // A long body with a dark window at the front, and two fins on a pointed tail.
  QN035: { px: 22, path: four(16, 11.4, 5.5) + arms(4.5, 3.4, 11.5, 8.2) + "M-2 -17.8H2L3.5 -17L4.6 -13V13L1.3 20.9H-1.3L-4.6 13V-13L-3.5 -17Z" + "M-4.6 -4.8H4.6M3.2 11L4.8 19M-3.2 11L-4.8 19" },
  // A ray: the body is the wing, and its tips are the antennas.
  QN060: { px: 29, path: four(16.5, 16, 5.5) + arms(6.5, 7.5, 12.5, 12) + "M0 -21C3.5 -21 4.5 -16 5.5 -11C7 -5 14 -4 22 2C14 1 7.5 4 5 11C3.5 16 2.5 19 0 19C-2.5 19 -3.5 16 -5 11C-7.5 4 -14 1 -22 2C-14 -4 -7 -5 -5.5 -11C-4.5 -16 -3.5 -21 0 -21Z" },
  // A wide body with a flat nose and two fins. The ball at the front is the upper 360 camera.
  QN100: { px: 32, path: four(17, 12.6, 6) + arms(5, 8.4, 12, 11) + "M-2.6 -18H2.6L4.4 -12L6.5 -7C8 -5 11.4 -3 11.4 0C11.4 3 6 6 4 11L2.2 17.8H-2.2L-4 11C-6 6 -11.4 3 -11.4 0C-11.4 -3 -8 -5 -6.5 -7L-4.4 -12Z" + "M3.6 12.5L5.4 19.5M-3.6 12.5L-5.4 19.5" + c(0, -12, 1.8) },
  // A long body with a flat nose and two fins, on four arms in a cross.
  QN210: { px: 40, path: four(17, 13.5, 6) + arms(4.4, 5, 12.3, 9.8) + "M-2.6 -13H2.6L4.4 -6V7L2.6 13H-2.6L-4.4 7V-6Z" + "M3.4 9L5 14M-3.4 9L-5 14" + c(0, -7, 1.7) },
};
export const NOSE = "M0 -23L3 -18H-3Z";
/** The swallow of the logo, centred on 0,0 and pointing to +x, one unit long. */
export const SWALLOW = "M0.527 -0.061C0.273 0.143 0.043 0.223 -0.467 0.333C-0.281 0.244 -0.178 0.194 -0.021 0.087C-0.213 0.063 -0.291 0.017 -0.42 -0.078C-0.052 -0.017 0.155 -0.006 0.527 -0.061ZM0.203 -0.049C0.049 -0.142 -0.051 -0.208 -0.139 -0.334C-0.117 -0.195 -0.085 -0.127 -0.011 -0.048C0.06 -0.045 0.13 -0.045 0.203 -0.049Z";
