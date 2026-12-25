import type { Aerial, Things } from "../../map/aerial";
import file from "./aerial.json";

/* The pictures are fetched when a map wants them, not before. */
const files = import.meta.glob<string>("./*.avif", { eager: true, query: "?url", import: "default" });
export const about = file as unknown as Aerial;
export const urlOf = (name: string) => files[`./${name}`]!;
export const things = () => import("./things.json").then((m) => m.default as unknown as Things);
