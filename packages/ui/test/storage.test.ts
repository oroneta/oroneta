import { afterEach, expect, it, vi } from "vitest";

afterEach(() => { vi.unstubAllGlobals(); vi.resetModules(); });
it("a page that keeps nothing never touches the storage of the browser", async () => {
  vi.stubGlobal("document", { documentElement: { dataset: { keep: "nothing" } } });
  vi.stubGlobal("localStorage", new Proxy({}, { get: () => { throw new Error("touched"); } }));
  const { local } = await import("../src/lib/storage"), s = local();
  expect(s.getItem("a")).toBeNull();
  s.setItem("a", "1"); s.setItem("b", "2");
  expect([s.getItem("a"), Object.keys(s)]).toEqual(["1", ["a", "b"]]);
});
it("every other page uses the real one", async () => {
  const real = {}; vi.stubGlobal("localStorage", real);
  expect((await import("../src/lib/storage")).local()).toBe(real);
});
