/** Contract between the server and Mirador. Units: metres, m/s, degrees, percent, Unix ms unless said otherwise. */
export type LatLon = [lat: number, lon: number];
export type ModelCode = "QN020" | "QN035" | "QN060" | "QN100" | "QN210";
export type Mode = "nest" | "takeoff" | "route" | "hold" | "observe" | "return" | "landing" | "lost" | "fault";
export type AlertClass = "person" | "vehicle" | "vessel" | "fire" | "smoke" | "intrusion" | "object_in_water" | "hotspot" | "tamper" | "interference";
export type Sensor = "camera" | "thermal" | "camera360" | "radio" | "other";
export type Role = "viewer" | "operator" | "admin";

export interface DroneModel { code: ModelCode; name: string; prop_in: number; role: string; radios: 1 | 2; mass_g: number; flight_min: number; cruise_ms: number; max_ms: number; wind_ms: number; nest: string; sensors: string[]; camera360: boolean; swarm: string }

/** dic: registration plate inherited from the first Oroneta, e.g. ESP00012-060-0001 (country+serial, model, unit). */
export interface Drone {
  id: string; shortId: number; dic: string; name: string; model: ModelCode; mode: Mode;
  pos: LatLon; alt: number; heading: number; speed: number; battery: number;
  /** Minutes of flight left after keeping what it needs to return. */
  spareMin: number;
  homeNest: string; routeId?: string; taskId?: string; target?: LatLon;
  link: { via: string | null; hops: number; snr: number; lastHeard: number; layer: "bandada" | "troncal" | null;
    /** When each radio of the drone itself was last heard, and by which Centinela. null: never, or it has no such radio. What another one says again for it does not count. */
    ways?: { bandada: { at: number; via: string } | null; troncal: { at: number; via: string } | null };
    /** One of its two radios is not heard, ready to show: "Flock lost, on the backbone". Absent: nothing to warn of. */
    warning?: string };
  video: boolean;
  /** What it is doing, ready to show: "Taking over from Plus 1". */
  duty?: string;
  /** It holds its place as a flying radio relay, instead of this Centinela. */
  relay?: string;
  /** Somebody moves it by steps. `heading`: where "forward" points. `until`: Oroneta takes it back then, if there is no other step. `busy`: a step is on its way, so another one would be refused. */
  manual?: { by: string; until: number; heading: number; busy: boolean };
  /** It could not land on its nest and is on the safe place next to it. It does not fly until somebody puts it back. */
  besideNest?: { since: number };
  /** A person flies it with a hand controller, in sight. It obeys nothing from here until they give it back, and Oroneta keeps the others away. */
  pilot?: { since: number };
  /** Oroneta took it back by itself: when, and why in one sentence. Until the next order of a person, or ten minutes. */
  manualEnded?: { at: number; why: string };
  /** Its camera program. blind: it does not see. slow: it sees, but slower, because it is hot. off: not looking now. Absent: not known. Only information: it changes no order. */
  eyes?: "blind" | "ok" | "slow" | "off";
  /** A warning for the operator, ready to show: it is blind, or it is in the air and does not look. Where it goes meanwhile does not count as watched. */
  notSeeing?: { since: number; text: string };
  /** What the charge board of its nest reports. Only in the nest, and only with that board. `pct`: how much of the full current the battery accepts. `fault`: why it does not charge, ready to show. */
  charge?: { state: "off" | "waiting" | "charging" | "full" | "opened" | "cold" | "hot" | "battery" | "feet" | "cutoff"; pct?: number; fault?: string };
}
/** internet: it reaches the server over the site network. Without it, it goes round by the backbone radio. */
export interface Sentinel { id: string; name: string; pos: LatLon; heightM: number; online: boolean; internet: boolean; camera360: boolean; neighbours: string[]; dutyPct: number }
export interface Nest { id: string; name: string; pos: LatLon; size: "S" | "M" | "L"; /** Inside a building: no wind, no landing column in the open air, no GNSS. */ indoor?: true; occupant?: string; charging: boolean; online: boolean;
  /** Landing places, when there is more than one, and who is in them. `occupant` is the first. */
  bays?: number; occupants?: string[];
  /** It has a network cable and carries a video module, like a Centinela: drones near it send their picture. */
  video?: boolean;
  /** On a post, under a shell of two halves (spec/NEST.md): how the one of each landing place is. null: nobody says it. Absent: this nest has no shell. */
  shells?: (ShellState | null)[];
  /** Its landing places that have a real controller (spec/NEST.md), and how each one is. */
  places?: NestPlace[] }
