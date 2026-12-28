import type { Incident, Snapshot } from "@oroneta/contract";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

/** The page keeps what has not gone yet in the browser: here, in an object with the same functions. */
const storage = (): Storage => Object.defineProperties({}, Object.fromEntries(Object.entries({
  getItem(this: Record<string, string>, k: string) { return Object.hasOwn(this, k) ? this[k] : null; },
  setItem(this: Record<string, string>, k: string, v: string) { this[k] = String(v); },
  removeItem(this: Record<string, string>, k: string) { delete this[k]; },
}).map(([k, value]) => [k, { value, enumerable: false }]))) as Storage;
const incident = (x: Partial<Incident> = {}): Incident => ({ id: "I-1", at: 1, state: "verifying", class: "fire", confidence: 98, pos: [39.7, -0.1], sources: [], assigned: [], summary: "", ...x });
const snap = (...incidents: Incident[]) => ({ now: 0, drones: [], routes: [], vessels: [], orders: [], incidents, site: { zones: [], sentinels: [], nests: [] } }) as unknown as Snapshot;
const user = { email: "guard@port.example", role: "operator" } as never;

/** A page that has just been opened. What the browser kept is still there, as after closing it. */
async function page() {
  vi.resetModules();
  const { api, ApiError } = await import("../src/lib/api"), { useStore } = await import("../src/store"), { readOverruled } = await import("../src/store"), d = await import("../src/decisions");
  const sent = vi.spyOn(api, "decide").mockImplementation(async (_id, state) => incident({ state, ...(state === "confirmed" && { inProgress: true as const }) }));
  const open = () => useStore.setState({ user, conn: "live", snap: snap(incident()) });
  return { ...d, readOverruled, ApiError, sent, open, get: useStore.getState, set: useStore.setState, said: () => useStore.getState().toasts.map((x) => x.text).join(" ") };
}
beforeEach(() => { vi.useFakeTimers(); vi.stubGlobal("localStorage", storage()); vi.stubGlobal("sessionStorage", storage()); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("a decision", () => {
  it("goes after five seconds, not before", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "confirmed", "Flames");
    await vi.advanceTimersByTimeAsync(4900);
    expect(p.sent).not.toHaveBeenCalled(); expect(p.get().snap!.incidents[0]!.state).toBe("verifying");
    await vi.advanceTimersByTimeAsync(200);
    expect(p.sent.mock.calls).toEqual([["I-1", "confirmed", "Flames"]]);
    expect(p.get().pending).toEqual({}); expect(p.get().snap!.incidents[0]).toMatchObject({ state: "confirmed", inProgress: true });
    expect(Object.keys(localStorage)).toEqual([]);
  });
  it("never goes once it is undone, and another one can follow", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "dismissed"); await vi.advanceTimersByTimeAsync(3000); p.undoDecision("I-1");
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(3000);
    expect(p.sent).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(20_000);
    expect(p.sent.mock.calls).toEqual([["I-1", "confirmed", ""]]);
  });
  it("is not sent when the connection drops, and says so", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(2000);
    p.set({ conn: "lost" });
    await vi.advanceTimersByTimeAsync(1000); expect(p.said()).toMatch(/Not sent: your decision on Fire/); expect(p.get().unsent["I-1"]).toMatch(/connection dropped/);
    p.set({ conn: "live" }); await vi.advanceTimersByTimeAsync(20_000);
    expect(p.sent).not.toHaveBeenCalled(); expect(p.get().pending).toEqual({}); expect(p.get().unsent["I-1"]).toMatch(/connection dropped/);
  });
  it("is not taken without a connection", async () => {
    const p = await page(); p.open(); p.set({ conn: "lost" });
    p.decideSoon("I-1", "confirmed"); expect(p.get().pending).toEqual({});
  });
  it("is not sent when the page closes, and the next page says so", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(2000); vi.clearAllTimers();
    const q = await page(); q.open(); await vi.advanceTimersByTimeAsync(100);
    expect(q.said()).toMatch(/Not sent: your decision on Fire/); expect(q.get().unsent["I-1"]).toMatch(/closed first/);
    await vi.advanceTimersByTimeAsync(20_000); expect(q.sent).not.toHaveBeenCalled();
    expect(Object.keys(localStorage)).toEqual([]);
  });
  it("says it when the server refuses or does not answer", async () => {
    const p = await page(); p.open(); p.sent.mockRejectedValueOnce(new p.ApiError("x", 0));
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(5100);
    expect(p.get().unsent["I-1"]).toMatch(/did not answer/); expect(p.get().snap!.incidents[0]!.state).toBe("verifying");
  });
  it("only gets a short word when the other person decided the same", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(1000);
    p.set({ snap: snap(incident({ state: "confirmed", inProgress: true, decidedBy: "ana@port.example" })) });
    expect(p.said()).toMatch(/ana@port\.example confirmed it first: Fire/); expect(p.get().overruled).toEqual({});
    await vi.advanceTimersByTimeAsync(20_000); expect(p.get().toasts).toEqual([]); expect(p.sent).not.toHaveBeenCalled();
  });
  it("gives way to another person who was first", async () => {
    const p = await page(); p.open();
    p.decideSoon("I-1", "confirmed"); await vi.advanceTimersByTimeAsync(1000);
    p.set({ snap: snap(incident({ state: "dismissed", decidedBy: "ana@port.example" })) });
    expect(p.said()).toMatch(/Fire\. ana@port\.example marked it as a false alarm\. You were confirming it\./);
    // It is not a word that passes: it stays until it is read.
    await vi.advanceTimersByTimeAsync(60_000);
    expect(p.get().overruled["I-1"]).toEqual({ mine: "confirmed", theirs: "dismissed", by: "ana@port.example" }); expect(p.get().toasts).toHaveLength(1);
    p.readOverruled("I-1"); expect(p.get().overruled).toEqual({}); expect(p.get().toasts).toEqual([]);
    await vi.advanceTimersByTimeAsync(20_000);
    expect(p.sent).not.toHaveBeenCalled();
  });
});
