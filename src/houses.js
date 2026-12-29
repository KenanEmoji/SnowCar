// The houses of the valley: six kinds, each with its own size, colours and details.
// One draw call per house: a single material paints every surface from the vertex attribute "kind".
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { fx } from './fx.js';
import { GLSL_NOISE, noise2, rng } from './noise.js';
import { DAY } from './sky.js';
import { coverU } from './snowcover.js';
import { ground, track, VILLAGE } from './world.js';

const PI = Math.PI;
const K = { paint: 0, log: 1, board: 2, clap: 3, stone: 4, brick: 5, metal: 6, snow: 7, shingle: 8, plaster: 9, glass: 10, ice: 11, lamp: 12, end: 13 };
const CABINS = [[60, 21], [505, -22], [905, 23], [1180, -21]]; // beside the rally road: sample, metres off centre

// type, wall colour, trim, roof, flip (door side), seed
const LOOKS = [
  ['stone', 0xb5a68c, 0xe9e4d8, 0x7c2f26, 0], ['dacha', 0x2f6a8c, 0xf2f1ec, 0x3a4650, 1], ['log', 0x7a4f2e, 0x3c7a5a, 0x5a3a2c, 0], ['chalet', 0x5f3f28, 0xe6dcc8, 0x3a322d, 1], ['dacha', 0xb8892f, 0xf5f2e8, 0x7a2b22, 0],
  ['stone', 0xa89f92, 0x3f6f9a, 0x35505c, 1], ['barn', 0x7d2b22, 0xe8e2d6, 0x4b5258, 0], ['log', 0x5b3b25, 0xb23b2c, 0x2f4a3c, 1], ['aframe', 0x6b4529, 0xddd2bd, 0x2d3338, 0], ['dacha', 0x4d7a4b, 0xf4f3ec, 0x54342a, 1],
  ['aframe', 0x7b4c2c, 0xe9e1cf, 0x5a2a22, 0], ['log', 0x6a4529, 0x2f5f8a, 0x39424a, 0], ['chalet', 0x6d4a30, 0xd8cdb6, 0x46352c, 0], ['barn', 0x5a4634, 0xcfc6b4, 0x3d4449, 1],
];
const SIZE = { log: [7.2, 5.2], dacha: [6.6, 5], chalet: [7.2, 6], stone: [8, 5.4], aframe: [7, 6], barn: [8, 5.6] };

/** Where every house stands and how it looks. Pure data. */
export const HOUSES = [...VILLAGE.map(([x, z, a]) => ({ x, z, a })), ...CABINS.map(([i, lat]) => {
  const k = track.wrap(i);
  return { x: track.x[k] - track.tz[k] * lat, z: track.z[k] + track.tx[k] * lat, a: -Math.atan2(track.tz[k], track.tx[k]) };
})].map((h, n) => {
  const [type, wall, trim, roof, flip] = LOOKS[n % LOOKS.length], [L, D] = SIZE[type], angle = h.a + (flip ? PI : 0), c = Math.cos(angle), s = Math.sin(angle);
  const at = (x, z) => [h.x + x * c + z * s, h.z - x * s + z * c];
  let top = -1e9, low = 1e9;
  for (const x of [-L / 2, 0, L / 2]) for (const z of [-D / 2, 0, D / 2]) { const y = ground(...at(x, z)).y; top = Math.max(top, y); low = Math.min(low, y); }
  return { ...h, angle, type, wall, trim, roof, L, D, y: top + 0.12, sink: top - low + 0.7, seed: 11 + n * 17, at };
});
/** Circles along the length of each house. */
export const houseObstacles = () => HOUSES.flatMap(({ L, D, at }) => { const r = D / 2 + 0.1, n = 3; return Array.from({ length: n }, (_, i) => { const [x, z] = at((i / (n - 1) - 0.5) * (L - D), 0); return { x, z, r }; }); });
const CHIMNEY = { log: [2, -0.9, 5.5], dacha: [-1.7, 0.7, 5.7], chalet: [1.9, 0.9, 7.6], stone: [2.6, 0.6, 5.9], aframe: [-2.0, 0.9, 6.4] };
/** Smoke rises here, in world space. */
export const chimneys = () => HOUSES.filter((h) => CHIMNEY[h.type]).map((h) => { const [x, z, y] = CHIMNEY[h.type]; const [X, Z] = h.at(x, z); return [X, h.y + y + 0.15, Z]; });

const col = new T.Color(), X = new T.Vector3(), M = new T.Matrix4(), Q = new T.Quaternion(), E = new T.Euler();

