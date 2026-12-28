import type { AlertClass, LatLon, Sentinel, Vessel } from "@oroneta/contract";
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { aerialFiles, type Things } from "../map/aerial";
import { toXY, type XY } from "../lib/geo";
import { bays, beam, hullPaint, outline, PAINT, seeded, seedOf, shipKind } from "../lib/ship";

/* What the simulated camera looks at: daylight, sea, ground and everything that stands on it. One sun, in the south west, the same as in the picture from above. */
export const SEA_Y = -2.5;
export const SUN = new THREE.Vector3(-0.62, 1, 0.5).normalize();
/** Metres. Used for the figure in the picture and for the box around it. */
export const BODY: Record<AlertClass, [w: number, h: number]> = {
  person: [0.9, 1.8], intrusion: [0.9, 1.8], object_in_water: [1.4, 0.7], vehicle: [4.6, 1.9], vessel: [20, 7],
  fire: [7, 7], smoke: [9, 14], hotspot: [2, 2], tamper: [1.5, 2], interference: [3, 3],
};
/** The haze is the colour of the sky at the horizon, so that far things and the sky meet without a line. */
const HAZE = new THREE.Color().setRGB(0.52, 0.585, 0.63);
export const fog = () => new THREE.FogExp2(HAZE.getHex(), 0.00028);

const canvasTexture = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, repeat = true) => {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
};
const lam = (color: number, extra: THREE.MeshLambertMaterialParameters = {}) => new THREE.MeshLambertMaterial({ color, ...extra });

// --- sky ---
const SKY_GLSL = /* glsl */`
  const vec3 SUN = vec3(${SUN.toArray().map((x) => x.toFixed(4)).join()});
  const vec3 HAZE = vec3(${HAZE.toArray().map((x) => x.toFixed(4)).join()});
  vec3 skyCol(vec3 n){
    float h = max(n.y, 0.0);
    vec3 c = mix(HAZE, vec3(.30,.44,.60), smoothstep(0.0,.22,h));
    c = mix(c, vec3(.12,.24,.44), smoothstep(.15,.95,h));
    float s = max(dot(n, SUN), 0.0);
    return c + vec3(1.0,.88,.70) * (.10*pow(s,5.0) + .30*pow(s,60.0));
  }`;
