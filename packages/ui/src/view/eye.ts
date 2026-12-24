import type { AlertClass, Incident, LatLon, Snapshot, Vessel, Zone } from "@oroneta/contract";
import * as THREE from "three";
import { toXY, turn, type XY } from "../lib/geo";
import { openEdges } from "../lib/site";
import { isOpen } from "../lib/state";

/** Where the camera is. fixed: a forward camera that cannot be turned. */
export interface Pose { pos: LatLon; alt: number; heading: number; fixed: boolean; self: string }
export interface Box { id: string; x: number; y: number; w: number; h: number; hidden: boolean; incident: Incident }
/** An incident outside the picture: turn this many degrees to see it. */
export interface Aside { incident: Incident; turn: number }
export interface Seen { boxes: Box[]; aside: Aside[]; heading: number; pitch: number; fov: number }

/** Metres. Used for the figure in the picture and for the box around it. */
export const BODY: Record<AlertClass, [w: number, h: number]> = {
  person: [0.9, 1.8], intrusion: [0.9, 1.8], object_in_water: [1.4, 0.7], vehicle: [4.6, 1.9], vessel: [20, 7],
  fire: [7, 7], smoke: [9, 14], hotspot: [2, 2], tamper: [1.5, 2], interference: [3, 3],
};
const v3 = (p: XY, h: number) => new THREE.Vector3(p.x, h, -p.y);
const SEA_Y = -2.5;
const BOXES = [0x5b4a86, 0x2f5d8c, 0x8a4a3c, 0x3f6e5a, 0x6b6f7a, 0x8a6b35, 0x3a4a6b];

/** Every picture in Mirador comes from this one WebGL context, drawn from the site's own geometry. It moves from panel to panel. */
export class Eye {
  readonly canvas: HTMLCanvasElement;
  private gl: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private cam = new THREE.PerspectiveCamera(70, 1, 0.4, 9000);
  private solid = new THREE.Group();
  private moving = new THREE.Group();
  private vessels = new Map<string, THREE.Object3D>();
  private drones = new Map<string, THREE.Object3D>();
  private marks = new Map<string, THREE.Object3D>();
  private zones: Zone[] | null = null;
  private snap: Snapshot | null = null;
  private host: HTMLElement | null = null;
  private pose: Pose | null = null;
  private at = new THREE.Vector3();
  private course = 0;
  private raf = 0;
  private last = 0;
  private ray = new THREE.Raycaster();
  private hidden = new Map<string, { at: number; v: boolean }>();
  private onSeen: ((s: Seen) => void) | null = null;
  private fps = 30;
  /** Relative to the nose of the drone, or to north on a tower. Degrees. */
  yaw = 0; pitch = -12; fov = 70;

