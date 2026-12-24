import type { RadioHop } from "@oroneta/contract";

/** A reported hop with the moment and duration at which it is drawn. Real hops last milliseconds, so they are slowed down to be seen, never reordered or invented. */
export interface Leg extends RadioHop { start: number; dur: number }
export const LEG_MS = 620;
export const LINGER_MS = 2600;
const MAX_WAIT_MS = 5000;

/** Queue new hops after the legs that brought the message to their origin, so the eye can follow it from tower to tower. */
export function schedule(legs: Leg[], hops: RadioHop[], now: number): Leg[] {
  const live = legs.filter((l) => now < l.start + l.dur + LINGER_MS);
  const flow = (h: RadioHop) => h.kind + ">" ;
  const arrives = new Map<string, number>();
  for (const l of live) if (l.ok) {
    const key = flow(l) + l.to, end = l.start + l.dur;
    if (end > now) arrives.set(key, Math.min(arrives.get(key) ?? Infinity, end));
  }
  for (const h of [...hops].sort((a, b) => a.at - b.at)) {
    const start = Math.min(now + MAX_WAIT_MS, Math.max(now, arrives.get(flow(h) + h.from) ?? now));
    live.push({ ...h, start, dur: LEG_MS });
    if (h.ok) {
      const key = flow(h) + h.to;
      if (!arrives.has(key)) arrives.set(key, start + LEG_MS);
    }
  }
  return live.slice(-600);
}

/** Walk back from a drone through the reported hops to name its path. Empty when the chain cannot be known. */
export function trail(hops: RadioHop[], to: string): string[] {
  const path = [to], seen = new Set(path);
  for (let at = to, before = Infinity; ;) {
    const h = hops.find((x) => x.ok && x.to === at && x.at <= before);
    if (!h || seen.has(h.from)) return path.length > 1 ? path : [];
    path.unshift(h.from); seen.add(h.from); at = h.from; before = h.at;
  }
}