/** Collects parts of one house. Texture coordinates are metres on the face of each part. */
class Yard {
  constructor(seed) { this.parts = []; this.rand = rng(seed); this.tone = 1; }
  put(geo, kind, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
    const g = geo.index ? geo.toNonIndexed() : geo.clone(), p = g.attributes.position, n = g.attributes.normal, N = p.count, uv = new Float32Array(N * 2), c = new Float32Array(N * 4), shift = this.rand() * 7;
    col.set(color);
    const own = kind === K.glass || kind === K.log || kind === K.end;
    for (let i = 0; i < N; i++) {
      if (own && g.attributes.uv) { uv[i * 2] = g.attributes.uv.getX(i); uv[i * 2 + 1] = g.attributes.uv.getY(i); } else {
        const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
        const [u, v] = ax > ay && ax > az ? [p.getZ(i), p.getY(i)] : ay > az ? [p.getX(i), p.getZ(i)] : [p.getX(i), p.getY(i)];
        uv[i * 2] = u + shift; uv[i * 2 + 1] = v;
      }
      c.set([col.r, col.g, col.b, kind], i * 4);
    }
    g.setAttribute('uv', new T.BufferAttribute(uv, 2)); g.setAttribute('tint', new T.BufferAttribute(c, 4));
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', 'tint'].includes(k)) g.deleteAttribute(k);
    this.parts.push(g.applyMatrix4(M.compose(X.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz)), new T.Vector3(1, 1, 1))));
    return this;
  }
  box(kind, color, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) { return this.put(new T.BoxGeometry(w, h, d), kind, color, x, y, z, rx, ry, rz); }
  /** Log or pole along x, with a grain that follows it. */
  pole(color, x, y, z, len, r, ry = 0, rz = 0, sides = 10) {
    const g = new T.CylinderGeometry(r, r * 0.96, len, sides, 1, true).rotateZ(PI / 2), uv = g.attributes.uv, off = this.rand() * 9;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i) * len + off, uv.getX(i) * r * 2 * PI);
    this.put(g, K.log, color, x, y, z, 0, ry, rz);
    for (const s of [-1, 1]) { const e = new T.CircleGeometry(r, sides).rotateY((s * PI) / 2).translate((s * len) / 2, 0, 0); this.put(e, K.end, color, x, y, z, 0, ry, rz); }
    return this;
  }
  /** Prism with the outline [(z, y)...] stretched along x. */
  prism(kind, color, outline, len, x = 0) {
    const s = new T.Shape(outline.map(([z, y]) => new T.Vector2(-z, y)));
    return this.put(new T.ExtrudeGeometry(s, { depth: len, bevelEnabled: false }).rotateY(PI / 2).translate(-len / 2, 0, 0), kind, color, x, 0, 0);
  }

  /**
   * A framed window. dir: 0 +z, 1 +x, 2 -z, 3 -x. (a, y) is its centre along the wall, d the wall distance.
   */
  window(dir, a, y, d, w, h, { trim, shutters = null, cross = [2, 2], lit = this.rand(), sill = true, arch = false }) {
    const ry = [0, PI / 2, PI, -PI / 2][dir], c = Math.cos(ry), s = Math.sin(ry);
    const at = (u, v, out, bw, bh, bd, kind, color, rz = 0) => this.box(kind, color, u * c + (d + out) * s, y + v, -u * s + (d + out) * c, bw, bh, bd, 0, ry, rz);
    const u = dir === 0 || dir === 3 ? a : -a, f = 0.085;
    const g = new T.PlaneGeometry(w, h); this.put(g, K.glass, new T.Color(lit, w / 3, h / 3), u * c + (d + 0.012) * s, y, -u * s + (d + 0.012) * c, 0, ry);
    at(u - w / 2 - f / 2, 0, 0.03, f, h + f * 2, 0.09, K.board, trim); at(u + w / 2 + f / 2, 0, 0.03, f, h + f * 2, 0.09, K.board, trim);
    at(u, h / 2 + f / 2, 0.035, w + f * 2.6, f * 1.2, 0.11, K.board, trim); at(u, -h / 2 - f / 2, 0.05, w + f * 3, f, 0.17, K.board, trim);
    for (let i = 1; i < cross[0]; i++) at(u - w / 2 + (w * i) / cross[0], 0, 0.03, 0.04, h, 0.045, K.paint, trim);
    for (let i = 1; i < cross[1]; i++) at(u, -h / 2 + (h * i) / cross[1], 0.03, w, 0.036, 0.045, K.paint, trim);
    if (sill) this.drift(u * c + (d + 0.1) * s, y - h / 2 - 0.005, -u * s + (d + 0.1) * c, w + 0.2, 0.17, 0.08, ry);
    if (arch) { at(u, h / 2 + 0.2, 0.04, w * 0.72, 0.13, 0.09, K.board, trim); at(u, h / 2 + 0.31, 0.04, w * 0.36, 0.1, 0.09, K.board, trim); }
    if (shutters !== null) for (const k of [-1, 1]) { at(u + k * (w * 0.75 + f + 0.03), 0, 0.035, w / 2, h + 0.06, 0.045, K.board, shutters); for (const v of [-0.32, 0.32]) at(u + k * (w * 0.75 + f + 0.03), v * h, 0.065, w / 2 - 0.03, 0.055, 0.025, K.paint, trim); }
    return this;
  }
  door(dir, a, d, { color, trim, w = 0.95, h = 2.02, y = 0, glass = true }) {
    const ry = [0, PI / 2, PI, -PI / 2][dir], c = Math.cos(ry), s = Math.sin(ry), u = dir === 0 || dir === 3 ? a : -a;
    const at = (q, v, out, bw, bh, bd, kind, tint) => this.box(kind, tint, (u + q) * c + (d + out) * s, y + v, -(u + q) * s + (d + out) * c, bw, bh, bd, 0, ry);
    at(0, h / 2, 0.02, w, h, 0.07, K.board, color);
    for (const k of [-1, 1]) at(k * (w / 2 + 0.05), h / 2, 0.04, 0.11, h + 0.1, 0.12, K.board, trim); at(0, h + 0.05, 0.045, w + 0.28, 0.12, 0.14, K.board, trim);
    for (const v of [0.35, 0.95]) at(0, v, 0.062, w * 0.66, 0.42, 0.02, K.board, color);
    if (glass) this.put(new T.PlaneGeometry(w * 0.5, 0.42), K.glass, new T.Color(0.8, w / 6, 0.14), u * c + (d + 0.062) * s, y + 1.62, -u * s + (d + 0.062) * c, 0, ry);
    at(w * 0.38, 1.02, 0.09, 0.03, 0.14, 0.06, K.paint, 0xb9a36a);
    at(w * 0.95, 1.95, 0.12, 0.13, 0.2, 0.13, K.lamp, 0xffc070); at(w * 0.95, 2.08, 0.1, 0.18, 0.04, 0.2, K.paint, 0x202428);
    return this;
  }
  /** Small pillow of snow on a ledge. */
  drift(x, y, z, w, d, h, ry = 0) { return this.put(pillow(w, d, h, this.rand() * 40), K.snow, 0xffffff, x, y, z, 0, ry); }

  chimney(kind, color, x, z, from, top) {
    const h = top - from; this.box(kind, color, x, from + h / 2, z, 0.62, h, 0.62); this.box(kind, color, x, top - 0.06, z, 0.78, 0.14, 0.78);
    this.box(K.paint, 0x0d0d0e, x, top + 0.02, z, 0.36, 0.04, 0.36); for (const s of [-1, 1]) this.drift(x + s * 0.29, top, z, 0.2, 0.76, 0.1);
    return this;
  }
  /** Straight ladder, woodpile, barrel, bench: things left around a lived-in house. */
  woodpile(x, z, len, ry) {
    const c = Math.cos(ry), s = Math.sin(ry), r = this.rand;
    for (let row = 0; row < 6; row++) for (let i = 0; i < Math.floor(len / 0.17) - (row % 2); i++) { const u = -len / 2 + 0.09 + i * 0.17 + (row % 2) * 0.085, R = 0.07 + r() * 0.022; this.pole([0x8a6240, 0x7a5333, 0x9a7450][Math.floor(r() * 3)], x + u * c, 0.1 + row * 0.148, z - u * s, 0.42, R, ry + PI / 2, 0, 7); }
    for (const k of [-1, 1]) this.box(K.board, 0x4b382a, x + (k * (len / 2 + 0.06)) * c, 0.6, z - (k * (len / 2 + 0.06)) * s, 0.08, 1.35, 0.5, 0, ry);
    this.box(K.board, 0x4b382a, x, 1.2, z, len + 0.4, 0.05, 0.7, 0.1, ry); this.drift(x, 1.22, z, len + 0.36, 0.66, 0.2, ry); return this;
  }
  barrel(x, z) { const g = new T.LatheGeometry([[0, 0], [0.23, 0], [0.29, 0.22], [0.3, 0.42], [0.29, 0.62], [0.23, 0.84], [0, 0.84]].map((p) => new T.Vector2(...p)), 16); this.put(g, K.board, 0x5d4430, x, 0, z); for (const y of [0.16, 0.66]) this.put(new T.CylinderGeometry(0.292, 0.292, 0.05, 18, 1, true), K.paint, 0x33373b, x, y, z); return this.drift(x, 0.83, z, 0.52, 0.52, 0.16); }
  bench(x, z, ry) { this.box(K.board, 0x6d4d33, x, 0.45, z, 1.5, 0.06, 0.38, 0, ry); for (const k of [-0.6, 0.6]) this.box(K.board, 0x5b3f2a, x + k * Math.cos(ry), 0.2, z - k * Math.sin(ry), 0.08, 0.5, 0.34, 0, ry); return this.drift(x, 0.48, z, 1.45, 0.36, 0.12, ry); }

  /**
   * Gabled roof along x. half: half span of the walls, eave: wall height, rise: ridge above the eave.
   */
  roof({ L, half, eave, rise, over = 0.55, end = 0.5, kind, color, trim, snow = 0.26, lace = false, hold = 1 }) {
    const tan = rise / half, run = half + over, slope = Math.hypot(run, run * tan), ang = Math.atan(tan), len = L + end * 2, ridge = eave + rise + 0.09;
    for (const s of [-1, 1]) {
      const cy = ridge - (run / 2) * tan, cz = (s * run) / 2;
      this.box(K.board, 0x5d4531, 0, cy - 0.075, cz, len - 0.04, 0.07, slope, s * ang); this.box(kind, color, 0, cy, cz, len, 0.07, slope, s * ang);
      for (const e of [-1, 1]) this.box(K.board, trim, e * (len / 2 + 0.02), cy - 0.05, cz, 0.05, 0.24, slope + 0.05, s * ang); // barge boards
      this.box(K.board, trim, 0, ridge - run * tan - 0.07, s * (run + 0.01), len, 0.17, 0.05);
      const n = Math.round(len / 0.72); for (let i = 0; i <= n; i++) this.box(K.board, 0x4f3a29, -len / 2 + 0.12 + (i * (len - 0.24)) / n, ridge - (half + over / 2) * tan - 0.17, s * (half + over / 2), 0.09, 0.14, over + 0.1, s * ang);
      if (lace) { const m = Math.round(len / 0.24); for (let i = 0; i < m; i++) this.put(new T.CircleGeometry(0.115, 5, PI, PI), K.paint, trim, -len / 2 + (i + 0.5) * (len / m), ridge - run * tan - 0.15, s * (run + 0.038), 0, s < 0 ? PI : 0); }
      const icicles = Math.round(len * 2.6);
      for (let i = 0; i < icicles; i++) { const h = 0.08 + 0.5 * this.rand() ** 3, x = (this.rand() - 0.5) * (len - 0.2); this.put(new T.ConeGeometry(0.012 + h * 0.045, h, 5, 1, true).rotateX(PI), K.ice, 0xcfe4f2, x, ridge - run * tan - 0.14 - h / 2, s * (run + 0.03)); }
    }
    this.put(blanket(len + 0.1, (run + 0.1) * hold, ridge + 0.05, tan, snow, this.rand() * 50), K.snow, 0xffffff);
    return this;
  }
  build(material) { const m = new T.Mesh(mergeGeometries(this.parts), material); m.castShadow = m.receiveShadow = true; return m; }
}

