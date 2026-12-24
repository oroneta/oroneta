/*
 * Copyright (C) 2026 - Oroneta
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
/** One aris-air and what the page wants to know of it besides the protocol: the transmissions, for slow motion, and the chunks of orders. */
import type { Burst } from "@oroneta/ui";
import type { Air, Chunk } from "./air";
import { envelope } from "./dissect";

/** A chunk of an order, or of its answer, with the names of the nodes. */
export interface Caught extends Chunk { from: string; to: string | null; what: "order" | "reply" }
export interface Watched { from: number; ms: number; bursts: Burst[] }

const WHAT = { 0xff10: "order", 0xff11: "reply", 0xff12: "alert", 0xff13: "order", 0xff14: "beacon", 0x0001: "status" } as const;
export class Desk {
  private names: string[] = [];
  watching = false;
  constructor(private readonly air: Air, private readonly onCaught: (c: Caught) => void, private readonly onWatched: (w: Watched) => void) {}

  /** The answer of aris-air, line by line, exactly as the process would print it. */
  run(line: string): string[] {
    const c = JSON.parse(line) as { cmd?: string; id?: string; ms?: number }, out = this.air.line(line).split("\n").filter(Boolean), last = out.at(-1) ?? "", ok = last.startsWith('{"ev":"ok"');
    if (c.cmd === "reset" && ok) { this.names = []; this.air.forget(); }
    if (c.cmd === "add" && ok) this.names.push(c.id!);
    if (c.cmd === "step" && ok) this.after(out, (JSON.parse(last) as { now: number }).now, c.ms!);
    return out;
  }
  private after(out: string[], now: number, ms: number) {
    // Finding the nodes at the start is a long step of which nothing is shown.
    if (ms > 1000) return this.air.forget();
    const bursts = new Map<string, Burst>();
    for (const c of this.air.chunks()) {
      const { opt, dest } = envelope(c.raw), from = this.names[c.node]!, to = dest === null ? null : (this.names[dest] ?? null);
      const type = c.plain && opt === 6 ? ((c.plain[0]! << 8) | c.plain[1]!) : -1, what = opt === 1 ? "ack" : opt === 6 ? (WHAT[type as keyof typeof WHAT] ?? "status") : "hello";
      if (type === 0xff10 || type === 0xff11) this.onCaught({ ...c, from, to, what: type === 0xff10 ? "order" : "reply" });
      if (this.watching) bursts.set(`${from}|${c.end}|${c.layer}`, { from, to, start: c.start, end: c.end, layer: c.layer, what, heard: [], lost: [] });
    }
    if (!this.watching) return;
    for (const l of out) if (l.startsWith('{"ev":"hop"')) {
      const h = JSON.parse(l) as { t: number; layer: string; from: string; to: string; ok: boolean };
      // The chunk is off the air within the ms in which it is heard.
      const b = bursts.get(`${h.from}|${h.t}|${h.layer}`);
      if (b) (h.ok ? b.heard : b.lost).push(h.to);
    }
    this.onWatched({ from: now - ms, ms, bursts: [...bursts.values()] });
  }
}
