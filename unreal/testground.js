// The test ground: a flat concrete field with ramps, snow lanes, a bumpy road and a dark hall, in the middle of the valley's mountains.
// Metres, x forward from the start, z to the right, y up. LAYOUT is the only place with sizes: the models, the map picture, Unreal and the tests read it.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { box, canvas, cyl } from '../src/parts.js';
import { ground, WORLD_SIZE } from '../src/world.js';

const PI = Math.PI, rad = (d) => (d * PI) / 180, mix = (a, b, k) => a + (b - a) * k, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const ARC = 7, KERB = 0.35, DOWN = 20; // radius of every bend, height of the side kerb, slope of the way down
const ANGLES = [[5, 24], [15, 20], [25, 16], [35, 13], [45, 11], [65, 7]]; // degrees, length of the straight part

/** A line of points bent into a road seen from the side: [x, y, slope]. The parts are ['go', length] and ['turn', to degrees]. */
function trace(x, y, parts) {
  const out = [[x, y, 0]]; let a = 0;
  for (const [kind, v] of parts) {
    if (kind === 'go') { const n = Math.max(1, Math.round(v / 2)); for (let i = 1; i <= n; i++) out.push([x + (Math.cos(a) * v * i) / n, y + (Math.sin(a) * v * i) / n, a]); }
    else { const to = rad(v), s = Math.sign(to - a), n = Math.max(2, Math.ceil(Math.abs(to - a) / rad(3))), cx = x - s * ARC * Math.sin(a), cy = y + s * ARC * Math.cos(a); for (let i = 1; i <= n; i++) { const b = mix(a, to, i / n); out.push([cx + s * ARC * Math.sin(b), cy - s * ARC * Math.cos(b), b]); } a = to; }
    [x, y] = out.at(-1);
  }
  return out;
}
/** The way down starts at the platform's end and must land exactly on the ground: its straight part is worked out from the height. */
function ramp(angle, straight, x) {
  const up = [['go', 2], ['turn', angle], ['go', straight], ['turn', 0], ['go', 14]], top = trace(x, 0, up).at(-1)[1], bend = 2 * ARC * (1 - Math.cos(rad(DOWN))), low = Math.min(DOWN, Math.acos(1 - top / 2 / ARC) * 180 / PI);
  const path = trace(x, 0, [...up, ['turn', -low], ['go', Math.max(0.01, (top - bend) / Math.sin(rad(low)))], ['turn', 0], ['go', 2]]); path.at(-1)[1] = 0;
  return { angle, x, top, path, end: path.at(-1)[0] };
}
export const LAYOUT = {
  spawn: { x: -60, z: 0, heading: 0 },
  flat: { x0: -200, x1: 40, z0: -100, z1: 100, every: 10 },
  ramps: ANGLES.flatMap(([a, l], i) => [false, true].map((snow, k) => ({ ...ramp(a, l, 40), snow, z: -60.5 + 22 * i + 11 * k, half: 4 }))),
  lanes: [0, 0.05, 0.10, 0.24].map((depth, i) => ({ depth, x0: -200, x1: -70, z: -114 - 10 * i, half: 4 })),
  bumps: { x0: -200, x1: -40, z: 120, half: 4, parts: ['DARAQ', 'DALĞA', 'ÇALA', 'TƏPƏCİK'] },
  hall: { x0: 0, x1: 30, z: -130, half: 7, high: 5 },
  yard: { x: 32, z: 128 }, cones: Array.from({ length: 9 }, (_, i) => ({ x: -170 + i * 14, z: 78 })),
};
const L = LAYOUT, RAMPS_END = Math.ceil(Math.max(...L.ramps.map((r) => r.end)) + 14);
/** Concrete rectangles in the snow field. */
export const PADS = [
  { x0: L.flat.x0, x1: L.flat.x1, z0: L.flat.z0, z1: L.flat.z1 }, { x0: L.flat.x1, x1: RAMPS_END, z0: -72, z1: 72 },
  { x0: -200, x1: -70, z0: -150, z1: -108 }, { x0: L.bumps.x0, x1: L.bumps.x1, z0: L.bumps.z - 8, z1: L.bumps.z + 8 }, { x0: -8, x1: L.hall.x1 + 1, z0: L.hall.z - 9, z1: L.hall.z + 9 },
];
const AREA = { x0: -232, x1: RAMPS_END + 26, z0: -182, z1: 182 }, away = (x, z) => Math.hypot(Math.max(AREA.x0 - x, 0, x - AREA.x1), Math.max(AREA.z0 - z, 0, z - AREA.z1));
/** Height of the field: flat around the test ground, the valley's own hills further out. */
export const field = (x, z) => ground(x, z).y * smooth(20, 260, away(x, z));
export const isFree = (x, z) => away(x, z) > 14;

