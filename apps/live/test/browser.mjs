/* The built page in a real browser without a window: every scenario, no server behind it, nothing asked from anywhere else.
   Needs `pnpm build` first and Google Chrome (or CHROME=/path/to/chrome). Speaks to Chrome with what Node already has. */
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist", import.meta.url)), shots = process.env.SHOTS;
const chrome = process.env.CHROME ?? ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(existsSync);
if (!chrome || !existsSync(join(dist, "index.html"))) { console.error(chrome ? "Build first: pnpm build" : "Chrome is not here. Set CHROME."); process.exit(1); }

/* Files only, below a folder like the one GitHub Pages uses. */
const TYPE = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".woff2": "font/woff2", ".glb": "model/gltf-binary", ".txt": "text/plain" };
const missing = [];
let bytes = 0;
const web = createServer((q, r) => {
  const path = new URL(q.url, "http://x").pathname, f = join(dist, normalize(path.replace(/^\/any\/place/, "")).replace(/\/$/, "/index.html"));
  if (!path.startsWith("/any/place/") || !f.startsWith(dist) || !existsSync(f) || !statSync(f).isFile()) { missing.push(path); r.writeHead(404).end(); return; }
  const b = readFileSync(f); bytes += b.length;
  r.writeHead(200, { "content-type": TYPE[extname(f)] ?? "application/octet-stream", "cache-control": "no-store" }).end(b);
});
await new Promise((ok) => web.listen(0, "127.0.0.1", ok));
const home = `http://127.0.0.1:${web.address().port}/any/place/`;

