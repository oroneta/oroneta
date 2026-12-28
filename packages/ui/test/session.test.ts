import type { Live as LiveMessage, Snapshot } from "@oroneta/contract";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

const MIN = 60_000, user = { email: "guard@port.example", name: "Guard", role: "operator" } as never;
const tower = (online: boolean) => ({ id: "S-1", name: "North Gate", pos: [39.7, -0.1], online, internet: true });
const snap = (online = true) => ({ now: Date.now(), drones: [], routes: [], vessels: [], orders: [], incidents: [], site: { timeZone: "UTC", zones: [], sentinels: [tower(online)], nests: [] } }) as unknown as Snapshot;
const storage = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) }; };

/** A panel with its session open, and the wire in our hand. */
async function panel(leftMs: number) {
  vi.resetModules();
  const lib = await import("../src/lib/api"), store = await import("../src/store");
  vi.spyOn(lib.api, "session").mockImplementation(async () => ({ user, leftMs, secondFactor: false, remote: false }) as never);
  vi.spyOn(lib.api, "ticket").mockResolvedValue({ ticket: "x" } as never);
  vi.stubGlobal("window", globalThis); vi.stubGlobal("location", { protocol: "http:", host: "x" });
  class Socket { static last: Socket; onmessage = (_: { data: string }) => {}; onclose = (_: { code: number }) => {}; constructor() { Socket.last = this; } close() {} }
  vi.stubGlobal("WebSocket", Socket);
  store.startSession({ token: "t", user } as never);
  await vi.advanceTimersByTimeAsync(10);
  const wire = { message: (m: LiveMessage) => Socket.last.onmessage({ data: JSON.stringify(m) }) };
  wire.message({ t: "snapshot", data: snap() } as LiveMessage);
  await vi.advanceTimersByTimeAsync(10);
  return { ...store, api: lib.api, wire, get: store.useStore.getState };
}
beforeEach(() => { vi.useFakeTimers(); vi.stubGlobal("localStorage", storage()); vi.stubGlobal("sessionStorage", storage()); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

it("knows when the session ends, and says why once it is over", async () => {
  const p = await panel(20 * MIN);
  expect(p.get().endsAt! - Date.now()).toBeGreaterThan(19 * MIN);
  await vi.advanceTimersByTimeAsync(19 * MIN); expect(p.get().user).not.toBeNull();
  await vi.advanceTimersByTimeAsync(2 * MIN);
  expect(p.get().user).toBeNull(); expect(p.get().ended).toMatch(/^Your session ended at \d\d:\d\d, when its time was over\. This screen shows no alarms/);
  await vi.advanceTimersByTimeAsync(60 * MIN); expect(p.get().ended).not.toBeNull();
});
it("goes on in the same place when the person signs in again before the end", async () => {
  const p = await panel(10 * MIN), renew = vi.spyOn(p.api, "renew").mockResolvedValue({ expires: 0, leftMs: 12 * 60 * MIN } as never);
  p.focusOn({ kind: "incident", id: "I-1" });
  await p.staySignedIn("a", "123456"); expect(renew).toHaveBeenCalledWith("a", "123456");
  await vi.advanceTimersByTimeAsync(11 * MIN);
  expect(p.get().user).not.toBeNull(); expect(p.get().focus).toEqual({ kind: "incident", id: "I-1" });
});
it("does not make a session longer when the password is wrong", async () => {
  const p = await panel(10 * MIN); vi.spyOn(p.api, "renew").mockRejectedValue(new Error("no"));
  await expect(p.staySignedIn("b")).rejects.toThrow();
  await vi.advanceTimersByTimeAsync(11 * MIN); expect(p.get().user).toBeNull();
});
it("says at once which tower stopped answering, and when it answers again", async () => {
  const p = await panel(600 * MIN), said = () => p.get().toasts.map((x) => x.text);
  p.wire.message({ t: "sentinels", data: [tower(false)] } as unknown as LiveMessage);
  await vi.advanceTimersByTimeAsync(15_000);
  expect(said()).toEqual([expect.stringMatching(/^North Gate stopped answering at \d\d:\d\d/)]);
  p.wire.message({ t: "sentinels", data: [tower(true)] } as unknown as LiveMessage);
  expect(said()).toEqual(["North Gate answers again."]);
});
it("tells apart two alerts that are outside every zone", async () => {
  const p = await panel(600 * MIN);
  expect(p.placeOf({ pos: [39.701, -0.1] } as never)).toBe("Near North Gate"); expect(p.placeOf({ pos: [39.7, -0.1] } as never)).toBe("North Gate");
});
