/** aris-air in WebAssembly: one JSON line in, the lines of its answer out. The same protocol as the process of the server (radio/README.md). */
export interface Chunk { node: number; layer: "bandada" | "troncal"; start: number; end: number; raw: Uint8Array; /** Opened by the code of ARIS with the key of the network; null if it does not open. */ plain: Uint8Array | null }

interface Exports {
  memory: WebAssembly.Memory; _initialize(): void;
  live_in(): number; live_line(n: number): void;
  live_chunk(): number; live_chunk_forget(): void; live_chunk_ptr(): number; live_chunk_len(): number; live_chunk_node(): number; live_chunk_layer(): number; live_chunk_start(): number; live_chunk_end(): number;
  live_open(): number; live_plain(): number;
}
export interface Air { line(json: string): string; chunks(): Chunk[]; forget(): void }

export async function loadAir(wasm: BufferSource): Promise<Air> {
  let x: Exports, out: Uint8Array[] = [];
  const dv = () => new DataView(x.memory.buffer);
  const wasi = {
    /** Everything it prints comes here. */
    fd_write(_fd: number, iovs: number, n: number, written: number): number {
      const v = dv();
      let total = 0;
      for (let i = 0; i < n; i++) {
        const at = v.getUint32(iovs + i * 8, true), len = v.getUint32(iovs + i * 8 + 4, true);
        out.push(new Uint8Array(x.memory.buffer, at, len).slice());
        total += len;
      }
      v.setUint32(written, total, true);
      return 0;
    },
  };
  /* The rest of WASI is linked by the C library but never needed: 52 is "not supported". */
  const module = await WebAssembly.compile(wasm);
  const env = Object.fromEntries(WebAssembly.Module.imports(module).map((i) => [i.name, (wasi as Record<string, unknown>)[i.name] ?? (() => 52)]));
  const instance = await WebAssembly.instantiate(module, { wasi_snapshot_preview1: env as WebAssembly.ModuleImports });
  x = instance.exports as unknown as Exports;
  x._initialize();
  const enc = new TextEncoder(), dec = new TextDecoder();
  const copy = (at: number, n: number) => new Uint8Array(x.memory.buffer, at, n).slice();
  return {
    line(json) {
      const b = enc.encode(json);
      if (b.length >= 65535) throw new Error("line too long");
      new Uint8Array(x.memory.buffer).set(b, x.live_in());
      out = [];
      x.live_line(b.length);
      const all = new Uint8Array(out.reduce((n, p) => n + p.length, 0));
      let at = 0;
      for (const p of out) { all.set(p, at); at += p.length; }
      return dec.decode(all);
    },
    chunks() {
      const list: Chunk[] = [];
      while (x.live_chunk()) {
        const raw = copy(x.live_chunk_ptr(), x.live_chunk_len()), n = x.live_open();
        list.push({ node: x.live_chunk_node(), layer: x.live_chunk_layer() ? "troncal" : "bandada", start: x.live_chunk_start(), end: x.live_chunk_end(), raw, plain: n < 0 ? null : copy(x.live_plain(), n) });
      }
      return list;
    },
    forget: () => x.live_chunk_forget(),
  };
}
