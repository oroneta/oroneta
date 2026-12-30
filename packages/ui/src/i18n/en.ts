/** Every word Mirador shows. A new language is a second file with the same shape: `const xx: Catalogue = {...}`. */
import type { AlertClass, Incident, Mode, OrderOp, OrderStatus, Sensor, SimEvent, StepMove, Role } from "@oroneta/contract";

const n = (count: number, one: string, many = `${one}s`) => `${count.toLocaleString("en-GB")} ${count === 1 ? one : many}`;
const list = (names: string[]) => new Intl.ListFormat("en-GB", { type: "conjunction" }).format(names);
const mode: Record<Mode, string> = { nest: "In nest", takeoff: "Taking off", route: "On route", hold: "Holding", observe: "Looking", return: "Returning", landing: "Landing", lost: "No link", fault: "Fault" };
const alert: Record<AlertClass, string> = { person: "Person", vehicle: "Vehicle", vessel: "Vessel", fire: "Fire", smoke: "Smoke", intrusion: "Intrusion", object_in_water: "Someone or something in the water", hotspot: "Hot spot", tamper: "Tampering", interference: "Interference" };
const sensor: Record<Sensor, string> = { camera: "camera", thermal: "thermal camera", camera360: "360 camera", radio: "radio", other: "other sensor" };
const incidentState: Record<Incident["state"] | "inProgress" | "closed", string> = { new: "New", verifying: "Checking", confirmed: "Confirmed", dismissed: "False alarm", inProgress: "Confirmed, in progress", closed: "Closed" };
const op: Record<OrderOp, string> = { GO: "Go", HOLD: "Hold", RETURN: "Return", LAND: "Land", ORBIT: "Orbit", ROUTE: "Fly route", LOOK: "Look", SIGNAL: "Signal" };
const orderStatus: Record<OrderStatus, string> = { queued: "Queued", sent: "Travelling by radio", partial: "Partly answered", accepted: "Accepted", done: "Done", rejected: "Rejected", expired: "Expired" };
const sim: { event: SimEvent; title: string; what: string }[] = [
  { event: "intruder", title: "Intruder", what: "A person enters a restricted zone. An incident should appear." },
  { event: "fire", title: "Fire", what: "A fire starts inside the port. An incident should appear." },
  { event: "vessel_dark", title: "Unidentified vessel", what: "A vessel comes closer without saying who it is." },
  { event: "man_overboard", title: "Person overboard", what: "Someone falls into the water. An incident should appear." },
  { event: "sentinel_down", title: "Centinela down", what: "A tower stops working. Orders should find another way." },
  { event: "internet_down", title: "Internet outage", what: "Nobody can connect from outside. The port keeps its panel, its orders and its video." },
  { event: "site_link_down", title: "Site network cut", what: "A Centinela loses the site network. Its orders should reach it by radio. Try it again to cut all of them." },
  { event: "gnss_jam", title: "GPS interference", what: "Drones in one area stop getting a position they can trust." },
  { event: "low_battery", title: "Low battery", what: "A flying drone runs low. It should return by itself." },
  { event: "strong_wind", title: "Strong wind", what: "The wind picks up. Small drones should stay in their nests." },
];