  constructor() {
    this.gl = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
    this.gl.toneMapping = THREE.ACESFilmicToneMapping;
    this.gl.toneMappingExposure = 1.4;
    this.canvas = this.gl.domElement;
    // The haze is the colour of the sky at the horizon, so sea and sky meet without a line.
    this.scene.fog = new THREE.FogExp2(new THREE.Color().setRGB(0.17, 0.13, 0.27).getHex(), 0.00048);
    this.scene.add(new THREE.HemisphereLight(0xa99fd8, 0x3a3848, 2.4), this.solid, this.moving);
    const moon = new THREE.DirectionalLight(0xd9ccff, 1.5);
    moon.position.set(-600, 700, 400);
    this.scene.add(moon, sky());
  }
  attach(host: HTMLElement, onSeen: ((s: Seen) => void) | null, fps = 30) {
    this.host = host; this.onSeen = onSeen; this.fps = fps;
    host.prepend(this.canvas);
    cancelAnimationFrame(this.raf);
    this.raf = requestAnimationFrame(this.frame);
  }
  detach(host: HTMLElement) {
    if (this.host !== host) return;
    cancelAnimationFrame(this.raf);
    this.canvas.remove();
    this.host = null; this.onSeen = null;
  }
  setPose(p: Pose) {
    const to = v3(toXY(p.pos, this.snap!.site.centre), Math.max(1.6, p.alt));
    if (!this.pose || this.pose.self !== p.self || this.at.distanceTo(to) > 200) { this.at.copy(to); this.course = p.heading; }
    this.pose = p;
  }
  lookAt(p: LatLon, height = 1) {
    if (!this.pose || !this.snap) return;
    const d = v3(toXY(p, this.snap.site.centre), height).sub(this.at);
    this.yaw = turn(this.pose.heading, (Math.atan2(d.x, -d.z) * 180) / Math.PI);
    this.pitch = (Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI;
  }
  /** Turn to an incident. When only its direction is known, turn that way and invent no place. */
  aim(i: Incident) {
    if (!i.directionOnly) return this.lookAt(i.pos, 1);
    if (this.pose && i.bearing !== undefined) { this.yaw = turn(this.pose.heading, i.bearing); this.pitch = -6; }
  }
  /** Angle that a class fills from here, to frame it with some air around. */
  frameFor(i: Incident) {
    if (i.directionOnly) { this.fov = 55; return; }
    const away = v3(toXY(i.pos, this.snap!.site.centre), 1).distanceTo(this.at);
    this.fov = Math.min(70, Math.max(8, (Math.atan2(BODY[i.class][1] * 7, away) * 180) / Math.PI));
  }

  update(s: Snapshot) {
    this.snap = s;
    const c = s.site.centre;
    if (this.zones !== s.site.zones) { this.zones = s.site.zones; this.build(s); }
    this.sync(this.vessels, s.vessels, (b) => vessel(b), (o, b) => { o.position.copy(v3(toXY(b.pos, c), SEA_Y)); o.rotation.y = (-b.heading * Math.PI) / 180; });
    this.sync(this.drones, s.drones, () => droneMesh(), (o, d) => { o.position.copy(v3(toXY(d.pos, c), Math.max(0.4, d.alt))); o.rotation.y = (-d.heading * Math.PI) / 180; o.visible = d.id !== this.pose?.self; });
    this.sync(this.marks, s.incidents.filter((i) => isOpen(i) && !i.directionOnly), (i) => mark(i.class), (o, i) => o.position.copy(v3(toXY(i.pos, c), i.class === "vessel" || i.class === "object_in_water" ? SEA_Y : 0)));
  }
  private sync<T extends { id: string }>(map: Map<string, THREE.Object3D>, items: T[], make: (t: T) => THREE.Object3D, put: (o: THREE.Object3D, t: T) => void) {
    const ids = new Set(items.map((i) => i.id));
    for (const [id, o] of map) if (!ids.has(id)) { this.moving.remove(o); map.delete(id); }
    for (const i of items) {
      let o = map.get(i.id);
      if (!o) { o = make(i); map.set(i.id, o); this.moving.add(o); }
      put(o, i);
    }
  }

  private build(s: Snapshot) {
    this.solid.traverse((o) => { if (o instanceof THREE.Mesh) o.geometry.dispose(); });
    this.solid.clear();
    const flat = openEdges(s.site.zones, s.site.centre);
    const lam = (color: number, extra: THREE.MeshLambertMaterialParameters = {}) => new THREE.MeshLambertMaterial({ color, ...extra });
    const shape = (pts: XY[]) => new THREE.Shape(pts.map((p) => new THREE.Vector2(p.x, p.y)));
    const slab = (pts: XY[], y0: number, h: number, m: THREE.Material) => {
      const g = new THREE.ExtrudeGeometry(shape(pts), { depth: h, bevelEnabled: false });
      g.rotateX(-Math.PI / 2);
      const o = new THREE.Mesh(g, m);
      o.position.y = y0;
      this.solid.add(o);
      return o;
    };
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(30_000, 30_000).rotateX(-Math.PI / 2), new THREE.MeshPhongMaterial({ color: 0x3a4468, emissive: 0x0b0d1a, specular: 0x7a6cae, shininess: 40, normalMap: ripples(), normalScale: new THREE.Vector2(0.5, 0.5) }));
    sea.position.y = SEA_Y;
    this.solid.add(sea);
    const ground = lam(0x4a4954), wall = lam(0x5b5a66), roof = lam(0x4b4a57), tank = lam(0x9a98a8), steel = lam(0x8a5a4a), mark = new THREE.LineBasicMaterial({ color: 0x6e6b85 });
    const windows = lam(0x62607a, { emissive: 0xffc87a, emissiveIntensity: 0.55, emissiveMap: panes() });
    const boxes: { m: THREE.Matrix4; c: number }[] = [];
    // The basins are already cut out of the land outline, so only land is raised above the sea.
    for (const z of s.site.zones) {
      const pts = flat.get(z.id)!;
      if (z.kind === "land") { slab(pts, SEA_Y - 1, -SEA_Y + 1, ground); grid(this.solid, pts, mark); continue; }
      if (z.kind !== "building" || pts.length < 3) continue;
      const h = z.heightM ?? 8;
      if (/^stack/i.test(z.name) && pts.length === 4) { stack(pts, h, boxes, z.id); continue; }
      if (/^crane/i.test(z.name) && pts.length === 4) { this.solid.add(crane(pts, h, steel)); continue; }
      const round = pts.length > 8;
      const g = slab(pts, 0, h, round ? tank : wall);
      if (!round) {
        const top = slab(pts, h, 0.35, roof);
        top.scale.set(1, 1, 1);
        if (h >= 10) { g.material = windows; const uv = g.geometry.getAttribute("uv"); for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / 9, uv.getY(i) / 5); }
      }
    }
    if (boxes.length) {
      const m = new THREE.InstancedMesh(new THREE.BoxGeometry(12, 2.5, 2.4), new THREE.MeshLambertMaterial({ map: ribs() }), boxes.length), col = new THREE.Color();
      boxes.forEach((b, i) => { m.setMatrixAt(i, b.m); m.setColorAt(i, col.setHex(BOXES[b.c % BOXES.length]!)); });
      this.solid.add(m);
    }
    for (const x of s.site.sentinels) {
      const p = v3(toXY(x.pos, s.site.centre), 0), pole = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.2, x.heightM, 8), lam(0xb8b4c8));
      pole.position.set(p.x, x.heightM / 2, p.z);
      pole.userData.self = x.id;
      const head = glow(0xcfc4ff, 5);
      head.position.set(p.x, x.heightM, p.z);
      head.userData.self = x.id;
      this.solid.add(pole, head);
    }
  }

  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    if (!this.host || !this.pose || !this.snap || document.hidden || now - this.last < 1000 / this.fps - 4) return;
    const dt = Math.min(0.5, (now - this.last) / 1000);
    this.last = now;
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    const dpr = Math.min(1.75, devicePixelRatio || 1);
    if (this.canvas.clientWidth !== w || this.canvas.width !== Math.floor(w * dpr) || this.canvas.height !== Math.floor(h * dpr)) { this.gl.setPixelRatio(dpr); this.gl.setSize(w, h); }
    const p = this.pose, to = v3(toXY(p.pos, this.snap.site.centre), Math.max(1.6, p.alt)), ease = 1 - Math.exp(-dt * 3);
    this.at.lerp(to, ease);
    this.course += turn(this.course, p.heading) * ease;
    this.pitch = Math.max(-89, Math.min(60, this.pitch));
    const yaw = this.course + (p.fixed ? 0 : this.yaw), pitch = p.fixed ? -14 : this.pitch;
    this.cam.position.copy(this.at);
    this.cam.rotation.set((pitch * Math.PI) / 180, (-yaw * Math.PI) / 180, 0, "YXZ");
    this.cam.fov = p.fixed ? 62 : this.fov;
    this.cam.aspect = w / h;
    this.cam.updateProjectionMatrix();
    this.cam.updateMatrixWorld();
    for (const o of this.solid.children) if (o.userData.self) o.visible = o.userData.self !== p.self;
    for (const o of this.marks.values()) if (o.userData.flicker) o.scale.setScalar(1 + 0.08 * Math.sin(now / 90) + 0.05 * Math.sin(now / 37));
    this.gl.render(this.scene, this.cam);
    this.onSeen?.(this.see(w, h, now, yaw, pitch));
  };
  private see(w: number, h: number, now: number, yaw: number, pitch: number): Seen {
    const boxes: Box[] = [], aside: Aside[] = [], c = this.snap!.site.centre;
    for (const i of this.snap!.incidents) {
      if (!isOpen(i)) continue;
      if (i.directionOnly) {
        // Only who noticed it knows which way it is, and there is nothing to put a box around.
        const way = i.bearing === undefined || !i.sources.some((s) => s.by === this.pose!.self) ? 0 : turn(yaw, i.bearing);
        if (Math.abs(way) > this.cam.fov / 2) aside.push({ incident: i, turn: way });
        continue;
      }
      const [bw, bh] = BODY[i.class], base = i.class === "vessel" || i.class === "object_in_water" ? SEA_Y : 0;
      const mid = v3(toXY(i.pos, c), base + bh / 2), q = mid.clone().project(this.cam), away = mid.distanceTo(this.at);
      if (q.z < 1 && Math.abs(q.x) < 1 && Math.abs(q.y) < 1) {
        const px = h / (2 * Math.tan((this.cam.fov * Math.PI) / 360)) / away, bx = Math.max(26, bw * px * 1.25), by = Math.max(26, bh * px * 1.25);
        boxes.push({ id: i.id, x: ((q.x + 1) / 2) * w - bx / 2, y: ((1 - q.y) / 2) * h - by / 2, w: bx, h: by, hidden: this.blocked(i.id, mid, away, now), incident: i });
      } else {
        const d = mid.sub(this.at);
        aside.push({ incident: i, turn: turn(yaw, (Math.atan2(d.x, -d.z) * 180) / Math.PI) });
      }
    }
    return { boxes, aside, heading: ((yaw % 360) + 360) % 360, pitch, fov: this.cam.fov };
  }
  private blocked(id: string, to: THREE.Vector3, away: number, now: number) {
    const was = this.hidden.get(id);
    if (was && now - was.at < 400) return was.v;
    this.ray.set(this.at, to.clone().sub(this.at).normalize());
    this.ray.near = 1; this.ray.far = Math.max(1, away - 4);
    this.ray.camera = this.cam;
    const v = this.ray.intersectObjects(this.solid.children.filter((o) => o instanceof THREE.Mesh && !o.userData.self), false).length > 0;
    this.hidden.set(id, { at: now, v });
    return v;
  }
}