/** Snow lying over both slopes, thick in the middle and rounded off at every edge. */
function blanket(len, run, ridge, tan, h, seed) {
  return sheet(26, 24, (u, v) => {
    const x = (u - 0.5) * len, z = (v - 0.5) * 2 * run, e = Math.min((0.5 - Math.abs(u - 0.5)) * len, run - Math.abs(z)), edge = Math.sqrt(Math.min(1, Math.max(0, e) / 0.3) * (2 - Math.min(1, Math.max(0, e) / 0.3)));
    const slump = 1 + 0.35 * (Math.abs(z) / run) ** 2; // it creeps down towards the eaves
    return [x + noise2(z * 1.3, seed) * 0.05, ridge - Math.sqrt(z * z + 0.02) * tan + edge * h * slump * (0.88 + 0.3 * noise2(x * 0.7 + seed, z * 0.9)) - (1 - edge) * 0.05, z * (1 + 0.012 * noise2(x * 1.7, seed + 5))];
  });
}
const pillow = (w, d, h, seed) => sheet(8, 5, (u, v) => { const a = Math.min(1, Math.min(u, 1 - u) * 6), b = Math.min(1, Math.min(v, 1 - v) * 3.2); return [(u - 0.5) * w, Math.sqrt(a * b) * h * (0.85 + 0.3 * noise2(u * 3 + seed, v * 2)), (v - 0.5) * d]; });
function sheet(nu, nv, f) {
  const pos = [], idx = [];
  // denser towards the rim, where the curvature is
  const ease = (t) => 0.5 - 0.5 * Math.cos(PI * t);
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) pos.push(...f(0.45 * ease(i / nu) + 0.55 * (i / nu), 0.4 * ease(j / nv) + 0.6 * (j / nv)));
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
const gable = (half, eave, rise) => [[-half, eave], [half, eave], [0, eave + rise]];

// ---------- the six kinds

