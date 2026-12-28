import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/** Parts of a drone that say how they are. Everything else of the model is shell. */
export type PartId = "battery" | "motors" | "computer" | "radio" | "eye";
export type PartTone = "ok" | "on" | "warn" | "bad" | "idle";
/** Newer models name each unit ("battery_cells"); the older ones only the material ("body_battery"). */
const PART: [RegExp, PartId][] = [[/^(body_)?battery/, "battery"], [/^(body_motor|motor_\d)/, "motors"], [/^computer_/, "computer"], [/^(body_rubber|radio_|antenna_)/, "radio"], [/^(body_lens|camera_|thermal_|eye_|gimbal_lens)/, "eye"]];
const OLD_COMPUTER = /^body_(pcb|chip)/;
/** Without a computer for the cameras, the board that follows the orders is the one to show. */
const SMALL_COMPUTER = /^(ave|autopilot)_/;
const TONE: Record<PartTone, number> = { ok: 0x01b574, on: 0x8f7dff, warn: 0xffb547, bad: 0xf5535a, idle: 0x5c6478 };
/** Edges only: what faces you is clear, what turns away shines. */
const ghost = (color: number, gain: number) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(color) }, gain: { value: gain } },
  vertexShader: "varying vec3 n; varying vec3 e; void main(){ vec4 p = modelViewMatrix * vec4(position,1.); n = normalize(normalMatrix * normal); e = normalize(-p.xyz); gl_Position = projectionMatrix * p; }",
  fragmentShader: "uniform vec3 c; uniform float gain; varying vec3 n; varying vec3 e; void main(){ float f = pow(1. - abs(dot(normalize(n), normalize(e))), 2.2); gl_FragColor = vec4(c, (.025 + f * .6) * gain); }",
});

export class XRay {
  private gl = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  private scene = new THREE.Scene();
  private cam = new THREE.PerspectiveCamera(26, 1, 0.01, 50);
  private model: THREE.Object3D | null = null;
  private meshes: { o: THREE.Mesh; own: THREE.Material | THREE.Material[]; part: PartId | null; prop: boolean }[] = [];
  private blades: THREE.Object3D[] = [];
  /** The blades that turn counter-clockwise seen from above. */
  private pairs = /_[14](_|$)/;
  private lit = Object.fromEntries(PART.map(([, p]) => [p, new THREE.MeshStandardMaterial({ color: 0x20222c, emissive: TONE.idle, emissiveIntensity: 0.3, roughness: 0.5, metalness: 0.2 })])) as Record<PartId, THREE.MeshStandardMaterial>;
  private shell = ghost(0x9a8cff, 0.62);
  private blade = ghost(0xb9c4dc, 0.7);
  private at = new Map<PartId, THREE.Vector3>();
  private lamps: [THREE.Light, number, number][] = [];
  /** A light shell needs less light than a dark one: with the same it burns out, and its lines and its name are lost. */
  private fair = false;
  private radius = 1;
  /** Some points of the model, enough to know how much room it takes from here. */
  private hull: THREE.Vector3[] = [];
  /** Pixels on each side that belong to words. */
  room = () => 0;
  private raf = 0;
  private last = 0;
  private dirty = true;
  private see = true;
  private size: ResizeObserver;
  private calm = matchMedia("(prefers-reduced-motion: reduce)");
  spin = false; yaw = 0.62; tilt = 0.36;

