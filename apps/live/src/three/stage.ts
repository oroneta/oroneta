/** A small studio for the models of hardware/. One WebGL context for each viewer, and only while it is on screen. */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const cache = new Map<string, Promise<THREE.Group>>();
/** Dark and light drones stand under the same lamps. The light shells are toned down, or they burn out and lose their lines. */
const calm = (g: THREE.Group) => {
  const done = new Set<THREE.Material>();
  g.traverse((o) => {
    if (!(o instanceof THREE.Mesh) || !(o.material instanceof THREE.MeshStandardMaterial) || done.has(o.material)) return;
    done.add(o.material);
    const c = o.material.color;
    if (/_shell/.test(o.name) && 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b > 0.4) { c.multiplyScalar(0.42); o.material.envMapIntensity = 0.8; }
  });
  return g;
};
const load = (url: string) => {
  let p = cache.get(url);
  if (!p) { p = new GLTFLoader().loadAsync(url).then((g) => calm(g.scene)); p.catch(() => cache.delete(url)); cache.set(url, p); }
  return p;
};
export interface Label { id: string; x: number; y: number }

export class Stage {
  private gl = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  private scene = new THREE.Scene();
  private cam = new THREE.PerspectiveCamera(32, 1, 0.005, 200);
  private hold = new THREE.Group();
  private floor: THREE.GridHelper | null = null;
  private look: OrbitControls;
  private tops: { id: string; at: THREE.Vector3 }[] = [];
  private raf = 0; private turn = 0; private touched = false; private seen = true; private last = 0;
  private readonly calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  private readonly size: ResizeObserver; private readonly view: IntersectionObserver;
  onLabels: (l: Label[]) => void = () => {};
  /** The browser took the graphics card away. This stage is over: whoever shows it builds another one. */
  onLost: () => void = () => {};
  private lost = (e: Event) => { e.preventDefault(); this.onLost(); };