const profile = mkdtempSync(join(tmpdir(), "oroneta-live-"));
const app = spawn(chrome, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-component-update", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", ...(process.env.CI ? ["--no-sandbox"] : []), "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const closed = new Promise((ok) => app.once("exit", ok));
let failed = 0;
try {
  const address = await new Promise((ok, no) => { let s = ""; app.stderr.on("data", (d) => { s += d; const m = /ws:\/\/\S+/.exec(s); if (m) ok(m[0]); }); app.once("exit", () => no(new Error("Chrome closed: " + s))); setTimeout(() => no(new Error("Chrome did not start: " + s)), 30_000).unref(); });
  const ws = new WebSocket(address), asked = new Map(), errors = [], outside = new Set();
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let n = 0;
  const send = (method, params = {}, sessionId) => new Promise((ok, no) => { asked.set(++n, { ok, no, method }); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
  const listen = (sid) => Promise.all([send("Runtime.enable", {}, sid), send("Network.enable", {}, sid), send("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: true, flatten: true }, sid)]);
  ws.onmessage = async ({ data }) => {
    const m = JSON.parse(data), p = m.params;
    if (m.id) { const a = asked.get(m.id); asked.delete(m.id); if (m.error) a.no(new Error(`${a.method}: ${m.error.message}`)); else a.ok(m.result); return; }
    // The workers too: they are where a hidden request would be.
    if (m.method === "Target.attachedToTarget") { await listen(p.sessionId).catch(() => {}); await send("Runtime.runIfWaitingForDebugger", {}, p.sessionId).catch(() => {}); }
    if (m.method === "Runtime.exceptionThrown") errors.push(p.exceptionDetails.exception?.description ?? p.exceptionDetails.text);
    if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(p.type)) errors.push(p.args.map((a) => a.value ?? a.description).join(" "));
    if (m.method === "Network.requestWillBeSent" && !p.request.url.startsWith(home) && !/^(data|blob):/.test(p.request.url)) outside.add(p.request.url);
    if (m.method === "Network.webSocketCreated") outside.add(p.url);
  };
  const { targetId } = await send("Target.createTarget", { url: "about:blank" }), { sessionId: page } = await send("Target.attachToTarget", { targetId, flatten: true });
  await listen(page); await send("Page.enable", {}, page);
  const run = async (js) => { const r = await send("Runtime.evaluate", { expression: js, awaitPromise: true, returnByValue: true }, page); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
  const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const until = async (what, js, s = 60) => { for (const end = Date.now() + s * 1000; Date.now() < end; await wait(150)) if (await run(js).catch(() => false)) return; throw new Error(`not seen in ${s} s: ${what}`); };
  const press = (name, where = "") => run(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(where + " button")})].find((x) => x.textContent.trim() === ${JSON.stringify(name)}); if (!b || b.disabled) throw new Error("no button " + ${JSON.stringify(name)}); b.click(); return true; })()`);
  const size = (w, h, mobile = false) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile }, page);
  const shot = async (name) => { if (!shots) return; const { data } = await send("Page.captureScreenshot", {}, page); writeFileSync(join(shots, `${name}.png`), Buffer.from(data, "base64")); };
  const text = (sel) => `(document.querySelector(${JSON.stringify(sel)})?.innerText ?? "")`;
  const test = async (name, f) => { const t = Date.now(); try { await f(); console.log(`ok    ${name} (${((Date.now() - t) / 1000).toFixed(1)} s)`); } catch (e) { failed++; console.log(`FAIL  ${name}: ${e.message}`); await shot(`fail-${failed}`); } };
  const trouble = (re) => until(String(re), `${re}.test(${text(".trouble")})`, 30);
  const calm = async () => { await press("Calm patrol"); await until("calm", `!document.querySelector(".trouble") && /no open incidents/i.test(${text(".stage")})`, 30); };

  await size(1280, 720);
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `window.said = []; new MutationObserver(() => { const x = document.querySelector(".opening")?.textContent; if (x && window.said.at(-1) !== x) window.said.push(x); }).observe(document, { subtree: true, childList: true, characterData: true });` }, page);
  await send("Page.navigate", { url: home }, page);
  // It can be over between two looks, so the page keeps every text it showed.
  await test("says what it is loading", async () => { await until("the count", `window.said.some((x) => /Flying the first patrols, \\d+ %/.test(x)) && window.said.some((x) => /Loading the radio/.test(x))`, 60); });
  await test("opens with patrols out", async () => { await until("patrols", `/[1-9]\\d* out of the nest/.test(${text(".stage")})`, 90); await wait(1000); await shot("port-1280"); });
  await test("patrols say how well they were kept", async () => { await until("a share or rounds", `/% of the last|Just started/.test(${text(".patrols")}) && /round/.test(${text(".patrols")})`, 20); });
  await test("first load is under 1.5 MB, without 3D", async () => { console.log(`      ${(bytes / 1e6).toFixed(2)} MB`); if (bytes > 1.5e6) throw new Error(`${bytes} bytes`); });
  await test("an order travels in slow motion and is answered", async () => {
    // This browser draws by software, where one camera picture would stop the page for minutes.
    await press("Choose a drone for me"); await until("a sentence instead of the camera", `/needs a graphics card/.test(${text(".picture-note")})`, 10);
    // Hold is one click: nothing to rehearse and nothing to send afterwards.
    await press("Hold", ".side"); await until("slow motion", `/Following your order/.test(${text(".slow-key")})`, 10);
    await until("answer", `/1 of 1 answered/.test(${text(".stage")})`, 30); await until("real time again, without a long wait", `!document.querySelector(".slow-key")`, 8);
    await until("the bytes of that order", `/yours/.test(${text("#order")}) && document.querySelectorAll("#order .bytes b").length > 80 && /answer came back/.test(${text("#order")})`, 10);
  });
  await test("moves a drone by steps", async () => {
    const pad = (name) => `document.querySelector('.pad button[aria-label^="${name}"]')`;
    const key = async (k, code, extra = {}) => { await send("Input.dispatchKeyEvent", { type: "rawKeyDown", key: k, code: k, windowsVirtualKeyCode: code, ...extra }, page); };
    await press("Choose a drone for me"); await press("Move by steps", ".side");
    await until("the pad", `!!${pad("Forward")} && document.activeElement.classList.contains("pad")`, 10);
    // Any direction that fits. Where it would end is on the map before it is sent.
    await until("a step that fits", `["Forward", "Back", "Left", "Right"].some((n) => { const b = document.querySelector('.pad button[aria-label^="' + n + '"]'); return b.getAttribute("aria-disabled") !== "true"; })`, 20);
    const move = await run(`["Forward", "Back", "Left", "Right"].find((n) => document.querySelector('.pad button[aria-label^="' + n + '"]').getAttribute("aria-disabled") !== "true")`);
    await run(`${pad(move)}.focus()`); await wait(400); await shot("step-preview");
    const sent = () => run(`[...document.querySelectorAll("#order select option")].filter((o) => o.textContent.startsWith("Yours")).length`), before = await sent();
    const [name, code] = { Forward: ["ArrowUp", 38], Back: ["ArrowDown", 40], Left: ["ArrowLeft", 37], Right: ["ArrowRight", 39] }[move];
    // While its position is old the arrows wait: a press then would do nothing.
    await until("the step can go", `${pad(move)}.getAttribute("aria-disabled") !== "true"`, 20);
    await key(name, code); for (let i = 0; i < 6; i++) await key(name, code, { autoRepeat: true });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: name, code: name, windowsVirtualKeyCode: code }, page);
    await until("the arrows wait and Hold does not", `document.querySelector(".pad.waiting") && !document.querySelector(".pad .hold").disabled`, 5); await shot("step-moving");
    await until("there", `document.querySelector(".step-phases .now")?.textContent === "There"`, 60);
    if ((await sent()) !== before + 1) throw new Error(`${(await sent()) - before} orders for one long key press`);
    await shot("step-there");
    const cut = await run(`(() => { const s = document.querySelector(".side").getBoundingClientRect(); return [".pad .hold", ".stepper footer"].filter((q) => { const r = document.querySelector(q).getBoundingClientRect(); return r.top < s.top || r.bottom > s.bottom + 1; }).join(); })()`);
    if (cut) throw new Error(`not in view: ${cut}`);
    await press("Hold", ".pad"); await until("holding", `/Holding/.test(${text(".step-said")})`, 20);
    await press("Give back to Oroneta", ".stepper"); await until("given back", `!document.querySelector(".stepper") && /is flying .* again/.test(${text(".toasts")})`, 10);
  });
  await test("takes over a drone", async () => {
    await press("Choose a drone for me"); await press("Take over", ".side");
    await until("it stops, and the pad is open", `/Holding/.test(${text(".step-said")})`, 10); await shot("taken");
    await press("Give back to Oroneta", ".stepper"); await until("given back", `!document.querySelector(".stepper")`, 10);
  });
  await press("10x");
  await test("the port is seen from above", async () => { await until("its credit on the map", `!!document.querySelector(".stage .map-credit")`, 10); await until("its pictures", `performance.getEntriesByType("resource").some((e) => /\\.avif$/.test(e.name) && e.responseStatus === 200)`, 10); });
  for (const name of ["Intruder", "Fire"]) await test(name.toLowerCase(), async () => { await press(name); await until("an alert on top of the panel, with what to do", `(() => { const a = document.querySelector(".side > .alert-bar:first-child"); return !!a && !!a.querySelector("strong").textContent && !!a.querySelector(".alert-do button"); })()`, name === "Intruder" ? 20 : 60); await shot(name.toLowerCase()); });
  await calm();
  await test("Centinela down", async () => { await press("Centinela down"); await trouble(/is down/); });
  await test("site network cut, one and then all", async () => { await press("Site network cut"); await trouble(/radio only/); await press("Site network cut"); await trouble(/and \d more/); await shot("cut"); });
  await test("internet down", async () => { await press("Internet down"); await trouble(/No access from outside/); });
  await test("calm again", calm);
  await test("60 drones", async () => { await press("60 drones"); await until("60 drones", `/of 60/.test(${text(".stage")})`, 120); await shot("crowd"); });
  await test("back to the port", async () => { await press("Calm patrol"); await until("18 drones", `/of 18/.test(${text(".stage")})`, 90); });
  await press("Pause");
  await test("pause stops the clock", async () => { await wait(700); const a = await run(text(".radio-count")); await wait(1500); if (a !== (await run(text(".radio-count")))) throw new Error("the radio went on"); });
  await test("every 3D model opens", async () => {
    for (const id of ["drones", "things"]) {
      await run(`document.getElementById("${id}").scrollIntoView()`);
      for (const name of await run(`[...document.querySelectorAll("#${id} .show .tabs button")].map((b) => b.textContent.trim())`)) { await press(name, `#${id}`); await until(name, `!!document.querySelector("#${id} .viewer-zoom")`, 60); await wait(400); await shot(`3d-${name.replace(/\W+/g, "-")}`); }
    }
  });
  await test("keyboard and reduced motion", async () => {
    await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] }, page);
    const key = async (k, code, text) => { for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: k, code: k, windowsVirtualKeyCode: code, ...(text && type === "keyDown" ? { text } : {}) }, page); };
    await run(`document.querySelector('.sidenav a[href="#how"]').focus()`);
    await key("Tab", 9); await key("Enter", 13, "\r");
    // Without smooth movement it is there at once.
    const off = await run(`document.getElementById("drones").getBoundingClientRect().top - document.getElementById("content").getBoundingClientRect().top`);
    if (Math.abs(off) > 3) throw new Error(`Enter on a section left it ${off} px away`);
    await key("?", 191, "?"); await until("the shortcuts", `!!document.querySelector("dialog[open], [role=dialog]")`, 5);
    await key("Escape", 27); await until("closed", `!document.querySelector("dialog[open], [role=dialog]")`, 5);
    await send("Emulation.setEmulatedMedia", { features: [] }, page);
  });
  await test("no section is wider than the window", async () => {
    for (const [w, h] of [[1280, 720], [1920, 1080], [390, 844]]) {
      await size(w, h, w < 700); await wait(700);
      for (const id of ["port", "how", "drones", "things", "order", "project"]) { await run(`document.getElementById("${id}").scrollIntoView()`); await wait(500); await shot(`${w}-${id}`); }
      const over = await run(`(() => { const m = document.getElementById("content"); return Math.max(m.scrollWidth - m.clientWidth, document.documentElement.scrollWidth - innerWidth); })()`);
      if (over > 1) throw new Error(`${over} px too wide at ${w}`);
    }
  });
  await test("nothing goes past the edge of the panel", async () => {
    await run(`document.getElementById("port").scrollIntoView()`);
    const past = async (what) => { const x = await run(`(() => { const s = document.querySelector(".side"), r = s.getBoundingClientRect(); return [...s.querySelectorAll("button,input,select,.pill,.fig")].filter((e) => { const q = e.getBoundingClientRect(); return q.width && (q.right > r.right + 1 || q.left < r.left - 1); }).map((e) => e.textContent || e.ariaLabel).join(", "); })()`); if (x) throw new Error(`${what}: ${x}`); };
    if (await run(`[...document.querySelectorAll("#port button")].some((b) => b.textContent.trim() === "Go on")`)) await press("Go on", "#port");
    for (const [w, h] of [[1024, 768], [390, 844]]) {
      await size(w, h, w < 700); await wait(500);
      await press("Choose a drone for me"); await wait(500); await past(`the drone at ${w}`);
      await press("Move by steps", ".side"); await until("the pad", `!!document.querySelector(".side .pad")`, 10); await wait(300); await past(`the steps at ${w}`); await shot(`${w}-steps`);
      await run(`document.querySelector('.side .stepper button[aria-label="Close"]').click()`);
    }
  });
  await test("on a phone the decision is above the menu", async () => {
    await size(390, 844, true); await run(`document.getElementById("content").scrollTo(0, 0)`); await press("Intruder", "#port");
    await until("the alert", `!!document.querySelector(".alert-do button")`, 30); await press("See details", ".alert-do").catch(() => run(`document.querySelector(".alert-do button").click()`));
    await until("Confirm in view", `(() => { const b = document.querySelector('[data-go=confirmed]'), n = document.querySelector(".sidenav"); return !!b && b.getBoundingClientRect().bottom <= n.getBoundingClientRect().top; })()`, 10); await shot("390-decide");
    await until("every byte is folded", `[...document.querySelectorAll("#order details")].every((d) => !d.open)`, 5);
  });
  await test("nothing asked from outside", async () => { if (outside.size || missing.length) throw new Error([...outside, ...missing].join(", ")); });
  await test("the console is clean", async () => { if (errors.length) throw new Error(errors.join("\n")); });
  await send("Browser.close").catch(() => {});
} catch (e) { failed++; console.error(e); }
app.kill(); await closed; web.close();
// The helpers of Chrome write a little longer than Chrome itself.
for (let i = 0; i < 20; i++) try { rmSync(profile, { recursive: true, force: true }); break; } catch { await new Promise((ok) => setTimeout(ok, 300)); }
process.exit(failed ? 1 : 0);