  constructor(host: HTMLElement, private onDraw: (at: Partial<Record<PartId, { x: number; y: number }>>) => void, private onLost: () => void = () => {}) {
    this.gl.domElement.addEventListener("webglcontextlost", this.lost);
    this.gl.setPixelRatio(Math.min(2, devicePixelRatio)); this.gl.toneMapping = THREE.ACESFilmicToneMapping; this.gl.toneMappingExposure = 1.35;
    const pm = new THREE.PMREMGenerator(this.gl); this.scene.environment = pm.fromScene(new RoomEnvironment()).texture; this.scene.environmentIntensity = 0.5; pm.dispose();
    for (const [c, i, x, y, z] of [[0xcfc0ff, 3, -3, 3, 1], [0xffd2a8, 2.4, 3, 1.4, -3]] as const) { const l = new THREE.DirectionalLight(c, i); l.position.set(x, y, z); this.scene.add(l); this.lamps.push([l, i, c]); }
    host.prepend(this.gl.domElement);
    this.size = new ResizeObserver(() => { const { clientWidth: w, clientHeight: h } = this.gl.domElement; if (!w || !h) return; this.gl.setSize(w, h, false); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); this.dirty = true; });
    this.size.observe(this.gl.domElement);
    this.raf = requestAnimationFrame(this.frame);
  }
  async load(url: string) {
    const g = (await new GLTFLoader().loadAsync(url)).scene, b = new THREE.Box3().setFromObject(g);
    g.position.sub(b.getCenter(new THREE.Vector3())); this.radius = b.getSize(new THREE.Vector3()).length() / 2;
    const boxes = new Map<PartId, THREE.Box3>();
    g.updateMatrixWorld(true);
    const own = !!g.getObjectByName("computer_pcb"), units = own || !!g.getObjectByName("ave_pcb"), blades = new Set<THREE.Object3D>();
    this.pairs = units ? /_[12](_|$)/ : /_[14](_|$)/;
    g.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const name = o.name || o.parent?.name || "", part = PART.find(([r]) => r.test(name))?.[1] ?? ((units ? !own && SMALL_COMPUTER.test(name) : OLD_COMPUTER.test(name)) ? "computer" : null);
      this.meshes.push({ o, own: o.material, part, prop: /^prop/.test(name) });
      if (/^prop/.test(name)) blades.add(o.parent && /^prop/.test(o.parent.name) ? o.parent : o);
      if (part) { const x = boxes.get(part) ?? new THREE.Box3(); x.expandByObject(o); boxes.set(part, x); }
    });
    this.blades = [...blades];
    const skin = this.meshes.find((m) => /^body_shell/.test(m.o.name || m.o.parent?.name || ""))?.own;
    if (skin instanceof THREE.MeshStandardMaterial) { const { r, g: gr, b: bl } = skin.color; this.fair = 0.2126 * r + 0.7152 * gr + 0.0722 * bl > 0.4; }
    for (const m of this.meshes) { const a = m.o.geometry.getAttribute("position"), step = Math.max(1, Math.floor(a.count / 60)); for (let i = 0; i < a.count; i += step) this.hull.push(new THREE.Vector3().fromBufferAttribute(a, i).applyMatrix4(m.o.matrixWorld)); }
    // The line ends on the part itself: the tip of the antenna, and the motor on the right.
    const best = (p: PartId, score: (v: THREE.Vector3) => number) => { const out = new THREE.Vector3(), v = new THREE.Vector3(); let top = -Infinity; for (const m of this.meshes) if (m.part === p) { const a = m.o.geometry.getAttribute("position"); for (let i = 0; i < a.count; i += 5) { const n = score(v.fromBufferAttribute(a, i).applyMatrix4(m.o.matrixWorld)); if (n > top) { top = n; out.copy(v); } } } return out; };
    for (const [p, x] of boxes) this.at.set(p, p === "radio" ? best(p, (v) => v.y) : p === "motors" ? best(p, (v) => v.x * Math.sin(this.yaw) - v.z * Math.cos(this.yaw)) : x.getCenter(new THREE.Vector3()));
    this.model = g; this.scene.add(g); this.look(true);
  }
  /** true: see through the shell. false: as it is from outside. */
  look(through: boolean) {
    this.see = through;
    for (const m of this.meshes) { m.o.material = !through ? m.own : m.part ? this.lit[m.part] : m.prop ? this.blade : this.shell; m.o.renderOrder = through && !m.part ? 1 : 0; }
    // Outside it is lit as an object. Inside, the parts give their own light.
    this.scene.environmentIntensity = through ? 0.12 : this.fair ? 0.3 : 0.5;
    for (const [l, i, c] of this.lamps) { l.intensity = through ? i * 0.16 : this.fair ? i * 0.34 : i; l.color.set(this.fair && !through ? 0xf3f1ff : c); }
    this.dirty = true;
  }
  tone(p: PartId, v: PartTone) { const m = this.lit[p]; if (m.emissive.getHex() !== TONE[v]) { m.emissive.setHex(TONE[v]); m.emissiveIntensity = v === "idle" ? 0.3 : 0.62; this.dirty = true; } }
  turn(dx: number, dy: number) { this.yaw += dx; this.tilt = Math.max(-0.5, Math.min(1.35, this.tilt + dy)); this.dirty = true; }
  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame);
    const turning = this.spin && !this.calm.matches && !!this.model;
    if (now - this.last < 33 || !(this.dirty || turning) || document.hidden) return;
    const dt = Math.min(0.1, (now - this.last) / 1000); this.last = now; this.dirty = false;
    // Slowed down on purpose, so that the eye can follow the blades.
    if (turning) for (const o of this.blades) o.rotateZ(dt * (this.pairs.test(o.name) ? 9 : -9));
    const d = (this.radius / Math.sin((this.cam.fov * Math.PI) / 360)) * 1.1, { clientWidth: w, clientHeight: h } = this.gl.domElement;
    if (!w || !h) return;
    this.cam.position.set(Math.cos(this.tilt) * Math.cos(this.yaw) * d, Math.sin(this.tilt) * d, Math.cos(this.tilt) * Math.sin(this.yaw) * d);
    this.cam.zoom = 1; this.cam.clearViewOffset(); this.cam.lookAt(0, 0, 0); this.cam.updateMatrixWorld(); this.cam.updateProjectionMatrix();
    // As large as the free room allows, and in the middle of it, from any side.
    if (this.hull.length) {
      const q = new THREE.Vector3(); let l = 9, r = -9, lo = 9, hi = -9;
      for (const v of this.hull) { q.copy(v).project(this.cam); l = Math.min(l, q.x); r = Math.max(r, q.x); lo = Math.min(lo, q.y); hi = Math.max(hi, q.y); }
      const z = Math.min((2 * (w - 2 * (this.see ? this.room() : 0) - 36)) / w / (r - l), (2 * (h - 36)) / h / (hi - lo));
      this.cam.zoom = z; this.cam.setViewOffset(w, h, ((l + r) / 4) * z * w, (-(lo + hi) / 4) * z * h, w, h);
    }
    this.gl.render(this.scene, this.cam);
    if (this.model) { const out: Partial<Record<PartId, { x: number; y: number }>> = {}; for (const [p, v] of this.at) { const q = v.clone().project(this.cam); out[p] = { x: ((q.x + 1) / 2) * w, y: ((1 - q.y) / 2) * h }; } this.onDraw(this.see ? out : {}); }
  };
  private lost = (e: Event) => { e.preventDefault(); cancelAnimationFrame(this.raf); this.onLost(); };
  destroy() { this.gl.domElement.removeEventListener("webglcontextlost", this.lost); cancelAnimationFrame(this.raf); this.size.disconnect(); this.meshes.forEach((m) => m.o.geometry.dispose()); this.gl.dispose(); this.gl.domElement.remove(); }
}
