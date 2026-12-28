/** Small filled and stroked icons on a 24 grid, in the tone of the original sidenav. */
const PATHS = {
  map: "M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6 9 4Zm0 0v14m6-12v14",
  dashboard: "M6 20v-8M12 20V5M18 20v-5",
  fleet: "M7 7l10 10M17 7 7 17M8 5.5a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Zm13 0a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0ZM8 18.5a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Zm13 0a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
  route: "M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4Zm12-10a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM8 17h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h3",
  alert: "M12 3 2.5 20h19L12 3Zm0 7v5m0 2.2v.3",
  network: "M12 21v-9m0-1.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 13a5.5 5.5 0 0 1 0-8m8 0a5.5 5.5 0 0 1 0 8M5 16A10 10 0 0 1 5 2m14 0a10 10 0 0 1 0 14",
  box: "M4 5h16v14H4zM4 9h16M8 13h5m-5 3h8",
  sim: "M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 15h9",
  home: "M4 11 12 4l8 7v9h-5v-6H9v6H4z",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7.5 8.5a7.5 7.5 0 0 1 15 0",
  sound: "M4 9.5v5h3.5L12 18.5V5.5L7.5 9.5zM15.5 9a4.5 4.5 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11",
  mute: "M4 9.5v5h3.5L12 18.5V5.5L7.5 9.5zM16 9.5l5 5m0-5-5 5",
  plus: "M12 5v14M5 12h14", minus: "M5 12h14", close: "M6 6l12 12M18 6 6 18", check: "M5 12.5 10 17.5 19.5 7",
  frame: "M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5",
  select: "M4 4h2m3 0h2m3 0h2M4 4v2m0 3v2m0 3v2M20 4v2m0 3v1M4 20h2m3 0h1m3-7 8 3-3.5 1.5L16 21z",
  layers: "M12 3 3 8l9 5 9-5-9-5ZM3 12.5l9 5 9-5M3 17l9 5 9-5",
  camera: "M3 7h12v10H3zM15 11l6-3.5v9L15 13",
  look: "M2 12s3.5-6.5 10-6.5S22 12 22 12s-3.5 6.5-10 6.5S2 12 2 12Zm10 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
  up: "M5 4h14M12 20V9m-5 5 5-5 5 5", down: "M5 20h14M12 4v11m-5-5 5 5 5-5", pad: "M9 9V3h6v6h6v6h-6v6H9v-6H3V9z",
  goto: "M12 21s7-6.5 7-12A7 7 0 0 0 5 9c0 5.5 7 12 7 12Zm0-9.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
  more: "M6 12a1.500 1.500 0 1 0-3 0 1.500 1.500 0 0 0 3 0Zm7.500 0a1.500 1.500 0 1 0-3 0 1.500 1.500 0 0 0 3 0Zm7.500 0a1.500 1.500 0 1 0-3 0 1.500 1.500 0 0 0 3 0Z",
  hold: "M9 5v14M15 5v14",
  orbit: "M12 13.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM20 12a8 8 0 1 1-3-6.200M17.5 2v4h-4",
  back: "M9 6 4 11l5 5M4 11h10a6 6 0 0 1 0 12",
  out: "M14 4h5v16h-5M4 12h11m-4-4 4 4-4 4",
  key: "M8 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7ZM11.5 12H21v3.5M17 12v3",
  bolt: "M13 3 5 13.5h6L10 21l8-10.5h-6z",
  chevron: "M6 9l6 6 6-6",
  arrow: "M4 12h15m-5-5 5 5-5 5",
  keyboard: "M3 6h18v12H3zM7 10h.01M11 10h.01M15 10h.01M8 14h8",
  trash: "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13",
  undo: "M8 5 4 9l4 4M4 9h10a5 5 0 0 1 0 10h-3",
  wind: "M3 9h11a2.5 2.5 0 1 0-2.5-2.5M3 13h15a2.5 2.5 0 1 1-2.5 2.5M3 17h7",
} as const;
/** The menu of the original has filled icons. Those that are only lines are drawn thicker. */
const SOLID: Partial<Record<string, string>> = {
  dashboard: "M4 11h4v9H4zM10 4h4v16h-4zM16 14h4v6h-4z",
  map: "M3 6.2 8 4.200v14L3 20.200zM9.500 4.200l5 2v14l-5-2zM16 6.200l5-2v14l-5 2z",
  alert: "M12 2.500 1.500 21h21zM11 9h2v6h-2zM11 16.500h2v2h-2z",
  box: "M4 4h16v4H4zM4 9.500h16V20H4zM7 12.500v1.600h7v-1.600zM7 16v1.600h4V16z",
  sim: "M8.500 2h7v2H14v5l5.700 9.500A1.700 1.700 0 0 1 18.200 21H5.800a1.700 1.700 0 0 1-1.500-2.500L10 9V4H8.500zM9.300 14h5.400L12.800 11h-1.600z",
};
export type IconName = keyof typeof PATHS;
export const NavIcon = ({ name }: { name: IconName }) => (SOLID[name]
  ? <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" fillRule="evenodd" aria-hidden="true"><path d={SOLID[name]} /></svg>
  : <svg width="17" height="17" viewBox="0 0 24 24" fill={name === "fleet" ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={PATHS[name]} /></svg>);
export const Icon = ({ name, size = 18 }: { name: IconName; size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={PATHS[name]} /></svg>
);