export const en = {
  locale: "en-GB",
  count: n,
  list,
  mode, alert, sensor, incidentState, op, orderStatus, sim,
  unit: { now: "just now", ago: (d: string) => `${d} ago`, none: "None" },
  compass: ["N", "NE", "E", "SE", "S", "SW", "W", "NW"],
  layer: { bandada: "Flock", troncal: "Backbone" },
  sensors: { camera: "camera", tof: "distance sensor", optical_flow: "optical flow", gnss: "GNSS", gnss_rtk: "RTK GNSS", thermal: "thermal camera", light: "light", camera360: "360 camera", speaker: "speaker", zoom: "zoom camera", lidar: "lidar", parachute: "parachute" } as Record<string, string>,
  nav: {
    dashboard: "Dashboard", operations: "Operations", fleet: "Fleet", routes: "Routes", incidents: "Incidents", network: "Network", blackbox: "Black box", simulator: "Simulator", people: "People", account: "Account", discover: "Discover",
    short: { people: "People", dashboard: "Home", operations: "Map", fleet: "Fleet", routes: "Routes", incidents: "Alerts", network: "Network", blackbox: "Log", simulator: "Tests", discover: "Discover" }, more: "More", moreTitle: "More screens",
    system: "System", main: "Main", home: "Home", skip: "Skip to content", shortcuts: "Shortcuts", open: (name: string, c: number) => `${name}, ${c} open`,
  },
  common: { close: "Close", cancel: "Cancel", retry: "Try again", nobody: "Nobody right now", view: "View", details: "Details" },
  errors: { unreachable: "The server is not answering. Check the connection and try again.", failed: "The server could not do that. Try again.", expired: "Your session has ended. Sign in again." },
  signin: {
    line1: "Sees first.", line2: "Always returns.", title: "Ready to fly", lead: "Enter your email and password to sign in.", email: "Email", password: "Password",
    keep: "Remember me on this computer", missing: "Enter your email and your password.", busy: "Signing in…", go: "Sign in",
    code: "Code", codeHint: "Six digits from your phone, or a recovery code.", outside: "You are outside the site.", missingCode: "Enter the code from your phone.",
    recoveryLeft: (c: number) => `You used a recovery code. ${n(c, "is", "are")} left.`,
    first: "Choose your password", firstLead: "This one was for one time. The new one has 12 characters or more.", old: "Password you were given", fresh: "New password", again: "New password again", differ: "The two new passwords are not the same.", save: "Save and open the panel", saving: "Saving…",
  },
  session: {
    left: (d: string) => `Your session ends in ${d}.`, soon: "When it ends, this screen shows no alarms.", stay: "Stay signed in", title: "Stay signed in", text: "Confirm that it is you. Everything stays where it is.", password: "Your password", code: "Code from your phone", going: "Checking…", done: (at: string) => `You stay signed in until ${at}.`,
    overTime: (at: string) => `Your session ended at ${at}, when its time was over. This screen shows no alarms until you sign in again.`,
    overIdle: (min?: number) => `Your session ended${min ? ` after ${min} minutes without use, or because somebody closed it` : ""}. This screen shows no alarms until you sign in again.`,
    overOther: "Your session was closed. This screen shows no alarms until you sign in again.", signedOut: "Signed out",
  },
  top: {
    simulated: "Simulated", simulatedHint: "Drones, radio and port are simulated", wind: "Wind", time: "Time at the site", soundLabel: "Alarm sound", soundOn: "Alarm sound is on", soundOff: "Turn on the alarm sound", muted: "Sound off",
    askSound: "This computer makes no sound when there is an alarm.", askSoundYes: "Turn on sound", askSoundNo: "Keep it off", signOut: "Sign out",
    opening: "Opening the port…", waiting: "The server is not answering. Still trying.",
    lost: "No connection to the server.", lostWhy: (age: string) => `What you see is from ${age}. Drones carry on with their last order, and return by themselves if they lose the link. Reconnecting…`,
  },
  toast: { newIncident: "New incident", decided: "Somebody decided first", towerDown: (n: string, at: string) => `${n} stopped answering at ${at}. The towers next to it carry its orders.`, towerBack: (n: string) => `${n} answers again.`, noOpen: "There are no open incidents.", pickFirst: "Choose a drone or a Centinela first." },
  recall: {
    button: "Return all", title: "Return all drones?", yes: "Yes, return all", sending: "Sending…",
    text: (c: number) => (c ? `${c === 1 ? "1 drone will stop what it is doing and return to its nest" : `${c} drones will stop what they are doing and return to their nests`}. Open incidents will be left without a drone.` : "No drones are working outside right now. The order will still be sent to all of them."),
  },
  keys: {
    title: "Keyboard shortcuts", mapHelp: "On the map: Shift and drag chooses several drones. Shift and click adds or removes one.",
    /** Several keys in one line are separate keys. */
    list: (screens: number): [string[], string][] => [[["H"], "Hold: the chosen drones stop at once"], [["N"], "Next incident"], [["G"], "Go (with drones chosen)"], [["L"], "Look"], [["O"], "Orbit"], [["R"], "Return"], [["T"], "Take over: the drone stops (with one drone chosen)"], [["M"], "Move by steps (with one drone chosen)"], [["Arrows"], "In the step pad: forward, back, left, right"], [["Page Up", "Page Down"], "In the step pad: up, down"], [["C"], "Camera of the drone, Centinela or incident"], [["F"], "Centre what is chosen"], [["0"], "See the whole port"], [["A"], "Choose every flying drone"], [["Shift", "R"], "Return all"], ...(screens ? [[["1", String(screens)], "First to last screen"] as [string[], string]] : []), [["Esc"], "Close or let go"], [["?"], "This help"]],
  },
  map: {
    label: "Map of the port. Arrows move it, plus and minus zoom, zero shows everything. The drones are also in the list.",
    zoomIn: "Zoom in", zoomOut: "Zoom out", home: "See the whole port", lasso: "Choose several drones", lassoHint: "Choose several: drag a box, or tap drones one by one", layers: "Layers", layersLabel: "Map layers", noNetwork: "radio only",
    layer: {
      zones: ["Zones", "Flight limit, restricted and no-fly zones"], routes: ["Routes", "Saved rounds"], vessels: ["Vessels", "Vessels in the port"], links: ["Links", "Which towers hear each other"],
      patrol: ["Patrol freshness", "How long ago each place was last seen"], heard: ["Radio coverage heard", "Where drones have answered by radio since you opened the map"], radio: ["Radio traffic", "Status messages too, not only orders"], labels: ["Names", "Zones, towers and drones"], photo: ["View from above", "The site as seen from the air. Off: the plain dark map"],
    } as Record<string, [string, string]>,
    routesKey: "Amber dashes: no live picture arrives from there. The drone records it, and its alerts arrive.",
    patrolKey: "Violet: seen just now. It fades over 30 minutes. No colour: not seen lately.", heardKey: "Blue: a drone answered from there. Stronger colour, better signal. No colour: not known yet.",
  },
  patrol: {
    label: "Patrols", share: (p: string, d: string) => `${p} of the last ${d}`, started: "Just started", empty: (d: string) => `Nobody there for ${d}`, emptyNow: "Nobody there right now",
    rounds: (a: number, b: number) => `${a} of ${n(b, "round")}`, notDue: "No round due yet", last: (at: string) => `last at ${at}`, hint: "What really happened, not what was planned", low: "Below 95 %", show: (r: string) => `Show ${r} on the map`,
  },
  steps: {
    take: "Take over", takeText: "It stops at once, whatever it is doing, and is yours to move.",
    open: "Move by steps", title: (d: string) => `Move ${d} by steps`, size: "Size of the step", pad: "Step pad. Arrows: forward, back, left and right, seen from the drone. Page Up and Page Down: up and down. One press, one step.",
    move: { forward: "Forward", back: "Back", left: "Left", right: "Right", up: "Up", down: "Down", turn_left: "Turn left", turn_right: "Turn right" } as Record<StepMove, string>,
    by: (m: StepMove, size: number) => (m.startsWith("turn") ? "45°" : m === "up" || m === "down" ? "5 m" : `${size} m`),
    hold: "Hold", holdSent: (d: string) => `Hold sent to ${d}.`, back: "Return", give: "Give back to Oroneta", given: (d: string) => `Oroneta is flying ${d} again.`,
    age: (s: string) => `Position ${s} old`, fresh: "Position just now", nextReport: (d: string) => `Waiting for ${d} to say where it is. Then you can move it.`,
    phase: { sent: "Sent", accepted: "Accepted", moving: "Moving", there: "There" }, sending: "Sending…", onWay: "A step is on its way", noAnswer: "The drone did not answer. Try again.", holding: "Holding", smaller: (m: string, s: number) => `${m} ${s} m`,
    before: "Choose a direction. The first step takes the drone out of its patrol.", until: (d: string) => `Back to Oroneta in ${d} without a step.`,
    ended: (d: string, why: string) => `Oroneta is flying ${d} again. ${why}`, other: (who: string) => `${who} is moving this drone by steps.`, mine: "You are moving this drone by steps.", ahead: "Forward",
  },
  ops: {
    detail: "Details", queue: "Open incidents", openCount: (c: number) => n(c, "open incident"), openMore: (c: number) => `${c} more open`, calm: "All calm", unseen: "Somebody is inside", unseenText: "No camera has seen them yet.", calmText: "There are no open incidents.", next: "Next incident",
    out: (c: number) => (c ? `${c} out of the nest` : "All in their nests"), of: (c: number) => `of ${c}`, inAir: (a: number, b: number) => `In the air: ${a} of ${b} allowed`, outLabel: "Drones out of the nest", howTo: "Choose a drone on the map to give it an order.",
    order: "Order", newOrder: "New order", cancelOrder: "Cancel the order", remove: (d: string) => `Remove ${d}`, whichDrone: "Which drone goes? The nearest ones:", away: (d: string) => `${d} away`,
    altitude: "Altitude", ownAltitude: "Its usual one", radius: "Radius", needDrone: "Choose one or more drones.", needOp: "Choose an order.", needPoint: "Click the map to mark the place.",
    rehearsal: "Rehearsal", working: "Working out the path…", arrives: (d: string, t: string) => `${d} · arrives in ${t}`, uses: (u: string, l: string) => `Uses ${u} · leaves ${l}`, cannot: "It cannot do this.", dropCannot: "Remove those that cannot", instead: "This does work:", looking: "Looking for something close that works…", nothing: "Nothing close to it works either. Mark another place on the map.",
    offerRadius: (r: string) => `A circle of ${r}`, offerDrone: (d: string, a: string) => `${d}, ${a} away`, offerPoint: (a: string) => `A point ${a} from there`, send: "Send order", sending: "Sending…",
    sent: "Order sent", to: (c: number) => n(c, "drone"), answered: (a: number, b: number) => `${a} of ${b} answered`, waiting: "Waiting for an answer", noAnswer: "No answer", hops: (c: number) => n(c, "hop"), swallow: "On the map, each swallow is one radio hop the server reported, slowed down so you can follow it.",
    chosen: (c: number) => `${n(c, "drone")} chosen`, dropAll: "Let go of all", dropOne: "Remove from the choice", camera: "Camera", noVideo: "No video", centre: "Centre",
    pilot: (d: string, s: string) => `A pilot has flown ${d} with a hand controller for ${s}. It takes orders from here again when they give it back.`, pilots: (c: number) => `${n(c, "drone")} flown by hand. No orders until the pilot gives ${c === 1 ? "it" : "them"} back.`,
    beside: (d: string, nest: string, s: string) => `${d} landed on the safe place next to ${nest}, ${s}. It flies again when somebody puts it back on its nest.`,
    silent: (d: string, t: string) => `Nothing heard from ${d} for ${t}. If it loses the link it returns to its nest by itself.`,
    altitudeNow: "Altitude", speed: "Speed", heading: "Heading", spare: "Flight time to spare", spareNone: "None. It must return", route: "Route", nest: "Nest", heardBy: "Heard by", duty: "Doing",
    tall: (h: string) => `${h} tall`, working_: "Working", place: (n: number) => `Place ${n}`, shell: "Shell", shells: { closed: "Closed", opening: "Opening", open: "Open", closing: "Closing", stuck: "Stuck" } as Record<string, string>, shellStuck: "The shell does not move, so no drone leaves from it. Somebody has to look at it.", shellUnknown: "Not known", down: "Down", network: "Site network", noNetwork: "Radio only", byRadio: "It is off the site network. It gets orders by radio, from the towers next to it.", airtime: "Airtime, last hour", hears: "Hears", serves: "Serving", noTower: "No tower", camera360: "360 camera", size: (s: string) => `size ${s}`, indoor: "Indoors", offline: "Offline", charging: "Charging", length: "Length", nobodyHome: "Empty right now.", videoHere: "Receives video",
  },
  incident: {
    near: (tower: string) => `Near ${tower}`, arriving: (who: string, d: string) => `${who} arrives in ${d}.`, arrived: (who: string) => `${who} is about to arrive.`, said: (what: string, place: string) => `New incident: ${[what, place].filter(Boolean).join(", ")}.`,
    reopen: "Open again", reopened: "The incident is open again.", reopenedBy: (who: string) => `Opened again by ${who}`,
    quiet: "False alarm: alerts of this kind here stay quiet for 10 minutes.", quietFire: "False alarm: if it is still seen after 2 minutes, a new incident opens.",
    quietUntil: (at: string) => `Alerts of this kind here stay quiet until ${at}.`, quietFireUntil: (at: string) => `If it is still seen after ${at}, a new incident opens.`,
    gone: "That incident is no longer here.", confidence: (c: string) => `Confidence ${c}`, openCamera: "Open the camera", from: (d: string) => `From ${d}`, noView: "No camera can show this place right now. Send a drone to look.",
    reports: (c: number) => n(c, "report"), decidedBy: (s: string, who: string) => `${s} by ${who}`, person: "a person", attending: (names: string[]) => `${list(names)} ${names.length === 1 ? "is" : "are"} on it.`,
    verify: "Check with a drone", verifying: "Checking", open_: "See details", urgent: "Most urgent", noPicture: "No live picture there", chosen: "Choose a drone", looking: "Finding the best drone to look.", decision: "Your decision", addNote: "Add a note", note: "Note (optional)", falseAlarm: "False alarm", confirm: "Confirm", dismissed: "Marked as a false alarm.", confirmed: "Confirmed. It stays open until somebody closes it.",
    view: "Seen from", first: (a: string, b: string) => `First seen ${a}, last seen ${b}`,
    proposal: { confirm: "Oroneta suggests: confirm.", unsure: "Oroneta suggests: confirm. Only one kind of sensor is sure, so look at the picture first.", dismiss: "Oroneta suggests: false alarm." },
    /** Confirmed, until a person closes it. */
    stays: (who: string, d: string) => `Confirmed. ${who} stays above for ${d}.`, goesOn: "Confirmed. No drone is above it now.", coming: (who: string) => `Confirmed. ${who} is there.`,
    keep: "Keep it there", keepFor: "It stays five minutes more.", sendBack: "Send a drone", happened: "What happened, in one line", happenedHint: "Checked on foot", close: "Close incident", closing: "Closing…", closed: "Incident closed.", closedBy: (who: string) => `Closed by ${who}`, waitsClose: "It stays open until somebody closes it.",
    history: "History", listLabel: "List of incidents", all: "All", open: "Open", closedTab: "Closed", emptyOpen: "There are no open incidents.", empty: "No incidents yet.", emptyText: "When a camera or a drone sees something, it will appear here.", toMap: "See on the map",
    onlyWay: (who: string, way: string | null) => way ? `Only the direction is known: ${way} from ${who}. Nobody knows how far. Pick a place and send a drone to look.` : `Only that it is somewhere around ${who}. Pick a place and send a drone to look.`,
    within: (d: string) => `The place can be off by up to ${d}.`,
  },
  /** The seconds in which a decision can still be undone. */
  decide: {
    going: { confirmed: (s: number) => `Confirming. It is sent in ${s} s.`, dismissed: (s: number) => `Marking as a false alarm. It is sent in ${s} s.` }, sending: "Sending…", undo: "Undo",
    title: "Your decision was not sent.", notSent: (what: string) => `Not sent: your decision on ${what}.`, read: "I have read it",
    same: { confirmed: (who: string, what: string) => `${who} confirmed it first: ${what}.`, dismissed: (who: string, what: string) => `${who} marked it as a false alarm first: ${what}.` },
    differ: (who: string, theirs: "confirmed" | "dismissed", mine: "confirmed" | "dismissed") => `${who} ${theirs === "confirmed" ? "confirmed it" : "marked it as a false alarm"}. You were ${mine === "confirmed" ? "confirming it" : "marking it as a false alarm"}.`,
    lost: "The connection dropped first. Decide again when it is back.", left: "The panel closed first. Decide again.", late: "This computer was asleep. Look again and decide.", noAnswer: "The server did not answer. Look at the incident again before you decide.",
  },
  fleet: {
    byModel: "Filter by model", target: (min: string, wind: string) => `Design target: ${min} of flight, wind up to ${wind}.`, sensors: (s: string) => `Sensors: ${s}.`, drones: (c: number) => n(c, "drone"), all: "All", out: "Out of the nest", nest: "In nest", care: "Needs attention",
    search: "Name or plate", searchLabel: "Search by name or plate", cols: { drone: "Drone", state: "State", battery: "Battery", spare: "Time to spare", health: "Health", link: "Link", altitude: "Altitude", actions: "Actions" },
    good: "Good", unknown: "Not heard yet", fault: "Fault. Grounded until checked", lost: "No link. Returning by itself", quiet: "Not heard for a while", beside: "Beside its nest. Put it back", pilot: "Flown by hand", byHand: "By hand", blind: "Its cameras do not see", low: "Low battery", charging: "Charging", unheard: "Nobody hears it", inNest: "In nest", showOnMap: (d: string) => `See ${d} on the map`, cameraOf: (d: string) => `Camera of ${d}`, none: "No drone matches those filters.", clear: "Clear filters",
  },
  routes: {
    label: "Routes", count: (c: number) => n(c, "route"), new: "New", newTitle: "New route", discard: "Discard", name: "Name", nameHint: "Breakwater round", points: (c: number) => n(c, "point"), undo: "Remove last", altitude: "Altitude", stop: "Stop at each point", noStop: "Do not stop", repeat: "Repeat", always: "All the time", every: (d: string) => `Every ${d}`, loop: "Close the loop", drones: "Drones",
    noPicture: (m: string) => `No live picture on ${m} of it, the amber dashes on the map. The drone records it, and its alerts arrive.`,
    needPoints: "Click the map to place at least two points. Drag them to move them.", needName: "Give it a name.", starts: "Once saved, Oroneta flies it on its own, with the drones you tick or the best one free.", save: "Save route", saving: "Saving…", saved: (r: string) => `Route “${r}” saved.`, removed: (r: string) => `Route “${r}” deleted.`,
    edit: "Edit", editTitle: "Edit route", editText: "Saving puts this in place of the old route. A drone that is flying the old one comes back first.", changed: (r: string) => `Route “${r}” changed.`, mixed: "Different at each point", shuffle: "Change the order on every round", shuffleText: "So nobody can learn it.", models: "Models that may fly it", modelsAny: "None ticked: any model.", onlyModels: (m: string) => `Only ${m}.`, wrongModel: (d: string) => `${d} is not one of the models ticked.`,
    closedLoop: "closed loop", unpredictable: "The order of the points changes on every round, so nobody can learn it.", flownBy: (names: string[]) => `Flown by ${list(names)}.`, unassigned: "Oroneta picks the drone.", empty: "No routes yet.", emptyOperator: "Press New and draw the first one on the map.", emptyViewer: "An operator creates them.", drone: "Drone", choose: "Choose one", fly: "Fly now", remove: (r: string) => `Delete ${r}`, removeTitle: (r: string) => `Delete “${r}”?`, removeText: "The drone flying it comes back, and the route will no longer be flown. This cannot be undone.", removeYes: "Delete route",
  },
  dashboard: {
    drones: "Drones", dronesN: (c: number) => n(c, "drone", "drones"), up: "In the air", upN: (a: number, b?: number) => (b ? `${a} of ${b}` : `${a}`), of: (b: number) => `of ${b}`, nestsWord: (c: number) => (c === 1 ? "nest" : "nests"), nests: "Charging", nestsN: (c: number) => n(c, "nest", "nests"), orders: "Messages delivered",
    glad: "Good to have you here.", copilot: "The flock is ready.", start: "Go to the map",
    air: "In the air", airText: "Of what one operator may fly", airNone: "Out of the nest", flying: "flying",
    charge: "Flock battery", charging: "Charging", care: "Need care", average: "Average", ready: "charged",
    activity: "Activity", activityText: (h: string) => `Orders and incidents of each hour, last ${h}`, hour: "Hour", given: "Orders", alerts: "Incidents", quiet: "Nothing in the log yet.", chart: (o: number, a: number) => `${n(o, "order", "orders")} and ${n(a, "incident", "incidents")}`,
    calm: "All calm", calmFor: "No open incidents", last: "Since the last one", none: "Nothing on record", open: (c: number) => n(c, "open incident", "open incidents"), see: (c: number) => (c === 1 ? "See it" : "See them"),
    patrols: "Patrols", every: (d: string) => `Every ${d}`, always: "Always on", goOn: "See route", kept: "Patrols kept", openTile: "Open incidents", first: "Most urgent first",
  },
  network: {
    now: "Radio right now", online: "Site network", towers: (a: number, b: number) => `${a} of ${b} towers`, allOnline: "Every tower reaches the server directly.", radioOnly: (c: number) => `${c} ${c === 1 ? "gets its" : "get their"} orders by radio.`, isDown: (c: number) => `${c} ${c === 1 ? "is" : "are"} down.`, none: "No tower connected", noneText: "New orders cannot go out. Each tower keeps its standing orders, and drones return by themselves.",
    internet: "Internet", internetOn: "Connected", internetOff: "Not connected", internetOnText: "Used only to connect from outside.", internetOffText: "Nobody can connect from outside. Everything here keeps working.",
    delivered: "Messages delivered", deliveredText: (a: string, b: string) => `${a} arrived, ${b} ${b === "1" ? "was" : "were"} lost`, nothing: "None yet", nothingText: "No message has gone through yet.", latency: "Time to arrive", latencyText: (t: string) => `95 out of 100 take less than ${t}`, noData: "No data", latencyNone: "Measured with every message.",
    engine: "Radio engine", aris: "ARIS", arisText: "The real ARIS protocol over simulated air.", model: "Model", modelText: "An approximate calculation. It does not run the real ARIS protocol.",
    who: "Who hears whom", whoLabel: "Towers and who hears whom", hears: (a: string, b: string) => `${a} hears ${b || "nobody"}`, off: (a: string) => `${a} is down`, serves: (c: number) => `serving ${c}`, down: "down", offNetwork: "radio only", keyNetwork: "Site network", keyRadio: "Radio only", keyDown: "Down",
    airtime: "Airtime", airtimeText: "How much of the time somebody is talking on each radio channel. Video does not travel here: it has its own link.", troncal: "Backbone, tower to tower", bandada: "Flock, with the drones", busy: "of the time", limit: (p: string) => `limit ${p} per hour`, perTower: "What each tower sends", perTowerText: "Share of the last hour spent transmitting to the drones. The law sets a limit for each node in any hour.", tower: "Centinela", state: "State", sends: "Airtime",
  },
  log: {
    title: "Everything that happened, in order", text: "Each entry carries the fingerprint of the one before. If someone changes one, the chain breaks and it shows.", search: "Search text or time", searchLabel: "Search the log", verify: "Check the chain", verifying: "Checking…",
    broken: (s: number | undefined) => `The chain breaks at entry ${s ?? "?"}. Someone has changed the log.`, gap: (s: number) => `The server says it is fine, but what it sent does not fit at entry ${s}.`, fine: (c: number) => `${n(c, "entry", "entries")} checked. Nobody has changed anything.`,
    loading: "Reading the log…", failed: "The log could not be read.", cols: { seq: "No.", time: "Time", who: "Who", what: "What", hash: "Fingerprint" }, none: "Nothing matches the search.", empty: "The log is empty.", older: "See earlier entries", incidents: "Incidents only", looking: (a: string, b: string) => `Looking through all entries, ${a} of ${b}…`, looked: (a: string, since: string) => `These are from the last ${a} entries, back to ${since}.`, further: "Look further back", shown: (a: string, b: string) => `The newest ${a} of ${b} that match.`, outside: "from outside", atSite: "at the site", yes: "yes", no: "no",
  },
  people: {
    you: "Your account", site: "At the site", outside: "From outside", ends: "Session until", factor: "Second factor", on: "Ready", off: "Not set up", offText: "With a second factor you can also sign in from outside the site.", onlySite: "Only at the site",
    setUp: "Set up second factor", password: "Change password", left: (c: number) => `${n(c, "recovery code", "recovery codes")} left`,
    list: "People", add: "Add a person", cols: { person: "Person", role: "Role", state: "State", factor: "Second factor", sessions: "Sessions", actions: "Actions" }, me: "You",
    role: { viewer: "Viewer", operator: "Operator", admin: "Administrator" } as Record<Role, string>, active: "Active", disabled: "Disabled", waiting: "Has to choose a password", none: "None", open: (c: number) => `${c} open`,
    more: (who: string) => `Actions for ${who}`, resetPassword: "New one-time password", resetFactor: "Reset the second factor", end: "End sessions", disable: "Disable", enable: "Enable",
    name: "Name", email: "Email", yours: "Your own password, to confirm", go: "Confirm", current: "Current password", show: "Show", hide: "Hide", keep: "It is shown only now. Close it when you have it.", working: "Working…", done: "Done",
    ask: {
      role: (who: string) => `Change the role of ${who}`, password: (who: string) => `Give ${who} a new one-time password`, factor: (who: string) => `Reset the second factor of ${who}`, end: (who: string) => `End the sessions of ${who}`, disable: (who: string) => `Disable ${who}`, enable: (who: string) => `Enable ${who}`,
      roleText: "Their sessions end, and they sign in again.", passwordText: "The old password stops working and their sessions end.", factorText: "They cannot sign in from outside until they set it up again at the site.", endText: "They have to sign in again on every device.", disableText: "They are out at once, and any drone they move by steps goes back to Oroneta.", enableText: "They can sign in again with the password they had.",
    },
    oneTime: "One-time password", oneTimeText: (who: string, h: number) => `Give it to ${who} in person. It works once, for ${h} hours, and it is not shown again.`, copy: "Copy", copied: "Copied",
    scan: "Scan it with the authenticator app of your phone", byHand: "Or type this key", code: "Code that the app shows", confirm: "Check the code", next: "Go on",
    recovery: "Recovery codes", recoveryText: "Each one opens the panel once if you lose the phone. Keep them on paper. They are not shown again.", kept: "I have them", handed: "I have it", changed: "Password changed.", ready: "Your second factor is ready.",
  },
  simulator: { lead: "Cause a problem in the simulated port and see what the system and your team do. It affects no real drone.", run: "Try it", reset: "Back to calm", resetText: "Removes every fault and leaves the port as it was at the start.", resetButton: "Clear faults", resetDone: "The port is calm again.", started: (s: string) => `Test running: ${s}.`, active: "Running now", sending: "Sending…" },
  watch: { out: "Out", all: "All", drone: "Drone", battery: "Batt.", height: "Height", speed: "Speed", events: "Events", alerts: "Alerts", orders: "Orders", nothing: "Nothing here yet.",
    accepted: "Accepted", done: "Done", refused: "Not carried out", confirmed: "Confirmed", dismissed: "False alarm", closed: "Closed", some: (k: number, all: number, word: string) => `${k} of ${all} ${word.toLowerCase()}`, drones: (k: number) => `${k} drones`, fold: (what: string) => `Fold ${what}`, unfold: (what: string) => `Open ${what}` },
  mission: { air: "In the air", alerts: "Alerts", patrols: "Patrols kept", radio: "Delivered", wind: "Wind", time: "Time" },
  card: { battery: "Battery", left: "Time left", home: "To its nest", signal: "Signal", height: "Height", speed: "Speed", heading: "Heading", doing: "Doing", via: "Heard by", page: "Inside", pageOf: (d: string) => `Inside ${d}`, photo: (m: string) => `${m}, drawn from its 3D model`, snr: "Signal over noise at the tower that hears it" },
  xray: {
    inside: "Inside", outside: "Outside", label: (d: string) => `3D model of ${d}. Drag to turn it.`, back: "Fleet", map: "See on the map", camera: "Camera", loading: "Opening the 3D model…", failed: "This browser cannot draw the 3D model.", broken: "The picture stopped. Opening it again…",
    battery: "Battery", motors: "Motors", computer: "Computer", radio: "Radio", eye: "Camera", turning: "Turning", stopped: "Stopped", answered: (a: string) => `Answered ${a}`, video: "Sending video", videoOff: "Off", spare: (m: string) => `${m} left`,
    current: (p: number) => `Charging, at ${p} % of the full current`, full: "Full", waiting: "Waiting to charge", notYet: "not heard yet", flock: (a: string) => `Flock ${a}`, backbone: (a: string) => `Backbone ${a}`,
    eyes: { ok: "Looking for people and vehicles", slow: "Looking, slower: it is hot", blind: "Its cameras do not see", off: "Not looking now" } as Record<string, string>,
    design: "Design", target: "Design targets, from the engineering files", prop: "Propellers", mass: "Take-off mass", flight: "Flight", cruise: "Cruise", max: "Top speed", wind: "Wind", nest: "Nest", radios: "Radios", sensors: "Sensors", now: "Now", live: "Live",
  },
  hud: { speed: "Speed", height: "Height" },
  camera: {
    label: (d: string) => `Camera of ${d}`, simulated: "Simulated image", preparing: "Preparing the image…", failed: "This browser cannot draw the image. Use the map and the data.", noCard: "The camera picture needs a graphics card. The map and the data work without it.", all: "360 camera. Drag to look around", front: "Forward camera", dataOnly: "Data only", data: "Data", stopped: "No connection to the server. Image and data are stopped.", broken: "The picture stopped. Opening it again…",
    help: "Simulated 360 degree image. Drag or use the arrows to look; plus and minus zoom.", hidden: "hidden from here", noCamera: "This Centinela has no camera.", towerDown: "Centinela offline. There is no image.", nested: (d: string) => `${d} is in its nest. Its camera is off.`, noVideo: (d: string) => `No video from ${d}. It is still sending its data by radio.`, gone: "That drone is no longer here.", altitude: "Altitude", network: "Site network", yes: "Yes", no: "No",
  },
};
export type Catalogue = typeof en;
