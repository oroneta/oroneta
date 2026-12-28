import type { SimEvent } from "@oroneta/contract";
import { api, clearSelection, go, theMap, toast, useStore } from "@oroneta/ui";
import { create } from "zustand";
import { openPlace, useLive } from "../client";

export const SCENES: { id: string; name: string; what: string; event?: SimEvent; crowd?: boolean }[] = [
  { id: "intruder", name: "Send an intruder", what: "Somebody has gone where they should not. A camera sees them, and a drone goes to look.", event: "intruder" },
  { id: "fire", name: "Start a fire", what: "Something is burning. A 360 camera sees smoke, and a drone with a thermal camera checks.", event: "fire" },
  { id: "down", name: "Switch off a tower", what: "One tower has gone dark. Its drones find another tower, and one flies over to see why.", event: "sentinel_down" },
  { id: "cut", name: "Cut the link", what: "A tower has lost its cable: orders reach it from tower to tower by radio. Press again to cut them all.", event: "site_link_down" },
  { id: "internet", name: "Cut the internet", what: "Nobody outside can connect. The port notices nothing: orders never went through the internet.", event: "internet_down" },
  { id: "crowd", name: "60 drones", what: "The same port with 60 drones and three pilots on duty, so that up to 24 may be in the air.", crowd: true },
  { id: "calm", name: "Back to calm", what: "Nothing is wrong. The drones fly their rounds, and the towers and the drones talk.", event: "reset" },
];
export const usePicked = create<{ id: string }>(() => ({ id: "calm" }));
/** Causes it, and shows the map, where it is seen. */
export async function scene(id: string) {
  const s = SCENES.find((x) => x.id === id)!, st = useLive.getState();
  if (!st.ready) return;
  usePicked.setState({ id });
  if (s.crowd) return void (st.place !== "crowd" && openPlace("crowd"));
  if (id === "calm" && st.place === "crowd") return openPlace("port");
  try {
    // Each one starts from a calm port, so that what is seen is what was pressed. Cutting the network again adds up.
    if (id !== "cut" || !useStore.getState().snap?.site.sentinels.some((x) => x.online && !x.internet)) await api.sim("reset");
    if (s.event !== "reset") { await api.sim(s.event!); go("operations"); }
    clearSelection();
    theMap.current?.goHome();
  } catch (e) { toast((e as Error).message, "bad"); }
}