/** stuck: a person has to look at it. */
export type ShellState = "closed" | "opening" | "open" | "closing" | "stuck";
export interface NestPlace { bay: number; online: boolean; charging: boolean; /** A person has to look at it. */ fault: boolean; /** Ready to show. */ why?: string; /** Who it says is on it. */ shortId?: number; amps?: number }
export interface Zone { id: string; name: string; kind: "land" | "water" | "geofence" | "no_fly" | "restricted" | "building"; polygon: LatLon[]; heightM?: number }
export interface Vessel { id: string; name: string; pos: LatLon; heading: number; lengthM: number }
export interface Site { id: string; name: string; fictional: true; centre: LatLon; zones: Zone[]; sentinels: Sentinel[]; nests: Nest[]; maxAltM: number;
  /** IANA name, for showing local time; data is always UTC. */
  timeZone?: string;
  /** How many drones one operator on duty may have in the air. Set by the authorisation. */
  maxDronesPerPilot?: number;
  /** Why that number, ready to show. */
  maxDronesNote?: string;
  /** Pilots on duty: the limit in the air is maxDronesPerPilot times this. Indoor drones do not count. */
  pilotsOnDuty?: number;
  /** Parts of the patrols where no picture arrives, with everything working: a line for the map. The drone sees and records there, and its alerts arrive. */
  noPicture?: { routeId: string; metres: number; line: LatLon[] }[];
  /** False while the site has no internet: only the local network reaches the server. */
  remoteAccess?: boolean;
  /** ARIS regions of the two radio layers. */
  radioRegions?: { bandada: string; troncal: string } }
export interface Route { id: string; name: string; points: { pos: LatLon; alt: number; holdS: number }[]; loop: boolean; drones: string[]; everyMin?: number;
  /** Order of the points changes each time and goes first where nobody has looked for longest. */
  unpredictable?: boolean;
  /** Models that may fly it. Empty: any with enough wind margin. */
  models?: ModelCode[] }

export type OrderOp = "GO" | "HOLD" | "RETURN" | "LAND" | "ORBIT" | "ROUTE" | "LOOK" | "SIGNAL";
/** Forward, back, left and right are seen from the drone, with its nose at `manual.heading`, or at `heading` before the first step. */
export type StepMove = "forward" | "back" | "left" | "right" | "up" | "down" | "turn_left" | "turn_right";
/** size: metres for the four moves on the level, 10 if absent. Up and down are always 5 m. degrees: for the turns, 45 if absent. */
export interface StepRequest { move: StepMove; size?: 5 | 10 | 25; degrees?: 15 | 45 }
/** Where a step would end. reason: why not, ready to show. fits: the largest size in metres that does fit, if there is one. */
export interface StepCheck { ok: boolean; pos: LatLon; alt: number; heading: number; reason?: string; fits?: 5 | 10 | 25 }
export type OrderStatus = "queued" | "sent" | "partial" | "accepted" | "done" | "rejected" | "expired";
export interface OrderRequest { op: OrderOp; to: { all: true } | { drones: string[] }; pos?: LatLon; alt?: number; speed?: number; radius?: number; turns?: number; routeId?: string; light?: boolean; speaker?: boolean; messageId?: number; ttlS?: number }
export interface Order extends OrderRequest { id: string; by: string; at: number; status: OrderStatus; replies: { drone: string; result: string; at: number; hops: number; latencyMs: number }[];
  /** This order is a step of somebody who moves the drone by hand. op is GO, or LOOK for a turn. */
  step?: StepRequest }