/** Height of the bumpy road. Four parts: washboard, waves that rock the car from side to side, potholes, humps. */
const HOLES = Array.from({ length: 26 }, (_, i) => { const r = (k) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); }; return { x: 2.5 + i * 1.38, z: (r(1) - 0.5) * 6, a: 0.4 + 0.4 * r(2), b: 0.35 + 0.3 * r(3), d: 0.06 + 0.07 * r(4) }; });
export function bump(x, z) {
  const b = L.bumps, len = (b.x1 - b.x0) / 4, k = clamp(Math.floor((x - b.x0) / len), 0, 3), u = x - b.x0 - k * len, on = smooth(0, 2.5, u) * smooth(len, len - 2.5, u) * smooth(b.half, b.half - 0.6, Math.abs(z)), wave = (l) => 0.5 - 0.5 * Math.cos((2 * PI * u) / l);
  if (k === 0) return 0.035 * wave(0.8) * on;
  if (k === 1) return 0.17 * (0.5 + 0.5 * Math.sin((2 * PI * u) / 5) * smooth(0, 1.4, Math.abs(z)) * Math.sign(z)) * on;
  if (k === 2) return -Math.max(0, ...HOLES.map((h) => h.d * smooth(1, 0.45, Math.hypot((u - h.x) / h.a, (z - h.z) / h.b)))) * on;
  return 0.30 * wave(len / 4) * on;
}

/** Triangles collected per material. ao carries the depth of the snow, or 1 for old asphalt. */
class Soup {
  constructor() { this.m = new Map(); }
  part(mat) { if (!this.m.has(mat)) this.m.set(mat, { p: [], n: [], u: [], a: [], i: [] }); return this.m.get(mat); }
  /** A grid of points: at(i, j) -> { p, n, u, a }. The front side is where p(i, j + 1) x p(i + 1, j) points. */
  grid(mat, ni, nj, at, keep = () => true) {
    const g = this.part(mat), base = g.p.length / 3;
    for (let i = 0; i <= ni; i++) for (let j = 0; j <= nj; j++) { const q = at(i, j); g.p.push(...q.p); g.n.push(...q.n); g.u.push(...(q.u ?? [q.p[0], q.p[2]])); g.a.push(q.a ?? 0); }
    for (let i = 0; i < ni; i++) for (let j = 0; j < nj; j++) if (keep(i, j)) { const a = base + i * (nj + 1) + j, b = a + nj + 1; g.i.push(a, a + 1, b, b, a + 1, b + 1); }
  }
  /** Four corners in the order of `grid`: (0,0) (0,1) (1,0) (1,1). */
  quad(mat, c, u, a = 0) { const v = c.map((q) => new T.Vector3(...q)), n = v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0])).normalize().toArray(); this.grid(mat, 1, 1, (i, j) => ({ p: c[i * 2 + j], n, u: u?.[i * 2 + j] ?? [Math.abs(n[0]) > 0.5 ? c[i * 2 + j][2] : c[i * 2 + j][0], Math.abs(n[1]) > 0.5 ? c[i * 2 + j][2] : c[i * 2 + j][1]], a })); }
  flat(mat, x0, x1, z0, z1, y = 0, u, a) { this.quad(mat, [[x0, y, z0], [x0, y, z1], [x1, y, z0], [x1, y, z1]], u, a); }
  group() {
    const g = new T.Group();
    for (const [mat, d] of this.m) {
      const o = new T.BufferGeometry(); o.setAttribute('position', new T.Float32BufferAttribute(d.p, 3)); o.setAttribute('normal', new T.Float32BufferAttribute(d.n, 3)); o.setAttribute('uv', new T.Float32BufferAttribute(d.u, 2)); o.setAttribute('ao', new T.Float32BufferAttribute(d.a, 1)); o.setIndex(d.i); g.add(new T.Mesh(o, mat));
    }
    return g;
  }
}

