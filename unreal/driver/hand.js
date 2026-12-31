// The gloved right hand: shape, joints and skin weights. +y towards the fingertips, +z out of the palm, +x thumb side, metres.
import { capsule, clamp, smax, smin, surfaceNets } from '../../src/sdf.js';
import { FINGERS as BARE, REST, THUMB } from '../../src/cabin-shapes.js';
/** The browser's hand with a longer little finger: around the rim only its tip showed. */
export const FINGERS = BARE.map((f, i) => (i === 3 ? { ...f, x: -0.0297, y: 0.0850, len: [0.0395, 0.0250, 0.0228], r: [0.0110, 0.0099, 0.0090] } : f));
export { REST, THUMB };

/** Joint positions per chain. `spread` scales how far the fingers fan out: 1 in the rest pose, small around a rim. */
export function joints(pose) {
  const k = pose.spread ?? 1, chains = FINGERS.map((f, i) => {
    const fan = f.fan * k, pts = [[f.x, f.y, 0]]; let a = 0;
    f.len.forEach((l, j) => { a += pose.flex[i][j]; const p = pts[j]; pts.push([p[0] - Math.sin(fan) * Math.cos(a) * l, p[1] + Math.cos(a) * Math.cos(fan) * l, p[2] + Math.sin(a) * l]); });
    return pts;
  });
  const t = [THUMB.base]; THUMB.len.forEach((l, j) => { const d = pose.thumb[j], n = Math.hypot(...d); t.push(t[j].map((v, c) => v + (d[c] / n) * l)); });
  return [...chains, t];
}
const J = joints(REST), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const norm = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
/** Every phalanx with its own frame: e along it, s across the finger, b towards the back of the hand. */
export const BONES = J.flatMap((p, c) => [0, 1, 2].map((k) => {
  const e = norm(sub(p[k + 1], p[k])), ref = c < 4 ? [1, 0, 0] : [0.35, 0, 0.94], s = norm(sub(ref, e.map((v) => v * dot(ref, e)))), b = c < 4 ? cross(s, e).map((v) => -v) : cross(s, e).map((v) => -v);
  return { c, k, a: p[k], z: p[k + 1], e, s, b: b[2] > 0 && c < 4 ? b.map((v) => -v) : b, l: Math.hypot(...sub(p[k + 1], p[k])) };
}));

/** One phalanx: a capsule that is wider than thick, with a blunt end. */
function phalanx(x, y, z, o, ra, rb, wide = 1.05, thick = 0.93, end = 0) {
  const q = [x - o.a[0], y - o.a[1], z - o.a[2]], t = dot(q, o.e), s = dot(q, o.s) / wide, b = dot(q, o.b) / thick, u = clamp(t / o.l, 0, 1), over = t < 0 ? t : t > o.l ? (t - o.l) * (end ? 1.18 : 1) : 0;
  return Math.hypot(s, b, over) - (ra + (rb - ra) * u);
}
const wristA = [0.002, -0.052, 0], wristB = [0.002, 0.012, 0.001];
export function glove(x, y, z) {
  let d = capsule(x, y, z * 1.24, wristA, wristB, 0.0305, 0.0292);
  if (d > 0.16) return d * 0.9;
  for (const f of FINGERS) d = smin(d, capsule(x, y, z * 1.06, [f.x * 0.62, 0.012, 0.001], [f.x, f.y - 0.002, -0.0008], 0.0158, f.r[0] + 0.0020), 0.016);
  d = smin(d, capsule(x, y, z, [0.016, 0.012, 0.010], J[4][1], 0.0200, 0.0162), 0.018); // ball of the thumb
  d = smin(d, capsule(x, y, z, [-0.021, 0.014, 0.010], [-0.027, 0.066, 0.008], 0.0165, 0.0122), 0.016); // outer edge of the palm
  { // the skin between thumb and forefinger: a thin saddle
    const a = [0.028, 0.034, 0.010], b = [0.030, 0.084, 0.001], c = J[4][1]; let m = 1; for (let i = 0; i <= 5; i++) { const u = i / 5, q = c.map((v, k) => a[k] + (v - a[k]) * u), r = c.map((v, k) => b[k] * (1 - u) + (c[k] + 0.004) * u); m = Math.min(m, capsule(x, y, z, q, r, 0.0068 - 0.0012 * u, 0.0060)); }
    d = smin(d, m, 0.014);
  }
  let digits = 1;
  for (let c = 0; c < 4; c++) {
    const f = FINGERS[c], o = BONES.slice(c * 3, c * 3 + 3); let q = phalanx(x, y, z, o[0], f.r[0], f.r[1] + 0.0004);
    q = smin(q, phalanx(x, y, z, o[1], f.r[1] + 0.0004, f.r[2] + 0.0004), 0.005); q = smin(q, phalanx(x, y, z, o[2], f.r[2] + 0.0003, f.r[2] - 0.0010, 1.07, 0.93, 1), 0.005);
    digits = smin(digits, q, 0.0012);
  }
  d = smin(d, digits, 0.0085);
  const T = BONES.slice(12); let t = phalanx(x, y, z, T[0], THUMB.r[0] - 0.0004, THUMB.r[1] + 0.0010, 1, 1); t = smin(t, phalanx(x, y, z, T[1], THUMB.r[1] + 0.0010, THUMB.r[2] + 0.0010, 0.97, 1.05), 0.006); t = smin(t, phalanx(x, y, z, T[2], THUMB.r[2] + 0.0011, THUMB.r[2] - 0.0012, 0.94, 1.10, 1), 0.006);
  d = smin(d, t, 0.0095);
  for (const f of FINGERS) d -= 0.0013 * Math.exp(-((x - f.x) ** 2 + (y - f.y + 0.003) ** 2 + (z + 0.0125) ** 2) / 0.00006); // knuckles under the leather
  // the glove narrows at the wrist, a strap lies around it, and the leather ends in a turned hem
  const round = Math.hypot(x - 0.002, z * 1.22);
  d = smax(d, -0.0565 - y, 0.004);
  d = smin(d, smax(Math.abs(round - 0.0322) - 0.0012, Math.abs(y + 0.0265) - 0.0082, 0.0014), 0.0010);
  return smin(d, Math.hypot(round - 0.0318, y + 0.0530) - 0.0022, 0.003);
}