/** High thin cloud over a pale horizon. The clouds are painted once, not in every frame. */
export function sky() {
  const clouds = canvasTexture(1024, 256, (g) => {
    const r = seeded(23), W = 1024;
    g.filter = "blur(5px)";
    for (let k = 0; k < 46; k++) {
      const x = r() * W, y = 40 + r() * 150, long = 30 + r() * 120, thick = 3 + (1 - Math.abs(y - 100) / 120) * 9;
      for (let j = 0; j < 16; j++) {
        const px = x + (r() - 0.5) * long * 2, py = y + (r() - 0.5) * thick * 2.4, rx = 10 + r() * 34, ry = 2 + r() * thick;
        g.fillStyle = `rgba(255,255,255,${0.05 + r() * 0.13})`;
        for (const o of [-W, 0, W]) { g.beginPath(); g.ellipse(px + o, py, rx, ry, 0, 0, 7); g.fill(); }
      }
    }
  });
  clouds.colorSpace = THREE.NoColorSpace;
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { map: { value: clouds } },
    vertexShader: "varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position,1.0); gl_Position = p.xyww; }",
    fragmentShader: `varying vec3 d; uniform sampler2D map; ${SKY_GLSL}
      void main(){ vec3 n = normalize(d); vec3 c = skyCol(n);
        float u = atan(n.z, n.x) / 6.28318, v = asin(clamp(n.y, 0.0, 1.0)) / 1.5708;
        // No jump of the picture where the angle starts again.
        float a = textureGrad(map, vec2(u, 1.0 - v * 1.5), vec2(dFdx(v), 0.0), vec2(0.0, dFdy(v))).a * smoothstep(.02,.16,n.y) * smoothstep(.66,.45,v);
        c = mix(c, vec3(.86,.88,.90), a * .8);
        gl_FragColor = vec4(c,1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const o = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), m);
  o.frustumCulled = false;
  o.renderOrder = -1;
  return o;
}

// --- sea ---
function ripples() {
  const n = 256, r = seeded(5), waves = Array.from({ length: 26 }, (_, i) => { const f = 2 + Math.floor(i * 0.9), a = -0.7 + (r() - 0.5) * 2.4; return { x: Math.round(Math.cos(a) * f), y: Math.round(Math.sin(a) * f), p: r() * 7, a: 1 / Math.sqrt(1 + f) }; });
  const t = canvasTexture(n, n, (g) => {
    const img = g.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let a = 0, b = 0;
      for (const w of waves) { const s = Math.cos(((x * w.x + y * w.y) / n) * 6.28318 + w.p) * w.a; a += s * Math.sign(w.x || 1); b += s * Math.sign(w.y || 1); }
      img.data.set([128 + a * 16, 128 + b * 16, 255, 255], (y * n + x) * 4);
    }
    g.putImageData(img, 0, 0);
  });
  t.colorSpace = THREE.NoColorSpace;
  return t;
}
export function sea() {
  const m = new THREE.ShaderMaterial({
    uniforms: { map: { value: ripples() }, time: { value: 0 }, thick: { value: 0.00028 } },
    vertexShader: "varying vec3 w; void main(){ vec4 p = modelMatrix * vec4(position,1.0); w = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }",
    fragmentShader: `varying vec3 w; uniform sampler2D map; uniform float time, thick; ${SKY_GLSL}
      void main(){
        vec3 e = cameraPosition - w; float d = length(e); e /= d;
        vec2 a = (texture2D(map, w.xz/19.0 + time*vec2(.020,.012)).xy - .5) + (texture2D(map, w.zx/47.0 - time*vec2(.008,.011)).xy - .5) + 1.3*(texture2D(map, w.xz/163.0 + time*vec2(.003,-.002)).xy - .5);
        a *= 1.0 / (1.0 + d/420.0); // Far away the small waves melt into each other.
        vec3 n = normalize(vec3(a.x*.42, 1.0, a.y*.42));
        float f = .02 + .98 * pow(1.0 - max(dot(n, e), 0.0), 5.0);
        vec3 r = reflect(-e, n); r.y = abs(r.y);
        float big = texture2D(map, w.xz/1400.0).x + texture2D(map, w.zx/610.0).y - 1.0;
        vec3 deep = mix(vec3(.022,.056,.072), vec3(.036,.080,.092), clamp(.5 + big*1.4, 0.0, 1.0));
        vec3 c = deep * (1.0 + a.x*.9) + skyCol(r) * min(f, .62) * .92;
        c += vec3(1.0,.93,.80) * pow(max(dot(r, SUN), 0.0), 220.0) * .9;
        float g = 1.0 - exp(-thick*thick*d*d);
        gl_FragColor = vec4(mix(c, HAZE, g), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const o = new THREE.Mesh(new THREE.PlaneGeometry(30_000, 30_000).rotateX(-Math.PI / 2), m);
  o.position.y = SEA_Y;
  o.userData.tick = (s: number) => { m.uniforms.time!.value = s; };
  return o;
}

// --- ground ---
const grain = () => canvasTexture(256, 256, (g) => {
  const r = seeded(3), img = g.createImageData(256, 256);
  for (let i = 0; i < 65536; i++) { const v = 118 + r() * 28 + (r() > 0.985 ? -40 : 0); img.data.set([v, v, v, 255], i * 4); }
  g.putImageData(img, 0, 0);
  g.strokeStyle = "rgba(60,60,60,.5)"; g.lineWidth = 0.8;
  for (let k = 0; k < 3; k++) { let x = r() * 256, y = r() * 256; g.beginPath(); g.moveTo(x, y); for (let j = 0; j < 9; j++) g.lineTo((x += (r() - 0.5) * 40), (y += r() * 24)); g.stroke(); }
});
const loader = new THREE.TextureLoader();
/** Ground and roofs wear the picture from above, with the shadows that are in it. Close to it a fine grain takes over. A site without a picture gets plain asphalt. */
export function ground(site: string, centre: LatLon) {
  const m = lam(0xffffff), sheets = aerialFiles(site).slice(-3), g = grain();
  g.colorSpace = THREE.NoColorSpace;
  const at = sheets.map((s) => {
    const o = toXY(s.corners.nw, centre), a = toXY(s.corners.ne, centre), b = toXY(s.corners.sw, centre), u = new THREE.Vector2(a.x - o.x, a.y - o.y), v = new THREE.Vector2(b.x - o.x, b.y - o.y);
    const map = loader.load(s.url); // The browser already has these files from the map.
    map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; map.flipY = false;
    return { map, o: new THREE.Vector2(o.x, o.y), u: u.divideScalar(u.lengthSq()), v: v.divideScalar(v.lengthSq()) };
  });
  m.onBeforeCompile = (s) => {
    s.uniforms.grain = { value: g };
    at.forEach((x, i) => { s.uniforms[`t${i}`] = { value: x.map }; s.uniforms[`o${i}`] = { value: x.o }; s.uniforms[`u${i}`] = { value: x.u }; s.uniforms[`v${i}`] = { value: x.v }; });
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vW;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvW = (modelMatrix * vec4(position,1.0)).xyz;");
    const list = at.map((_, i) => `uniform sampler2D t${i}; uniform vec2 o${i}, u${i}, v${i};`).join("");
    const pick = at.map((_, i) => `{ vec2 q = vec2(dot(p - o${i}, u${i}), dot(p - o${i}, v${i})); vec4 c = texture2D(t${i}, q); if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0 && c.a > 0.5) base = c.rgb; }`).join("\n");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>\nvarying vec3 vW; uniform sampler2D grain; ${list}`).replace("#include <map_fragment>", `
      vec2 p = vec2(vW.x, -vW.z); vec3 base = vec3(.105,.105,.108); ${pick}
      float away = length(cameraPosition - vW), fine = texture2D(grain, p/3.1).r, wide = texture2D(grain, p/41.0).r;
      base *= mix(1.0, .45 + fine*1.1, .55*exp(-away/70.0)) * mix(1.0, .5 + wide, .5);
      diffuseColor.rgb *= base;`);
  };
  return { m, free: () => { for (const x of at) x.map.dispose(); g.dispose(); m.dispose(); } };
}

// --- buildings ---
/** Metal cladding with loading doors at the foot: 24 m wide, as high as the wall. */
const cladding = () => canvasTexture(1024, 512, (g) => {
  const r = seeded(9);
  g.fillStyle = "#b9b7b0"; g.fillRect(0, 0, 1024, 512);
  for (let x = 0; x < 1024; x += 8) { g.fillStyle = x % 16 ? "rgba(255,255,255,.10)" : "rgba(30,34,44,.13)"; g.fillRect(x, 0, 4, 512); }
  g.fillStyle = "rgba(52,66,84,.85)"; g.fillRect(0, 0, 1024, 34);
  g.fillStyle = "#8d989f"; g.fillRect(0, 92, 1024, 40); g.fillStyle = "rgba(20,30,40,.35)"; for (let x = 0; x < 1024; x += 43) g.fillRect(x, 92, 3, 40);
  for (let k = 0; k < 60; k++) { const x = r() * 1024, h = 60 + r() * 260, l = g.createLinearGradient(0, 34, 0, 34 + h); l.addColorStop(0, "rgba(82,68,52,.20)"); l.addColorStop(1, "rgba(82,68,52,0)"); g.fillStyle = l; g.fillRect(x, 34, 3 + r() * 11, h); }
  for (const x of [120, 460, 800]) { g.fillStyle = "#4c5761"; g.fillRect(x - 8, 296, 156, 216); g.fillStyle = "#7f8b92"; g.fillRect(x, 304, 140, 208); g.fillStyle = "rgba(20,26,34,.28)"; for (let y = 304; y < 512; y += 12) g.fillRect(x, y, 140, 3); }
  const foot = g.createLinearGradient(0, 430, 0, 512); foot.addColorStop(0, "rgba(40,36,32,0)"); foot.addColorStop(1, "rgba(40,36,32,.5)"); g.fillStyle = foot; g.fillRect(0, 430, 1024, 82);
});
/** Offices: bands of windows, one floor of 3.6 m. */
const floors = () => canvasTexture(512, 128, (g) => {
  const r = seeded(17);
  g.fillStyle = "#aaa69c"; g.fillRect(0, 0, 512, 128); g.fillStyle = "#94908a"; g.fillRect(0, 118, 512, 10);
  for (let x = 0; x < 512; x += 64) { const v = 46 + r() * 34; g.fillStyle = `rgb(${v},${v + 14},${v + 24})`; g.fillRect(x + 5, 30, 54, 62); g.fillStyle = "rgba(190,205,215,.35)"; g.beginPath(); g.moveTo(x + 5, 30); g.lineTo(x + 34, 30); g.lineTo(x + 5, 70); g.fill(); g.fillStyle = "#6f6d69"; g.fillRect(x + 31, 30, 2, 62); }
});
/** Steel plates of a tank, with streaks of rust. */
const plates = () => canvasTexture(512, 256, (g) => {
  const r = seeded(29);
  g.fillStyle = "#cfccc3"; g.fillRect(0, 0, 512, 256);
  for (let y = 0; y < 256; y += 43) { g.fillStyle = "rgba(60,60,64,.28)"; g.fillRect(0, y, 512, 1.5); for (let x = (y / 43) % 2 ? 0 : 42; x < 512; x += 85) g.fillRect(x, y, 1.5, 43); }
  for (let k = 0; k < 40; k++) { const h = 40 + r() * 190, l = g.createLinearGradient(0, 0, 0, h); l.addColorStop(0, "rgba(120,82,54,.26)"); l.addColorStop(1, "rgba(120,82,54,0)"); g.fillStyle = l; g.fillRect(r() * 512, 0, 2 + r() * 7, h); }
});
/** The walls of extruded shapes carry metres; this turns them into a share of one picture. */
function wrap(g: THREE.BufferGeometry, across: number, up: number) {
  const uv = g.getAttribute("uv");
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / across, (uv.getY(i) - 1) / up);
}
export class Walls {
  private clad = lam(0xffffff, { map: cladding() });
  private office = lam(0xffffff, { map: floors() });
  private steel = lam(0xffffff, { map: plates() });
  constructor(private roof: THREE.Material) {}
  building(name: string, pts: XY[], h: number) {
    const g = new THREE.ExtrudeGeometry(new THREE.Shape(pts.map((p) => new THREE.Vector2(p.x, p.y))), { depth: h, bevelEnabled: false });
    const round = pts.length > 8, desk = /office|terminal|customs|tower|gate/i.test(name) || h > 24;
    // Up the wall the picture runs the other way round: shape space counts from 1 down.
    wrap(g, round ? 14 : desk ? 24 : 24, round ? -h : desk ? -3.6 : -h);
    const uv = g.getAttribute("uv"); for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i));
    g.rotateX(-Math.PI / 2);
    return new THREE.Mesh(g, [this.roof, round ? this.steel : desk ? this.office : this.clad]);
  }
  free() { for (const m of [this.clad, this.office, this.steel]) { m.map?.dispose(); m.dispose(); } }
}

// --- containers ---
/** One picture with the long side, the door end and the top of a container. The paint colour multiplies it. */
const boxSkin = () => canvasTexture(1024, 256, (g) => {
  const r = seeded(41);
  const wear = (x: number, w: number, n: number) => { for (let k = 0; k < n; k++) { const h = 30 + r() * 190, l = g.createLinearGradient(0, 8, 0, 8 + h); l.addColorStop(0, `rgba(70,44,30,${0.1 + r() * 0.28})`); l.addColorStop(1, "rgba(70,44,30,0)"); g.fillStyle = l; g.fillRect(x + r() * (w - 8), 8, 1 + r() * 7, h); } };
  const frame = (x: number, w: number) => { g.fillStyle = "#cfcfcf"; g.fillRect(x, 0, w, 12); g.fillRect(x, 242, w, 14); g.fillRect(x, 0, 9, 256); g.fillRect(x + w - 9, 0, 9, 256); g.fillStyle = "rgba(0,0,0,.42)"; g.fillRect(x, 12, w, 3); g.fillRect(x, 239, w, 3); };
  g.fillStyle = "#f2f2f2"; g.fillRect(0, 0, 640, 256);
  for (let x = 8; x < 632; x += 14) { const l = g.createLinearGradient(x, 0, x + 14, 0); l.addColorStop(0, "rgba(0,0,0,.36)"); l.addColorStop(0.3, "rgba(0,0,0,.08)"); l.addColorStop(0.6, "rgba(255,255,255,.12)"); l.addColorStop(1, "rgba(0,0,0,.30)"); g.fillStyle = l; g.fillRect(x, 12, 14, 230); }
  wear(0, 640, 34); frame(0, 640);
  g.fillStyle = "rgba(255,255,255,.55)"; g.fillRect(560, 28, 52, 7); g.fillRect(574, 41, 38, 5); g.fillRect(24, 30, 34, 6);
  g.fillStyle = "#e6e6e6"; g.fillRect(648, 0, 184, 256); g.fillStyle = "rgba(0,0,0,.5)"; g.fillRect(738, 12, 4, 230);
  for (const x of [672, 706, 772, 806]) { g.fillStyle = "rgba(255,255,255,.6)"; g.fillRect(x, 14, 4, 226); g.fillStyle = "rgba(0,0,0,.45)"; g.fillRect(x + 4, 14, 2, 226); g.fillRect(x - 6, 150, 18, 5); }
  wear(648, 184, 9); frame(648, 184);
  g.fillStyle = "#e2e2e0"; g.fillRect(840, 0, 184, 256); for (let y = 6; y < 250; y += 9) { g.fillStyle = "rgba(0,0,0,.20)"; g.fillRect(846, y, 172, 3); }
  for (let k = 0; k < 14; k++) { g.fillStyle = `rgba(90,70,54,${r() * 0.25})`; g.beginPath(); g.ellipse(850 + r() * 160, r() * 256, 6 + r() * 22, 4 + r() * 12, 0, 0, 7); g.fill(); }
}, false);
function boxShape() {
  const g = new THREE.BoxGeometry(12.1, 2.52, 2.42), uv = g.getAttribute("uv");
  const part = [[650, 830], [650, 830], [842, 1022], [842, 1022], [2, 638], [2, 638]] as const;
  for (let i = 0; i < uv.count; i++) {
    const [a, b] = part[i >> 2]!, top = i >> 2 === 2 || i >> 2 === 3, u = uv.getX(i), v = uv.getY(i);
    uv.setXY(i, (a + (b - a) * (top ? v : u)) / 1024, 0.01 + 0.98 * (top ? u : v));
  }
  return g;
}
let box: { g: THREE.BufferGeometry; m: THREE.Material } | null = null;
const dust = new THREE.Color(0x8c877d);
export interface Boxes { m: THREE.Matrix4; c: number }
export function containers(list: Boxes[]) {
  box ??= { g: boxShape(), m: lam(0xffffff, { map: boxSkin() }) };
  const o = new THREE.InstancedMesh(box.g, box.m, list.length), col = new THREE.Color();
  list.forEach((b, i) => { o.setMatrixAt(i, b.m); o.setColorAt(i, col.setHex(PAINT[b.c % PAINT.length]!).lerp(dust, 0.24).multiplyScalar(0.95 + ((b.c * 7) % 11) * 0.03)); });
  o.computeBoundingSphere();
  return o;
}
/** The polygon's own axes, for things that are really a box. */
function axes(pts: XY[]) {
  const [a, b, , d] = pts as [XY, XY, XY, XY];
  const w = Math.hypot(b.x - a.x, b.y - a.y), h = Math.hypot(d.x - a.x, d.y - a.y);
  return { w, h, ux: { x: (b.x - a.x) / w, y: (b.y - a.y) / w }, uy: { x: (d.x - a.x) / h, y: (d.y - a.y) / h }, a };
}
export function stack(pts: XY[], height: number, out: Boxes[], id: string) {
  const { w, h, ux, uy, a } = axes(pts), nx = Math.max(1, Math.floor(w / 12.4)), ny = Math.max(1, Math.floor(h / 2.62)), nz = Math.max(1, Math.round(height / 2.6));
  const rot = new THREE.Matrix4().makeRotationY(Math.atan2(ux.y, ux.x)), r = seeded(seedOf(id));
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    // Not every pile is full: a yard is never one flat block.
    const tall = r() > 0.8 ? Math.max(1, nz - 1) : nz;
    for (let z = 0; z < tall; z++) {
      const c = Math.floor(r() * 97);
      if (z < nz - 2 && i > 0 && i < nx - 1 && j > 0 && j < ny - 1) continue;
      const u = ((i + 0.5) * w) / nx, v = ((j + 0.5) * h) / ny;
      out.push({ m: new THREE.Matrix4().makeTranslation(a.x + ux.x * u + uy.x * v, 1.28 + z * 2.6, -(a.y + ux.y * u + uy.y * v)).multiply(rot), c });
    }
  }
}

// --- things made of many small parts, joined into one mesh each ---
class Kit {
  private parts: THREE.BufferGeometry[] = [];
  add(g: THREE.BufferGeometry, color: number) {
    const flat = g.index ? g.toNonIndexed() : g, n = flat.getAttribute("position").count, c = new THREE.Color(color), a = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) c.toArray(a, i * 3);
    flat.setAttribute("color", new THREE.BufferAttribute(a, 3));
    flat.deleteAttribute("uv"); flat.clearGroups();
    this.parts.push(flat);
    return this;
  }
  box(x: number, y: number, z: number, sx: number, sy: number, sz: number, color: number) { return this.add(new THREE.BoxGeometry(sx, sy, sz).translate(x, y, z), color); }
  /** A round bar between two points. */
  bar(a: [number, number, number], b: [number, number, number], r: number, color: number) {
    const p = new THREE.Vector3(...a), q = new THREE.Vector3(...b), d = q.clone().sub(p), L = d.length();
    return this.add(new THREE.CylinderGeometry(r, r, L, 6).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())).translate((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2), color);
  }
  mesh() { const g = mergeGeometries(this.parts)!; this.parts.forEach((p) => p.dispose()); return new THREE.Mesh(g, painted); }
}
const painted = new THREE.MeshLambertMaterial({ vertexColors: true });

/** A gantry crane on the quay: four legs, a boom over the water, ties, a machine house and a cab. */
export function crane(pts: XY[], height: number) {
  const { w, h, ux, uy, a } = axes(pts), k = new Kit(), S = 0x55707f, D = 0x3c4c57, L = 0xb9b7b0, deck = height * 0.58, far = h * 1.15;
  for (const x of [-w / 2 + 1, w / 2 - 1]) {
    for (const z of [-h / 4, h / 4]) { k.box(x, deck / 2, z, 1.3, deck, 1.5, S).box(x, 0.7, z, 5, 1.4, 1.6, D); }
    k.box(x, deck * 0.32, 0, 1.1, 1.3, h / 2, S).box(x, deck, 0, 1.2, 1.8, h / 2 + 2, S).bar([x, deck * 0.34, -h / 4], [x, deck, h / 4], 0.42, S);
    k.bar([x, deck, h / 4], [x * 0.35, height, h / 6], 0.5, S).bar([x, deck, -h / 4], [x * 0.35, height, h / 6], 0.4, S);
  }
  for (const z of [-h / 4, h / 4]) k.box(0, deck, z, w, 1.6, 1.3, S);
  for (const x of [-3.2, 3.2]) {
    k.box(x, deck + 2, (far - h * 0.7) / 2, 0.9, 1.7, far + h * 0.7, S);
    for (let z = -h * 0.65; z < far - 5; z += 6) k.bar([x, deck + 1.2, z], [x, deck + 4.6, z + 3], 0.16, S).bar([x, deck + 4.6, z + 3], [x, deck + 1.2, z + 6], 0.16, S);
    k.box(x, deck + 4.7, (far - h * 0.7) / 2, 0.35, 0.35, far + h * 0.7, S);
    k.bar([x * 0.8, height, h / 6], [x, deck + 3, far * 0.92], 0.2, L).bar([x * 0.8, height, h / 6], [x, deck + 3, far * 0.5], 0.2, L).bar([x * 0.8, height, h / 6], [x, deck + 3, -h * 0.65], 0.22, L);
  }
  k.box(0, height, h / 6, w * 0.4, 1.2, 1.4, S).box(0, deck + 5.4, -h * 0.42, 7, 4.4, 10, L).box(0, deck - 0.8, h * 0.62, 2.4, 2.4, 3, 0xd6d8d4).box(0, deck + 0.6, h * 0.62, 5, 0.7, 4, D);
  k.bar([-1.5, deck, h * 0.62], [-1.5, deck * 0.5, h * 0.62], 0.05, D).bar([1.5, deck, h * 0.62], [1.5, deck * 0.5, h * 0.62], 0.05, D).box(0, deck * 0.5, h * 0.62, 12, 0.5, 2.4, 0xb2863a);
  const o = k.mesh();
  o.position.set(a.x + (ux.x * w + uy.x * h) / 2, 0, -(a.y + (ux.y * w + uy.y * h) / 2));
  o.rotation.y = Math.atan2(ux.y, ux.x);
  return o;
}
/** The tower that carries the radio and the camera. */
export function tower(x: Pick<Sentinel, "id" | "heightM">) {
  const h = x.heightM;
  return new Kit().add(new THREE.CylinderGeometry(0.1, 0.19, h, 10).translate(0, h / 2, 0), 0xa9acae).box(0, 0.25, 0, 0.9, 0.5, 0.9, 0x8d8a82).box(0, h * 0.42, 0.22, 0.42, 0.62, 0.24, 0x2c2e34)
    .add(new THREE.CylinderGeometry(0.24, 0.24, 0.3, 14).translate(0, h, 0), 0x2c2e34).add(new THREE.SphereGeometry(0.2, 14, 8, 0, 7, Math.PI / 2, 2).translate(0, h - 0.13, 0), 0x15161a).bar([0.18, h, 0], [0.18, h + 1.1, 0], 0.018, 0xd8d8d4).mesh();
}

/** Cars, lorries and trees where the picture from above has them. */
const CARS = [0xc9c9c6, 0xe2e2df, 0x26282e, 0x5c6066, 0x7a2a2a, 0x33486a, 0x80827f];
export function yard(t: Things) {
  const g = new THREE.Group(), m = new THREE.Matrix4(), col = new THREE.Color(), turn = new THREE.Matrix4();
  const many = (kit: Kit, n: number, put: (i: number) => void, tint: (i: number) => number) => {
    const one = kit.mesh(), o = new THREE.InstancedMesh(one.geometry, painted, n);
    for (let i = 0; i < n; i++) { put(i); o.setMatrixAt(i, m); o.setColorAt(i, col.setHex(tint(i))); }
    o.userData.own = true;
    g.add(o);
  };
  const place = (x: number, y: number, a: number) => m.makeTranslation(x, 0, -y).multiply(turn.makeRotationY(a));
  many(new Kit().box(0, 0.62, 0, 4.3, 0.55, 1.76, 0xffffff).box(-0.15, 1.1, 0, 2.3, 0.45, 1.5, 0x2a3138).box(-0.2, 1.36, 0, 1.8, 0.06, 1.42, 0xffffff).box(0, 0.3, 0, 3.5, 0.36, 1.6, 0x101114), t.cars.length, (i) => place(...(t.cars[i]!.slice(0, 3) as [number, number, number])), (i) => CARS[t.cars[i]![3] % CARS.length]!);
  many(new Kit().box(1.6, 0.85, 0, 14.6, 0.35, 1.1, 0x4a4c50).box(-3.6, 0.5, 0, 3.4, 1, 2.3, 0x2a2b2e).box(3.4, 0.5, 0, 1.6, 1, 2.3, 0x2a2b2e).box(7.7, 0.5, 0, 1.1, 1, 2.3, 0x2a2b2e).box(7.9, 1.95, 0, 2.3, 2.5, 2.4, 0xd8d6cf).box(8.75, 2.35, 0, 0.7, 0.9, 2.2, 0x1f262c), t.trucks.length, (i) => place(...(t.trucks[i]!.slice(0, 3) as [number, number, number])), () => 0xffffff);
  g.add(containers(t.trucks.map(([x, y, a, c]) => ({ m: new THREE.Matrix4().makeTranslation(x, 2.35, -y).multiply(new THREE.Matrix4().makeRotationY(a)), c }))));
  const r = seeded(77), leaf = (x: number, y: number, z: number, s: number, c: number) => ({ g: new THREE.IcosahedronGeometry(s, 1).scale(1, 0.85, 1).translate(x, y, z), c });
  const crown = new Kit().bar([0, 0, 0], [0, 1.1, 0], 0.09, 0x4a3f33);
  for (const l of [leaf(0, 1.45, 0, 0.72, 0x7c8a5c), leaf(0.42, 1.2, 0.2, 0.5, 0x6d7b50), leaf(-0.38, 1.25, 0.28, 0.52, 0x74825a), leaf(0.02, 1.2, -0.44, 0.5, 0x66744a), leaf(-0.1, 1.85, 0.05, 0.42, 0x8a9768)]) crown.add(l.g, l.c);
  many(crown, t.trees.length, (i) => { const [x, y, s] = t.trees[i]!; m.makeTranslation(x, 0, -y).multiply(turn.makeRotationY(r() * 6)).scale(new THREE.Vector3(s, s * (0.9 + r() * 0.4), s)); }, () => { const v = 0.62 + r() * 0.4; return new THREE.Color(v, v, v * 0.92).getHex(); });
  return g;
}

// --- ships ---
export function vessel(b: Vessel) {
  const g = new THREE.Group(), L = b.lengthM, W = beam(L), H = L > 90 ? L * 0.05 : Math.max(1.4, L * 0.075), kind = shipKind(b), k = new Kit();
  const slab = (y: number, h: number, f: number, color: number) => k.add(new THREE.ExtrudeGeometry(new THREE.Shape(outline(L * f, W * f).map(([x, y]) => new THREE.Vector2(x, y))), { depth: h, bevelEnabled: false }).rotateX(-Math.PI / 2).translate(0, y, 0), color);
  slab(-1, 1 + H * 0.22, 0.992, 0x6b2f2a); slab(H * 0.22, H * 0.78, 1, hullPaint(b)); slab(H, 0.12, 0.985, kind === "tanker" ? 0x71463a : kind === "container" ? 0x5b5f5c : 0x8f8b80);
  // Bulwark at the bow, and white rails along the sides.
  if (L > 60) for (const s of [-1, 1]) k.box((s * W) / 2 - s * 0.15, H + 0.5, -(-0.1 * L), 0.12, 1, L * 0.6, 0xc9c8c2);
  const house = (z: number, w: number, d: number, levels: number, lh: number, step = 0.4) => {
    for (let i = 0; i < levels; i++) { const s = 1 - i * step * 0.12; k.box(0, H + (i + 0.5) * lh, z, w * s, lh * 0.97, d * s, 0xd9d8d1); k.box(0, H + (i + 0.6) * lh, z, w * s + 0.06, lh * 0.3, d * s + 0.06, 0x33404b); }
    return H + levels * lh;
  };
  if (kind === "container") {
    const z0 = L * 0.33, top = house(z0, W * 0.86, L * 0.045, 7, 2.9, 0.1);
    k.box(0, top + 0.5, z0, W * 1.02, 1, L * 0.02, 0xd9d8d1).bar([0, top, z0], [0, top + 7, z0], 0.25, 0xd9d8d1).box(0, H + 9, z0 + L * 0.055, W * 0.3, 18, L * 0.03, 0x33506a);
    const list: Boxes[] = [], turned = new THREE.Matrix4().makeRotationY(Math.PI / 2);
    for (const y of bays(b)) y.paint.forEach((c, i) => { if (i >= y.tiers - 2 || y.edge) list.push({ m: new THREE.Matrix4().makeTranslation(y.x, H + 1.6 + i * 2.6, y.z).multiply(turned), c }); });
    g.add(containers(list));
  } else if (kind === "ferry") {
    const lh = 2.7;
    for (let i = 0; i < 5; i++) { const d = L * (0.74 - i * 0.07), z = L * 0.05 + i * L * 0.012; k.box(0, H + (i + 0.5) * lh, z, W * (0.96 - i * 0.05), lh, d, 0xdcdbd4).box(0, H + (i + 0.58) * lh, z, W * (0.96 - i * 0.05) + 0.08, lh * 0.34, d * 0.96, 0x3a4854); }
    k.box(0, H + 5.6 * lh, -L * 0.2, W * 0.92, lh * 1.1, L * 0.06, 0xdcdbd4).box(0, H + 5.7 * lh, -L * 0.2, W * 0.94, lh * 0.4, L * 0.062, 0x26313b).box(0, H + 6.6 * lh, L * 0.2, W * 0.3, 7, L * 0.06, 0x2f5f78);
    for (const s of [-1, 1]) for (let z = -L * 0.12; z < L * 0.3; z += 13) k.box(s * W * 0.45, H + 4.6 * lh, z, 2.4, 2, 8, 0xb5602f);
  } else if (kind === "tanker") {
    const top = house(L * 0.36, W * 0.8, L * 0.09, 5, 2.7, 0.3); k.bar([0, top, L * 0.36], [0, top + 6, L * 0.36], 0.2, 0xd9d8d1).box(0, H + 7, L * 0.43, W * 0.25, 14, L * 0.03, 0x4c5a62);
    for (const z of [-0.28, -0.11, 0.06, 0.21]) k.add(new THREE.SphereGeometry(W * 0.36, 22, 11, 0, 7, 0, Math.PI / 2).translate(0, H, z * L), 0xc9c6bc);
    k.bar([0, H + W * 0.37, -L * 0.36], [0, H + W * 0.37, L * 0.3], 0.35, 0x9a9a94);
  } else {
    const lh = 2.2, z = kind === "tug" ? -L * 0.08 : -L * 0.12;
    const top = house(z, W * 0.62, L * 0.26, kind === "tug" ? 3 : 1, lh, 1); k.box(0, top + lh * 0.45, z - L * 0.03, W * 0.46, lh * 0.9, L * 0.13, 0xd9d8d1).box(0, top + lh * 0.55, z - L * 0.03, W * 0.48, lh * 0.36, L * 0.135, 0x26313b).bar([0, top + lh, z], [0, top + lh + L * 0.16, z], 0.07, 0xb9b7b0);
    if (kind === "tug") { k.box(0, H + 0.9, L * 0.2, 1.6, 1.8, 1.8, 0x3d3f43); for (let i = -4; i < 5; i++) for (const s of [-1, 1]) k.add(new THREE.TorusGeometry(0.55, 0.2, 5, 10).rotateY(Math.PI / 2).translate((s * W) / 2, H * 0.7, i * L * 0.085), 0x1c1d20); }
    else { k.box(0, H + 0.5, L * 0.22, W * 0.5, 1, L * 0.14, 0x5d6a5f).bar([0, H, L * 0.32], [0, H + L * 0.2, L * 0.36], 0.08, 0x8b8a84).bar([-W * 0.4, H + L * 0.1, L * 0.4], [W * 0.4, H + L * 0.1, L * 0.4], 0.07, 0x8b8a84); }
  }
  g.add(k.mesh(), onWater(W * 1.6, L * 1.12, H));
  return g;
}

// --- small things ---
let soft: THREE.Texture | null = null;
/** After the graphics card was lost: what was painted once is black, and is painted again. */
export const forgetPaint = () => { box = soft = null; };
const blob = () => (soft ??= canvasTexture(64, 64, (g) => { const r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.45, "rgba(255,255,255,.7)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, 64, 64); }, false));
/** A soft shadow on the ground, cast away from the sun. */
const shade = (w: number, d: number, dark = 0.5) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: blob(), color: 0x07090d, transparent: true, opacity: dark, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4 })); o.renderOrder = 1; o.userData.shade = true; return o; };
function onWater(w: number, l: number, h: number) { const s = shade(w + h, l, 0.62); s.position.y = 0.12; return s; }
export function glow(color: number, size: number, add = true) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: blob(), color, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: false, transparent: true }));
  s.scale.setScalar(size);
  return s;
}
export function droneMesh() {
  const k = new Kit().box(0, 0, 0, 0.17, 0.1, 0.42, 0x24262b).box(0, 0.07, 0.03, 0.1, 0.06, 0.24, 0x3a3d45).box(0, -0.03, -0.23, 0.08, 0.08, 0.06, 0x0d0e10);
  for (const x of [-0.3, 0.3]) for (const z of [-0.3, 0.3]) k.bar([0, 0, z * 0.4], [x, 0.02, z], 0.022, 0x2c2f35).add(new THREE.CylinderGeometry(0.035, 0.035, 0.09, 8).translate(x, 0.05, z), 0x8d9097).add(new THREE.CylinderGeometry(0.23, 0.23, 0.006, 20).translate(x, 0.1, z), 0x50545c);
  const g = new THREE.Group(), lamp = glow(0xffffff, 0.35);
  lamp.position.set(0, -0.02, 0.24);
  g.add(k.mesh(), lamp);
  return g;
}
export function mark(c: AlertClass) {
  const g = new THREE.Group(), [w, h] = BODY[c], k = new Kit();
  const cast = (a: number, b: number, tall: number) => { const s = shade(a, b, 0.55); s.position.set(tall * 0.31, 0.04, -tall * 0.25); s.rotation.y = Math.atan2(0.5, 0.62); s.scale.x = 1 + tall / a; g.add(s); };
  if (c === "person" || c === "intrusion" || c === "tamper") {
    const coat = 0x3f4a44, trousers = 0x2b3038;
    k.add(new THREE.CapsuleGeometry(0.19, 0.42, 4, 10).scale(1.15, 1, 0.8).translate(0, 1.18, 0), coat).add(new THREE.SphereGeometry(0.115, 12, 10).translate(0, 1.67, 0), 0xa07a62).add(new THREE.SphereGeometry(0.125, 12, 8, 0, 7, 0, 1.5).translate(0, 1.69, 0.01), 0x201c1a);
    k.bar([-0.1, 0.92, 0], [-0.13, 0.05, 0.16], 0.075, trousers).bar([0.1, 0.92, 0], [0.13, 0.05, -0.2], 0.075, trousers).bar([-0.25, 1.4, 0], [-0.3, 0.92, -0.16], 0.055, coat).bar([0.25, 1.4, 0], [0.3, 0.92, 0.14], 0.055, coat).box(0, 1.24, 0.2, 0.3, 0.42, 0.14, 0x55483a);
    g.add(k.mesh()); cast(0.7, 0.6, 1.8);
  } else if (c === "fire" || c === "smoke" || c === "hotspot") {
    const r = seeded(11);
    if (c !== "hotspot") for (let i = 0; i < 18; i++) { const s = glow(i < 6 ? 0x26231f : 0x4b4844, 5 + i * 1.7, false); s.material.opacity = 0.5 - i * 0.02; s.position.set(i * 1.5 + (r() - 0.5) * 3, 4 + i * 2.7, -i * 0.8 + (r() - 0.5) * 3); g.add(s); }
    if (c !== "smoke") for (let i = 0; i < 14; i++) { const u = r(), s = glow(u < 0.35 ? 0xffe09a : 0xff6a14, w * (0.55 - u * 0.3), u >= 0.35 && i % 2 === 0); s.position.set((r() - 0.5) * w * 0.7 * (1 - u), 0.3 + u * h * 0.75, (r() - 0.5) * w * 0.4); s.renderOrder = 2; g.add(s); }
    const burnt = shade(w * 1.8, w * 1.6, 0.7); burnt.position.y = 0.05;
    const light = new THREE.PointLight(0xff8a3a, 260, 60); light.position.y = 4;
    g.add(burnt, light);
    g.userData.flicker = true;
  } else if (c === "vehicle") {
    k.box(0, 0.62, 0, 4.4, 0.62, 1.8, 0x5c6b74).box(-0.2, 1.18, 0, 2.5, 0.56, 1.56, 0x20272d).box(-0.25, 1.47, 0, 2.1, 0.06, 1.46, 0x5c6b74).box(2.18, 0.7, 0, 0.08, 0.16, 1.5, 0xd8d8cc).box(-2.18, 0.72, 0, 0.08, 0.14, 1.5, 0x7a241d);
    for (const x of [-1.4, 1.4]) for (const z of [-0.8, 0.8]) k.add(new THREE.CylinderGeometry(0.33, 0.33, 0.22, 14).rotateX(Math.PI / 2).translate(x, 0.33, z), 0x15161a);
    g.add(k.mesh()); const s = shade(5.6, 3, 0.75); s.position.set(0.4, 0.04, -0.3); g.add(s);
  } else if (c === "vessel") g.add(vessel({ id: "", name: "", pos: [0, 0], heading: 0, lengthM: 20 }));
  else if (c === "object_in_water") g.add(k.add(new THREE.SphereGeometry(0.13, 12, 10).translate(0, 0.2, 0), 0x9a7660).add(new THREE.TorusGeometry(0.34, 0.12, 8, 18).rotateX(Math.PI / 2).translate(0, 0.05, 0), 0xc4622e).mesh());
  return g;
}
