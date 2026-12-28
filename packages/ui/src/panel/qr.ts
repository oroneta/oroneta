/* A QR code drawn here, so that a secret is never sent to anybody who draws them. Bytes, correction level M, versions 1 to 12. */
const EC = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22], BLOCKS = [0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8];
const ALIGN = [[], [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50], [6, 30, 54], [6, 32, 58]];
/** How many modules carry data, without the fixed patterns. */
const room = (v: number) => { let n = (16 * v + 128) * v + 64; if (v > 1) { const a = Math.floor(v / 7) + 2; n -= (25 * a - 10) * a - 55; if (v > 6) n -= 36; } return n; };
const times = (a: number, b: number) => { let z = 0; for (let i = 7; i >= 0; i--) { z = (z << 1) ^ ((z >>> 7) * 0x11d); z ^= ((b >>> i) & 1) * a; } return z; };

export function qr(text: string): boolean[][] {
  const bytes = [...new TextEncoder().encode(text)];
  const holds = (v: number) => Math.floor(room(v) / 8) - EC[v]! * BLOCKS[v]!;
  let v = 1; while (v < 13 && 4 + (v < 10 ? 8 : 16) + bytes.length * 8 > holds(v) * 8) v++;
  if (v > 12) throw new Error("Too long for this code");
  // Data: what kind it is, how long it is, the bytes, and filling.
  const bits: number[] = [], put = (x: number, n: number) => { for (let i = n - 1; i >= 0; i--) bits.push((x >>> i) & 1); };
  put(4, 4); put(bytes.length, v < 10 ? 8 : 16); bytes.forEach((b) => put(b, 8));
  const all = holds(v) * 8; put(0, Math.min(4, all - bits.length)); put(0, (8 - (bits.length % 8)) % 8);
  for (let p = 0xec; bits.length < all; p ^= 0xec ^ 0x11) put(p, 8);
  const data = Array.from({ length: all / 8 }, (_, i) => bits.slice(i * 8, i * 8 + 8).reduce((a, b) => (a << 1) | b, 0));
  // Correction, block by block, and then mixed.
  const ec = EC[v]!, nb = BLOCKS[v]!, total = Math.floor(room(v) / 8), short = nb - (total % nb), len = Math.floor(total / nb), gen = Array<number>(ec).fill(0); gen[ec - 1] = 1;
  for (let i = 0, root = 1; i < ec; i++) { for (let j = 0; j < ec; j++) { gen[j] = times(gen[j]!, root); if (j + 1 < ec) gen[j]! ^= gen[j + 1]!; } root = times(root, 2); }
  const blocks: { d: number[]; e: number[] }[] = [];
  for (let i = 0, k = 0; i < nb; i++) {
    const d = data.slice(k, (k += len - ec + (i < short ? 0 : 1))), e = Array<number>(ec).fill(0);
    for (const b of d) { const f = b ^ e.shift()!; e.push(0); gen.forEach((g, j) => (e[j]! ^= times(g, f))); }
    blocks.push({ d, e });
  }
  const mixed: number[] = [];
  for (let i = 0; i <= len - ec; i++) for (const b of blocks) if (i < b.d.length) mixed.push(b.d[i]!);
  for (let i = 0; i < ec; i++) for (const b of blocks) mixed.push(b.e[i]!);
  // The picture.
  const n = v * 4 + 17, m = Array.from({ length: n }, () => Array<boolean>(n).fill(false)), fixed = Array.from({ length: n }, () => Array<boolean>(n).fill(false));
  const set = (x: number, y: number, on: boolean) => { if (x >= 0 && y >= 0 && x < n && y < n) { m[y]![x] = on; fixed[y]![x] = true; } };
  for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
  for (const [cx, cy] of [[3, 3], [n - 4, 3], [3, n - 4]] as const) for (let y = -4; y <= 4; y++) for (let x = -4; x <= 4; x++) { const r = Math.max(Math.abs(x), Math.abs(y)); set(cx + x, cy + y, r !== 2 && r !== 4); }
  const al = ALIGN[v]!, end = al.length - 1;
  al.forEach((cy, i) => al.forEach((cx, j) => { if ((!i && !j) || (!i && j === end) || (i === end && !j)) return; for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) set(cx + x, cy + y, Math.max(Math.abs(x), Math.abs(y)) !== 1); }));
  const format = (mask: number) => {
    let r = mask; for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537);
    const f = ((mask << 10) | r) ^ 0x5412, bit = (i: number) => ((f >>> i) & 1) === 1; // Level M is 00.
    for (let i = 0; i <= 5; i++) set(8, i, bit(i));
    set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
    set(8, n - 8, true);
  };
  format(0);
  if (v > 6) { let r = v; for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25); const b = (v << 12) | r; for (let i = 0; i < 18; i++) { const on = ((b >>> i) & 1) === 1, x = n - 11 + (i % 3), y = Math.floor(i / 3); set(x, y, on); set(y, x, on); } }
  let k = 0;
  for (let right = n - 1; right >= 1; right -= 2) { if (right === 6) right = 5; for (let up = 0; up < n; up++) for (let j = 0; j < 2; j++) { const x = right - j, y = ((right + 1) & 2) === 0 ? n - 1 - up : up; if (!fixed[y]![x] && k < mixed.length * 8) { m[y]![x] = ((mixed[k >>> 3]! >>> (7 - (k & 7))) & 1) === 1; k++; } } }
  // One mask is enough for a phone at this size: a checkerboard breaks up large areas.
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!fixed[y]![x] && (x + y) % 2 === 0) m[y]![x] = !m[y]![x];
  return m;
}