const step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Two bones per point: 0 the palm, then three per chain. The leather gives way over a few millimetres around each joint, and the skin beside a finger stays with the palm. */
export function weights(x, y, z) {
  const p = [x, y, z]; let best = 1e9, c = 0, run = 0, off = 0;
  for (const o of BONES) {
    const q = sub(p, o.a), t = dot(q, o.e), u = clamp(t, 0, o.l), r = o.c < 4 ? FINGERS[o.c].r[o.k] : THUMB.r[o.k], d = Math.hypot(...sub(q, o.e.map((v) => v * u))) - r;
    if (d < best) { best = d; c = o.c; off = d; const base = BONES.slice(c * 3, c * 3 + o.k).reduce((a, b) => a + b.l, 0); run = base + (o.k === 0 ? t : o.k === 2 ? Math.max(0, t) : u); }
  }
  const [A, B] = BONES.slice(c * 3, c * 3 + 2).map((o) => o.l), thumb = c === 4, soft = thumb ? 0.0085 : 0.0068;
  const a0 = thumb ? step(-0.014, 0.016, run) * (1 - step(0.001, 0.015, off)) : step(-0.007, 0.009, run) * (1 - step(0.0015, 0.0075, off) * (1 - step(0.010, 0.020, run))), a1 = step(A - soft, A + soft, run), a2 = step(A + B - soft * 0.85, A + B + soft * 0.85, run), b = 1 + c * 3;
  const w = [[0, 1 - a0], [b, a0 * (1 - a1)], [b + 1, a0 * a1 * (1 - a2)], [b + 2, a0 * a2]].sort((m, n) => n[1] - m[1]), sum = w[0][1] + w[1][1]; return [w[0][0], w[1][0], w[0][1] / sum, w[1][1] / sum];
}

/** Chart and place on the glove's pattern: every finger is unrolled along its seam, the hand is unrolled from the outer edge. Metres. */
export const SHEET = 0.34; const ROW = 0.124, FW = 0.0845, SPAN = [0.0755, 0.0755, 0.0755, 0.0755, 0.089, 0.215];
function unroll(p, chart) {
  if (chart === 5) { const a = Math.atan2(-(p[0] - 0.004), -p[2] * 1.5); return [0.114 + (a / Math.PI) * 0.1075, ROW + 0.0665 + p[1]]; }
  if (chart > 5) { const o = BONES[(chart - 6) * 3 + 2], q = sub(p, o.z), k = 1 + 6 * Math.max(0, dot(q, o.e)); return [0.021 + 0.029 * (chart - 6) + dot(q, o.s) * k, 0.318 + dot(q, o.b) * k]; } // fingertips are flat discs
  const B = BONES.slice(chart * 3, chart * 3 + 3); let best = 1e9, out = null, run = 0;
  for (const o of B) {
    const q = sub(p, o.a), t = dot(q, o.e), u = clamp(t, 0, o.l), r = Math.hypot(...sub(q, o.e.map((v) => v * u))), ang = Math.atan2(dot(q, o.s), dot(q, o.b));
    const over = o.k === 2 ? Math.max(0, t - o.l) : 0, under = o.k === 0 ? Math.min(0, t) : 0;
    if (r < best) { best = r; out = [ang, run + u + over + under]; } run += o.l;
  }
  return [(chart === 4 ? 0.289 : 0.0025 + FW * (chart + 0.5)) + (out[0] / (2 * Math.PI)) * SPAN[chart], chart === 4 ? ROW + 0.030 + out[1] : 0.012 + out[1]];
}
const chartOf = (p) => { const w = weights(...p), top = w[2] >= w[3] ? w[0] : w[1]; if (top === 0) return 5; const c = Math.floor((top - 1) / 3), k = (top - 1) % 3; if (k === 2) { const o = BONES[c * 3 + 2]; if (dot(sub(p, o.z), o.e) > 0.003) return 6 + c; } return c === 4 && k === 0 ? 5 : c; };