const BUILD = {
  /** Round logs with crossed corners and a covered porch. */
  log(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, r = 0.165, n = 9, eave = n * 0.3 + 0.1, rise = 2.1;
    y.box(K.stone, 0x8b8780, 0, -sink / 2 + 0.05, 0, L + 0.1, sink + 0.1, D + 0.1); y.box(K.board, 0x2b1d14, 0, eave / 2, 0, L - 0.25, eave, D - 0.25);
    for (let i = 0; i < n; i++) for (const s of [-1, 1]) { const t = y.rand() * 0.16 + 0.92, c = col.set(wall).multiplyScalar(t).getHex(); y.pole(c, 0, 0.18 + i * 0.3, s * (half - 0.08), L + 0.62 + y.rand() * 0.1, r); y.pole(c, s * (L / 2 - 0.08), 0.33 + i * 0.3, 0, D + 0.62 + y.rand() * 0.1, r, PI / 2); }
    y.prism(K.board, wall, gable(half - 0.02, eave - 0.05, rise), L - 0.12);
    y.roof({ L, half, eave, rise, over: 0.75, end: 0.7, kind: K.shingle, color: roof, trim: 0x4a3626, snow: 0.34 });
    for (const x of [-2, 0.2]) y.window(0, x, 1.55, half + 0.06, 0.95, 0.95, { trim, shutters: trim });
    y.window(2, 1.9, 1.55, half + 0.06, 1.05, 0.95, { trim, shutters: trim }); y.window(1, 0.2, 1.55, L / 2 + 0.06, 0.95, 0.95, { trim }); y.window(3, 0, 3.35, L / 2 - 0.05, 0.7, 0.62, { trim }); y.window(1, 0, 3.35, L / 2 - 0.05, 0.7, 0.62, { trim, lit: 0.1 });
    // porch at the back-left corner of the front
    y.door(2, -1.7, half + 0.05, { color: 0x4a2f1d, trim });
    const px = -1.7, pz = -half - 0.85; y.box(K.board, 0x6b4d34, px, -0.02, pz, 3, 0.12, 1.7); y.box(K.stone, 0x8b8780, px, -0.6, pz, 2.8, 1.1, 1.5);
    for (const k of [-1.35, 1.35]) { y.pole(wall, px + k, 1.2, pz - 0.7, 2.4, 0.085, 0, PI / 2); y.pole(wall, px + k, 0.75, pz, 1.5, 0.05, PI / 2); y.pole(wall, px + k, 0.4, pz, 1.5, 0.05, PI / 2); }
    y.box(K.shingle, roof, px, 2.52, pz + 0.0, 3.4, 0.09, 2, -0.2); y.drift(px, 2.55, pz, 3.4, 2.0, 0.24);
    y.box(K.board, 0x6b4d34, px, -0.2, pz - 1.0, 1.3, 0.12, 0.4);
    y.chimney(K.stone, 0x8f8a82, ...CHIMNEY.log.slice(0, 2), 3.3, CHIMNEY.log[2]); y.woodpile(2.0, half + 0.6, 2.2, 0); y.barrel(-L / 2 - 0.55, -1.4);
  },
  /** Painted clapboard, carved white trim, attic window. */
  dacha(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, eave = 2.75, rise = 2.35;
    y.box(K.brick, 0x9a5a42, 0, -sink / 2 + 0.15, 0, L + 0.06, sink + 0.3, D + 0.06); y.box(K.clap, wall, 0, eave / 2 + 0.15, 0, L, eave - 0.3, D); y.prism(K.board, wall, gable(half, eave, rise), L);
    for (const a of [-1, 1]) for (const b of [-1, 1]) y.box(K.board, trim, a * (L / 2 + 0.01), eave / 2 + 0.15, b * (half + 0.01), 0.17, eave - 0.3, 0.17);
    for (const s of [-1, 1]) { y.box(K.board, trim, 0, 0.32, s * (half + 0.02), L, 0.13, 0.07); y.box(K.board, trim, s * (L / 2 + 0.02), eave, 0, 0.07, 0.15, D + 0.1); }
    y.roof({ L, half, eave, rise, over: 0.5, end: 0.45, kind: K.metal, color: roof, trim, snow: 0.22, lace: true });
    const sh = col.set(wall).multiplyScalar(0.55).getHex();
    for (const x of [-2, 0, 2]) y.window(0, x, 1.62, half, 0.82, 1.2, { trim, arch: true, cross: [2, 3], shutters: x ? null : sh });
    y.window(2, 1.9, 1.62, half, 0.82, 1.2, { trim, arch: true, cross: [2, 3], shutters: sh }); for (const k of [1, 3]) { y.window(k, 0.9, 1.62, L / 2, 0.82, 1.2, { trim, arch: true, cross: [2, 3] }); y.window(k, 0, 3.55, L / 2, 0.8, 0.95, { trim, arch: true }); }
    // glazed veranda with its own roof
    const vx = -1.35, vd = 1.45, vz = -half - vd / 2; y.box(K.brick, 0x9a5a42, vx, -0.4, vz, 3.1, 1.3, vd); y.box(K.board, wall, vx, 0.62, vz, 3, 0.8, vd);
    y.window(2, vx - 0.72, 1.62, half + vd, 1.3, 1.1, { trim, cross: [4, 2], lit: 0.75, sill: false }); y.door(2, vx + 0.82, half + vd, { color: trim, trim: wall, h: 1.98, y: 0.22 });
    for (const s of [-1, 1]) y.window(s > 0 ? 1 : 3, vz, 1.62, 1.5 + s * vx, 1.05, 1.1, { trim, cross: [3, 2], lit: 0.75, sill: false });
    y.box(K.board, trim, vx, 2.3, vz, 3.1, 0.2, vd + 0.06); y.box(K.metal, roof, vx, 2.52, vz - 0.08, 3.5, 0.07, vd + 0.5, -0.2); y.drift(vx, 2.55, vz - 0.05, 3.5, vd + 0.45, 0.22);
    for (let i = 0; i < 2; i++) y.box(K.board, 0x7d6045, vx + 0.82, 0.02 - i * 0.2, -half - vd - 0.25 - i * 0.28, 1.2, 0.1, 0.32);
    y.chimney(K.brick, 0x9c4f3a, ...CHIMNEY.dacha.slice(0, 2), 3.6, CHIMNEY.dacha[2]); y.bench(2.3, -half - 0.45, 0); y.barrel(L / 2 + 0.5, half - 0.5);
  },
  /** Stone ground floor, timber upstairs with a balcony under a wide roof. */
  chalet(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, eave = 4.6, rise = 2.0;
    y.box(K.stone, 0xa39a8c, 0, 1.2 - sink / 2, 0, L, 2.4 + sink, D); y.box(K.clap, wall, 0, 3.5, 0, L + 0.16, 2.3, D + 0.16); y.prism(K.board, wall, gable(half + 0.08, eave, rise + 0.05), L + 0.16); y.box(K.board, 0x3d2a1c, 0, 2.42, 0, L + 0.3, 0.2, D + 0.3);
    y.roof({ L, half: half + 0.08, eave, rise, over: 1.0, end: 1.15, kind: K.shingle, color: roof, trim: 0x3d2a1c, snow: 0.36 });
    const green = 0x2f5b45;
    for (const s of [0, 2]) { for (const x of [-2.3, 2.3]) y.window(s, x, 1.45, half, 0.95, 1.05, { trim, shutters: green }); for (const x of [-2.2, 0, 2.2]) y.window(s, x, 3.6, half + 0.08, 0.9, 1.1, { trim, shutters: green }); }
    y.door(2, 0, half, { color: 0x5a2f1c, trim, w: 1.05 });
    for (const k of [1, 3]) {
      const s = k === 1 ? 1 : -1, X0 = s * (L / 2 + 0.6); y.window(k, -1.5, 1.45, L / 2, 0.95, 1.05, { trim, shutters: green }); y.window(k, 1.5, 1.45, L / 2, 0.95, 1.05, { trim, shutters: green });
      y.door(k, 0, L / 2 + 0.08, { color: green, trim, y: 2.52 }); y.window(k, -1.7, 3.6, L / 2 + 0.08, 0.9, 1.1, { trim }); y.window(k, 1.7, 3.6, L / 2 + 0.08, 0.9, 1.1, { trim }); y.window(k, 0, 5.35, L / 2 + 0.08, 0.8, 0.7, { trim });
      y.box(K.board, 0x5b4029, X0, 2.46, 0, 1.15, 0.1, D); y.box(K.board, 0x4a3322, X0 + s * 0.53, 3.42, 0, 0.09, 0.1, D); y.box(K.board, 0x4a3322, X0 + s * 0.53, 2.66, 0, 0.07, 0.08, D);
      for (let i = 0; i <= 24; i++) y.box(K.board, i % 2 ? 0x6b4a30 : 0x5b4029, X0 + s * 0.53, 3.04, -half + 0.06 + (i * (D - 0.12)) / 24, 0.035, 0.72, 0.14); y.drift(X0 + s * 0.53, 3.46, 0, 0.14, D, 0.08);
      for (const z of [-half + 0.1, 0, half - 0.1]) y.box(K.board, 0x4a3322, X0, 2.34, z, 1.2, 0.15, 0.12).box(K.board, 0x4a3322, X0 + s * 0.5, 3.7, z, 0.1, 2.4, 0.1);
    }
    y.chimney(K.stone, 0x9b9286, ...CHIMNEY.chalet.slice(0, 2), 5.4, CHIMNEY.chalet[2]); y.woodpile(-2.2, half + 0.55, 2.0, 0); y.bench(1.9, -half - 0.4, 0);
  },
  /** Mountain-village house: cut stone and a glazed wooden gallery (şüşəbənd). */
  stone(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, eave = 3.0, rise = 1.7;
    y.box(K.stone, wall, 0, eave / 2 - sink / 2, 0, L, eave + sink, D); y.prism(K.stone, wall, gable(half, eave, rise), L);
    for (const a of [-1, 1]) for (const b of [-1, 1]) for (let i = 0; i < 7; i++) y.box(K.plaster, 0xcfc6b4, a * (L / 2 - 0.12), 0.2 + i * 0.42, b * (half - 0.12), i % 2 ? 0.46 : 0.32, 0.38, i % 2 ? 0.32 : 0.46); // quoins
    y.roof({ L, half, eave, rise, over: 0.6, end: 0.4, kind: K.metal, color: roof, trim, snow: 0.24 });
    for (const x of [-2.7, -0.9, 0.9, 2.7]) { y.window(0, x, 1.65, half, 0.85, 1.3, { trim, cross: [2, 3] }); y.box(K.plaster, 0xcfc6b4, x, 2.5, half + 0.02, 1.25, 0.24, 0.1); }
    for (const k of [1, 3]) { y.window(k, 1.2, 1.65, L / 2, 0.85, 1.3, { trim, cross: [2, 3] }); y.window(k, -1.2, 1.65, L / 2, 0.85, 1.3, { trim, cross: [2, 3] }); y.window(k, 0, 3.6, L / 2, 0.6, 0.6, { trim }); }
    const gd = 1.35, gz = -half - gd / 2, gl = L - 1.2; y.box(K.stone, wall, 0, -0.35, gz, gl, 1.1, gd); y.box(K.board, trim, 0, 0.55, gz, gl, 0.7, gd);
    for (let i = 0; i < 5; i++) { const x = -gl / 2 + (i + 0.5) * (gl / 5); if (i === 2) y.door(2, x, half + gd, { color: 0x6d4527, trim, w: 0.9, y: 0.2, h: 2 }); else y.window(2, x, 1.62, half + gd, gl / 5 - 0.24, 1.35, { trim, cross: [3, 3], lit: 0.7, sill: false }); }
    for (const s of [-1, 1]) { y.window(s > 0 ? 1 : 3, gz, 1.62, gl / 2, 0.95, 1.35, { trim, cross: [2, 3], lit: 0.7, sill: false }); }
    y.box(K.board, trim, 0, 2.42, gz, gl + 0.1, 0.22, gd + 0.08); y.box(K.metal, roof, 0, 2.66, gz - 0.1, gl + 0.5, 0.07, gd + 0.55, -0.16); y.drift(0, 2.69, gz - 0.1, gl + 0.5, gd + 0.5, 0.2);
    for (let i = 0; i < 2; i++) y.box(K.stone, 0x9d978c, 0, 0.0 - i * 0.2, -half - gd - 0.3 - i * 0.3, 1.5, 0.2, 0.4);
    y.chimney(K.plaster, 0xc9c0b0, ...CHIMNEY.stone.slice(0, 2), 3.5, CHIMNEY.stone[2]); y.woodpile(L / 2 + 0.55, 0.9, 1.9, PI / 2); y.barrel(-L / 2 - 0.5, 1.6);
  },
  /** Steep roof down to the snow, glass front. */
  aframe(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, rise = 5.4, tan = rise / half;
    y.box(K.stone, 0x8b8780, 0, -sink / 2 + 0.06, 0, L, sink + 0.12, D - 0.3); y.prism(K.board, wall, gable(half - 0.12, 0.1, rise - 0.25), L - 0.5);
    y.roof({ L, half, eave: 0.1, rise, over: 0.12, end: 0.35, kind: K.metal, color: roof, trim: 0x4a3322, snow: 0.17, hold: 0.56 }); // too steep: the lower half has already slid off
    const face = L / 2 - 0.25, tri = (y0, y1, z0, z1, lit) => { // glass between the rafters
      for (const s of [-1, 1]) { const g = new T.BufferGeometry(), e = (h) => (half - 0.35) - (h - 0.1) / tan, zi = z0 * s, a = [[zi, y0], [Math.min(z1, e(y0)) * s, y0], [Math.min(z1, e(y1)) * s, y1], [Math.min(z0, e(y1)) * s, y1]];
        const q = s > 0 ? [0, 2, 1, 0, 3, 2] : [0, 1, 2, 0, 2, 3]; g.setAttribute('position', new T.Float32BufferAttribute(q.flatMap((i) => [face + 0.02, a[i][1], a[i][0]]), 3)); g.setAttribute('uv', new T.Float32BufferAttribute(q.flatMap((i) => [Math.abs(a[i][0]) / (half), (a[i][1] - y0) / (y1 - y0)]), 2)); g.computeVertexNormals(); y.put(g, K.glass, new T.Color(lit, 0.5, 0.4)); }
    };
    tri(0.35, 2.3, 0.62, 2.4, 0.85); tri(2.5, 4.5, 0.05, 1.9, 0.7); y.door(1, 0, face, { color: 0x3a2a1e, trim: 0x4a3322, w: 1.0, y: 0.1 });
    for (const z of [-1.25, 1.25]) y.box(K.board, 0x4a3322, face + 0.04, 1.3, z, 0.08, 2.0, 0.09); y.box(K.board, 0x4a3322, face + 0.04, 2.4, 0, 0.1, 0.17, 3.0); y.box(K.board, 0x4a3322, face + 0.04, 3.4, 0, 0.09, 2.0, 0.1);
    y.window(3, 0, 1.5, L / 2 - 0.25, 1.1, 1.0, { trim }); y.window(3, 0, 3.4, L / 2 - 0.25, 0.8, 0.7, { trim });
    y.box(K.board, 0x74563b, L / 2 + 0.75, 0.0, 0, 1.6, 0.12, D - 0.9); y.box(K.stone, 0x8b8780, L / 2 + 0.75, -0.5, 0, 1.4, 0.9, D - 1.2); // deck
    for (const s of [-1, 1]) { for (const x of [0.15, 0.75, 1.45]) y.box(K.board, 0x4a3322, L / 2 + x, 0.5, s * (half - 0.5), 0.08, 1.0, 0.08); y.box(K.board, 0x4a3322, L / 2 + 0.75, 1.0, s * (half - 0.5), 1.6, 0.07, 0.11); y.drift(L / 2 + 0.75, 1.03, s * (half - 0.5), 1.6, 0.13, 0.08); }
    y.chimney(K.paint, 0x2a2e33, ...CHIMNEY.aframe.slice(0, 2), 3.0, CHIMNEY.aframe[2]); y.bench(L / 2 + 0.55, 1.5, PI / 2); y.woodpile(-L / 2 - 0.45, 0, 1.8, PI / 2);
  },
  /** Working barn with a gambrel roof, braced doors and a hay loft. */
  barn(y, { L, D, wall, trim, roof, sink }) {
    const half = D / 2, eave = 2.7, k = half * 0.62, mid = eave + 1.75, top = eave + 2.6;
    y.box(K.stone, 0x86827b, 0, -sink / 2 + 0.2, 0, L + 0.06, sink + 0.4, D + 0.06); y.box(K.board, wall, 0, eave / 2 + 0.2, 0, L, eave - 0.4, D); y.prism(K.board, wall, [[-half, eave], [half, eave], [k, mid], [0, top], [-k, mid]], L);
    for (const s of [-1, 1]) for (const [z0, y0, z1, y1, over] of [[half + 0.35, eave - 0.45, k, mid + 0.06, 0], [k, mid + 0.06, 0, top + 0.08, 0]]) { const dz = z0 - z1, dy = y1 - y0, len = Math.hypot(dz, dy), a = Math.atan2(dy, dz); y.box(K.metal, roof, 0, (y0 + y1) / 2, (s * (z0 + z1)) / 2, L + 0.9, 0.08, len + 0.06, s * a); for (const e of [-1, 1]) y.box(K.board, trim, e * (L / 2 + 0.47), (y0 + y1) / 2 - 0.05, (s * (z0 + z1)) / 2, 0.05, 0.2, len + 0.08, s * a); }
    y.put(blanket(L + 0.95, k + 0.16, top + 0.12, (top - mid) / k, 0.3, 3), K.snow, 0xffffff); for (const s of [-1, 1]) y.drift(0, eave - 0.5, s * (half + 0.36), L + 0.8, 0.3, 0.2);
    for (const e of [1, 3]) {
      const s = e === 1 ? 1 : -1, x = s * (L / 2 + 0.04); for (const z of [-0.78, 0.78]) { y.box(K.board, col.set(wall).multiplyScalar(0.8).getHex(), x, 1.3, z, 0.08, 2.4, 1.5); for (const v of [0.15, 1.3, 2.45]) y.box(K.board, trim, x + s * 0.05, v, z, 0.04, 0.14, 1.5); for (const q of [-1, 1]) y.box(K.board, trim, x + s * 0.05, 0.72 + (q > 0 ? 1.15 : 0), z, 0.035, 0.12, 1.75, q * 0.62); for (const q of [-0.7, 0.7]) y.box(K.board, trim, x + s * 0.05, 1.3, z + q, 0.04, 2.4, 0.13); }
      y.box(K.paint, 0x33373c, x + s * 0.1, 2.66, 0, 0.05, 0.09, 3.9); y.box(K.board, trim, x, 3.75, 0, 0.09, 1.15, 1.15); y.box(K.board, 0x2a1d15, x + s * 0.03, 3.75, 0, 0.08, 0.95, 0.95); y.box(K.board, 0x4a3424, x + s * 0.5, top - 0.25, 0, 1.2, 0.14, 0.14);
      y.box(K.lamp, 0xffc070, x + s * 0.2, 2.95, 0, 0.14, 0.12, 0.2); y.box(K.paint, 0x24282c, x + s * 0.2, 3.04, 0, 0.34, 0.05, 0.36);
    }
    for (const s of [0, 2]) for (const v of [-2.6, 0, 2.6]) y.window(s, v, 1.75, half, 0.8, 0.6, { trim, lit: v ? 0.05 : 0.55 });
    y.woodpile(-1.6, half + 0.55, 2.6, 0); y.barrel(L / 2 + 0.6, -2.2); y.barrel(L / 2 + 1.15, -1.95);
  },
};

