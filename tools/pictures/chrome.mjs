/* Opens a page of this folder in Chrome without a window and gives back what its `picture()` draws. Only what Node has, and Google Chrome (or CHROME=...). */
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

export const root = fileURLToPath(new URL("../..", import.meta.url));
const chrome = process.env.CHROME ?? ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find(existsSync);

export async function inChrome(page, work) {
  const three = realpathSync(join(root, "packages/ui/node_modules/three")), TYPE = { html: "text/html", js: "text/javascript", json: "application/json" };
  const web = createServer((q, r) => {
    const p = normalize(new URL(q.url, "http://x").pathname), f = p.startsWith("/three/") ? join(three, p.slice(6)) : join(root, p);
    if (!(f.startsWith(root) || f.startsWith(three)) || !existsSync(f) || !statSync(f).isFile()) return r.writeHead(404).end();
    r.writeHead(200, { "content-type": TYPE[f.split(".").pop()] ?? "application/octet-stream" }).end(readFileSync(f));
  });
  await new Promise((ok) => web.listen(0, "127.0.0.1", ok));
  const profile = mkdtempSync(join(tmpdir(), "oroneta-pictures-"));
  const app = spawn(chrome, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--disable-background-networking", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  const closed = new Promise((ok) => app.once("exit", ok));
  try {
    const address = await new Promise((ok, no) => { let s = ""; app.stderr.on("data", (d) => { s += d; const m = /ws:\/\/\S+/.exec(s); if (m) ok(m[0]); }); setTimeout(() => no(new Error("Chrome did not start")), 30_000).unref(); });
    const ws = new WebSocket(address), asked = new Map(); let n = 0;
    await new Promise((ok) => (ws.onopen = ok));
    ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) { asked.get(m.id)(m); asked.delete(m.id); } else if (m.method === "Runtime.exceptionThrown") console.error(m.params.exceptionDetails.exception?.description); };
    const send = (method, params = {}, sessionId) => new Promise((ok) => { asked.set(++n, ok); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
    const { result: { targetId } } = await send("Target.createTarget", { url: "about:blank" }), { result: { sessionId } } = await send("Target.attachToTarget", { targetId, flatten: true });
    await send("Runtime.enable", {}, sessionId); await send("Page.enable", {}, sessionId);
    await send("Page.navigate", { url: `http://127.0.0.1:${web.address().port}/tools/pictures/${page}` }, sessionId);
    const run = async (expression) => { const { result: r } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
    for (let i = 0; i < 100 && !(await run("typeof window.picture === 'function'").catch(() => false)); i++) await new Promise((ok) => setTimeout(ok, 100));
    /** The PNG that picture(...args) returns as a data address, or anything else as it is. */
    await work(async (...args) => { const v = await run(`picture(${args.map((a) => JSON.stringify(a)).join()})`); return typeof v === "string" ? Buffer.from(v.split(",")[1], "base64") : v; });
    await send("Browser.close"); await closed;
  } finally {
    app.kill(); await closed; web.close();
    // Chrome may still be writing for a moment. A folder left in the temporary place is not a reason to fail.
    try { rmSync(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 250 }); } catch { /* it stays */ }
  }
}
