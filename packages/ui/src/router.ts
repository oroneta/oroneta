import { useSyncExternalStore } from "react";
import type { Screen } from "./store";

const SCREENS: Screen[] = ["operations", "incidents", "fleet", "routes", "network", "blackbox", "simulator"];
const read = (): Screen => SCREENS.find((s) => s === location.hash.slice(2)) ?? "operations";
let show = (s: Screen): void => { location.hash = `/${s}`; };
export const go = (s: Screen) => show(s);
/** For a page that has other ways to show a screen. */
export const setGo = (f: (s: Screen) => void) => void (show = f);
export const useScreen = () => useSyncExternalStore((f) => { addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, read);
