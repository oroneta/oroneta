import { useSyncExternalStore } from "react";
import type { Screen } from "./store";

const SCREENS: Screen[] = ["operations", "incidents", "fleet", "routes", "network", "blackbox", "simulator", "dashboard", "people"];
const read = (): Screen => SCREENS.find((s) => s === location.hash.slice(2).split("/")[0]) ?? "operations";
const part = () => decodeURIComponent(location.hash.split("/")[2] ?? "");
let show = (s: Screen): void => { location.hash = `/${s}`; };
export const go = (s: Screen) => show(s);
/** For a page that has other ways to show a screen. */
export const setGo = (f: (s: Screen) => void) => void (show = f);
export const useScreen = () => useSyncExternalStore((f) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, read);
/** What comes after the screen: #/fleet/plus-1 */
export const usePart = () => useSyncExternalStore((f) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, part);
