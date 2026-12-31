// Snow that the car moves and carries: the heap in front of the bumper, lumps, and the layer on the bonnet, the roof and the headlamps.
// ao: how thick the layer may grow there (0 at its edge). inside: 1 on the headlamps, where the layer is a thin crust.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { meshShell } from '../src/niva-shell.js';

const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
const hash = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
function noise(x, y, z) { const i = [x, y, z].map(Math.floor), f = [x - i[0], y - i[1], z - i[2]].map((v) => v * v * (3 - 2 * v)); let s = 0; for (let k = 0; k < 8; k++) { const o = [k & 1, (k >> 1) & 1, k >> 2]; s += hash(i[0] + o[0], i[1] + o[1], i[2] + o[2]) * o.reduce((p, b, c) => p * (b ? f[c] : 1 - f[c]), 1); } return s; }
const lumpy = (x, y, z) => 0.6 * noise(x, y, z) + 0.28 * noise(x * 2.3 + 5, y * 2.3, z * 2.3) + 0.12 * noise(x * 5.1, y * 5.1 + 9, z * 5.1);

/** One lump, about 1 m across: scaled down where it is used. */
export function lump(seed = 0) { const g = new T.IcosahedronGeometry(0.5, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = new T.Vector3().fromBufferAttribute(p, i), k = 0.62 + 0.75 * lumpy(v.x * 2.6 + seed, v.y * 2.6, v.z * 2.6); v.multiplyScalar(k); p.setXYZ(i, v.x, v.y * 0.82, v.z); } g.computeVertexNormals(); return g; }
/** The heap that the bumper pushes: 1.66 m wide, steep in front, its foot on the ground. Origin on the ground under its middle. */
export function heap() {
  const nx = 26, nz = 84, P = [], U = [], A = [], I = [], w = 1.66, d = 0.78;
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= nz; j++) { const u = i / nx, v = j / nz, x = (u - 0.42) * d, z = (v - 0.5) * w, side = smooth(0, 0.16, v) * smooth(1, 0.84, v), over = smooth(0, 0.30, u) * smooth(1, 0.42, u), h = side * over * (0.25 + 0.13 * lumpy(x * 6, 3, z * 6)); P.push(x + 0.10 * (lumpy(z * 5, 1, 7) - 0.5) * over, h - 0.015, z); U.push(x, z); A.push(side * over); }
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const a = i * (nz + 1) + j, b = a + nz + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('ao', new T.Float32BufferAttribute(A, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}
/** The upper faces of the body as a separate skin, with the distance to its edge. Snow grows on it. */
export function cap() {
  const s = meshShell(0.018), src = s.index ? s : null; if (!src) throw new Error('meshShell gave no triangles');
  const pos = s.position ?? s.pos ?? s.positions, nor = s.normal ?? s.normals, ins = s.inside, pick = (i) => nor[i * 3 + 1] > 0.60 && pos[i * 3 + 1] > 0.97 && !(ins && ins[i] > 0.5), tri = [];
  for (let i = 0; i < s.index.length; i += 3) { const t = [s.index[i], s.index[i + 1], s.index[i + 2]]; if (t.every(pick)) tri.push(t); }
  const edge = new Map(), key = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`); for (const t of tri) for (let k = 0; k < 3; k++) { const e = key(t[k], t[(k + 1) % 3]); edge.set(e, (edge.get(e) ?? 0) + 1); }
  const rim = new Set(); for (const [e, n] of edge) if (n === 1) e.split(',').forEach((v) => rim.add(+v));
  // the distance to the edge, found in a grid of cells
  const C = 0.08, cells = new Map(), id = (x, y, z) => `${Math.floor(x / C)},${Math.floor(y / C)},${Math.floor(z / C)}`; for (const v of rim) { const k = id(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); if (!cells.has(k)) cells.set(k, []); cells.get(k).push(v); }
  const near = (v) => { const p = [pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]], c = p.map((q) => Math.floor(q / C)); let best = C; for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let e = -1; e <= 1; e++) for (const r of cells.get(`${c[0] + a},${c[1] + b},${c[2] + e}`) ?? []) best = Math.min(best, Math.hypot(pos[r * 3] - p[0], pos[r * 3 + 1] - p[1], pos[r * 3 + 2] - p[2])); return best; };
  const map = new Map(), P = [], N = [], U = [], A = [], S = [], I = []; for (const t of tri) for (const v of t) { if (!map.has(v)) { map.set(v, P.length / 3); P.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); N.push(nor[v * 3], nor[v * 3 + 1], nor[v * 3 + 2]); U.push(pos[v * 3], pos[v * 3 + 2]); A.push(smooth(0, C, near(v)) * (0.8 + 0.5 * lumpy(pos[v * 3] * 3, 1, pos[v * 3 + 2] * 3))); S.push(0); } I.push(map.get(v)); }
  const g = new T.BufferGeometry(); for (const [k, a, n] of [['position', P, 3], ['normal', N, 3], ['uv', U, 2], ['ao', A, 1], ['inside', S, 1]]) g.setAttribute(k, new T.Float32BufferAttribute(a, n)); g.setIndex(I);
  const lamps = [-1, 1].map((side) => { const l = new T.CircleGeometry(0.088, 40).rotateY(Math.PI / 2).translate(1.672, 0.823, side * 0.578), n = l.attributes.position.count; l.setAttribute('ao', new T.Float32BufferAttribute(new Array(n).fill(0), 1)); l.setAttribute('inside', new T.Float32BufferAttribute(new Array(n).fill(1), 1)); for (let i = 0; i < n; i++) l.attributes.uv.setXY(i, l.attributes.position.getY(i), l.attributes.position.getZ(i)); return l; });
  // a small cushion on each mirror, laid over the round top of its housing
  const cushions = [-1, 1].map((side) => { const nx = 10, nz = 20, P = [], U = [], A = [], S = [], I = []; for (let i = 0; i <= nx; i++) for (let j = 0; j <= nz; j++) { const u = (i / nx) * 2 - 1, v = (j / nz) * 2 - 1, x = 0.330 + u * 0.045, z = side * (0.872 + v * 0.125); P.push(x, 1.338 - 0.014 * u * u - 0.020 * v ** 4, z); U.push(x, z); A.push(smooth(1, 0.55, Math.max(Math.abs(u), Math.abs(v))) * 0.75); S.push(0); } for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const a = i * (nz + 1) + j, b = a + nz + 1; I.push(...(side > 0 ? [a, a + 1, b, b, a + 1, b + 1] : [a, b, a + 1, b, b + 1, a + 1])); } const c = new T.BufferGeometry(); for (const [k, a, n] of [['position', P, 3], ['uv', U, 2], ['ao', A, 1], ['inside', S, 1]]) c.setAttribute(k, new T.Float32BufferAttribute(a, n)); c.setIndex(I); c.computeVertexNormals(); return c; });
  return mergeGeometries([g, ...lamps, ...cushions]);
}
