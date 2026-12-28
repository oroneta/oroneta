import panel from "../assets/panel-1200.avif";
import tower from "../assets/tower-900.avif";
import family1600 from "../assets/family-1600.avif";
import family800 from "../assets/family-800.avif";
import { photoOf } from "@oroneta/ui";

export interface Shown { src: string; /** The same one, 800 px wide, for a phone. */ small?: string; width: number; height: number; alt: string; /** Said below the picture: what it is, so that nobody takes a render for a photograph. */ note: string }
/* PLACE FOR THE PRODUCT PICTURES. Everything the page shows of the product comes from here, so a new picture changes only this file.
   WIDE fills the width of the page in "The project" and "The drones". Give it 1600 px or more, about 2.6 to 1, with its subject in the middle:
   a phone shows the centre of it, and in "The project" the words lie on the lower left. */
export const WIDE: Shown = { src: family1600, small: family800, width: 1600, height: 608, alt: "The five drones on one floor at the same scale: the Pro behind, and the Mini, the Micro, the Nano and the Plus in front of it", note: "The five drones at one scale, drawn from their design files." };
export const THREE: (Shown & { title: string; text: string })[] = [
  { src: panel, width: 1200, height: 750, alt: "Mirador with a fire in the container yard: the map, the picture of the drone above it and the decision", title: "The panel", text: "One screen for the whole port. It shows what was seen, who is on the way and what Oroneta suggests. A person decides. The map and the orders of this page are the same ones.", note: "Mirador, with the simulated port" },
  { src: tower, width: 900, height: 563, alt: "The head of a Centinela, with its camera below and its two antennas", title: "The tower", text: "A Centinela watches all around and carries the radio. Orders go from tower to tower, so the port keeps its flock when the internet is gone. Switch one off here and see.", note: "Centinela, drawn from its design files" },
  { src: photoOf("QN060")!, width: 900, height: 563, alt: "A Mini, with its two cameras in front", title: "The drone", text: "It goes to look, stays above while people arrive and returns to its nest by itself. Give one an order: the engine that answers is the one of our server.", note: "Mini, drawn from its design files" },
];
export const Shot = ({ of: p, className }: { of: Shown; className?: string }) => <img className={className} src={p.src} srcSet={p.small && `${p.small} 800w, ${p.src} ${p.width}w`} sizes={p.small && "(max-width:759px) 100vw, (max-width:1799px) calc(100vw - 160px), 1576px"} width={p.width} height={p.height} loading="lazy" decoding="async" alt={p.alt} />;