// ---- words on signs and on the ground
const FONT = '"Barlow Condensed", sans-serif', SIGNS = [...L.ramps.map((r) => ({ big: `${r.angle}°`, small: r.snow ? 'QARLI' : 'TƏMİZ', snow: r.snow })), ...L.lanes.map((l) => ({ big: `${Math.round(l.depth * 100)} sm`, small: l.depth ? 'QAR' : 'TƏMİZ', snow: l.depth > 0 })), ...L.bumps.parts.map((s) => ({ big: s })), { big: 'LAMPA DİVARI' }, { big: 'TEST MEYDANI' }];
const NUM = 20, W = 2048, H = 4096, SH = 256, NW = 256, NY = SH * Math.ceil(SIGNS.length / 2);
const cell = (i) => [(i % 2) * 1024, Math.floor(i / 2) * SH, 1024, SH], numCell = (i) => [(i % 8) * NW, NY + Math.floor(i / 8) * 128, NW, 128];
const uvOf = ([x, y, w, h]) => { const e = 2, u0 = (x + e) / W, u1 = (x + w - e) / W, top = 1 - (y + e) / H, low = 1 - (y + h - e) / H; return { u0, u1, top, low }; };
function sheet() {
  return canvas(W, H, (g) => {
    g.fillStyle = '#f2f4f6'; g.fillRect(0, 0, W, H); g.textBaseline = 'middle';
    SIGNS.forEach((s, i) => {
      const [x, y, w, h] = cell(i); g.fillStyle = s.snow ? '#1d4f86' : '#20262e'; g.fillRect(x, y, w, h); g.strokeStyle = '#f4f6f8'; g.lineWidth = 9; g.strokeRect(x + 16, y + 16, w - 32, h - 32); g.fillStyle = '#ffffff';
      if (s.small) { g.textAlign = 'left'; g.font = `800 188px ${FONT}`; g.fillText(s.big, x + 70, y + h / 2 + 10); g.textAlign = 'right'; g.font = `600 128px ${FONT}`; g.fillText(s.small, x + w - 70, y + h / 2 + 8); }
      else { g.textAlign = 'center'; g.font = `800 160px ${FONT}`; g.fillText(s.big, x + w / 2, y + h / 2 + 10); }
    });
    g.textAlign = 'center'; for (let i = 0; i < NUM; i++) { const [x, y, w, h] = numCell(i); g.fillStyle = '#9fa3a6'; g.fillRect(x, y, w, h); g.fillStyle = '#f7f3e6'; g.font = `800 122px ${FONT}`; g.fillText(String((i + 1) * L.flat.every), x + w / 2, y + h / 2 + 8); }
  }, { srgb: true });
}
/** The far wall of the dark hall: a line every half metre, a thick one every metre, and the height of the headlamps. */
const chart = () => canvas(2048, 1024, (g, w, h) => {
  const X = w / (2 * L.hall.half), Y = h / L.hall.high; g.fillStyle = '#e9ebec'; g.fillRect(0, 0, w, h);
  for (let i = 0; i <= 4 * L.hall.half; i++) { g.fillStyle = i % 2 ? '#b9bec3' : '#5d656d'; g.fillRect((i / 2) * X - (i % 2 ? 1.5 : 3), 0, i % 2 ? 3 : 6, h); } for (let i = 0; i <= 2 * L.hall.high; i++) { g.fillStyle = i % 2 ? '#b9bec3' : '#5d656d'; g.fillRect(0, h - (i / 2) * Y - (i % 2 ? 1.5 : 3), w, i % 2 ? 3 : 6); }
  g.fillStyle = '#c8371f'; g.fillRect(0, h - 0.79 * Y - 3, w, 6); g.font = `800 52px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'bottom'; for (let i = 1; i < L.hall.high; i++) { g.fillStyle = '#2b3138'; g.fillText(`${i} m`, 14, h - i * Y - 6); }
}, { srgb: true });

const plain = (o) => new T.MeshStandardMaterial(o);
/** All models. Every entry of `meshes` is [name, group]. Materials test_clean, test_snow... are painted by Unreal, the others are plain. */
export function build() {
  const M = { snow: plain({}), snow5: plain({}), snow24: plain({}), clean: plain({ roughness: 0.9 }), paint: plain({ color: 0xe9e2c8, roughness: 0.7 }), sign: plain({ roughness: 0.55 }), num: plain({ roughness: 0.7 }), chart: plain({ roughness: 0.8 }), steel: plain({ color: 0x59616a, roughness: 0.45, metalness: 0.8 }), kerb: plain({ color: 0xc98a1b, roughness: 0.75 }), wall: plain({ color: 0x23282e, roughness: 0.85, side: T.DoubleSide }), wood: plain({ color: 0x5b3d25, roughness: 0.9 }), cut: plain({ color: 0xb98d5c, roughness: 0.9 }), cone: plain({ color: 0xe8480c, roughness: 0.6 }), white: plain({ color: 0xf0f0ee, roughness: 0.5 }), rubber: plain({ color: 0x15171a, roughness: 0.85 }) };
  M.sign.map = M.num.map = sheet(); M.chart.map = chart();
  // the snow field: one grid whose lines also run along the edges of the pads, so the pads fit in without gaps
  const step = 3.125, half = WORLD_SIZE / 2, lines = (a, b) => { const s = new Set(Array.from({ length: WORLD_SIZE / step + 1 }, (_, i) => i * step - half)); for (const p of PADS) for (const v of [p[a], p[b]]) { s.add(v); s.add(v + (v === p[a] ? -0.7 : 0.7)); } const l = [...s].sort((x, y) => x - y); return l.filter((v, i) => !i || v - l[i - 1] > 1e-6); };
  const X = lines('x0', 'x1'), Z = lines('z0', 'z1'), inside = (x, z) => PADS.some((p) => x > p.x0 && x < p.x1 && z > p.z0 && z < p.z1), touches = (x, z) => PADS.some((p) => x >= p.x0 && x <= p.x1 && z >= p.z0 && z <= p.z1);
  const land = [], C = 4, cut = (l, k) => Math.round((k * (l.length - 1)) / C);
  for (let a = 0; a < C; a++) for (let b = 0; b < C; b++) {
    const s = new Soup(), i0 = cut(X, a), i1 = cut(X, a + 1), j0 = cut(Z, b), j1 = cut(Z, b + 1);
    s.grid(M.snow, i1 - i0, j1 - j0, (i, j) => { const x = X[i0 + i], z = Z[j0 + j], e = 1.6, n = new T.Vector3(field(x - e, z) - field(x + e, z), 2 * e, field(x, z - e) - field(x, z + e)).normalize(); return { p: [x, field(x, z), z], n: n.toArray(), a: touches(x, z) ? 0 : 0.10 }; }, (i, j) => !inside((X[i0 + i] + X[i0 + i + 1]) / 2, (Z[j0 + j] + Z[j0 + j + 1]) / 2));
    land.push([`SM_Test_Field_${a * C + b}`, s.group()]);
  }
  const clean = new Soup(), snow = new Soup(), paint = new Soup(), steel = [];
  const post = (x, z, h, r = 0.05) => steel.push(cyl(r, h, 10).translate(x, h / 2, z));
  const board = (i, x, z, y, w) => { const h = w / 4, { u0, u1, top, low } = uvOf(cell(i)); paint.quad(M.sign, [[x, y, z - w / 2], [x, y, z + w / 2], [x, y + h, z - w / 2], [x, y + h, z + w / 2]], [[u0, low], [u1, low], [u0, top], [u1, top]]); steel.push(box(0.05, h + 0.06, w + 0.06, 0.01).translate(x + 0.03, y + h / 2, z)); };
  for (const p of PADS.slice(0, 2)) clean.flat(M.clean, p.x0, p.x1, p.z0, p.z1);
  // brake lines with their distance
  for (let i = 0; i <= 20; i++) { const x = L.flat.x0 + i * L.flat.every, big = i % 5 === 0; paint.flat(M.paint, x - (big ? 0.15 : 0.07), x + (big ? 0.15 : 0.07), -20, 20, 0.006); if (i) { const { u0, u1, top, low } = uvOf(numCell(i - 1)); for (const z of [-7, 5]) paint.flat(M.num, x + 0.5, x + 2.9, z, z + 2.4, 0.006, [[u0, low], [u1, low], [u0, top], [u1, top]]); } }
  for (const z of [-20, 20]) paint.flat(M.paint, L.flat.x0, 0, z - 0.07, z + 0.07, 0.006);
  // ramps: deck, kerbs and walls down to the ground
  L.ramps.forEach((r, k) => {
    const P = r.path, n = P.length - 1, w = r.half - 0.3, s = [0]; for (let i = 1; i <= n; i++) s.push(s[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    const edge = (i) => smooth(0, 1.6, Math.min(s[i], s[n] - s[i])), up = (i) => [-Math.sin(P[i][2]), Math.cos(P[i][2]), 0], lift = (i, z, h) => { const u = up(i); return [P[i][0] + u[0] * h, P[i][1] + u[1] * h, z]; };
    const at = (i, z) => ({ p: [P[i][0], P[i][1] + 0.004, z], n: up(i), u: [s[i], z], a: r.snow ? 0.10 * edge(i) : 0 });
    (r.snow ? snow : clean).grid(r.snow ? M.snow : M.clean, n, 4, (i, j) => at(i, r.z + mix(-w, w, j / 4)));
    for (const side of [-1, 1]) {
      const zi = r.z + side * w, zo = r.z + side * r.half, flip = (f) => (side > 0 ? f : (i, j) => f(i, 1 - j)), h = (i) => KERB * edge(i);
      clean.grid(M.kerb, n, 1, flip((i, j) => ({ p: lift(i, zi, j ? h(i) : 0), n: [0, 0, -side], u: [s[i], j] }))); // inner side
      clean.grid(M.kerb, n, 1, flip((i, j) => ({ p: lift(i, j ? zo : zi, h(i)), n: up(i), u: [s[i], j] })));
      clean.grid(M.clean, n, 1, flip((i, j) => { const q = lift(i, zo, h(i)); return { p: j ? [q[0], 0, zo] : q, n: [0, 0, side], u: [q[0], j ? 0 : q[1]] }; }));
      post(r.x - 0.6, r.z + side * (r.half + 0.25), 4.5, 0.07);
    }
    steel.push(cyl(0.05, 2 * r.half + 0.5, 10).rotateX(PI / 2).translate(r.x - 0.6, 4.42, r.z)); board(k, r.x - 0.72, r.z, 3.25, 4.6);
  });
  // snow lanes side by side, concrete between them
  { const p = PADS[2], zs = [p.z0, ...L.lanes.filter((l) => l.depth).flatMap((l) => [l.z - l.half, l.z + l.half]).sort((a, b) => a - b), p.z1]; for (let i = 0; i < zs.length; i += 2) clean.flat(M.clean, p.x0, p.x1, zs[i], zs[i + 1]); }
  L.lanes.forEach((l, i) => {
    if (l.depth) { const mat = l.depth < 0.08 ? M.snow5 : l.depth > 0.2 ? M.snow24 : M.snow, xs = [0, 1.2, ...Array.from({ length: 31 }, (_, q) => 4 + (q * (l.x1 - l.x0 - 8)) / 30), l.x1 - l.x0 - 1.2, l.x1 - l.x0], zs = [-4, -3.5, -2, 0, 2, 3.5, 4]; snow.grid(mat, xs.length - 1, zs.length - 1, (a, b) => ({ p: [l.x0 + xs[a], 0, l.z + zs[b]], n: [0, 1, 0], a: a && b && a < xs.length - 1 && b < zs.length - 1 ? l.depth : 0 })); }
    for (const side of [-1, 1]) post(l.x0 - 0.5, l.z + side * 1.1, 2.6); board(L.ramps.length + i, l.x0 - 0.6, l.z, 1.9, 2.6);
  });
  // bumpy road
  { const b = L.bumps, p = PADS[3], nx = 1340, nz = 24, e = 0.03; clean.flat(M.clean, p.x0, p.x1, p.z0, b.z - b.half, 0, null, 1); clean.flat(M.clean, p.x0, p.x1, b.z + b.half, p.z1, 0, null, 1);
    clean.grid(M.clean, nx, nz, (i, j) => { const x = mix(b.x0, b.x1, i / nx), z = mix(-b.half, b.half, j / nz), n = new T.Vector3(bump(x - e, z) - bump(x + e, z), 2 * e, bump(x, z - e) - bump(x, z + e)).normalize(); return { p: [x, bump(x, z), b.z + z], n: n.toArray(), a: 1 }; });
    b.parts.forEach((_, i) => { const x = b.x0 + (i * (b.x1 - b.x0)) / 4 + 0.4; for (const s of [-1, 1]) post(x + 0.1, b.z - 6 + s * 0.9, 2.5); board(L.ramps.length + L.lanes.length + i, x, b.z - 6, 1.9, 2.4); }); }
  // dark hall, open towards the start
  { const h = L.hall, p = PADS[4], t = 0.25, z0 = h.z - h.half, z1 = h.z + h.half; clean.flat(M.clean, p.x0, p.x1, p.z0, p.z1); const wall = (x, y, z, sx, sy, sz) => { const m = box(sx, sy, sz, 0.01).translate(x, y, z); hall.push(m); }, hall = [];
    wall((h.x0 + h.x1) / 2, h.high / 2, z0 - t / 2, h.x1 - h.x0, h.high, t); wall((h.x0 + h.x1) / 2, h.high / 2, z1 + t / 2, h.x1 - h.x0, h.high, t); wall(h.x1 + t / 2, h.high / 2, h.z, t, h.high, 2 * h.half + 2 * t); wall((h.x0 + h.x1) / 2, h.high + t / 2, h.z, h.x1 - h.x0 + 2 * t, t, 2 * h.half + 2 * t); wall(h.x0, h.high - 0.55, h.z, t, 1.1, 2 * h.half);
    clean.m.set(M.wall, soupOf(mergeGeometries(hall.map((g) => g.index ? g : g)))); paint.quad(M.chart, [[h.x1 - 0.02, 0, z0], [h.x1 - 0.02, 0, z1], [h.x1 - 0.02, h.high, z0], [h.x1 - 0.02, h.high, z1]], [[0, 0], [1, 0], [0, 1], [1, 1]]);
    board(SIGNS.length - 2, h.x0 - 0.2, h.z, h.high - 1.05, 3.8); }
  // a yard with a fence and firewood beside the house
  const wood = [], ends = [], { x: yx, z: yz } = L.yard;
  for (let i = 0; i <= 12; i++) wood.push(box(0.12, 1.25, 0.12, 0.02).translate(yx - 18 + i * 3, 0.55, yz - 9)); for (const y of [0.45, 0.95]) wood.push(box(36, 0.13, 0.045, 0.01).translate(yx, y, yz - 9.08));
  for (let row = 0; row < 4; row++) for (let i = 0; i < 9 - row; i++) { const x = yx + 9 + (i + row / 2) * 0.27, y = 0.14 + row * 0.235; wood.push(cyl(0.13, 0.9, 12).rotateX(PI / 2).translate(x, y, yz - 2)); for (const s of [-1, 1]) ends.push(cyl(0.122, 0.01, 12).rotateX(PI / 2).translate(x, y, yz - 2 + s * 0.452)); }
  board(SIGNS.length - 1, 31, 0, 5.3, 9); for (const s of [-1, 1]) post(31.1, s * 1.0, 5.4, 0.1); // between two ramps, so nobody drives into the posts
  const props = new T.Group(); for (const [m, l] of [[M.steel, steel], [M.wood, wood], [M.cut, ends]]) props.add(new T.Mesh(mergeGeometries(l.map((g) => { g = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k); return g; })), m));
  const cone = new T.Group(); { const a = (g, m, y) => { const o = new T.Mesh(g, m); o.position.y = y; cone.add(o); }; a(box(0.40, 0.035, 0.40, 0.012), M.rubber, 0.0175); const r = (y) => 0.145 - 0.24 * y; for (const [y0, y1, m] of [[0, 0.17, M.cone], [0.17, 0.27, M.white], [0.27, 0.34, M.cone], [0.34, 0.42, M.white], [0.42, 0.52, M.cone]]) a(new T.CylinderGeometry(r(y1), r(y0), y1 - y0, 28, 1, y1 < 0.5), m, 0.035 + (y0 + y1) / 2); }
  return { names: M, meshes: [...land, ['SM_Test_Clean', clean.group()], ['SM_Test_Snow', snow.group()], ['SM_Test_Paint', paint.group()], ['SM_Test_Props', props], ['SM_Test_Cone', cone]] };
}
const soupOf = (g) => ({ p: [...g.attributes.position.array], n: [...g.attributes.normal.array], u: [...g.attributes.uv.array], a: new Array(g.attributes.position.count).fill(0), i: g.index ? [...g.index.array] : Array.from({ length: g.attributes.position.count }, (_, i) => i) });

/** What the map picture shows on top of the snow. to: metres to pixels, k: pixels in a metre. */
export function drawMap(g, to, k) {
  const rect = (c, x0, x1, z0, z1) => { g.fillStyle = c; g.fillRect(to(x0), to(z0), (x1 - x0) * k, (z1 - z0) * k); };
  for (const p of PADS) { rect('#2b3442', p.x0 - 2, p.x1 + 2, p.z0 - 2, p.z1 + 2); } for (const p of PADS) rect('#8d949c', p.x0, p.x1, p.z0, p.z1);
  for (let i = 0; i <= 20; i++) rect(i % 5 ? '#b9bfc5' : '#f6b74e', L.flat.x0 + i * 10 - 0.6, L.flat.x0 + i * 10 + 0.6, -20, 20);
  for (const r of L.ramps) { rect('#2b3442', r.x, r.end, r.z - r.half, r.z + r.half); rect(r.snow ? '#eef4fa' : '#f08a3c', r.x + 1, r.end - 1, r.z - r.half + 1, r.z + r.half - 1); }
  for (const l of L.lanes) if (l.depth) rect('#eef4fa', l.x0, l.x1, l.z - l.half, l.z + l.half); rect('#5a6068', L.bumps.x0, L.bumps.x1, L.bumps.z - 4, L.bumps.z + 4); rect('#1d2530', L.hall.x0, L.hall.x1, L.hall.z - 7, L.hall.z + 7); rect('#e2573a', L.yard.x - 5, L.yard.x + 5, L.yard.z - 4, L.yard.z + 4);
}
/** Numbers for Unreal. */
export const forUnreal = () => ({ spawn: L.spawn, ramps: L.ramps.map(({ angle, snow, x, z, top, end }) => ({ angle, snow, x, z, top: +top.toFixed(3), end: +end.toFixed(2) })), lanes: L.lanes, bumps: { x0: L.bumps.x0, x1: L.bumps.x1, z: L.bumps.z }, hall: L.hall, yard: L.yard, cones: L.cones });
