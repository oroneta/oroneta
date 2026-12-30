import family1600 from "../assets/family-1600.avif";
import family800 from "../assets/family-800.avif";
import indoors from "../assets/indoors-900.avif";
import micro from "../assets/micro-800.avif";
import mini from "../assets/mini-800.avif";
import nano from "../assets/nano-800.avif";
import nest from "../assets/nest-900.avif";
import plus from "../assets/plus-800.avif";
import port1600 from "../assets/port-1600.avif";
import port800 from "../assets/port-800.avif";
import pro from "../assets/pro-800.avif";
import tower from "../assets/tower-900.avif";

export interface Shown { src: string; /** The same one, 800 px wide, for a phone. */ small?: string; width: number; height: number; alt: string }
/* Smaller copies of docs/images/product. Everything the page shows of the product comes from here, so a new picture changes only this file. */
export const FAMILY: Shown = { src: family1600, small: family800, width: 1600, height: 900, alt: "The five drones on one floor at the same scale: the Pro behind, and the Mini, the Micro, the Nano and the Plus in front of it" };
export const PORT: Shown = { src: port1600, small: port800, width: 1600, height: 1067, alt: "A Plus over a port in the evening" };
const drone = (src: string, name: string): Shown => ({ src, width: 800, height: 533, alt: `The ${name}` });
export const DRONE: Record<string, Shown> = { QN020: drone(nano, "Nano"), QN035: drone(micro, "Micro"), QN060: drone(mini, "Mini"), QN100: drone(plus, "Plus"), QN210: drone(pro, "Pro") };
export const THREE: (Shown & { title: string; text: string })[] = [
  { src: tower, width: 900, height: 563, alt: "The head of a Centinela, with its camera below and its two antennas", title: "The tower", text: "A Centinela watches all around and carries the radio. Orders go from tower to tower, so the port keeps its flock when the internet is gone. Switch one off here and see." },
  { src: nest, width: 900, height: 600, alt: "A Mini leaves its Nest, on a post, at dusk", title: "The drone and its Nest", text: "It goes to look, stays above while people arrive and returns to its Nest by itself. Give one an order: the engine that answers is the one of our server." },
  { src: indoors, width: 900, height: 600, alt: "The Nano between the shelves of a store", title: "Indoors too", text: "The Nano has guarded propellers and flies where people work: a store, a corridor, a hall. It is part of the same flock and speaks the same radio." },
];
export const Shot = ({ of: p, className }: { of: Shown; className?: string }) => <img className={className} src={p.src} srcSet={p.small && `${p.small} 800w, ${p.src} ${p.width}w`} sizes={p.small && "(max-width:759px) 100vw, (max-width:1799px) calc(100vw - 300px), 1500px"} width={p.width} height={p.height} loading="lazy" decoding="async" alt={p.alt} />;
