import type { Incident, LatLon, Snapshot, Zone } from "@oroneta/contract";
import * as THREE from "three";
import { toXY, turn, type XY } from "../lib/geo";
import { thingsOf } from "../map/aerial";
import { openEdges } from "../lib/site";
import { isOpen } from "../lib/state";
import { BODY, containers, crane, droneMesh, fog, forgetPaint, ground, mark, SEA_Y, sea, sky, stack, SUN, tower, vessel, Walls, yard, type Boxes } from "./scenery";

/** Where the camera is. fixed: a forward camera that cannot be turned. */
export interface Pose { pos: LatLon; alt: number; heading: number; fixed: boolean; self: string }
export interface Box { id: string; x: number; y: number; w: number; h: number; hidden: boolean; incident: Incident }
/** An incident outside the picture: turn this many degrees to see it. */
export interface Aside { incident: Incident; turn: number }
export interface Seen { boxes: Box[]; aside: Aside[]; heading: number; pitch: number; fov: number }

const v3 = (p: XY, h: number) => new THREE.Vector3(p.x, h, -p.y);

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

  /** The browser took the graphics card away. This picture is over: whoever shows it opens another one. */
  onLost: (() => void) | null = null;
  constructor() {
    this.gl = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
    this.gl.toneMapping = THREE.LinearToneMapping;
    this.canvas = this.gl.domElement;
    this.canvas.addEventListener("webglcontextlost", this.lost);
    this.scene.fog = fog();
    const sun = new THREE.DirectionalLight(0xfff0da, 2.5);
    sun.position.copy(SUN);
    this.scene.add(new THREE.HemisphereLight(0xc9d9e8, 0x6f675c, 1.75), sun, sky(), this.solid, this.moving);
  }
  private lost = (e: Event) => { e.preventDefault(); cancelAnimationFrame(this.raf); this.canvas.removeEventListener("webglcontextlost", this.lost); this.canvas.remove(); this.host = null; this.gl.dispose(); forgetPaint(); this.onLost?.(); };
  attach(host: HTMLElement, onSeen: ((s: Seen) => void) | null, fps = 30) {
    this.host = host; this.onSeen = onSeen; this.fps = fps; this.frames = 0;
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
  /** Whether this place has a clear view of the incident, without going there. A camera that looks forward also needs it in front. */
  clear(p: Pose, i: Incident): boolean {
    if (!this.snap || i.directionOnly) return false;
    const c = this.snap.site.centre, sea = i.class === "vessel" || i.class === "object_in_water", from = v3(toXY(p.pos, c), Math.max(1.6, p.alt)), to = v3(toXY(i.pos, c), (sea ? SEA_Y : 0) + BODY[i.class][1] / 2);
    if (p.fixed) {
      this.probe.position.copy(from); this.probe.rotation.set((-14 * Math.PI) / 180, (-p.heading * Math.PI) / 180, 0, "YXZ"); this.probe.updateMatrixWorld();
      const q = to.clone().project(this.probe);
      if (q.z >= 1 || Math.abs(q.x) > 0.95 || Math.abs(q.y) > 0.95) return false;
    }
    return !this.hit(from, to);
  }
  private readonly probe = new THREE.PerspectiveCamera(62, 16 / 9, 0.5, 5000);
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

  private free: (() => void)[] = [];
  private tick: ((s: number) => void) | null = null;
  private build(s: Snapshot) {
    this.solid.traverse((o) => { if (o instanceof THREE.Mesh && !(o instanceof THREE.InstancedMesh)) o.geometry.dispose(); else if (o instanceof THREE.InstancedMesh) o.dispose(); });
    this.solid.clear();
    for (const f of this.free) f();
    const c = s.site.centre, flat = openEdges(s.site.zones, c), floor = ground(s.site.id, c), walls = new Walls(floor.m), water = sea(), boxes: Boxes[] = [];
    this.free = [floor.free, () => walls.free()];
    this.tick = water.userData.tick as (s: number) => void;
    this.solid.add(water);
    const quay = new THREE.MeshLambertMaterial({ color: 0x77736a });
    // The basins are already cut out of the land outline, so only land is raised above the sea.
    for (const z of s.site.zones) {
      const pts = flat.get(z.id)!;
      if (z.kind === "land") {
        const g = new THREE.ExtrudeGeometry(new THREE.Shape(pts.map((p) => new THREE.Vector2(p.x, p.y))), { depth: 1 - SEA_Y, bevelEnabled: false }).rotateX(-Math.PI / 2), o = new THREE.Mesh(g, [floor.m, quay]);
        o.position.y = SEA_Y - 1;
        this.solid.add(o);
        continue;
      }
      if (z.kind !== "building" || pts.length < 3) continue;
      const h = z.heightM ?? 8;
      if (/^stack/i.test(z.name) && pts.length === 4) stack(pts, h, boxes, z.id);
      else if (/^crane/i.test(z.name) && pts.length === 4) this.solid.add(crane(pts, h));
      else this.solid.add(walls.building(z.name, pts, h));
    }
    if (boxes.length) this.solid.add(containers(boxes));
    void thingsOf(s.site.id).then((t) => { if (t && this.zones === s.site.zones) this.solid.add(yard(t)); }, () => {});
    for (const x of s.site.sentinels) {
      const p = v3(toXY(x.pos, c), 0), o = tower(x);
      o.position.copy(p);
      o.userData.self = x.id;
      this.solid.add(o);
    }
  }

  /** Slower than wanted for a while: fewer pixels, and after that more again if there is time. */
  private sharp = 1;
  private pace = 0;
  private calm = 0;
  private frames = 0;
  private keepUp(dt: number) {
    const want = 1 / this.fps;
    // The first seconds load pictures: they say nothing about the pace.
    if (++this.frames < this.fps * 4) return;
    this.pace = this.pace * 0.95 + Math.min(dt - want, want * 3) * 0.05;
    if (this.pace > want * 0.45 && this.sharp > 0.55) { this.sharp = Math.max(0.55, this.sharp - 0.15); this.pace = 0; }
    this.calm = this.pace < want * 0.1 ? this.calm + dt : 0;
    if (this.calm > 20 && this.sharp < 1) { this.sharp = Math.min(1, this.sharp + 0.15); this.calm = 0; }
  }

  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    if (!this.host || !this.pose || !this.snap || document.hidden || now - this.last < 1000 / this.fps - 4) return;
    const dt = Math.min(0.5, (now - this.last) / 1000);
    this.last = now;
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    this.keepUp(dt);
    const dpr = Math.min(1.5, devicePixelRatio || 1) * Math.round(this.sharp * 20) / 20;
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
    this.tick?.(now / 1000);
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
      const mid = v3(toXY(i.pos, c), base + bh / 2), q = mid.clone().project(this.cam);
      if (q.z < 1 && Math.abs(q.x) < 1 && Math.abs(q.y) < 1) {
        const px = h / (2 * Math.tan((this.cam.fov * Math.PI) / 360)) / mid.distanceTo(this.at), bx = Math.max(26, bw * px * 1.25), by = Math.max(26, bh * px * 1.25);
        boxes.push({ id: i.id, x: ((q.x + 1) / 2) * w - bx / 2, y: ((1 - q.y) / 2) * h - by / 2, w: bx, h: by, hidden: this.blocked(i.id, mid, now), incident: i });
      } else {
        const d = mid.sub(this.at);
        aside.push({ incident: i, turn: turn(yaw, (Math.atan2(d.x, -d.z) * 180) / Math.PI) });
      }
    }
    return { boxes, aside, heading: ((yaw % 360) + 360) % 360, pitch, fov: this.cam.fov };
  }
  /** Something solid between the two. Towers do not count. */
  private hit(from: THREE.Vector3, to: THREE.Vector3) {
    this.ray.set(from, to.clone().sub(from).normalize());
    this.ray.near = 1; this.ray.far = Math.max(1, from.distanceTo(to) - 4);
    this.ray.camera = this.cam;
    this.solid.updateMatrixWorld();
    return this.ray.intersectObjects(this.solid.children.filter((o) => o instanceof THREE.Mesh && !o.userData.self), false).length > 0;
  }
  private blocked(id: string, to: THREE.Vector3, now: number) {
    const was = this.hidden.get(id);
    if (was && now - was.at < 400) return was.v;
    const v = this.hit(this.at, to);
    this.hidden.set(id, { at: now, v });
    return v;
  }
}
