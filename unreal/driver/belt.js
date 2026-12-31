// The seat belt: the strap as it lies on this driver (a tight string over the body, made into a ribbon), the tongue that the hand carries, and a straight piece that is stretched while it is pulled out.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { bodyAt } from './body.js';
import { car, V } from './grip.js';
import { joints } from './hand.js';
import { FREE, touch } from './poses.js';
const WIDE = 0.0465, THICK = 0.0013, LIFT = 0.0035;
const slope = (p) => { const e = 0.002, d = (x, y, z) => bodyAt(p.x + x, p.y + y, p.z + z); return V(d(e, 0, 0) - d(-e, 0, 0), d(0, e, 0) - d(0, -e, 0), d(0, 0, e) - d(0, 0, -e)).normalize(); };
/** A string pulled tight between the ends of a path without entering the body. */
function tight(points, n = 72, rounds = 2600) {
  const line = new T.CatmullRomCurve3(points.map((p) => V(...p))).getSpacedPoints(n), q = V();
  for (let r = 0; r < rounds; r++) for (let i = 1; i < n; i++) { const p = line[i]; q.addVectors(line[i - 1], line[i + 1]).multiplyScalar(0.5); p.lerp(q, 0.9); const d = bodyAt(p.x, p.y, p.z) - LIFT; if (d < 0) p.addScaledVector(slope(p), -d); }
  return line;
}
/** A flat strap along a line. Its broad side lies on the body where it touches and turns smoothly in between. */
function ribbon(line, first, last) {
  const n = line.length, N = line.map((p, i) => { const near = Math.exp(-Math.max(0, bodyAt(p.x, p.y, p.z) - LIFT) / 0.02), s = slope(p); return [s, near, i]; }), out = [];
  for (let i = 0; i < n; i++) { const v = V(), t = i / (n - 1); for (let j = 0; j < n; j++) v.addScaledVector(N[j][0], N[j][1] * Math.exp(-(((i - j) / 4) ** 2)) + 1e-5); v.addScaledVector(first, Math.exp(-((t / 0.10) ** 2)) * 6).addScaledVector(last, Math.exp(-(((1 - t) / 0.05) ** 2)) * 6); out.push(v); }
  const pos = [], nor = [], uv = [], idx = []; let run = 0;
  const edge = (p, u) => { for (let k = 0; k < 4; k++) { const d = bodyAt(p.x, p.y, p.z) - 0.0022; if (d < 0) p.addScaledVector(u, -d * 1.1); } return p; }; // the edges of a flat strap would cut into a round chest
  for (let i = 0; i < n; i++) {
    const a = line[Math.max(0, i - 1)], b = line[Math.min(n - 1, i + 1)], t = b.clone().sub(a).normalize(), u = out[i].addScaledVector(t, -out[i].dot(t)).normalize(), side = t.clone().cross(u); if (i) run += line[i].distanceTo(line[i - 1]); const rim = [-1, 1].map((s) => edge(line[i].clone().addScaledVector(side, s * WIDE / 2), u));
    for (const [s, h, ns, nu] of [[-1, 0, 0, 1], [1, 0, 0, 1], [1, 0, 1, 0], [1, -1, 1, 0], [1, -1, 0, -1], [-1, -1, 0, -1], [-1, -1, -1, 0], [-1, 0, -1, 0]]) { const p = rim[s < 0 ? 0 : 1].clone().addScaledVector(u, h * THICK), m = side.clone().multiplyScalar(ns).addScaledVector(u, nu); pos.push(p.x, p.y, p.z); nor.push(m.x, m.y, m.z); uv.push(0.5 + s * 0.5, run / WIDE); }
    if (i) for (const k of [0, 2, 4, 6]) { const c = (i - 1) * 8 + k, d = i * 8 + k; idx.push(c, c + 1, d, c + 1, d + 1, d); }
  }
  return { position: new Float32Array(pos), normal: new Float32Array(nor), uv: new Float32Array(uv), index: idx };
}
const solid = (...parts) => { // [geometry, x, y, z] boxes joined into one part
  const pos = [], nor = [], uv = [], index = []; for (const [g0, x, y, z] of parts) { const g = (g0.index ? g0.toNonIndexed() : g0).translate(x, y, z), k = pos.length / 3; pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); uv.push(...g.attributes.uv.array); for (let i = 0; i < g.attributes.position.count; i++) index.push(k + i); }
  return { position: new Float32Array(pos), normal: new Float32Array(nor), uv: new Float32Array(uv), index };
};
const join = (...list) => { const pos = [], nor = [], uv = [], index = []; for (const g of list) { const k = pos.length / 3; for (const [a, b] of [[pos, g.position], [nor, g.normal], [uv, g.uv]]) for (const v of b) a.push(v); for (const i of g.index) index.push(k + i); } return { position: new Float32Array(pos), normal: new Float32Array(nor), uv: new Float32Array(uv), index }; };
const box = (w, h, d, r) => new RoundedBoxGeometry(w, h, d, 3, r);
const moved = (g, m) => { const p = V(), n = new T.Matrix3().getNormalMatrix(m), P = g.position.slice(), N = g.normal.slice(); for (let i = 0; i < P.length; i += 3) { p.fromArray(P, i).applyMatrix4(m).toArray(P, i); p.fromArray(N, i).applyMatrix3(n).normalize().toArray(N, i); } return { ...g, position: P, normal: N }; };
/** The tongue: origin where the fingers hold it, +x is the way it goes into the buckle, the strap comes from the other side. */
const tongue = () => ({ metal: solid([box(0.030, 0.0024, 0.024, 0.0008), 0.027, 0, 0], [box(0.006, 0.0026, 0.052, 0.0009), -0.013, 0, 0]), black: solid([box(0.024, 0.0125, 0.054, 0.004), 0.002, 0, 0]) });
export function buildBelt() {
  const B = car.belt, D = car.z, ring = V(...B.ring), end = V(...B.buckle), floor = V(...B.floor), S = car.shoulders;
  const chest = ribbon(tight([B.ring, [S[0] + 0.05, S[1] + 0.13, D - 0.165], [S[0] + 0.19, S[1] - 0.06, D - 0.06], [S[0] + 0.19, S[1] - 0.20, D + 0.10], [end.x + 0.02, end.y + 0.05, end.z - 0.012]]), V(0.9, 0.1, 0.4), V(0.5, 0.1, 0.85));
  const lap = ribbon(tight([[end.x + 0.022, end.y + 0.048, end.z - 0.012], [S[0] + 0.17, S[1] - 0.215, D + 0.13], [S[0] + 0.19, S[1] - 0.21, D], [S[0] + 0.15, S[1] - 0.24, D - 0.14], B.floor]), V(0.5, 0.1, 0.85), V(0.4, 0.2, -0.9));
  const t = tongue(), down = V(-0.18, -0.98, 0.06).normalize(), wide = V(0.98, -0.18, 0).normalize(), m = new T.Matrix4().makeBasis(down, wide.clone().cross(down).normalize(), wide).setPosition(end.x + 0.012, end.y + 0.034, end.z);
  return { strap: join(chest, lap), metal: moved(t.metal, m), black: moved(t.black, m), tongue: t, piece: ribbonPiece(), gap: chestGap(chest) };
}
const chestGap = (g) => { let far = 0; for (let i = 0; i < g.position.length; i += 24) far = Math.max(far, bodyAt(g.position[i], g.position[i + 1], g.position[i + 2])); return far; };
/** One metre of strap along +x, its broad side up: the game puts it between two points and stretches it. */
function ribbonPiece() { const g = box(1, THICK, WIDE, 0.0005).translate(0.5, 0, 0); return { position: g.attributes.position.array, normal: g.attributes.normal.array, uv: g.attributes.uv.array, index: Array.from({ length: g.attributes.position.count }, (_, i) => i) }; }
/** Where the left hand is when it takes the hanging tongue and when it pushes it into the buckle, in right-hand space, and where in the hand the tongue is held. */
export const pinch = () => { const j = joints(FREE.pinch), a = j[0][3], b = j[4][3]; return a.map((v, i) => (v + b[i]) / 2); };
export function beltHands() {
  const m = (p) => V(p[0], p[1], -p[2]), B = car.belt, tip = pinch(); // the left hand lives in a mirrored car
  return { hang: touch(m(B.hang).add(V(0.012, 0, -0.006)), V(-0.42, 0.10, 0.90), V(-0.86, -0.12, -0.40), tip), buckle: touch(m(B.buckle).add(V(0.016, 0.042, 0)), V(-0.52, -0.70, -0.42), V(-0.62, 0.28, 0.72), tip) };
}