/** An alert becomes an incident. A person decides what it is, and what is confirmed stays in progress until a person closes it. */
export interface Incident {
  id: string; class: AlertClass; confidence: number; pos: LatLon; at: number; zone?: string;
  state: "new" | "verifying" | "confirmed" | "dismissed";
  /** at: when this one saw it last. first: when it saw it first, if that was another moment. */
  sources: { by: string; sensor: Sensor; confidence: number; at: number; first?: number }[];
  assigned: string[]; decidedBy?: string; decidedAt?: number; note?: string; summary: string;
  /** Confirmed and not over: show it as open. Gone when a person closes it. */
  inProgress?: true;
  /** Who said that it was over, when, and what happened in one line. Confirmed without this and without inProgress: from before 28 December 2026, when confirming also closed. */
  closedBy?: string; closedAt?: number; outcome?: string;
  /** Confirmed, with a drone above: until when it stays. POST verify makes it five minutes from now. */
  stayUntil?: number;
  /** The drone that is on its way, and when it should be there. Gone when it arrives. */
  arrives?: { drone: string; at: number };
  /** Marked as a false alarm: until when what was already seen here stays quiet. Fire and smoke, 2 minutes; the rest, 10. Another device, or one that is clearly surer, opens an incident before. */
  quietUntil?: number;
  /** Decisions that somebody took back. The one that counts is in decidedBy. */
  history?: { at: number; by: string; what: "dismissed" | "reopened"; note?: string }[];
  /** What Oroneta would answer after the second look. A person decides. */
  proposal?: "confirm" | "dismiss";
  /** How far from `pos` it can be, in metres. Missing: not known. */
  errorM?: number;
  /** Nobody will see live video of it: no working video module reaches the place. Ready to show, and to be shown clearly: a person decides without a picture. */
  noPicture?: string;
  /** Only the direction is known, not the distance. Then `pos` is where the reporter was, not where the thing is: draw a line from there, never a point. */
  directionOnly?: boolean;
  /** With directionOnly: degrees from north, from `pos` to the thing. Missing: not even that is known. */
  bearing?: number;
}
/** Heat map of the patrol: when each square of cellM metres was last seen. 0 = never. */
export interface Coverage { cellM: number; cells: { pos: LatLon; seenAt: number }[] }
/**
 * How well a patrol was really kept in the last `windowMin` minutes: at most 240, and fewer after a start.
 * continuous: pct is the share of the time with a drone on its line and in contact. rounds: the share of the rounds that were due and were flown.
 */
export interface PatrolWatch { routeId: string; kind: "continuous" | "rounds"; pct: number; windowMin: number;
  /** Since when nobody is there. Absent: somebody is there now. Only for continuous. */
  emptySince?: number;
  /** Only for rounds. */
  done?: number; due?: number; lastAt?: number;
  /** This patrol is not kept as planned. text: ready to show. late: at this moment; false: it was, within the last hour. Absent: it is kept. */
  warning?: { since: number; late: boolean; text: string } }
export interface LogEntry { seq: number; at: number; actor: string; action: string; detail: Record<string, unknown>; prev: string; hash: string }
export interface RadioHop { from: string; to: string; layer: "bandada" | "troncal"; at: number; ok: boolean; kind: "order" | "reply" | "status" | "alert" | "beacon" }
export interface RadioStats { engine: "aris" | "model"; delivered: number; lost: number; p50Ms: number; p95Ms: number; airtimePct: { bandada: number; troncal: number } }
export interface Snapshot { now: number; simulated: true; speed: number; windMs: number; site: Site; models: DroneModel[]; drones: Drone[]; vessels: Vessel[]; routes: Route[]; incidents: Incident[]; orders: Order[]; radio: RadioStats; coverage?: Coverage; events?: SimEvent[]; patrols?: PatrolWatch[]; /** Names of the people who may sign in, by email. */ staff?: Record<string, string>; /** Only in Oroneta Live. */ people?: { id: string; pos: LatLon }[] }

/** WebSocket /api/live?ticket= (from POST /api/live-ticket). ?token= still works, but only at the site. First "snapshot", then changes. */
export type Live =
  | { t: "snapshot"; data: Snapshot }
  | { t: "tick"; now: number; drones: Drone[]; vessels: Vessel[]; radio: RadioStats; windMs: number; patrols?: PatrolWatch[]; /** Only in the demo: who is really there, seen or not. */ people?: { id: string; pos: LatLon }[] }
  | { t: "sentinels"; data: Sentinel[] } | { t: "nests"; data: Nest[] }
  | { t: "incident"; data: Incident } | { t: "order"; data: Order } | { t: "route"; data: Route }
  | { t: "hops"; data: RadioHop[] } | { t: "log"; data: LogEntry }
  | { t: "coverage"; data: Coverage } | { t: "events"; data: SimEvent[] };

/** Fault buttons of the simulator. internet_down: no access from outside, the site keeps working. site_link_down: a Centinela loses the site network; again while active, all of them. */
export type SimEvent = "intruder" | "fire" | "vessel_dark" | "man_overboard" | "sentinel_down" | "internet_down" | "site_link_down" | "gnss_jam" | "low_battery" | "strong_wind" | "reset";
/** Result of rehearsing an order before sending it. */
export interface Rehearsal { ok: boolean; perDrone: { drone: string; ok: boolean; reasons: string[]; distanceM: number; etaS: number; batteryUse: number; batteryLeft: number; path: LatLon[] }[] }

