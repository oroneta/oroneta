import type { ModelCode } from "@oroneta/contract";

/** The drones as they are designed, drawn from the 3D models by tools/pictures/drones.mjs. */
const files = import.meta.glob<string>("../assets/drones/*.webp", { eager: true, query: "?url", import: "default" });
export const photoOf = (m: ModelCode) => files[`../assets/drones/${m}.webp`];