/** The skinned mesh: rest position and normal, pattern coordinates, tangents, two bones per vertex. */
export function buildGlove(cell = 0.00125) {
  const m = surfaceNets(glove, [-0.056, -0.062, -0.037], [0.098, 0.212, 0.092], cell), n = m.position.length / 3, at = (i) => [m.position[i * 3], m.position[i * 3 + 1], m.position[i * 3 + 2]];
  const chart = Array.from({ length: n }, (_, i) => chartOf(at(i))), made = new Map(), pos = [], nor = [], uv = [], ao = [], index = [], from = [], sheetOf = [];
  const vertex = (i, c, turn, ref) => { const [u, v] = unroll(at(i), c); let uu = u + turn; const key = `${i}|${c}|${turn}`; if (!made.has(key)) { made.set(key, pos.length / 3); pos.push(...at(i)); nor.push(m.normal[i * 3], m.normal[i * 3 + 1], m.normal[i * 3 + 2]); uv.push(uu / SHEET, v / SHEET); ao.push(m.ao[i]); from.push(i); sheetOf.push(c); } return made.get(key); };
  for (let t = 0; t < m.index.length; t += 3) {
    const T = [m.index[t], m.index[t + 1], m.index[t + 2]], C = T.map((i) => chart[i]), c = C[0] === C[1] || C[0] === C[2] ? C[0] : C[1], w = SPAN[c] ?? 9, U = T.map((i) => unroll(at(i), c)[0]), hi = Math.max(...U);
    index.push(...T.map((i, k) => vertex(i, c, hi - U[k] > w / 2 ? w : 0)));
  }
  const g = { position: new Float32Array(pos), normal: new Float32Array(nor), uv: new Float32Array(uv), ao: new Float32Array(ao), index: new Uint32Array(index), chart: sheetOf };
  g.tangent = tangents(g); const w = pos.length / 3; g.bones = new Uint16Array(w * 4); g.weights = new Float32Array(w * 4);
  for (let i = 0; i < w; i++) { const q = weights(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]); g.bones[i * 4] = q[0]; g.bones[i * 4 + 1] = q[1]; g.weights[i * 4] = q[2]; g.weights[i * 4 + 1] = q[3]; }
  return g;
}
/** Tangents as Unreal makes them: averaged over the triangles that share a vertex, square to the normal. w is the side of the bitangent. */
export function tangents({ position: P, normal: N, uv: U, index: I }) {
  const n = P.length / 3, T = new Float32Array(n * 3), B = new Float32Array(n * 3), out = new Float32Array(n * 4);
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]], e = [0, 1, 2].map((k) => P[b * 3 + k] - P[a * 3 + k]), f = [0, 1, 2].map((k) => P[c * 3 + k] - P[a * 3 + k]), u1 = U[b * 2] - U[a * 2], v1 = U[b * 2 + 1] - U[a * 2 + 1], u2 = U[c * 2] - U[a * 2], v2 = U[c * 2 + 1] - U[a * 2 + 1], r = u1 * v2 - u2 * v1; if (Math.abs(r) < 1e-14) continue;
    for (const i of [a, b, c]) for (let k = 0; k < 3; k++) { T[i * 3 + k] += Math.sign(r) * (e[k] * v2 - f[k] * v1); B[i * 3 + k] += Math.sign(r) * (f[k] * u1 - e[k] * u2); }
  }
  for (let i = 0; i < n; i++) { const m = [N[i * 3], N[i * 3 + 1], N[i * 3 + 2]], t = [T[i * 3], T[i * 3 + 1], T[i * 3 + 2]], d = dot(m, t); let q = t.map((v, k) => v - m[k] * d), l = Math.hypot(...q); if (l < 1e-12) { q = Math.abs(m[0]) < 0.8 ? cross(m, [1, 0, 0]) : cross(m, [0, 1, 0]); l = Math.hypot(...q); } q = q.map((v) => v / l); out.set([...q, dot(cross(m, q), [B[i * 3], B[i * 3 + 1], B[i * 3 + 2]]) < 0 ? -1 : 1], i * 4); }
  return out;
}