  constructor(private readonly host: HTMLElement) {
    this.gl.toneMapping = THREE.ACESFilmicToneMapping;
    this.gl.toneMappingExposure = 1.25;
    this.gl.setPixelRatio(Math.min(2, devicePixelRatio || 1));
    this.gl.domElement.addEventListener("webglcontextlost", this.lost);
    host.prepend(this.gl.domElement);
    const room = new THREE.PMREMGenerator(this.gl);
    this.scene.environment = room.fromScene(new RoomEnvironment(), 0.03).texture;
    room.dispose();
    const key = new THREE.DirectionalLight(0xffffff, 2.2), rim = new THREE.DirectionalLight(0x8f7dff, 3);
    key.position.set(2, 4, 3); rim.position.set(-3, 1.5, -3);
    this.scene.add(this.hold, key, rim);
    this.look = new OrbitControls(this.cam, this.gl.domElement);
    this.look.enableDamping = !this.calm; this.look.enablePan = false;
    // The wheel belongs to the page. On a phone, one finger up and down does too.
    this.look.enableZoom = false;
    this.gl.domElement.style.touchAction = "pan-y";
    this.look.addEventListener("start", () => { this.touched = true; });
    this.size = new ResizeObserver(() => this.fit()); this.size.observe(host);
    this.view = new IntersectionObserver(([e]) => { this.seen = !!e?.isIntersecting; }); this.view.observe(host);
    this.raf = requestAnimationFrame(this.frame);
  }
  destroy() { this.gl.domElement.removeEventListener("webglcontextlost", this.lost); cancelAnimationFrame(this.raf); this.size.disconnect(); this.view.disconnect(); this.look.dispose(); this.scene.environment?.dispose(); this.hold.clear(); this.gl.dispose(); this.gl.forceContextLoss(); this.gl.domElement.remove(); }
  private fit() {
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    this.gl.setSize(w, h);
    this.cam.aspect = w / h; this.cam.updateProjectionMatrix();
    this.frameAll();
  }
  /** Puts these models in a row on the floor, all at the same scale. `cell`: side of a square of the floor, metres. */
  async show(items: { id: string; url: string }[], cell: number): Promise<void> {
    const turn = ++this.turn, models = await Promise.all(items.map((i) => load(i.url)));
    if (turn !== this.turn) return;
    this.hold.clear(); this.tops = [];
    const boxes = models.map((m) => new THREE.Box3().setFromObject(m)), gap = items.length > 1 ? 0.07 : 0;
    let x = -boxes.reduce((s, b) => s + b.max.x - b.min.x, 0) / 2 - (gap * (items.length - 1)) / 2;
    models.forEach((m, i) => {
      const b = boxes[i]!, o = new THREE.Group(), w = b.max.x - b.min.x;
      m.position.set(0, 0, 0);
      o.add(m);
      const c = new THREE.Box3().setFromObject(o);
      o.position.set(x + w / 2 - (c.min.x + c.max.x) / 2, -c.min.y, -(c.min.z + c.max.z) / 2);
      this.hold.add(o);
      this.tops.push({ id: items[i]!.id, at: new THREE.Vector3(x + w / 2, c.max.y - c.min.y, 0) });
      x += w + gap;
    });
    this.floor?.dispose(); this.floor?.removeFromParent();
    const all = new THREE.Box3().setFromObject(this.hold), wide = Math.max(all.max.x - all.min.x, all.max.z - all.min.z), n = Math.ceil((wide * 1.8) / cell / 2) * 2;
    this.floor = new THREE.GridHelper(n * cell, n, 0x4a4570, 0x2a2838);
    this.scene.add(this.floor);
    this.touched = false;
    this.cam.position.set(0, 0, 0);
    this.frameAll();
  }
  private frameAll() {
    if (!this.hold.children.length) return;
    const box = new THREE.Box3().setFromObject(this.hold), mid = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3()), one = this.hold.children.length === 1;
    const v = Math.tan((this.cam.fov * Math.PI) / 360), r = one ? size.length() / 2 : 0;
    const d = one ? (r / Math.sin(Math.atan(Math.min(v, v * this.cam.aspect)))) * (size.y > size.x * 2 ? 1.03 : 0.93) : Math.max(size.x / 2 / (v * this.cam.aspect), size.y / 2 / v) * 1.05 + size.z / 2;
    const way = this.cam.position.lengthSq() ? this.cam.position.clone().sub(this.look.target).normalize() : one ? new THREE.Vector3(0.62, 0.42, 0.75).normalize() : new THREE.Vector3(0.12, 0.5, 1).normalize();
    this.look.target.copy(mid);
    this.cam.near = d / 50; this.cam.far = d * 20; this.cam.updateProjectionMatrix();
    this.cam.position.copy(mid).addScaledVector(way, d);
    this.look.update();
  }
  /** From the keyboard and the buttons. */
  rotate(deg: number, up = 0) {
    this.touched = true;
    const s = new THREE.Spherical().setFromVector3(this.cam.position.clone().sub(this.look.target));
    s.theta += (deg * Math.PI) / 180; s.phi = Math.min(3, Math.max(0.15, s.phi - (up * Math.PI) / 180));
    this.cam.position.setFromSpherical(s).add(this.look.target);
  }
  zoom(f: number) { const v = this.cam.position.clone().sub(this.look.target); this.cam.position.copy(this.look.target).add(v.multiplyScalar(f)); }
  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    if (!this.seen || document.hidden || !this.hold.children.length) { this.last = now; return; }
    const dt = Math.min(100, now - this.last); this.last = now;
    if (!this.calm && !this.touched && this.hold.children.length === 1) { this.look.autoRotate = true; this.look.autoRotateSpeed = 1.1; } else this.look.autoRotate = false;
    this.look.update(dt / 1000);
    this.gl.render(this.scene, this.cam);
    const w = this.host.clientWidth, h = this.host.clientHeight;
const tags: Label[] = [];
    // Two names that would touch, on a phone: the second one goes above the first.
    if (this.hold.children.length > 1) for (const t of this.tops) { const q = t.at.clone().project(this.cam), x = ((q.x + 1) / 2) * w, y = ((1 - q.y) / 2) * h, near = tags.find((o) => Math.abs(o.x - x) < 50 && Math.abs(o.y - y) < 18); tags.push({ id: t.id, x, y: near ? near.y - 18 : y }); }
    this.onLabels(tags);
  };
}
