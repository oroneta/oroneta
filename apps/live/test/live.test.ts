import type { LogEntry, Order, OrderRequest, Person, Rehearsal, SessionInfo } from "@oroneta/contract";
import { decodeOrder, encodeOrder } from "@oroneta/trino";
import { describe, expect, it } from "vitest";
import { offersFor } from "../../../packages/ui/src/lib/offers";
import { dissect, orderFields } from "../src/radio/dissect";
import { bench } from "./helpers";

const flying = (b: Awaited<ReturnType<typeof bench>>) => b.snap().drones.filter((d) => d.mode !== "nest" && d.mode !== "fault");

describe("the port in the page", () => {
  it("runs the real ARIS code and has patrols out when it opens", async () => {
    const b = await bench();
    await b.host.open("port", 5);
    await b.run(5);
    expect(b.snap().radio.engine).toBe("aris");
    expect(flying(b).length).toBeGreaterThan(0);
    expect(b.snap().radio.delivered).toBeGreaterThan(5);
  }, 60_000);

  it("answers what the other screens of the panel ask for", async () => {
    const b = await bench();
    await b.host.open("port", 5);
    const all = b.call("GET", "/log?after=0&limit=1000") as LogEntry[], check = b.call("GET", "/log/verify") as { ok: boolean; entries: number };
    expect(check).toEqual({ ok: true, entries: all.at(-1)!.seq });
    expect((b.call("GET", `/log?after=${check.entries - 2}&limit=50`) as LogEntry[]).map((e) => e.seq)).toEqual([check.entries - 1, check.entries]);
    // What somebody changes afterwards shows.
    all[3]!.detail = { changed: true };
    expect(b.call("GET", "/log/verify")).toMatchObject({ ok: false, brokenAt: all[3]!.seq });
    expect((b.call("GET", "/session") as SessionInfo).user.name).toBe("Visitor");
    // Nobody real, and an address that cannot be anybody's.
    expect((b.call("GET", "/users") as Person[]).every((p) => p.email.endsWith(".example"))).toBe(true);
    expect(() => b.call("POST", "/users", { email: "x@port.example" })).toThrow();
  }, 60_000);

  it("carries an order, and its chunk can be read byte by byte", async () => {
    const b = await bench();
    await b.host.open("port", 5);
    const d = flying(b).find((x) => x.mode === "route")!;
    b.desk.watching = true;
    b.caught.length = 0;
    const o = b.call("POST", "/orders", { op: "HOLD", to: { drones: [d.id] } }) as Order;
    await b.run(6);
    expect(["accepted", "done"]).toContain(b.snap().orders.find((x) => x.id === o.id)!.status);
    const c = b.caught.find((x) => x.what === "order" && x.to && decodeOrder(x.plain!.slice(2)).id === Number(o.id.slice(2)))!;
    const x = dissect(c.raw)!;
    expect(x.ok).toBe(true);
    expect(x.opt).toBe(6);
    expect(x.fields.at(-1)!.end).toBe(c.raw.length);
    expect(x.fields.every((f, i) => f.start === (x.fields[i - 1]?.end ?? 0))).toBe(true);
    // The locked part really is locked, and as long as what is inside.
    expect(x.payload[1] - x.payload[0]).toBe(c.plain!.length);
    expect(Buffer.from(c.raw.slice(...x.payload)).equals(Buffer.from(c.plain!))).toBe(false);
    expect(orderFields(c.plain!)!.at(-1)!.end).toBe(c.plain!.length);
    // The answer came back, and slow motion saw both.
    expect(b.caught.some((y) => y.what === "reply" && y.from === `D${d.shortId}`)).toBe(true);
    const bursts = b.watched.flatMap((w) => w.bursts);
    expect(bursts.some((y) => y.what === "order" && y.heard.includes(`D${d.shortId}`))).toBe(true);
    expect(b.watched.every((w) => w.bursts.every((y) => y.end > y.start && y.end <= w.from + w.ms + 1))).toBe(true);
  }, 60_000);

  it("offers something that works whenever a point is refused", async () => {
    const b = await bench();
    await b.host.open("port", 3);
    const ask = (r: OrderRequest) => b.call("POST", "/rehearse", r) as Rehearsal;
    let refused = 0;
    for (let k = 0; k < 20; k++) {
      await b.run(7);
      const s = b.snap(), d = s.drones.find((x) => x.mode === "route" && x.model !== "QN020")!;
      for (const north of [-80, 0, 80]) {
        const r: OrderRequest = { op: "ORBIT", to: { drones: [d.id] }, pos: [d.pos[0] + north / 111_320, d.pos[1]], radius: 40 };
        if (ask(r).ok) continue;
        refused++;
        const offers = await offersFor(r, s, async (q) => ask(q));
        expect(offers.length).toBeGreaterThan(0);
        for (const o of offers) expect(ask({ ...r, ...(o.kind === "radius" ? { radius: o.radius } : o.kind === "point" ? { pos: o.pos } : { to: { drones: [o.drone] } }) }).ok).toBe(true);
      }
    }
    expect(refused).toBeGreaterThan(0);
  }, 60_000);

  it.each([["intruder", 180], ["fire", 180]] as const)("%s becomes an incident that a person can close", async (event, s) => {
    const b = await bench();
    await b.host.open("port", 5);
    b.call("POST", "/sim", { event });
    for (let t = 0; t < s && !b.snap().incidents.length; t += 5) await b.run(5);
    const i = b.snap().incidents[0]!;
    expect(i.state === "new" || i.state === "verifying").toBe(true);
    b.call("POST", `/incidents/${i.id}/decision`, { state: "dismissed" });
    expect(b.snap().incidents.find((x) => x.id === i.id)!.state).toBe("dismissed");
  }, 60_000);

  it("keeps a confirmed incident open until somebody says what happened", async () => {
    const b = await bench();
    await b.host.open("port", 5);
    b.call("POST", "/sim", { event: "fire" });
    for (let t = 0; t < 180 && !b.snap().incidents.length; t += 5) await b.run(5);
    const { id } = b.snap().incidents[0]!, now = () => b.snap().incidents.find((x) => x.id === id)!;
    b.call("POST", `/incidents/${id}/decision`, { state: "confirmed" });
    await b.run(20);
    expect(now()).toMatchObject({ state: "confirmed", inProgress: true });
    expect(() => b.call("POST", `/incidents/${id}/close`, { note: " " })).toThrow();
    b.call("POST", `/incidents/${id}/close`, { note: "Put out" });
    expect(now()).toMatchObject({ state: "confirmed", outcome: "Put out" });
    expect(now().inProgress).toBeUndefined();
  }, 60_000);

  it("shows a Centinela down, the internet down, and calm again", async () => {
    const b = await bench();
    await b.host.open("port", 5);
    b.call("POST", "/sim", { event: "sentinel_down" });
    b.call("POST", "/sim", { event: "internet_down" });
    await b.run(5);
    expect(b.snap().site.sentinels.some((x) => !x.online)).toBe(true);
    expect(b.snap().events).toContain("internet_down");
    b.call("POST", "/sim", { event: "reset" });
    await b.run(5);
    expect(b.snap().site.sentinels.every((x) => x.online)).toBe(true);
    expect(b.snap().events ?? []).toEqual([]);
  }, 60_000);

  it("changes to 60 drones and back", async () => {
    const b = await bench();
    await b.host.open("port", 5, 5000);
    await b.host.open("crowd", 5);
    expect(b.snap().drones.length).toBe(60);
    await b.run(60);
    expect(flying(b).length).toBeGreaterThan(9);
    await b.host.open("port", 5, 5000);
    expect(b.snap().drones.length).toBe(18);
  }, 120_000);

  it("refuses in words", async () => {
    const b = await bench();
    await b.host.open("port", 5, 5000);
    expect(() => b.call("POST", "/orders", { op: "GO", to: { drones: ["nobody"] }, pos: [41, 2] })).toThrow(/\w+ /);
    expect(() => b.call("GET", "/nothing")).toThrow("nothing at this address");
  });
});

it("splits every kind of order to the last byte", () => {
  const head = { id: 7, issuedAt: 1.7e9, ttlS: 30, dest: "one", target: 3 } as const, at = { lat: 41.5, lon: 2.1 };
  const all = [{ op: "GO", ...at, alt: 40, speed: 0 }, { op: "HOLD" }, { op: "RETURN" }, { op: "LAND" }, { op: "ORBIT", ...at, alt: 40, radius: 30, turns: 0 }, { op: "ROUTE", routeId: 2, turns: 1 }, { op: "LOOK", ...at }, { op: "SIGNAL", light: true, speaker: false, messageId: 1 }] as const;
  for (const o of all) { const b = Uint8Array.from([0xff, 0x10, ...encodeOrder({ ...head, ...o })]), f = orderFields(b)!; expect(f.at(-1)!.end, o.op).toBe(b.length); }
});
