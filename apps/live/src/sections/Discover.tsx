import { go, Tabs, usePart } from "@oroneta/ui";
import { How } from "./How";
import { Drones, Things } from "./Models";
import { Real } from "./Real";

const PAGES = { how: { name: "How it works", Body: How }, drones: { name: "The drones", Body: Drones }, ground: { name: "Tower, nest, radio", Body: Things }, project: { name: "The project", Body: Real } };
type Page = keyof typeof PAGES;
export function Discover() {
  const part = usePart(), on = (part in PAGES ? part : "how") as Page, { Body } = PAGES[on];
  return (
    <div className="page discover">
      <Tabs value={on} onChange={(x: Page) => go("discover", x)} options={Object.fromEntries(Object.entries(PAGES).map(([k, p]) => [k, p.name])) as Record<Page, string>} />
      <section key={on} id={on} className="chapter" aria-label={PAGES[on].name}><Body /></section>
    </div>
  );
}
