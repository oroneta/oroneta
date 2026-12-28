import { useSyncExternalStore } from "react";
import type { Screen } from "./store";

let home: Screen = "operations";
/** The first screen, when the address says none. */
export const firstScreen = () => home;
export const setHome = (s: Screen) => void (home = s);
const SCREENS: Screen[] = ["operations", "incidents", "fleet", "routes", "network", "blackbox", "simulator", "dashboard", "people", "discover"];
const read = (): Screen => SCREENS.find((s) => s === location.hash.slice(2).split("/")[0]) ?? home;
const part = () => decodeURIComponent(location.hash.split("/")[2] ?? "");
export const go = (s: Screen, part?: string) => { location.hash = `/${s}${part ? `/${part}` : ""}`; };
export const useScreen = () => useSyncExternalStore((f) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, read);
/** What comes after the screen: #/fleet/plus-1 */
export const usePart = () => useSyncExternalStore((f) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, part);
