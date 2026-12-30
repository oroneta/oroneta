import type { Drone, Incident, LatLon, RadioHop, Rehearsal, Snapshot, Vessel, Zone, StepCheck, StepMove } from "@oroneta/contract";
import { centroid, fit, project, toLatLon, toXY, turn, unproject, zoomAt, type Camera, type Padding, type Size, type XY } from "../lib/geo";
import { t as words } from "../i18n";
import { LINGER_MS, schedule, type Leg } from "../lib/hops";
import { openEdges } from "../lib/site";
import { isOpen } from "../lib/state";
import type { Focus, LayerName } from "../store";
import { DRONE_GLYPH, NOSE, SWALLOW } from "./glyphs";

export interface View {
  snap: Snapshot;
  layers: Record<LayerName, boolean>;
  selected: string[];
  focus: Focus;
  stale: boolean;
  pin: LatLon | null;
  orbit: number | null;
  rehearsal: Rehearsal | null;
  /** Route being drawn or shown on its own. */
  draft: LatLon[] | null;
  draftLoop: boolean;
  onlyRoute: string | null;
  /** Moving one drone by steps: where it looks, and where the step being considered would end. */
  step?: { drone: string; show: (StepCheck & { move: StepMove; /** Where the drone was when it was checked. */ from: LatLon }) | null } | null;
}
/** One transmission of the simulated radio: what the air really did, not what the panel tells about a message. Times in ms of the radio's clock. */
export interface Burst { from: string; /** Who it is for; null: everyone. */ to: string | null; start: number; end: number; layer: RadioHop["layer"]; what: RadioHop["kind"] | "ack" | "hello"; heard: string[]; lost: string[] }
/** A piece of time to play slowly: `scale` real ms for each ms of the radio. */
export interface Play { from: number; scale: number; bursts: Burst[] }
export type Hit = { kind: "drone" | "sentinel" | "nest" | "vessel" | "incident"; id: string };
export interface Events {
  pick(hit: Hit, add: boolean): void;
  ground(pos: LatLon, add: boolean): void;
  lasso(ids: string[]): void;
  moveDraft(index: number, pos: LatLon): void;
  hover(hit: Hit | null): void;
}

import { beam, outline } from "../lib/ship";
import { forgetSheets, sheetsFor, type Sheet } from "./aerial";
import { AIR, forgetShips, shipPicture } from "./ships";
const C = {
  photoSea: "#0e191f",
  sea: "#262629", land: "#0a0a0c", parcel: "#1b1b1f", building: "#000000", edge: "#34343b", label: "#d3d9e4",
  violet: "#664eff", violetLight: "#9d8dff", blue: "#2d8cfc", green: "#01b574", /** Routes, as the roads and routes of the original map. */ road: "#19c887", amber: "#ffb547", red: "#f5535a", white: "#ffffff", grey: "#a0aec0",
  sky: ["#e6b3c2", "#e667b5", "#a45fd6", "#00c2d7"],
};
const FONT = '"Plus Jakarta Display", Helvetica, Arial, sans-serif';
const P = Object.fromEntries(Object.entries(DRONE_GLYPH).map(([k, g]) => [k, new Path2D(g.path)])) as Record<Drone["model"], Path2D>;
const nose = new Path2D(NOSE), swallow = new Path2D(SWALLOW);
const CELL_M = 40;

type Rect = [x0: number, y0: number, x1: number, y1: number];
const clear = (b: Rect, taken: Rect[]) => !taken.some((t) => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]);
interface Shown { x: number; y: number; h: number; fx: number; fy: number; fh: number; tx: number; ty: number; th: number }

/** Draws the site and everything that moves on two stacked canvases: the ground only when the camera changes, the rest every frame. */
export class PortMap {
  private ground: CanvasRenderingContext2D;
  private top: CanvasRenderingContext2D;
  private size: Size = { w: 1, h: 1 };
  private dpr = 1;
  private cam: Camera = { cx: 0, cy: 0, k: 0.4 };
  private glide: { from: Camera; to: Camera; at: number } | null = null;
  private view: View | null = null;
  private shown = new Map<string, Shown>();
  private tickAt = 0;
  private tickMs = 500;
  private lastDrones: Drone[] | null = null;
  private legs: Leg[] = [];
  private heard = new Map<string, number>();
  private raf = 0;
  private groundDirty = true;
  private sheets = new Map<string, Sheet>();
  private fitted = false;
  private flat = new Map<string, XY[]>();
  private pointers = new Map<number, XY>();
  private down: { at: XY; cam: Camera; moved: boolean; lasso: boolean; draft: number; pinch: number } | null = null;
  private whole: Camera | null = null;
  private lasso: { a: XY; b: XY } | null = null;
  private hovered: Hit | null = null;
  private watch: ResizeObserver;
  private calm = matchMedia("(prefers-reduced-motion: reduce)");
  pad: Padding = { top: 40, right: 40, bottom: 40, left: 40 };
  lassoMode = false;
  /** Inside a page that scrolls: the wheel only zooms with Ctrl or Cmd. */
  inPage = false;
  /** Slow motion: the transmissions themselves are drawn, so the slowed-down hops of messages are not. */
  slow = false;
  private plays: (Play & { at: number })[] = [];

  constructor(private host: HTMLElement, private a: HTMLCanvasElement, private b: HTMLCanvasElement, private on: Events) {
    this.ground = a.getContext("2d", { alpha: false })!;
    // The canvas does not wait for a font by itself: draw the ground again with the right one.
    void Promise.all([500, 700].map((w) => document.fonts.load(`${w} 11px "Plus Jakarta Display"`))).then(() => { this.groundDirty = true; }, () => {});
    this.top = b.getContext("2d")!;
    this.watch = new ResizeObserver(() => this.resize());
    this.watch.observe(host);
    b.addEventListener("pointerdown", this.pointerDown);
    b.addEventListener("pointermove", this.pointerMove);
    b.addEventListener("pointerup", this.pointerUp);
    b.addEventListener("pointercancel", this.pointerUp);
    b.addEventListener("pointerleave", () => this.setHover(null));
    b.addEventListener("wheel", this.wheel, { passive: false });
    a.addEventListener("contextrestored", () => this.paintAgain());
    this.resize();
    this.raf = requestAnimationFrame(this.frame);
  }
  /** When the browser loses the graphics card, the pictures painted in advance are left black. */
  paintAgain() { forgetSheets(); forgetShips(); this.sheets.clear(); this.groundDirty = true; }
  destroy() { cancelAnimationFrame(this.raf); this.watch.disconnect(); }
  setEvents(e: Events) { this.on = e; }

  setView(v: View) {
    const old = this.view;
    this.view = v;
    if (!old || old.snap.site.zones !== v.snap.site.zones || old.layers !== v.layers || (v.layers.patrol && old.snap.coverage !== v.snap.coverage) || old.stale !== v.stale) this.groundDirty = true;
    if (!old || old.snap.site.zones !== v.snap.site.zones) this.flat = openEdges(v.snap.site.zones, v.snap.site.centre);
    if (v.snap.drones !== this.lastDrones) this.takeTick(v.snap);
    if (!this.fitted) { this.fitted = true; this.cam = this.home(); this.groundDirty = true; }
  }
  /** Smooth movement between two reports: each drone glides to its last reported position, never beyond it. */
  private takeTick(s: Snapshot) {
    const now = performance.now();
    if (this.tickAt) this.tickMs = Math.min(2000, Math.max(80, this.tickMs * 0.7 + (now - this.tickAt) * 0.3));
    this.tickAt = now;
    this.lastDrones = s.drones;
    const ids = new Set<string>();
    for (const d of s.drones) {
      ids.add(d.id);
      const p = toXY(d.pos, s.site.centre), o = this.shown.get(d.id);
      const jump = !o || Math.hypot(o.x - p.x, o.y - p.y) > 400;
      const from = jump ? { x: p.x, y: p.y, h: d.heading } : o;
      this.shown.set(d.id, { x: from.x, y: from.y, h: from.h, fx: from.x, fy: from.y, fh: from.h, tx: p.x, ty: p.y, th: d.heading });
      if (d.link.via && d.mode !== "nest" && s.now - d.link.lastHeard < 5000) {
        const key = `${Math.floor(p.x / CELL_M)},${Math.floor(p.y / CELL_M)}`;
        const best = this.heard.get(key);
        if (best === undefined || d.link.snr > best) { this.heard.set(key, d.link.snr); if (this.view?.layers.heard) this.groundDirty = true; }
      }
    }
    for (const id of this.shown.keys()) if (!ids.has(id)) this.shown.delete(id);
  }
  addHops(h: RadioHop[]) { if (!this.slow) this.legs = schedule(this.legs, h, performance.now()); }

