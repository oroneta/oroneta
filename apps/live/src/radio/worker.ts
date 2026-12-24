/*
 * Copyright (C) 2026 - Oroneta
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
/** The radio in its own worker, apart from the engine as aris-air is apart from the server: text lines in, text lines out. */
import { loadAir } from "./air";
import { Desk } from "./desk";

type FromPage = { t: "open"; wasm: string; port: MessagePort } | { t: "watch"; on: boolean };
let desk: Desk | null = null, watching = false;

self.onmessage = async (e: MessageEvent<FromPage>) => {
  const m = e.data;
  if (m.t === "watch") { watching = m.on; if (desk) desk.watching = m.on; return; }
  try {
    const r = await fetch(m.wasm);
    if (!r.ok) throw new Error(`the radio did not load (${r.status})`);
    const d = (desk = new Desk(await loadAir(await r.arrayBuffer()), (c) => postMessage({ t: "caught", c }), (w) => postMessage({ t: "watched", w })));
    d.watching = watching;
    postMessage({ t: "up" });
    m.port.onmessage = (q: MessageEvent<string>) => { try { m.port.postMessage({ lines: d.run(q.data) }); } catch (x) { m.port.postMessage({ fail: String(x) }); } };
  } catch (x) { m.port.postMessage({ fail: String(x) }); }
};
