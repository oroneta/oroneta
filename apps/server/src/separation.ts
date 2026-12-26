/**
 * How far apart two drones are planned to fly, and why. This is the only place with these numbers.
 *
 * Every drone follows its line as it measures it. What it measures is wrong by some metres, and never tells.
 * So two planned lines keep the smallest distance allowed, plus what the errors of both drones can take from it.
 * The simulated sensors (ave.ts) draw their errors from the same table. Assumed from data sheets of the usual parts: to be replaced by measured values.
 *
 * Late positions do not count here: the server never relies on where a drone is now, only on the lines it has reserved for it (corridors.ts).
 */
export const SENSOR = {
  /** Standard deviation per axis of GNSS without corrections, and how slowly it wanders. */
  gnssM: 1.5, gnssTauS: 120,
  /** Barometer against the take-off point. It starts at 0 and drifts with the weather and the temperature. */
  baroM: 1.3, baroTauS: 900,
  /** How far a gust takes it from its line, at most, and how well it keeps a height. */
  gustM: 1.4, heightHoldM: 0.3,
  /** Inside a warehouse: optical flow, marks on the floor and a laser to measure height. */
  indoorM: 0.15, indoorTauS: 60,
} as const;
/** No two drones come closer than this, centre to centre. The gate for three drones together, in docs/business/roadmap.md, asks for the same. The tests watch the true distance. */
export const TOO_CLOSE_M = 10;
/** Standard deviations covered of the difference between the errors of two drones. The errors of one do not depend on the other, so the difference has 1.41 times those of one. Crossings are many: with 3 one in 740 would fail. */
const SIGMAS = 4;

const wander = (one: number): number => SIGMAS * Math.SQRT2 * one;
/** Between two lines at the same height: 22 m. */
export const SEP_H = Math.ceil(TOO_CLOSE_M + wander(SENSOR.gnssM) + 2 * SENSOR.gustM);
/** Between two heights: 18 m. Drones cross one above the other all the time, so this is the one that decides the closest pass. */
export const SEP_V = Math.ceil(TOO_CLOSE_M + wander(SENSOR.baroM) + 2 * SENSOR.heightHoldM);
/** A single drone stays this near to its height 99.99 % of the time. */
const upright = SIGMAS * SENSOR.baroM + SENSOR.heightHoldM;
/** Inside a warehouse. */
export const SEP_INDOOR = 3;

const LOWEST_M = 24;
/** The heights that may be used outdoors, lowest first. */
export const layers = (maxAltM: number): number[] => { const out: number[] = []; for (let h = LOWEST_M; h + upright <= maxAltM; h += SEP_V) out.push(h); return out; };
