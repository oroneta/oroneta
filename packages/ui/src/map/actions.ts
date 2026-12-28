import { openCamera, useStore } from "../store";
import { theMap } from "./MapView";

/** What a camera can open from what is selected now. */
export function cameraTarget(): Parameters<typeof openCamera>[0] {
  const { snap, drones, focus } = useStore.getState();
  if (!snap) return null;
  if (drones[0]) return { kind: "drone", id: drones[0] };
  if (focus?.kind === "sentinel") return { kind: "sentinel", id: focus.id };
  if (focus?.kind === "incident") {
    const i = snap.incidents.find((x) => x.id === focus.id);
    const by = i && [...i.assigned, ...i.sources.map((s) => s.by).reverse()].find((id) => snap.drones.some((d) => d.id === id && d.video) || snap.site.sentinels.some((s) => s.id === id && s.online));
    if (i && by) return { kind: snap.drones.some((d) => d.id === by) ? "drone" : "sentinel", id: by, incident: i.id };
  }
  return null;
}
/** Bring what is selected into view, or the whole port when nothing is. */
export function showSelected() {
  const { snap, drones, focus } = useStore.getState();
  if (!snap) return;
  const lists = { incident: snap.incidents, sentinel: snap.site.sentinels, nest: snap.site.nests, vessel: snap.vessels };
  const at = drones.length ? snap.drones.filter((d) => drones.includes(d.id)).map((d) => d.pos) : focus ? lists[focus.kind].filter((x) => x.id === focus.id).map((x) => x.pos) : [];
  if (at.length) theMap.current?.show(at); else theMap.current?.goHome();
}