/* REST. JSON, Authorization: Bearer <token>. Errors: { error: string } in English, ready to show.
 * GET  /api/health                        -> { ok, radio, remote }. remote: true through the door for people outside. Then the sign-in asks for a code
 * POST /api/session {email,password,code?} -> SignedIn, or 401 { error, code?: true }. From outside, code is needed: 6 digits, or a recovery code. One answer for everything that is wrong
 * GET  /api/session                       -> SessionInfo
 * POST /api/session/renew {password, code?} -> { expires, leftMs }. The same session, from now. code: if that person has a second factor. 403 with the reason
 * POST /api/session/active                -> 204. From outside: somebody is using the panel. At most once a minute
 * DELETE /api/session                     -> 204. Sign out
 * POST /api/live-ticket                   -> { ticket }. For one connection, 10 s
 * POST /api/totp {password}               -> { secret, uri }. Starts the second factor. Only at the site. uri: for a QR code
 * POST /api/totp/confirm {code}           -> { recovery: string[] }. Only at the site. Shown once
 * POST /api/session/password {old, password} -> 204. Own password, 12 characters or more. The other sessions of that person end. 400 or 403 with the reason
 *   After a one-time password everything else answers 403 { error, changePassword: true } until this is done
 * GET  /api/users                         -> Person[]        (admin)
 * POST /api/users {email, name, role, password} -> OneTime   (admin, only at the site). In all of these, password is the administrator's own
 * POST /api/users/:email/role {role, password}  -> { person } (admin, only at the site). Ends their sessions
 * POST /api/users/:email/password {password}    -> OneTime   (admin, only at the site). Ends their sessions. Not for oneself
 * POST /api/users/:email/disable                -> { person } (admin, also from outside). At once: sessions, live view, and the drones they move by steps
 * POST /api/users/:email/enable {password}      -> { person } (admin, only at the site)
 *   409 if it would leave the site without an administrator who can sign in. Nobody is deleted: their name stays in the black box
 * DELETE /api/users/:email/totp {password} -> 204            (admin, only at the site, with the password of the administrator). Ends their sessions too
 * DELETE /api/users/:email/sessions       -> 204             (admin)
 * GET  /api/snapshot                      -> Snapshot
 * POST /api/rehearse OrderRequest         -> Rehearsal
 * POST /api/drones/:id/take                    -> Order. It stops at once, by both radios, and is yours to move by steps. Later come the steps
 * GET  /api/drones/:id/steps?size=10&degrees=45 -> Record<StepMove, StepCheck>. Sends nothing, logs nothing
 * POST /api/drones/:id/step StepRequest   -> Order, or 409 { error, fits? }. The first one takes the drone out of its patrol
 * POST /api/drones/:id/give-back          -> {}. Oroneta has it again
 * POST /api/orders OrderRequest           -> Order           (operator)
 * POST /api/routes Omit<Route,"id">       -> Route           (operator)
 * DELETE /api/routes/:id                  -> 204             (operator)
 * POST /api/incidents/:id/decision {state:"confirmed"|"dismissed", note?} -> Incident (operator)
 * POST /api/incidents/:id/close {note}    -> Incident        (operator) one line of 200 characters at most: what happened. 409 if it is not confirmed, or is closed already
 * POST /api/incidents/:id/reopen          -> Incident        (operator) one that was marked as a false alarm is as new, and a drone goes to look. 409 if it is not
 * POST /api/incidents/:id/verify          -> Incident        (operator) sends the best drone to look
 * GET  /api/log?after=seq&limit=          -> LogEntry[]
 * GET  /api/log/verify                    -> { ok, entries, brokenAt? }
 * POST /api/sim {event: SimEvent}         -> 204             (operator)
 */
export interface SignedIn { token: string; user: { email: string; name: string; role: Role }; expires: number; remote: boolean; /** From outside: minutes without use until it ends. */ idleMin?: number; /** A recovery code was used, and this many are left. */ recoveryLeft?: number; /** It was a one-time password: ask for a new one now. */ changePassword?: true }
export interface SessionInfo { user: SignedIn["user"]; expires: number; /** How long it still lasts, for a computer whose clock is wrong. */ leftMs: number; remote: boolean; secondFactor: boolean; recoveryLeft: number; idleMin?: number; changePassword?: true }
/** The one-time password is shown once, to the administrator, who gives it in person. */
export interface OneTime { person: Person; oneTimePassword: string; hours: number }
/** changePassword: has not used the one-time password yet. */
export interface Person { email: string; name: string; role: Role; active: boolean; changePassword: boolean; secondFactor: boolean; recoveryLeft: number; sessions: number }
