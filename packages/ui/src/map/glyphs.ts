import type { ModelCode } from "@oroneta/contract";

/** Top views, nose up, in a box from -24 to 24. Drawn from one source on the map and in lists. They continue the icon of the first Oroneta. */
const c = (x: number, y: number, r: number) => `M${x + r} ${y}a${r} ${r} 0 1 0 ${-2 * r} 0a${r} ${r} 0 1 0 ${2 * r} 0`;
const four = (x: number, y: number, r: number) => c(-x, -y, r) + c(x, -y, r) + c(-x, y, r) + c(x, y, r);
const arms = (x0: number, y0: number, x1: number, y1: number) =>
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => `M${a! * x0} ${b! * y0}L${a! * x1} ${b! * y1}`).join("");
const pill = (w: number, h: number) => `M${-w} ${-h + w}a${w} ${w} 0 0 1 ${2 * w} 0V${h - w}a${w} ${w} 0 0 1 ${-2 * w} 0Z`;

export const DRONE_GLYPH: Record<ModelCode, { path: string; px: number }> = {
  // Ducts that touch: it bumps into things and keeps flying.
  QN020: { px: 19, path: four(10.5, 10.5, 9.5) + c(0, 0, 3.5) },
  // A thin racing cross.
  QN035: { px: 21, path: four(16, 15, 5.5) + arms(2.5, 4, 12, 11) + "M0 -8L3.5 -2V6H-3.5V-2Z" },
  // The original icon.
  QN050: { px: 25, path: four(15, 15, 7) + arms(4, 5, 10, 10) + pill(4, 10) },
  // The ball in the middle is the 360 camera.
  QN100: { px: 31, path: four(16, 16, 6.5) + arms(6, 6, 11.5, 11.5) + c(0, 0, 8) + c(0, 0, 2.6) },
  // Long booms and a wide body.
  QN210: { px: 40, path: four(17, 15, 6) + "M-17 -9V9M17 -9V9M-17 0H-7M17 0H7M-5 -12H5L7 -6V9L4 13H-4L-7 9V-6Z" + c(0, -4, 2.6) },
};
export const NOSE = "M0 -23L3 -18H-3Z";
/** The swallow of the logo, centred on 0,0 and pointing to +x, one unit long. */
export const SWALLOW = "M0.527 -0.061C0.273 0.143 0.043 0.223 -0.467 0.333C-0.281 0.244 -0.178 0.194 -0.021 0.087C-0.213 0.063 -0.291 0.017 -0.42 -0.078C-0.052 -0.017 0.155 -0.006 0.527 -0.061ZM0.203 -0.049C0.049 -0.142 -0.051 -0.208 -0.139 -0.334C-0.117 -0.195 -0.085 -0.127 -0.011 -0.048C0.06 -0.045 0.13 -0.045 0.203 -0.049Z";