const canvasTexture = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
};
/** A repeatable pseudo-random sequence, so the picture is the same every time. */
const seeded = (n: number) => () => { n = (n * 16807) % 2147483647; return n / 2147483647; };
const panes = () => canvasTexture(256, 128, (g) => {
  const r = seeded(7);
  g.fillStyle = "#000"; g.fillRect(0, 0, 256, 128);
  for (let x = 0; x < 8; x++) if (r() > 0.62) { g.fillStyle = r() > 0.5 ? "#fff" : "#887"; g.fillRect(x * 32 + 8, 44, 16, 26); }
});
const ribs = () => canvasTexture(128, 32, (g) => { g.fillStyle = "#fff"; g.fillRect(0, 0, 128, 32); g.fillStyle = "#c4c4cc"; for (let x = 0; x < 128; x += 8) g.fillRect(x, 2, 3, 28); g.fillStyle = "#777"; g.fillRect(0, 0, 128, 2); g.fillRect(0, 0, 2, 32); });
function ripples() {
  const t = canvasTexture(256, 256, (g) => {
    const img = g.createImageData(256, 256);
    for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) {
      const u = (x / 256) * 6.283, v = (y / 256) * 6.283, a = Math.cos(u * 5 + 2 * Math.sin(v * 3)) + Math.cos(u * 11 - v * 4), b = Math.cos(v * 7 + 2 * Math.sin(u * 2)) + Math.cos(v * 13 + u * 3);
      img.data.set([128 + a * 22, 128 + b * 22, 240, 255], (y * 256 + x) * 4);
    }
    g.putImageData(img, 0, 0);
  });
  t.colorSpace = THREE.NoColorSpace;
  t.repeat.set(900, 900);
  return t;
}
let halo: THREE.Texture | null = null;
function glow(color: number, size: number) {
  halo ??= canvasTexture(64, 64, (g) => { const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.2, "rgba(255,255,255,.55)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, 64, 64); });
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo, color, blending: THREE.AdditiveBlending, depthWrite: false }));
  s.scale.setScalar(size);
  return s;
}
function sky() {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: "varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position,1.0); gl_Position = p.xyww; }",
    fragmentShader: `varying vec3 d;
      float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
      void main(){ vec3 n = normalize(d); float h = max(n.y, 0.0);
        vec3 c = mix(vec3(.17,.13,.27), vec3(.045,.045,.10), smoothstep(0.0,.35,h)); c = mix(c, vec3(.014,.014,.035), smoothstep(.3,.9,h));
        float west = max(0.0, dot(normalize(vec3(n.x,0.0,n.z)+1e-5), vec3(-1.0,0.0,0.0))); c += vec3(.30,.13,.24) * pow(west,3.0) * exp(-h*7.0);
        vec2 g = vec2(atan(n.z,n.x)*150.0, n.y*150.0); vec2 i = floor(g); float s = step(.9972, hash(i)) * smoothstep(.5,.0,length(fract(g)-.5)) * smoothstep(.08,.4,h); c += s*.7;
        gl_FragColor = vec4(c,1.0); #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`.replace("vec4(c,1.0); #include", "vec4(c,1.0);\n#include"),
  });
  const o = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), m);
  o.frustumCulled = false;
  o.renderOrder = -1;
  return o;
}
/** The same 100 m ground marks as on the map, so both views can be read together. */
function grid(into: THREE.Group, pts: XY[], m: THREE.Material) {
  const at: number[] = [];
  const cut = (vertical: boolean, k: number) => {
    const hits: number[] = [];
    pts.forEach((a, i) => {
      const b = pts[(i + 1) % pts.length]!, [a1, a2, b1, b2] = vertical ? [a.x, a.y, b.x, b.y] : [a.y, a.x, b.y, b.x];
      if (a1 > k !== b1 > k) hits.push(a2 + ((b2 - a2) * (k - a1)) / (b1 - a1));
    });
    hits.sort((x, y) => x - y);
    for (let i = 0; i + 1 < hits.length; i += 2) { const [s, e] = [Math.max(-2000, hits[i]!), Math.min(2000, hits[i + 1]!)]; if (e > s) at.push(...(vertical ? [k, 0.06, -s, k, 0.06, -e] : [s, 0.06, -k, e, 0.06, -k])); }
  };
  for (let k = -2000; k <= 2000; k += 100) { cut(true, k); cut(false, k); }
  into.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(at, 3)), m));
}
/** The polygon's own axes, for things that are really a box. */
function axes(pts: XY[]) {
  const [a, b, , d] = pts as [XY, XY, XY, XY];
  const w = Math.hypot(b.x - a.x, b.y - a.y), h = Math.hypot(d.x - a.x, d.y - a.y);
  return { w, h, ux: { x: (b.x - a.x) / w, y: (b.y - a.y) / w }, uy: { x: (d.x - a.x) / h, y: (d.y - a.y) / h }, a };
}
function stack(pts: XY[], height: number, out: { m: THREE.Matrix4; c: number }[], id: string) {
  const { w, h, ux, uy, a } = axes(pts), nx = Math.max(1, Math.floor(w / 12.4)), ny = Math.max(1, Math.floor(h / 2.6)), nz = Math.max(1, Math.round(height / 2.6));
  const rot = new THREE.Matrix4().makeRotationY(Math.atan2(ux.y, ux.x)), r = seeded([...id].reduce((s, c) => s * 31 + c.charCodeAt(0), 7) % 99991 + 1);
  for (let z = 0; z < nz; z++) for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const colour = Math.floor(r() * 97);
    if (z < nz - 1 && i > 0 && i < nx - 1 && j > 0 && j < ny - 1) continue;
    const u = ((i + 0.5) * w) / nx, v = ((j + 0.5) * h) / ny;
    out.push({ m: new THREE.Matrix4().makeTranslation(a.x + ux.x * u + uy.x * v, 1.3 + z * 2.6, -(a.y + ux.y * u + uy.y * v)).multiply(rot), c: colour });
  }
}
function crane(pts: XY[], height: number, m: THREE.Material) {
  const { w, h, ux, uy, a } = axes(pts), g = new THREE.Group();
  const bar = (x: number, y: number, z: number, sx: number, sy: number, sz: number) => { const o = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), m); o.position.set(x, y, z); g.add(o); };
  const deck = height * 0.6;
  for (const x of [-w / 2 + 1, w / 2 - 1]) for (const z of [-h / 4, h / 4]) bar(x, deck / 2, z, 1.6, deck, 1.6);
  for (const z of [-h / 4, h / 4]) bar(0, deck * 0.55, z, w, 1.4, 1.4);
  for (const x of [-4, 4]) bar(x, deck, 0, 1.6, 2.2, h * 2);
  bar(0, deck + 3, -h * 0.25, 9, 5, 9);
  for (const x of [-4, 4]) bar(x, deck + (height - deck) / 2, h / 4, 1.3, height - deck, 1.3);
  const lamp = glow(0xff5a4a, 5); lamp.position.set(0, height + 1, h / 4); g.add(lamp);
  g.position.set(a.x + (ux.x * w + uy.x * h) / 2, 0, -(a.y + (ux.y * w + uy.y * h) / 2));
  g.rotation.y = Math.atan2(ux.y, ux.x);
  return g;
}
function vessel(b: Vessel) {
  const g = new THREE.Group(), L = b.lengthM, W = Math.max(3, L * 0.15), H = Math.max(1.6, L * 0.055);
  const hull = new THREE.Shape([[0, L / 2], [W / 2, L / 3], [W / 2, -L / 2], [-W / 2, -L / 2], [-W / 2, L / 3]].map(([x, y]) => new THREE.Vector2(x, y)));
  const geo = new THREE.ExtrudeGeometry(hull, { depth: H, bevelEnabled: false }).rotateX(-Math.PI / 2), big = L > 120;
  g.add(new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: big ? 0x3d3a55 : 0x6b7690 })));
  const box = (x: number, y: number, z: number, sx: number, sy: number, sz: number, color: number, emissive = 0) => { const o = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), new THREE.MeshLambertMaterial({ color, emissive })); o.position.set(x, y, z); g.add(o); };
  box(0, H + L * 0.035, L * (big ? 0.36 : 0.05), W * 0.8, L * 0.07, L * 0.12, 0xc9c5d8, 0x2a2210);
  if (L > 190) { const r = seeded(Math.round(L)); for (let i = 0; i < 9; i++) for (let j = 0; j < 4; j++) { const n = 1 + Math.floor(r() * 4), tall = n * 2.6; box((j - 1.5) * W * 0.23, H + tall / 2, -L * 0.4 + i * L * 0.075, W * 0.21, tall, L * 0.068, BOXES[Math.floor(r() * BOXES.length)]!); } }
  for (const [x, c] of [[W / 2, 0x4bff9a], [-W / 2, 0xff5a5a]] as const) { const s = glow(c, Math.max(2, L * 0.03)); s.position.set(x, H + 1.5, -L * 0.3); g.add(s); }
  return g;
}
function droneMesh() {
  const g = new THREE.Group(), m = new THREE.MeshLambertMaterial({ color: 0xe8e6f2 });
  g.add(new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.16, 0.5), m));
  for (const a of [0.8, -0.8]) { const o = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.05, 0.06), m); o.rotation.y = a; g.add(o); }
  const s = glow(0xffffff, 1.8); g.add(s);
  return g;
}
function mark(c: AlertClass) {
  const g = new THREE.Group(), [w, h] = BODY[c];
  const put = (geo: THREE.BufferGeometry, color: number, y: number, emissive = 0) => { const o = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color, emissive })); o.position.y = y; g.add(o); };
  if (c === "person" || c === "intrusion" || c === "tamper") { put(new THREE.CapsuleGeometry(0.24, 0.55, 4, 10), 0xd8cfc4, 1.15, 0x2a2622); put(new THREE.CylinderGeometry(0.17, 0.13, 0.85, 8), 0x3b4a6b, 0.43, 0x11131c); put(new THREE.SphereGeometry(0.15, 12, 10), 0xc9a68c, 1.68, 0x2a2018); }
  else if (c === "fire" || c === "smoke" || c === "hotspot") {
    const r = seeded(11);
    for (let i = 0; i < 9; i++) { const s = glow(i % 3 ? 0xff7a1e : 0xffd36a, w * (0.4 + r() * 0.5)); s.position.set((r() - 0.5) * w * 0.6, r() * h * 0.6, (r() - 0.5) * w * 0.4); g.add(s); }
    if (c !== "hotspot") for (let i = 0; i < 12; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: (glow(0, 1).material as THREE.SpriteMaterial).map, color: 0x4a4550, transparent: true, opacity: 0.35, depthWrite: false })); s.scale.setScalar(5 + i * 1.6); s.position.set(i * 1.3, 5 + i * 3, i * 0.5); g.add(s); }
    g.add(new THREE.PointLight(0xff8a3a, 900, 90));
    g.children.at(-1)!.position.y = 4;
    g.userData.flicker = true;
  } else if (c === "vehicle") { put(new THREE.BoxGeometry(4.4, 1, 1.9), 0x9aa0b4, 0.8, 0x15151a); put(new THREE.BoxGeometry(2.2, 0.7, 1.7), 0x3a3d4a, 1.6); }
  else if (c === "vessel") g.add(vessel({ id: "", name: "", pos: [0, 0], heading: 0, lengthM: 20 }));
  else if (c === "object_in_water") { put(new THREE.SphereGeometry(0.17, 12, 10), 0xc9a68c, 0.25, 0x2a2018); put(new THREE.TorusGeometry(0.4, 0.13, 8, 18).rotateX(Math.PI / 2), 0xff7a3c, 0.05, 0x401a08); }
  return g;
}
