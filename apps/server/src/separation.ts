/**
 * How far apart two drones are planned to fly, and why. This is the only place with these numbers.
 *
 * Every drone follows its line as it measures it. What it measures is wrong by some metres, and never tells.
 * So two planned lines keep the error of both drones, taken together at their worst, plus their bodies.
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
/** Standard deviations covered for each of the two drones. A single one stays inside 99.97 % of the time sideways and 99.99 % in height. */
const SIGMAS = 4;
/** Side to side of the largest one, with propellers; and its height. */
const BODY_M = 1.2, BODY_H_M = 0.6;

const sideways = SIGMAS * SENSOR.gnssM + SENSOR.gustM, upright = SIGMAS * SENSOR.baroM + SENSOR.heightHoldM;
/** Between two lines at the same height: 16 m. */
export const SEP_H = Math.ceil(2 * sideways + BODY_M);
/** Between two heights: 12 m. */
export const SEP_V = Math.ceil(2 * upright + BODY_H_M);
/** Inside a warehouse. */
export const SEP_INDOOR = 3;
/** From here down, two drones are too close, whatever the plan said. The tests watch the true distance. */
export const TOO_CLOSE_M = 5;

const LOWEST_M = 24;
/** The heights that may be used outdoors, lowest first. */
export const layers = (maxAltM: number): number[] => { const out: number[] = []; for (let h = LOWEST_M; h + upright <= maxAltM; h += SEP_V) out.push(h); return out; };