function material() {
  const mat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 });
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, coverU, { uDay: DAY, uNoise: fx.noise, uNormal: fx.normal, uRough: fx.rough, uAO: fx.ao });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 tint; varying vec4 vTint; varying vec2 vMetre; varying vec3 vHouse, vUpN; uniform vec4 uCoverAt;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = tint; vMetre = uv; vHouse = position; vUpN = normal;\nif (abs(tint.a - 7.0) < 0.1) transformed.y += uCoverAt.z * 0.9 * smoothstep(0.1, 0.6, normal.y);');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec4 vTint; varying vec2 vMetre; varying vec3 vHouse, vUpN; uniform vec4 uCoverAt; uniform float uDay, uNoise, uNormal, uRough, uAO;
        ${GLSL_NOISE}
        float hRough = 0.9; vec3 hGlow = vec3(0.0); float hSnow = 0.0;
        vec2 h_cell(vec2 p){ vec2 n = floor(p), f = fract(p); float a = 8.0, b = 8.0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 g = vec2(float(i), float(j)); vec2 o = 0.15 + 0.7 * vec2(sc_hash(n + g), sc_hash(n + g + 17.3)); vec2 r = abs(g + o - f); float d = max(r.x, r.y) * 0.6 + length(r) * 0.4; if (d < a) { b = a; a = d; } else if (d < b) b = d; } return vec2(b - a, a); }
        // surface height in metres. The colour side reads the same patterns
        float h_board(vec2 p, float w){ float x = p.x / w, f = abs(fract(x) - 0.5) * 2.0; return -0.012 * smoothstep(0.88, 0.99, f) + 0.0022 * sc_noise(vec2(p.x * 70.0, p.y * 3.0 + floor(x) * 7.0)); }
        float h_bump(int k, vec2 p){
          if (k == 2) return h_board(p, 0.15);
          if (k == 3) { float y = fract(p.y / 0.16); return 0.016 * (1.0 - y) - 0.012 * smoothstep(0.1, 0.0, y) + 0.0018 * sc_noise(vec2(p.x * 3.0, p.y * 70.0)); }
          if (k == 1) return 0.006 * sc_noise(vec2(p.x * 2.2, p.y * 34.0)) + 0.003 * sc_noise(vec2(p.x * 9.0, p.y * 70.0));
          if (k == 4) { vec2 c = h_cell(p * vec2(2.3, 3.4)); return 0.03 * smoothstep(0.02, 0.2, c.x) + 0.008 * sc_noise(p * 19.0); }
          if (k == 5) { float r = floor(p.y / 0.085), x = p.x / 0.26 + 0.5 * mod(r, 2.0); vec2 e = min(vec2(fract(x), fract(p.y / 0.085)), 1.0 - vec2(fract(x), fract(p.y / 0.085))) * vec2(0.26, 0.085); return 0.009 * smoothstep(0.003, 0.012, min(e.x, e.y)) + 0.002 * sc_noise(p * 60.0); }
          if (k == 6) { float x = abs(fract(p.x / 0.42) - 0.5) * 0.42; return 0.026 * smoothstep(0.022, 0.012, x); }
          if (k == 8) { float r = floor(p.y / 0.24), x = p.x / 0.19 + sc_hash(vec2(r, 3.0)); return 0.018 * fract(-p.y / 0.24) - 0.01 * smoothstep(0.42, 0.5, abs(fract(x) - 0.5)); }
          if (k == 7) return 0.03 * sc_noise(p * 3.1) + 0.007 * sc_noise(p * 17.0);
          if (k == 9) return 0.004 * sc_noise(p * 14.0) + 0.002 * sc_noise(p * 55.0);
          return 0.0;
        }`)
      .replace('#include <color_fragment>', `
        {
          int k = int(vTint.a + 0.5); vec2 p = vMetre; vec3 c = vTint.rgb; float big = sc_fbm(p * 0.8 + 3.0), far = smoothstep(90.0, 25.0, length(vViewPosition));
          if (k == 2 || k == 3) { float id = floor(k == 2 ? p.x / 0.15 : p.y / 0.16), g = k == 2 ? sc_noise(vec2(p.x * 60.0, p.y * 2.4 + id * 9.0)) : sc_noise(vec2(p.x * 2.4 + id * 9.0, p.y * 60.0)); float f = k == 2 ? abs(fract(p.x / 0.15) - 0.5) * 2.0 : 1.0 - fract(p.y / 0.16);
            c *= (0.80 + 0.30 * sc_hash(vec2(id, 5.0))) * mix(1.0, 0.72 + 0.5 * g, far); c *= 1.0 - 0.62 * smoothstep(0.9, 0.99, f) * far; c = mix(c, vec3(dot(c, vec3(0.33))) * 1.05, 0.28 * smoothstep(0.45, 0.8, big)); hRough = 0.82; }
          else if (k == 1) { float g = sc_noise(vec2(p.x * 2.2, p.y * 34.0)), knot = smoothstep(0.86, 0.93, sc_noise(p * vec2(2.7, 9.0) + 4.0)); c *= 0.68 + 0.6 * g; c = mix(c, c * 0.35, knot); c *= 0.85 + 0.3 * big; hRough = 0.85; }
          else if (k == 13) { float r = length(p - 0.5) * 2.0; c = mix(vec3(0.42, 0.28, 0.16), vec3(0.24, 0.15, 0.08), 0.5 + 0.5 * sin(r * 34.0 + 3.0 * sc_noise(p * 6.0))); c *= 1.0 - 0.6 * smoothstep(0.86, 0.97, r); }
          else if (k == 4) { vec2 q = p * vec2(2.3, 3.4), v = h_cell(q); float id = sc_noise(floor(q + 0.5) * 0.37 + 8.0); c *= 0.66 + 0.55 * id + 0.22 * (sc_noise(p * 21.0) - 0.5); c = mix(vec3(0.40, 0.38, 0.35) * 0.8, c, smoothstep(0.02, 0.10, v.x)); hRough = 0.93; }
          else if (k == 5) { float r = floor(p.y / 0.085), x = p.x / 0.26 + 0.5 * mod(r, 2.0); vec2 f = vec2(fract(x), fract(p.y / 0.085)), e = min(f, 1.0 - f) * vec2(0.26, 0.085); c *= 0.62 + 0.62 * sc_hash(vec2(floor(x), r)); c = mix(vec3(0.42, 0.39, 0.36), c, mix(0.86, smoothstep(0.003, 0.010, min(e.x, e.y)), far)); }
          else if (k == 6) { c *= 0.86 + 0.24 * big; c = mix(c, vec3(0.24, 0.12, 0.06), 0.55 * smoothstep(0.62, 0.85, sc_fbm(p * vec2(3.0, 0.9) + 7.0))); hRough = 0.42; }
          else if (k == 8) { float r = floor(p.y / 0.24), x = p.x / 0.19 + sc_hash(vec2(r, 3.0)); c *= 0.6 + 0.65 * sc_hash(vec2(floor(x), r)); c *= 1.0 - 0.5 * smoothstep(0.42, 0.5, abs(fract(x) - 0.5)) * far; }
          else if (k == 7) { c = mix(vec3(0.58, 0.66, 0.78), vec3(0.76, 0.79, 0.84), smoothstep(0.2, 0.75, 0.6 * big + 0.4 * sc_noise(p * 5.0))) * mix(0.72, 1.0, smoothstep(0.3, 0.85, normalize(vUpN).y)); hRough = 0.95; }
          else if (k == 9) { c *= 0.82 + 0.3 * big; }
          else if (k == 11) { c = vec3(0.62, 0.78, 0.88); hRough = 0.08; }
          else if (k == 12) { hGlow = c * 5.0; }
          else if (k == 10) {
            // a room behind the glass: lamp, back wall and curtains, or a dark pane that mirrors the sky
            float on = smoothstep(0.24, 0.3, c.r), seed = fract(c.r * 91.7); vec3 view = normalize(vViewPosition);
            vec3 n0 = normalize(vNormal), tx = normalize(cross(vec3(0.0, 1.0, 0.0), n0)); vec2 q = p - vec2(dot(view, tx), view.y) / max(dot(view, n0), 0.25) * 0.22;
            vec3 room = mix(vec3(1.0, 0.56, 0.22), vec3(1.0, 0.74, 0.42), seed); float lamp = exp(-dot((q - vec2(0.3 + 0.4 * seed, 0.72)) * vec2(2.2, 2.0), (q - vec2(0.3 + 0.4 * seed, 0.72)) * vec2(2.2, 2.0)) * 2.0);
            float wall = 0.42 + 0.75 * lamp; wall *= 1.0 - 0.55 * smoothstep(0.02, 0.0, abs(q.y - 0.3 + 0.1 * seed)) - 0.4 * step(q.y, 0.3 - 0.1 * seed) * step(abs(q.x - 0.5), 0.3);
            float hang = abs(p.x - 0.5) * 2.0, cur = smoothstep(0.52 + 0.1 * p.y, 0.6 + 0.1 * p.y, hang) * step(0.35, seed + 0.2); vec3 cloth = mix(vec3(1.0, 0.82, 0.6), vec3(0.9, 0.42, 0.3), step(0.7, seed)) * (0.62 + 0.3 * sin(p.x * 95.0)) * (0.5 + 0.7 * lamp);
            hGlow = mix(room * wall, cloth * 0.8, cur * 0.85) * on * mix(2.3, 1.7, uDay);
            float frost = smoothstep(0.55, 1.15, max(abs(p.x - 0.5), abs(p.y - 0.42)) * 1.7 + 0.5 * sc_fbm(p * 7.0 + seed * 9.0) - 0.1); hGlow *= 1.0 - 0.55 * frost;
            c = mix(vec3(0.012, 0.016, 0.022), vec3(0.62, 0.72, 0.82), frost * 0.5); hRough = mix(0.06, 0.6, frost);
          }
          float up = normalize(vUpN).y;
          if (k != 10 && k != 12 && k != 7) {
            // weather: dirt low on the walls, blown snow at the foot and on every ledge
            c *= mix(1.0, 0.72 + 0.28 * smoothstep(0.0, 0.9, vHouse.y), uAO);
            float n = sc_fbm(vHouse.xz * 2.1 + vHouse.y), foot = smoothstep(0.02, -0.3, vHouse.y - n * 0.34) * 0.8, ledge = smoothstep(0.55, 0.85, up) * smoothstep(0.25, 0.6, n + 0.35 + uCoverAt.z * 2.0);
            hSnow = k == 11 ? 0.0 : max(foot, ledge); c = mix(c, vec3(0.72, 0.77, 0.85), hSnow); hRough = mix(hRough, 0.95, hSnow);
          }
          diffuseColor.rgb = mix(k == 7 ? vec3(0.86) : vTint.a > 9.5 && vTint.a < 10.5 ? vec3(0.1) : vTint.rgb, c, uNoise);
        }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.85, hRough, uRough);')
      .replace('#include <normal_fragment_maps>', `
        if (uNormal > 0.01 && length(vViewPosition) < 70.0) {
          int k = int(vTint.a + 0.5); vec2 px = dFdx(vMetre), py = dFdy(vMetre); float h = h_bump(k, vMetre);
          vec2 dh = vec2(h_bump(k, vMetre + px), h_bump(k, vMetre + py)) - h; dh *= (1.0 - hSnow) * uNormal * smoothstep(70.0, 35.0, length(vViewPosition));
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1) * faceDirection;
          float lim = 0.9 * length(sx) ; dh = clamp(dh, -lim, lim);
          if (abs(det) > 1e-12) normal = normalize(abs(det) * normal - sign(det) * (dh.x * r1 + dh.y * r2));
        }`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += hGlow;');
  };
  return mat;
}

export function buildHouses(scene) {
  const mat = material(), group = new T.Group(); scene.add(group);
  for (const h of HOUSES) {
    const y = new Yard(h.seed); BUILD[h.type](y, h);
    const m = y.build(mat); m.position.set(h.x, h.y, h.z); m.rotation.y = h.angle; group.add(m);
  }
  return group;
}