  play(p: Play) { this.plays = [...this.plays.slice(-1), { ...p, at: performance.now() }]; }

  private home(): Camera {
    const s = this.view!.snap.site;
    const shapes = s.zones.filter((z) => z.kind === "geofence");
    const pts = (shapes.length ? shapes : s.zones).flatMap((z) => z.polygon).concat(s.sentinels.map((x) => x.pos));
    return (this.whole = fit(pts.map((p) => toXY(p, s.centre)), this.size, this.pad));
  }
  private fly(to: Camera) {
    if (this.calm.matches) { this.cam = to; this.groundDirty = true; return; }
    this.glide = { from: this.cam, to, at: performance.now() };
  }
  goHome() { if (this.view) this.fly(this.home()); }
  zoom(f: number) { this.fly(zoomAt(this.glide?.to ?? this.cam, this.size, { x: this.size.w / 2, y: this.size.h / 2 }, f)); }
  pan(dx: number, dy: number) { const c = this.glide?.to ?? this.cam; this.fly({ ...c, cx: c.cx + dx / c.k, cy: c.cy + dy / c.k }); }
  /** Bring points into view without zooming in further than a readable level. */
  show(points: LatLon[], maxK = 1.1) {
    if (!this.view || !points.length) return;
    const c = fit(points.map((p) => toXY(p, this.view!.snap.site.centre)), this.size, { top: this.pad.top + 50, right: this.pad.right + 50, bottom: this.pad.bottom + 50, left: this.pad.left + 50 });
    if (c.k <= maxK) return this.fly(c);
    const mid = fit(points.map((p) => toXY(p, this.view!.snap.site.centre)), this.size, { top: 0, right: 0, bottom: 0, left: 0 });
    this.fly({ k: maxK, cx: mid.cx + (this.pad.right - this.pad.left) / 2 / maxK, cy: mid.cy - (this.pad.bottom - this.pad.top) / 2 / maxK });
  }
  /** Move only when the point is hidden behind a panel or off the screen. */
  reveal(p: LatLon) {
    if (!this.view) return;
    const q = this.at(p), { pad, size } = this;
    if (q.x < pad.left + 20 || q.x > size.w - pad.right - 20 || q.y < pad.top + 20 || q.y > size.h - pad.bottom - 20) this.show([p], this.cam.k);
  }

  private resize() {
    const r = this.host.getBoundingClientRect(), before = this.size;
    this.size = { w: Math.max(1, r.width), h: Math.max(1, r.height) };
    this.dpr = Math.min(2, devicePixelRatio || 1);
    for (const c of [this.a, this.b]) { c.width = Math.round(this.size.w * this.dpr); c.height = Math.round(this.size.h * this.dpr); }
    this.groundDirty = true;
    // Keep showing the whole port when the window changes, unless the operator is looking at something else.
    if (before.w <= 1 || this.atHome()) this.refit();
    this.last = 0;
  }
  private atHome() { return (this.glide?.to ?? this.cam) === this.whole; }
  private refit() { if (this.view) { this.glide = null; this.cam = this.home(); this.groundDirty = true; } }
  /** The panels changed places, for example when the window became narrow. */
  setPad(p: Padding) { const home = this.atHome(); this.pad = p; if (home) this.refit(); }

  // --- pointer ---
  private local = (e: PointerEvent | WheelEvent): XY => { const r = this.b.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  private pointerDown = (e: PointerEvent) => {
    if (e.button !== 0) return;
    this.b.setPointerCapture(e.pointerId);
    const p = this.local(e);
    this.pointers.set(e.pointerId, p);
    this.glide = null;
    const [p1, p2] = [...this.pointers.values()];
    const pinch = p1 && p2 ? Math.hypot(p1.x - p2.x, p1.y - p2.y) : 0;
    this.down = { at: p, cam: this.cam, moved: pinch > 0, lasso: !pinch && (this.lassoMode || e.shiftKey), draft: pinch ? -1 : this.draftAt(p), pinch };
  };
  private pointerMove = (e: PointerEvent) => {
    const p = this.local(e);
    if (!this.down) { this.setHover(e.pointerType === "mouse" ? this.hit(p) : null); return; }
    if (!this.pointers.has(e.pointerId)) return;
    this.pointers.set(e.pointerId, p);
    const d = this.down;
    const [p1, p2] = [...this.pointers.values()];
    if (p1 && p2 && d.pinch) {
      const now = Math.hypot(p1.x - p2.x, p1.y - p2.y);
      this.cam = zoomAt(this.cam, this.size, { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 }, now / d.pinch);
      d.pinch = now;
      this.groundDirty = true;
      return;
    }
    if (!d.moved && Math.hypot(p.x - d.at.x, p.y - d.at.y) < 5) return;
    d.moved = true;
    if (d.draft >= 0) { this.on.moveDraft(d.draft, this.geo(p)); return; }
    if (d.lasso) { this.lasso = { a: d.at, b: p }; return; }
    this.cam = { ...d.cam, cx: d.cam.cx - (p.x - d.at.x) / d.cam.k, cy: d.cam.cy + (p.y - d.at.y) / d.cam.k };
    this.groundDirty = true;
  };
  private pointerUp = (e: PointerEvent) => {
    const d = this.down;
    this.pointers.delete(e.pointerId);
    if (this.pointers.size) { if (d) { d.pinch = 0; d.cam = this.cam; d.at = [...this.pointers.values()][0]!; } return; }
    this.down = null;
    if (!d || e.type === "pointercancel") { this.lasso = null; return; }
    const p = this.local(e), add = e.shiftKey || e.metaKey || e.ctrlKey;
    if (this.lasso) {
      const { a, b } = this.lasso;
      this.lasso = null;
      const [x0, x1, y0, y1] = [Math.min(a.x, b.x), Math.max(a.x, b.x), Math.min(a.y, b.y), Math.max(a.y, b.y)];
      const ids = [...this.shown].filter(([, s]) => { const q = project(s, this.cam, this.size); return q.x >= x0 && q.x <= x1 && q.y >= y0 && q.y <= y1; }).map(([id]) => id);
      return this.on.lasso(ids);
    }
    if (d.moved || d.draft >= 0) return;
    const hit = this.view?.draft ? null : this.hit(p, e.pointerType === "touch" ? 12 : 4);
    if (hit) this.on.pick(hit, add || this.lassoMode);
    else this.on.ground(this.geo(p), add);
  };
  private wheel = (e: WheelEvent) => {
    if (this.inPage && !e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    this.glide = null;
    this.cam = zoomAt(this.cam, this.size, this.local(e), Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) * (e.ctrlKey ? 0.012 : 0.004)));
    this.groundDirty = true;
  };
  private geo = (p: XY) => toLatLon(unproject(p, this.cam, this.size), this.view!.snap.site.centre);
  private draftAt(p: XY) { return this.view?.draft?.findIndex((q) => { const s = this.at(q); return Math.hypot(s.x - p.x, s.y - p.y) < 14; }) ?? -1; }
  private setHover(h: Hit | null) {
    if (h?.id === this.hovered?.id) return;
    this.hovered = h;
    this.b.style.cursor = h ? "pointer" : this.lassoMode || this.view?.draft || this.view?.selected.length ? "crosshair" : "grab";
    this.on.hover(h);
  }
  private hit(p: XY, slack = 4): Hit | null {
    const v = this.view;
    if (!v) return null;
    let best: Hit | null = null, score = Infinity;
    const test = (q: XY, r: number, hit: Hit, rank: number) => {
      const d = Math.hypot(q.x - p.x, q.y - p.y);
      if (d < r + slack && d + rank < score) { score = d + rank; best = hit; }
    };
    for (const d of v.snap.drones) { const s = this.shown.get(d.id); if (s) test(project(s, this.cam, this.size), DRONE_GLYPH[d.model].px / 2, { kind: "drone", id: d.id }, d.mode === "nest" ? 6 : 0); }
    for (const i of v.snap.incidents) if (isOpen(i) || this.isFocus("incident", i.id)) test(this.mark(i), 15, { kind: "incident", id: i.id }, 3);
    for (const s of v.snap.site.sentinels) test(this.at(s.pos), 12, { kind: "sentinel", id: s.id }, 4);
    for (const n of v.snap.site.nests) test(this.at(n.pos), 11, { kind: "nest", id: n.id }, 9);
    if (v.layers.vessels) for (const s of v.snap.vessels) test(this.at(s.pos), Math.max(9, (s.lengthM * this.cam.k) / 2.5), { kind: "vessel", id: s.id }, 12);
    return best;
  }
  private isFocus(kind: string, id: string) { return this.view?.focus?.kind === kind && this.view.focus.id === id; }

  // --- drawing ---
  private at(p: LatLon): XY { return project(toXY(p, this.view!.snap.site.centre), this.cam, this.size); }
  private last = 0;
  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    if (!this.view || document.hidden) return;
    if (this.glide) {
      const t = Math.min(1, (now - this.glide.at) / 420), e = 1 - (1 - t) ** 3, { from, to } = this.glide;
      const k = from.k * (to.k / from.k) ** e;
      this.cam = { k, cx: from.cx + (to.cx - from.cx) * e, cy: from.cy + (to.cy - from.cy) * e };
      if (t === 1) { this.glide = null; this.cam = to; }
      this.groundDirty = true;
    }
    // Half rate is enough for things that move at walking pace on screen.
    if (!this.groundDirty && !this.lasso && now - this.last < 30) return;
    this.last = now;
    for (const s of this.shown.values()) {
      const t = this.calm.matches ? 1 : Math.min(1, (now - this.tickAt) / this.tickMs);
      s.x = s.fx + (s.tx - s.fx) * t; s.y = s.fy + (s.ty - s.fy) * t; s.h = s.fh + turn(s.fh, s.th) * t;
    }
    if (this.groundDirty) { this.groundDirty = false; this.safe(this.ground, () => this.drawGround()); }
    this.drawTop(now);
  };
  /** Each thing by itself: a name, a line or a picture that fails never takes a drone, a tower or an incident with it. */
  private told = false;
  private safe(g: CanvasRenderingContext2D, draw: () => void) {
    g.save();
    try { draw(); } catch (e) { if (!this.told) { this.told = true; console.error(e); } }
    g.restore();
  }
  private trace(g: CanvasRenderingContext2D, pts: LatLon[], close = true) {
    g.beginPath();
    pts.forEach((p, i) => { const q = this.at(p); if (i) g.lineTo(q.x, q.y); else g.moveTo(q.x, q.y); });
    if (close) g.closePath();
  }
  private text(g: CanvasRenderingContext2D, s: string, x: number, y: number, o: { size?: number; color?: string; weight?: number; align?: CanvasTextAlign; halo?: string } = {}) {
    g.font = `${o.weight ?? 500} ${o.size ?? 12}px ${FONT}`;
    g.textAlign = o.align ?? "center";
    g.textBaseline = "middle";
    g.lineJoin = "round";
    g.lineWidth = 4;
    g.strokeStyle = o.halo ?? "rgba(8,8,10,.92)";
    g.strokeText(s, x, y);
    g.fillStyle = o.color ?? C.white;
    g.fillText(s, x, y);
  }
  private hatch(g: CanvasRenderingContext2D, z: Zone, color: string, gap: number) {
    g.save();
    this.trace(g, z.polygon);
    g.clip();
    const q = z.polygon.map((p) => this.at(p));
    const x0 = Math.max(-50, Math.min(...q.map((p) => p.x))), x1 = Math.min(this.size.w + 50, Math.max(...q.map((p) => p.x)));
    const y0 = Math.max(-50, Math.min(...q.map((p) => p.y))), y1 = Math.min(this.size.h + 50, Math.max(...q.map((p) => p.y)));
    g.strokeStyle = color;
    g.lineWidth = 1;
    g.beginPath();
    // Anchored to the ground so it does not swim while panning.
    const o = this.at(this.view!.snap.site.centre), phase = (((o.x + o.y) % gap) + gap) % gap;
    for (let s = Math.floor((x0 + y0) / gap) * gap + phase; s < x1 + y1; s += gap) { g.moveTo(s - y0, y0); g.lineTo(s - y1, y1); }
    g.stroke();
    g.restore();
  }
  private drawGround() {
    const g = this.ground, v = this.view!, { zones } = v.snap.site, k = this.cam.k;
    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    g.fillStyle = C.sea;
    g.fillRect(0, 0, this.size.w, this.size.h);
    const of = (kind: Zone["kind"]) => zones.filter((z) => z.kind === kind);
    g.lineJoin = "round";
    const photo = v.layers.photo ? sheetsFor(v.snap.site.id, k, this.sheets, () => { this.groundDirty = true; }) : [];
    if (photo.length) this.drawPhoto(g, photo);
    // Land and water in the order of the site file: open sea, then land, then the basins cut into it.
    else for (const z of zones) if (z.kind === "land" || z.kind === "water") {
      const q = this.flat.get(z.id)!.map((p) => project(p, this.cam, this.size));
      g.beginPath();
      q.forEach((p, i) => (i ? g.lineTo(p.x, p.y) : g.moveTo(p.x, p.y)));
      g.closePath();
      g.fillStyle = z.kind === "land" ? C.land : C.sea; g.fill();
      if (z.kind === "land") { this.parcels(g); g.strokeStyle = "#3f3f48"; g.lineWidth = Math.max(1, 2 * k); g.stroke(); }
    }
    if (v.layers.patrol) this.drawPatrol(g);
    if (v.layers.heard) this.drawHeard(g);
    if (v.layers.zones) {
      for (const z of of("restricted")) { this.hatch(g, z, photo.length ? "rgba(255,181,71,.07)" : "rgba(255,181,71,.2)", 9); this.trace(g, z.polygon); g.strokeStyle = "rgba(255,181,71,.65)"; g.lineWidth = 1; g.stroke(); }
      for (const z of of("no_fly")) { this.hatch(g, z, "rgba(245,83,90,.24)", 7); this.trace(g, z.polygon); g.strokeStyle = "rgba(245,83,90,.8)"; g.lineWidth = 1.2; g.setLineDash([5, 4]); g.stroke(); g.setLineDash([]); }
    }
    if (!photo.length) for (const z of of("building")) {
      const h = (z.heightM ?? 8) * k * 0.35, q = z.polygon.map((p) => this.at(p));
      // A short wall to the south gives the height a hint without leaving the flat map.
      g.fillStyle = "#17171b";
      g.beginPath();
      q.forEach((p, i) => { const n = q[(i + 1) % q.length]!; g.moveTo(p.x, p.y); g.lineTo(n.x, n.y); g.lineTo(n.x, n.y + h); g.lineTo(p.x, p.y + h); g.closePath(); });
      g.fill("nonzero");
      this.trace(g, z.polygon);
      g.fillStyle = C.building; g.fill(); g.strokeStyle = C.edge; g.lineWidth = 1; g.stroke();
    }
    if (v.layers.zones) for (const z of of("geofence")) { this.trace(g, z.polygon); g.strokeStyle = "rgba(157,141,255,.6)"; g.lineWidth = 1.2; g.setLineDash([10, 6]); g.stroke(); g.setLineDash([]); }
    if (v.stale) { g.fillStyle = "rgba(12,11,16,.45)"; g.fillRect(0, 0, this.size.w, this.size.h); }
  }
  /** The view from above. Three corners say where each picture goes; the finer ones come later and lie on top. */
  private drawPhoto(g: CanvasRenderingContext2D, photo: Sheet[]) {
    g.fillStyle = C.photoSea; g.fillRect(0, 0, this.size.w, this.size.h);
    g.imageSmoothingQuality = "high";
    for (const p of photo) {
      const a = this.at(p.nw), b = this.at(p.ne), c = this.at(p.sw), d = this.dpr;
      g.setTransform(((b.x - a.x) / p.w) * d, ((b.y - a.y) / p.w) * d, ((c.x - a.x) / p.h) * d, ((c.y - a.y) / p.h) * d, a.x * d, a.y * d);
      g.drawImage(p.image, 0, 0);
    }
    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
  }
  /** Ground markings: a plain 100 m grid clipped to the land. It gives scale; it is not client data. */
  private parcels(g: CanvasRenderingContext2D) {
    const step = 100;
    if (step * this.cam.k < 14) return;
    g.save();
    g.clip();
    const lines = new Path2D();
    const a = unproject({ x: 0, y: this.size.h }, this.cam, this.size), b = unproject({ x: this.size.w, y: 0 }, this.cam, this.size);
    for (let x = Math.ceil(a.x / step) * step; x < b.x; x += step) { const s = project({ x, y: 0 }, this.cam, this.size).x; lines.moveTo(s, 0); lines.lineTo(s, this.size.h); }
    for (let y = Math.ceil(a.y / step) * step; y < b.y; y += step) { const s = project({ x: 0, y }, this.cam, this.size).y; lines.moveTo(0, s); lines.lineTo(this.size.w, s); }
    g.strokeStyle = C.parcel;
    g.lineWidth = 1;
    g.stroke(lines);
    g.restore();
  }
  /** What the patrol has seen lately, from the server. It fades to nothing in half an hour. */
  private drawPatrol(g: CanvasRenderingContext2D) {
    const c = this.view!.snap.coverage, now = this.view!.snap.now;
    if (!c) return;
    const px = c.cellM * this.cam.k;
    for (const cell of c.cells) {
      const fresh = cell.seenAt ? 1 - (now - cell.seenAt) / 1_800_000 : 0;
      if (fresh <= 0) continue;
      const q = this.at(cell.pos);
      if (q.x < -px || q.y < -px || q.x > this.size.w + px || q.y > this.size.h + px) continue;
      g.fillStyle = `rgba(102,78,255,${(0.08 + 0.42 * fresh).toFixed(3)})`;
      g.fillRect(q.x - px / 2, q.y - px / 2, px, px);
    }
  }
  private drawHeard(g: CanvasRenderingContext2D) {
    const px = CELL_M * this.cam.k;
    for (const [key, snr] of this.heard) {
      const [cx, cy] = key.split(",").map(Number) as [number, number];
      const q = project({ x: cx * CELL_M, y: (cy + 1) * CELL_M }, this.cam, this.size);
      if (q.x < -px || q.y < -px || q.x > this.size.w || q.y > this.size.h) continue;
      g.fillStyle = `rgba(45,140,252,${Math.min(0.6, Math.max(0.12, 0.12 + (snr + 5) / 50))})`;
      g.fillRect(q.x + 0.5, q.y + 0.5, px - 1, px - 1);
    }
  }
  /** Space the towers and their names use, so other names stay out of it. */
  private names: Rect[] = [];
  /** On a small screen the whole port leaves no room for names. They appear when you zoom in, and what is selected keeps its own. */
  private get tight() { return (this.size.w < 600 || this.size.h < 520) && this.cam.k <= 0.22; }
  private towerLabels(): Rect[] {
    if (this.cam.k <= 0.22) return [];
    return this.view!.snap.site.sentinels.flatMap((s): Rect[] => { const q = this.at(s.pos), w = (s.name.length - 8) * 3.7; return [[q.x - w, q.y + 11, q.x + w, q.y + (s.online && !s.internet ? 41 : 28)], [q.x - 12, q.y - 12, q.x + 12, q.y + 12]]; });
  }
  /** Where the name of each zone was, so that it moves only when a drone comes over it. */
  private nameAt = new Map<string, number>();
  private zoneLabels(g: CanvasRenderingContext2D) {
    const over = this.view!.snap.drones.flatMap((d): Rect[] => { const s = this.shown.get(d.id); if (!s) return []; const p = project(s, this.cam, this.size), r = DRONE_GLYPH[d.model].px / 2 + 2; return [[p.x - r, p.y - r, p.x + r, p.y + r]]; }).concat(this.view!.snap.incidents.filter(isOpen).map((i): Rect => { const p = this.mark(i), w = Math.max(14, words.alert[i.class].length * 3.8 + 4); return [p.x - w, p.y - 14, p.x + w, p.y + 34]; }), this.view!.snap.site.nests.map((n): Rect => { const p = this.at(n.pos); return [p.x - 10, p.y - 9, p.x + 10, p.y + 9]; }));
    const taken = this.towerLabels(), towers = taken.length, rank = { land: 9, water: 1, restricted: 2, no_fly: 2, building: 3, geofence: 9 };
    g.font = `700 12px ${FONT}`;
    for (const z of [...this.view!.snap.site.zones].sort((a, b) => rank[a.kind] - rank[b.kind])) {
      if (z.kind === "geofence" || z.kind === "land" || !z.name) continue;
      const q = z.polygon.map((p) => this.at(p)), c = centroid(q);
      const name = z.kind === "building" ? z.name : z.name.toUpperCase(), w = g.measureText(name).width + 10;
      const span = Math.max(...q.map((p) => p.x)) - Math.min(...q.map((p) => p.x));
      if (z.kind === "building" && (span < w * 0.75 || (this.view!.layers.photo && this.cam.k < 2.5 && /^(stack|crane|tank)/i.test(z.name)))) continue;
      if (this.tight && (span < w * 1.2 || z.kind === "water")) continue;
      const top = Math.min(...q.map((p) => p.y)), low = Math.max(...q.map((p) => p.y)), high = low - top;
      // In the middle, or higher or lower in the same zone. Beside the edge when the zone is too thin. A little to one side when nothing else is free.
      const inside = (y: number) => Math.max(top + 14, Math.min(low - 14, y)), side = Math.max(26, Math.min(w, (span - w) / 2));
      const at = [0, 26, -26, side, -side].flatMap((dx) => (high > 70 ? [c.y, inside(c.y - 22), inside(c.y + 22), inside(c.y - 48), inside(c.y + 48), top + 14, low - 14] : [c.y, c.y - 20, c.y + 20, top - 12, low + 12, c.y - 32, c.y + 32]).map((y) => ({ x: c.x + dx, y }))), boxOf = (p: XY): Rect => [p.x - w / 2, p.y - 9, p.x + w / 2, p.y + 9];
      // The zone may have fewer places now than when its place was remembered.
      const kept = this.nameAt.get(z.id) ?? 0, was = kept < at.length ? kept : 0, can = (n: number) => clear(boxOf(at[n]!), taken);
      const spot = [was, ...at.keys()].find((n) => can(n) && clear(boxOf(at[n]!), over)) ?? [was, ...at.keys()].find(can);
      if (spot === undefined) continue;
      this.nameAt.set(z.id, spot);
      const p = at[spot]!;
      taken.push(boxOf(p));
      this.text(g, name, p.x, p.y, { size: 12, weight: 700, color: z.kind === "restricted" ? "#ffc772" : z.kind === "no_fly" ? "#ffa3a8" : C.label, halo: "rgba(10,10,12,.92)" });
    }
    this.names = taken.slice(towers);
  }

  private drawTop(now: number) {
    const g = this.top, v = this.view!, s = v.snap, still = this.calm.matches;
    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    g.clearRect(0, 0, this.size.w, this.size.h);
    g.globalAlpha = v.stale ? 0.5 : 1;
    const base = g.globalAlpha, chosen = new Set(v.selected);
    const pos = (id: string): XY | null => {
      const d = this.shown.get(id);
      if (d) return project(d, this.cam, this.size);
      const n = s.site.sentinels.find((x) => x.id === id) ?? s.site.nests.find((x) => x.id === id);
      return n ? this.at(n.pos) : null;
    };

    if (v.layers.links) this.safe(g, () => {
      g.lineWidth = 1;
      const done = new Set<string>();
      for (const a of s.site.sentinels) for (const id of a.neighbours) {
        const b = s.site.sentinels.find((x) => x.id === id), key = [a.id, id].sort().join();
        if (!b || done.has(key)) continue;
        done.add(key);
        const p = this.at(a.pos), q = this.at(b.pos), ok = a.online && b.online;
        g.strokeStyle = ok ? "rgba(157,141,255,.34)" : "rgba(160,174,192,.16)";
        g.setLineDash(ok ? [] : [3, 5]);
        g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(q.x, q.y); g.stroke();
      }
      g.setLineDash([2, 4]);
      for (const d of s.drones) if (chosen.has(d.id) && d.link.via) {
        const p = pos(d.id), q = pos(d.link.via);
        if (p && q) { g.strokeStyle = C.violetLight; g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(q.x, q.y); g.stroke(); }
      }
      g.setLineDash([]);
    });
    if (v.layers.routes || v.onlyRoute) this.safe(g, () => { for (const r of s.routes) {
      const hot = v.onlyRoute === r.id || r.drones.some((d) => chosen.has(d));
      if (v.onlyRoute && !hot) continue;
      if (v.draft && !v.onlyRoute) continue;
      this.trace(g, r.points.map((p) => p.pos), r.loop);
      g.strokeStyle = hot ? C.road : "rgba(25,200,135,.24)";
      g.lineWidth = hot ? 2.5 : 1.3;
      g.stroke();
      // Where no live picture arrives, dashes on top.
      const dark = s.site.noPicture?.filter((x) => x.routeId === r.id);
      if (!dark?.length) continue;
      g.strokeStyle = hot ? C.amber : "rgba(255,181,71,.6)"; g.lineWidth = hot ? 3 : 2; g.setLineDash([7, 6]);
      for (const x of dark) { this.trace(g, x.line, false); g.stroke(); }
      g.setLineDash([]);
    } });
    if (v.layers.vessels) for (const b of s.vessels) this.safe(g, () => this.vessel(g, b, this.isFocus("vessel", b.id), v.layers.labels));
    this.safe(g, () => { for (const n of s.site.nests) {
      const q = this.at(n.pos), r = { S: 6, M: 7.5, L: 9 }[n.size];
      g.fillStyle = "#151419"; g.strokeStyle = this.isFocus("nest", n.id) ? C.violetLight : n.online ? "#8b93a3" : C.red; g.lineWidth = 1.3;
      g.beginPath(); g.roundRect(q.x - r, q.y - r, 2 * r, 2 * r, 2); g.fill(); g.stroke();
      /* Its shell, in two halves: beside it when it is open. */
      const wings = n.shells?.includes("stuck") ? C.amber : n.shells?.some((x) => x && x !== "closed") ? C.violetLight : null;
      if (wings) { g.strokeStyle = wings; g.lineWidth = 2; for (const side of [-1, 1]) { g.beginPath(); g.arc(q.x + side * (r - 1), q.y, r - 1, side > 0 ? -1 : Math.PI - 1, side > 0 ? 1 : Math.PI + 1); g.stroke(); } }
      if (this.cam.k > 1.4 && v.layers.labels) this.text(g, n.name, q.x, q.y + r + 10, { size: 12, color: C.label });
    } });

    this.names = [];
    if (v.layers.labels) this.safe(g, () => this.zoneLabels(g));
    this.safe(g, () => this.rehearsed(g, v));
    for (const x of s.site.sentinels) this.safe(g, () => this.sentinel(g, x.id, x.online, this.at(x.pos)));
    this.safe(g, () => this.drawLegs(g, now, pos, v, base));
    if (this.plays.length) this.safe(g, () => this.drawBursts(g, now, pos, base));
    if (s.people?.length) this.safe(g, () => { for (const x of s.people!) this.person(g, this.at(x.pos)); });

    const sorted = [...s.drones].sort((a, b) => Number(chosen.has(a.id)) - Number(chosen.has(b.id)));
    for (const d of sorted) this.safe(g, () => this.drone(g, d, chosen.has(d.id), v, base));
    g.globalAlpha = base;
    for (const x of s.site.sentinels) this.safe(g, () => this.sentinelName(g, x.id, x.online, x.internet, this.at(x.pos), x.name, v));
    for (const i of s.incidents) if (isOpen(i) || this.isFocus("incident", i.id)) this.safe(g, () => this.incident(g, i, now, still));
    if (v.layers.labels) this.safe(g, () => this.droneLabels(g, sorted, chosen));
    if (v.draft) this.safe(g, () => this.draft(g, v.draft!, v.draftLoop));
    if (v.step) this.safe(g, () => this.steps(g, v));
    if (v.pin) this.safe(g, () => this.pin(g, v));
    if (this.lasso) {
      const { a, b } = this.lasso;
      g.fillStyle = "rgba(102,78,255,.16)"; g.strokeStyle = C.violetLight; g.lineWidth = 1;
      g.fillRect(a.x, a.y, b.x - a.x, b.y - a.y); g.strokeRect(a.x, a.y, b.x - a.x, b.y - a.y);
    }
  }
  private wakes = new Map<string, { pos: LatLon; at: number }>();
  private vessel(g: CanvasRenderingContext2D, b: Vessel, hot: boolean, label: boolean) {
    const { pos, heading, lengthM: len, name } = b, q = this.at(pos), L = Math.max(13, len * this.cam.k), W = (L * beam(len)) / len;
    if (q.x < -L || q.y < -L || q.x > this.size.w + L || q.y > this.size.h + L) return;
    g.save();
    g.translate(q.x, q.y);
    g.rotate((heading * Math.PI) / 180);
    // The water behind a ship that moves.
    const was = this.wakes.get(b.id), now = performance.now(), moved = was && (was.pos[0] !== pos[0] || was.pos[1] !== pos[1]);
    if (!was || moved) this.wakes.set(b.id, { pos, at: moved ? now : -Infinity });
    if (now - (this.wakes.get(b.id)?.at ?? -Infinity) < 4000) { const f = g.createLinearGradient(0, 0, 0, L * 1.9); f.addColorStop(0, "rgba(214,228,236,.3)"); f.addColorStop(1, "rgba(214,228,236,0)"); g.fillStyle = f; g.beginPath(); g.moveTo(-W * 0.3, 0); g.lineTo(W * 0.3, 0); g.lineTo(W * 1.1, L * 1.9); g.lineTo(-W * 1.1, L * 1.9); g.fill(); }
    const c = shipPicture(b, L / len, this.dpr), h = L * (1 + 2 * AIR), w0 = (h * c.width) / c.height;
    g.imageSmoothingQuality = "high";
    g.drawImage(c, -w0 / 2, -h / 2, w0, h);
    if (hot) { g.beginPath(); outline(L + 5, W + 5).forEach(([x, y], i) => (i ? g.lineTo(x, -y) : g.moveTo(x, -y))); g.closePath(); g.strokeStyle = C.violetLight; g.lineWidth = 2; g.stroke(); }
    g.restore();
    const w = name.length * 3.5 + 3;
    if (label && (hot || (this.cam.k > 0.5 && clear([q.x - w, q.y + 7, q.x + w, q.y + 21], [...this.towerLabels(), ...this.names])))) this.text(g, name, q.x, q.y + 14, { size: 12, color: C.label });
  }
  /** Only in the demo: somebody who is really there. No camera of the port has to have seen them. */
  private person(g: CanvasRenderingContext2D, q: XY) {
    g.fillStyle = C.white; g.strokeStyle = "rgba(8,8,10,.9)"; g.lineWidth = 3;
    g.beginPath(); g.arc(q.x, q.y - 6, 3.4, 0, 7); g.roundRect(q.x - 4.5, q.y - 1.5, 9, 10, 3); g.stroke(); g.fill();
  }
  private sentinel(g: CanvasRenderingContext2D, id: string, online: boolean, q: XY) {
    const hot = this.isFocus("sentinel", id), color = online ? C.white : "#8b93a3";
    g.lineWidth = hot ? 2 : 1.4;
    g.fillStyle = "#0c0b10"; g.strokeStyle = online ? (hot ? C.violet : C.violetLight) : C.red;
    g.beginPath(); g.arc(q.x, q.y, hot ? 12 : 10, 0, 7); g.fill(); g.stroke();
    // Lamp post: pole, arm and the head that looks and talks.
    g.strokeStyle = color; g.lineWidth = 1.7; g.lineCap = "round";
    g.beginPath(); g.moveTo(q.x, q.y + 6); g.lineTo(q.x, q.y - 2.5); g.stroke();
    g.fillStyle = color; g.beginPath(); g.arc(q.x, q.y - 4, 2.5, 0, 7); g.fill();
    if (online) { g.lineWidth = 1.1; g.beginPath(); g.arc(q.x, q.y - 4, 5, -0.7, 0.7); g.moveTo(q.x - 3.8, q.y - 7.2); g.arc(q.x, q.y - 4, 5, Math.PI + 0.7, Math.PI - 0.7, true); g.stroke(); }
    else { g.strokeStyle = C.red; g.beginPath(); g.moveTo(q.x - 6, q.y + 6); g.lineTo(q.x + 6, q.y - 6); g.stroke(); }
    g.lineCap = "butt";
  }
  /** After the drones: a name under one cannot be read. */
  private sentinelName(g: CanvasRenderingContext2D, id: string, online: boolean, internet: boolean, q: XY, name: string, v: View) {
    if (v.layers.labels && (this.cam.k > 0.22 || this.isFocus("sentinel", id))) this.text(g, name.replace("Centinela ", ""), q.x, q.y + 20, { size: 12 });
    if (online && !internet && this.cam.k > 0.22) this.text(g, words.map.noNetwork, q.x, q.y + 33, { size: 12, color: C.amber });
  }

  /** The signature moment. A swallow carries the order along each hop the server reported, and the answer comes back in green. */
  private drawLegs(g: CanvasRenderingContext2D, now: number, pos: (id: string) => XY | null, v: View, base: number) {
    if (this.legs.length) this.legs = this.legs.filter((l) => now < l.start + l.dur + LINGER_MS);
    for (const l of this.legs) {
      const chatter = l.kind === "status" || l.kind === "beacon";
      if (now < l.start || (chatter && !v.layers.radio)) continue;
      const b = pos(l.to), a = pos(l.from);
      const t = this.calm.matches ? 1 : Math.min(1, (now - l.start) / l.dur), fade = Math.max(0, 1 - Math.max(0, now - l.start - l.dur) / LINGER_MS);
      if (!b) continue;
      const strong = l.kind === "order", color = l.kind === "reply" ? C.green : l.kind === "alert" ? C.amber : strong ? C.violetLight : "#718096";
      if (!a) {
        // It came in over the internet: the tower lights up, no line is drawn from a place that is not on the map.
        if (strong && l.ok) { g.globalAlpha = base * fade; g.strokeStyle = color; g.lineWidth = 2; g.beginPath(); g.arc(b.x, b.y, 12 + 12 * t, 0, 7); g.stroke(); }
        continue;
      }
      const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy);
      if (len < 2) continue;
      // Orders fly out on one side and answers come back on the other, so both can be read.
      const bow = Math.min(46, len * 0.14), c = { x: (a.x + b.x) / 2 + (dy / len) * bow, y: (a.y + b.y) / 2 - (dx / len) * bow };
      const reach = l.ok ? 1 : 0.62, e = (t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2) * reach;
      const at = (u: number): XY => ({ x: (1 - u) ** 2 * a.x + 2 * (1 - u) * u * c.x + u * u * b.x, y: (1 - u) ** 2 * a.y + 2 * (1 - u) * u * c.y + u * u * b.y });
      const mid = { x: a.x + (c.x - a.x) * e, y: a.y + (c.y - a.y) * e }, head = at(e);
      g.globalAlpha = base * fade * (chatter ? 0.45 : 1);
      if (strong && l.ok) {
        const grad = g.createLinearGradient(a.x, a.y, b.x, b.y);
        C.sky.forEach((s, i) => grad.addColorStop(i / (C.sky.length - 1), s));
        g.strokeStyle = grad;
      } else g.strokeStyle = l.ok ? color : C.red;
      g.lineWidth = chatter ? 1 : strong ? 2.6 : 1.8;
      g.setLineDash(l.ok ? [] : [4, 5]);
      g.lineCap = "round";
      g.beginPath(); g.moveTo(a.x, a.y); g.quadraticCurveTo(mid.x, mid.y, head.x, head.y); g.stroke();
      g.setLineDash([]);
      if (!l.ok && t === 1) { g.beginPath(); g.moveTo(head.x - 4, head.y - 4); g.lineTo(head.x + 4, head.y + 4); g.moveTo(head.x + 4, head.y - 4); g.lineTo(head.x - 4, head.y + 4); g.stroke(); }
      if (t < 1 && !chatter) {
        if (strong) {
          const q = at(Math.min(1, e + 0.02)), r = at(Math.max(0, e - 0.02)), ang = Math.atan2(q.y - r.y, q.x - r.x);
          this.swallow(g, head, ang, now);
        } else { g.fillStyle = color; g.beginPath(); g.arc(head.x, head.y, 3.4, 0, 7); g.fill(); }
      }
      if (t === 1 && l.ok && !chatter) {
        const u = Math.min(1, (now - l.start - l.dur) / 700);
        if (u < 1 && !this.calm.matches) { g.globalAlpha = base * (1 - u); g.strokeStyle = strong ? C.white : color; g.lineWidth = 1.6; g.beginPath(); g.arc(b.x, b.y, 10 + 16 * u, 0, 7); g.stroke(); }
      }
      g.lineCap = "butt";
    }
    g.globalAlpha = base;
  }

  private swallow(g: CanvasRenderingContext2D, p: XY, angle: number, now: number) {
    g.save();
    g.translate(p.x, p.y); g.rotate(angle);
    if (Math.abs(angle) > Math.PI / 2) g.scale(1, -1);
    g.scale(27, 27 * (1 + 0.22 * Math.sin(now / 55)));
    g.lineWidth = 0.13; g.strokeStyle = "#0c0b10"; g.stroke(swallow);
    g.fillStyle = C.white; g.fill(swallow);
    g.restore();
  }
  /** Slow motion. The ring is the transmission going out; it reaches everybody in range. The line is who it is for. A cross: that one was deaf or heard two at once. */
  private drawBursts(g: CanvasRenderingContext2D, now: number, pos: (id: string) => XY | null, base: number) {
    const LINGER = 900;
    this.plays = this.plays.filter((p) => p.bursts.some((b) => now - p.at < (b.end - p.from) * p.scale + LINGER));
    for (const p of this.plays) for (const b of p.bursts) {
      const t0 = p.at + (b.start - p.from) * p.scale, t1 = p.at + (b.end - p.from) * p.scale, a = pos(b.from);
      if (now < t0 || now > t1 + LINGER || !a) continue;
      const u = this.calm.matches ? 1 : Math.min(1, (now - t0) / (t1 - t0)), fade = 1 - Math.max(0, now - t1) / LINGER, main = b.what === "order" || b.what === "reply" || b.what === "alert";
      const color = b.what === "order" ? C.violetLight : b.what === "reply" ? C.green : b.what === "alert" ? C.amber : b.what === "ack" ? C.blue : C.grey;
      const ears = [...b.heard, ...b.lost].map(pos).filter((q) => q !== null), far = Math.max(30, ...ears.map((q) => Math.hypot(q.x - a.x, q.y - a.y)));
      g.globalAlpha = base * fade * (main ? 0.9 : 0.4); g.strokeStyle = color; g.lineWidth = main ? 2 : 1.2;
      g.beginPath(); g.arc(a.x, a.y, 10 + (far - 10) * u, 0, 7); g.stroke();
      if (main) { g.globalAlpha *= 0.09; g.fillStyle = color; g.fill(); }
      const d = b.to ? pos(b.to) : null;
      if (d) {
        g.globalAlpha = base * fade; g.lineWidth = main ? 3 : 1.8; g.lineCap = "round";
        const x = a.x + (d.x - a.x) * u, y = a.y + (d.y - a.y) * u;
        g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(x, y); g.stroke(); g.lineCap = "butt";
        if (b.what === "order" && u < 1) this.swallow(g, { x, y }, Math.atan2(d.y - a.y, d.x - a.x), now);
        else { g.fillStyle = C.white; g.beginPath(); g.arc(x, y, main ? 4 : 2.5, 0, 7); g.fill(); }
      }
      if (u < 1) continue;
      g.globalAlpha = base * fade * (main ? 0.9 : 0.55); g.fillStyle = color;
      for (const id of b.heard) { const q = pos(id); if (q) { g.beginPath(); g.arc(q.x, q.y, id === b.to ? 6 : 3, 0, 7); g.fill(); } }
      g.strokeStyle = C.red; g.lineWidth = 1.8;
      for (const id of b.lost) { const q = pos(id); if (q) { g.beginPath(); g.moveTo(q.x - 5, q.y - 5); g.lineTo(q.x + 5, q.y + 5); g.moveTo(q.x + 5, q.y - 5); g.lineTo(q.x - 5, q.y + 5); g.stroke(); } }
    }
    g.globalAlpha = base;
  }

  private drone(g: CanvasRenderingContext2D, d: Drone, hot: boolean, v: View, base: number) {
    const s = this.shown.get(d.id);
    if (!s) return;
    const q = project(s, this.cam, this.size), glyph = DRONE_GLYPH[d.model], inNest = d.mode === "nest";
    if (q.x < -40 || q.y < -40 || q.x > this.size.w + 40 || q.y > this.size.h + 40) return;
    const px = glyph.px * (inNest && !hot ? 0.62 : 1) * Math.min(1.25, Math.max(0.8, 0.75 + this.cam.k * 0.3)), k = px / 48;
    const old = v.snap.now - d.link.lastHeard > 10_000 && !inNest;
    const color = d.mode === "lost" || d.mode === "fault" ? C.red : d.mode === "return" || d.mode === "landing" ? C.amber : inNest ? "#8b93a3" : C.white;
    g.globalAlpha = base * (old && !hot ? 0.6 : 1);
    if (hot) {
      if (d.target && !inNest) { const t = this.at(d.target); g.strokeStyle = "rgba(157,141,255,.8)"; g.lineWidth = 1.4; g.setLineDash([5, 5]); g.beginPath(); g.moveTo(q.x, q.y); g.lineTo(t.x, t.y); g.stroke(); g.setLineDash([]); g.beginPath(); g.arc(t.x, t.y, 4, 0, 7); g.stroke(); }
      g.fillStyle = "rgba(102,78,255,.32)"; g.strokeStyle = C.violetLight; g.lineWidth = 1.6;
      g.beginPath(); g.arc(q.x, q.y, px * 0.72, 0, 7); g.fill(); g.stroke();
    }
    g.save();
    g.translate(q.x, q.y);
    g.rotate((s.h * Math.PI) / 180);
    g.scale(k, k);
    g.lineJoin = g.lineCap = "round";
    g.strokeStyle = "rgba(8,8,10,.9)"; g.lineWidth = 6.5 / Math.max(k, 0.4) / 1.6; g.stroke(P[d.model]);
    g.strokeStyle = color; g.lineWidth = 1.5 / k; g.stroke(P[d.model]);
    if (!inNest) { g.fillStyle = color; g.fill(nose); }
    g.restore();
    if (d.notSeeing) this.warn(g, q.x + px * 0.5, q.y - px * 0.5);
  }
  /** Its cameras do not see: nobody is watching from there. */
  private warn(g: CanvasRenderingContext2D, x: number, y: number) {
    g.fillStyle = C.amber; g.strokeStyle = "rgba(8,8,10,.9)"; g.lineWidth = 2;
    g.beginPath(); g.moveTo(x, y - 9); g.lineTo(x + 9, y + 7); g.lineTo(x - 9, y + 7); g.closePath(); g.stroke(); g.fill();
    g.fillStyle = "#1a1003"; g.fillRect(x - 1, y - 3, 2, 5); g.fillRect(x - 1, y + 3.5, 2, 2);
  }
  private droneLabels(g: CanvasRenderingContext2D, drones: Drone[], chosen: Set<string>) {
    const taken = this.towerLabels().concat(this.view!.snap.incidents.filter(isOpen).map((i): Rect => { const p = this.mark(i), w = Math.max(14, words.alert[i.class].length * 3.6 + 3); return [p.x - w, p.y - 14, p.x + w, p.y + 32]; }));
    const wanted = drones.filter((d) => chosen.has(d.id) || this.hovered?.id === d.id || (d.mode !== "nest" && this.cam.k > 0.3));
    wanted.sort((a, b) => Number(chosen.has(b.id)) - Number(chosen.has(a.id)) || a.shortId - b.shortId);
    for (const d of wanted) {
      const s = this.shown.get(d.id);
      if (!s) continue;
      const q = project(s, this.cam, this.size), r = DRONE_GLYPH[d.model].px * 0.62 + 9, w = d.name.length * 6.8 + 6;
      const at = ([[q.x, q.y - r], [q.x, q.y + r], [q.x + r + w / 2 - 6, q.y], [q.x - r - w / 2 + 6, q.y]]) as [number, number][];
      const free = (others: Rect[]) => at.find(([x, y]) => clear([x - w / 2, y - 7, x + w / 2, y + 7], others));
      // The name of a drone matters more than the name of a place, and the one that is selected always has its name.
      const spot = free([...taken, ...this.names]) ?? free(taken) ?? (chosen.has(d.id) ? at[0] : undefined);
      if (!spot) continue;
      const [x, y] = spot;
      taken.push([x - w / 2, y - 7, x + w / 2, y + 7]);
      this.text(g, d.name, x, y, { size: 12, color: d.mode === "lost" || d.mode === "fault" ? "#ff8a90" : C.white });
    }
  }
  /** Where the mark of an incident goes. When only the direction is known it sits on the line, a fixed way from who saw it: it is a label, not a place. */
  private mark(i: Incident): XY {
    const q = this.at(i.pos);
    if (!i.directionOnly) return q;
    const a = ((i.bearing ?? 0) * Math.PI) / 180, r = i.bearing === undefined ? 34 : 74;
    return { x: q.x + Math.sin(a) * r, y: q.y - Math.cos(a) * r };
  }
  /** What is not known about the place: a ring as wide as the error, a fading line, or a ring around who noticed it. */
  private doubt(g: CanvasRenderingContext2D, i: Incident, color: string) {
    const o = this.at(i.pos), r = (i.errorM ?? 0) * this.cam.k;
    g.strokeStyle = color; g.lineWidth = 1.5;
    if (i.directionOnly && i.bearing !== undefined) {
      const a = (i.bearing * Math.PI) / 180, L = Math.max(160, 700 * this.cam.k), end = { x: o.x + Math.sin(a) * L, y: o.y - Math.cos(a) * L };
      const fade = g.createLinearGradient(o.x, o.y, end.x, end.y);
      fade.addColorStop(0, color); fade.addColorStop(1, "rgba(0,0,0,0)");
      g.strokeStyle = fade; g.lineWidth = 2.5; g.setLineDash([9, 6]);
      g.beginPath(); g.moveTo(o.x, o.y); g.lineTo(end.x, end.y); g.stroke();
    } else if (i.directionOnly || r > 12) {
      g.setLineDash([4, 5]);
      g.beginPath(); g.arc(o.x, o.y, i.directionOnly ? 34 : r, 0, 7); g.stroke();
      if (!i.directionOnly) { const was = g.globalAlpha; g.globalAlpha = was * 0.1; g.fillStyle = color; g.fill(); g.globalAlpha = was; }
    }
    g.setLineDash([]);
  }
  private incident(g: CanvasRenderingContext2D, i: Incident, now: number, still: boolean) {
    const q = this.mark(i), hot = this.isFocus("incident", i.id), color = i.state === "new" ? C.red : i.state === "verifying" ? C.amber : isOpen(i) ? C.red : C.grey;
    if (i.state === "new" && !still) {
      const u = (now % 2200) / 2200, a = g.globalAlpha;
      g.globalAlpha = a * (1 - u) * 0.8; g.strokeStyle = color; g.lineWidth = 1.6; g.beginPath(); g.arc(q.x, q.y, 11 + 20 * u, 0, 7); g.stroke();
      g.globalAlpha = a;
    }
    this.doubt(g, i, color);
    // Filled: this is where it is. Hollow: this only says which way.
    g.save();
    g.translate(q.x, q.y);
    g.rotate(Math.PI / 4);
    g.beginPath(); g.roundRect(-9, -9, 18, 18, 3); g.fillStyle = i.directionOnly ? "#0c0b10" : color; g.fill(); g.strokeStyle = hot ? C.white : i.directionOnly ? color : "#0c0b10"; g.lineWidth = 2; g.stroke();
    g.restore();
    g.fillStyle = i.directionOnly ? color : "#0c0b10"; g.fillRect(q.x - 1.3, q.y - 6, 2.6, 7); g.fillRect(q.x - 1.3, q.y + 3, 2.6, 2.8);
    const w = words.alert[i.class].length * 3.6, below = clear([q.x - w, q.y + 17, q.x + w, q.y + 33], this.towerLabels());
    if (hot || i.state === "new" || (isOpen(i) && i.state === "confirmed")) this.text(g, words.alert[i.class], q.x, q.y + (below ? 25 : -24), { size: 12, weight: 700 });
  }
  private rehearsed(g: CanvasRenderingContext2D, v: View) {
    for (const r of v.rehearsal?.perDrone ?? []) {
      if (!r.path.length) continue;
      this.trace(g, r.path, false);
      g.strokeStyle = r.ok ? C.violetLight : C.red; g.lineWidth = 2; g.setLineDash([7, 5]); g.stroke(); g.setLineDash([]);
    }
  }
  /** The arrow says where "forward" is. The step being considered is drawn before it is sent: violet if it fits, red with the reason if it does not. */
  private steps(g: CanvasRenderingContext2D, v: View) {
    const { drone, show } = v.step!, d = v.snap.drones.find((x) => x.id === drone), s = this.shown.get(drone);
    if (!d || !s) return;
    const q = project(s, this.cam, this.size), r = DRONE_GLYPH[d.model].px * 0.72 + 5;
    const arrow = (deg: number, color: string, dash: number[], len: number, word?: string) => {
      const a = (deg * Math.PI) / 180, [x, y] = [Math.sin(a), -Math.cos(a)], tip = { x: q.x + x * (r + len), y: q.y + y * (r + len) };
      g.strokeStyle = g.fillStyle = color; g.lineWidth = 2.5; g.setLineDash(dash);
      g.beginPath(); g.moveTo(q.x + x * r, q.y + y * r); g.lineTo(tip.x, tip.y); g.stroke(); g.setLineDash([]);
      g.beginPath(); g.moveTo(tip.x + x * 10, tip.y + y * 10); g.lineTo(tip.x - y * 6, tip.y + x * 6); g.lineTo(tip.x + y * 6, tip.y - x * 6); g.closePath(); g.fill();
      if (word) this.text(g, word, tip.x + x * 40, tip.y + y * 20, { size: 12 });
    };
    arrow(d.manual?.heading ?? d.heading, C.white, [], 22, words.steps.ahead);
    if (!show) return;
    const color = show.ok ? C.violetLight : C.red, turns = show.move.startsWith("turn"), level = !turns && show.move !== "up" && show.move !== "down", b = this.at(show.from), end = this.at(show.pos), e = { x: q.x + end.x - b.x, y: q.y + end.y - b.y }; // The drone is drawn ahead of its last report: the step goes from where it is drawn.
    if (turns) arrow(show.heading, color, [4, 4], 30);
    else if (level) {
      g.strokeStyle = color; g.lineWidth = 2; g.setLineDash([6, 5]);
      g.beginPath(); g.moveTo(q.x, q.y); g.lineTo(e.x, e.y); g.stroke(); g.setLineDash([]);
      const px = DRONE_GLYPH[d.model].px, k = px / 48;
      g.beginPath(); g.arc(e.x, e.y, px * 0.62, 0, 7); g.fillStyle = show.ok ? "rgba(102,78,255,.34)" : "rgba(245,83,90,.28)"; g.fill(); g.stroke();
      g.save(); g.translate(e.x, e.y); g.rotate((show.heading * Math.PI) / 180); g.scale(k, k); g.lineWidth = 1.5 / k; g.stroke(P[d.model]); g.restore();
    } else { g.strokeStyle = color; g.lineWidth = 3; g.beginPath(); g.arc(q.x, q.y, r, 0, 7); g.stroke(); }
    const said = show.ok ? (level || turns ? "" : `${Math.round(show.alt)} m`) : (show.reason ?? "");
    // In lines that fit on a phone, below or above: on the side where the arrow is not.
    const lines: string[] = [];
    for (const word of said.split(" ")) { const last = lines.at(-1); if (last !== undefined && `${last} ${word}`.length <= 34) lines[lines.length - 1] = `${last} ${word}`; else lines.push(word); }
    const x = Math.min(this.size.w - 110, Math.max(110, level ? (q.x + e.x) / 2 : q.x)), down = Math.cos(((d.manual?.heading ?? d.heading) * Math.PI) / 180) > -0.3, y = down ? Math.max(q.y, level ? e.y : 0) + r + 14 : Math.min(q.y, level ? e.y : Infinity) - r - 24 - 15 * (lines.length - 1);
    lines.forEach((l, i) => l && this.text(g, l, x, y + i * 15, { size: 12, color: show.ok ? C.white : "#ff9ba0" }));
  }
  private pin(g: CanvasRenderingContext2D, v: View) {
    const q = this.at(v.pin!);
    if (v.orbit) { g.strokeStyle = C.violetLight; g.lineWidth = 1.5; g.setLineDash([4, 4]); g.beginPath(); g.arc(q.x, q.y, v.orbit * this.cam.k, 0, 7); g.stroke(); g.setLineDash([]); }
    g.strokeStyle = "#0c0b10"; g.lineWidth = 5; const cross = () => { g.beginPath(); g.arc(q.x, q.y, 7, 0, 7); g.moveTo(q.x - 13, q.y); g.lineTo(q.x - 4, q.y); g.moveTo(q.x + 4, q.y); g.lineTo(q.x + 13, q.y); g.moveTo(q.x, q.y - 13); g.lineTo(q.x, q.y - 4); g.moveTo(q.x, q.y + 4); g.lineTo(q.x, q.y + 13); g.stroke(); };
    cross(); g.strokeStyle = C.white; g.lineWidth = 2; cross();
  }
  private draft(g: CanvasRenderingContext2D, pts: LatLon[], loop: boolean) {
    if (pts.length > 1) { this.trace(g, pts, loop && pts.length > 2); g.strokeStyle = C.road; g.lineWidth = 2.5; g.stroke(); }
    pts.forEach((p, i) => {
      const q = this.at(p);
      g.beginPath(); g.arc(q.x, q.y, 10, 0, 7); g.fillStyle = C.road; g.fill(); g.strokeStyle = "#0c0b10"; g.lineWidth = 2; g.stroke();
      g.font = `700 11px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#0c0b10"; g.fillText(String(i + 1), q.x, q.y + 0.5);
    });
  }
}
