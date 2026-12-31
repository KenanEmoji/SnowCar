// How the hand holds things. Everything is in right-hand space (the car's space, +z passenger side); the left hand is its mirror image.
import * as T from 'three';
import niva from '../cars/niva.js';
import { FINGERS, joints, REST, THUMB } from './hand.js';
export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), DEG = Math.PI / 180;
const UP = V(), SIDE = V(0, 0, 1), FACE = V(); // in the rim's plane: up and to the side; FACE looks at the driver
/** The car the driver sits in. Everything here is left-hand drive: a car with its wheel on the right is seen in a mirror (`mirror`). */
export const car = {};
export function sitIn(card) {
  const mirror = card.wheel.at[2] > 0, m = (p) => (mirror ? [p[0], p[1], -p[2]] : [...p]), w = card.wheel, tilt = w.tilt * DEG, L = card.gearbox.lever, B = card.handbrake;
  UP.set(Math.sin(tilt), Math.cos(tilt), 0); FACE.set(-Math.cos(tilt), Math.sin(tilt), 0);
  return Object.assign(car, { card, mirror, wheel: { ...w, x: w.at[0], y: w.at[1], z: m(w.at)[2], tilt }, z: m(w.at)[2], shoulders: card.seat.shoulders, pedals: card.pedals, spokes: { arcs: (card.spokes?.arcs ?? []).map(([a, b]) => (mirror ? [-b * DEG, -a * DEG] : [a * DEG, b * DEG])), back: card.spokes?.back ?? 0.02 },
    lever: L && { ...L, at: m(L.at), lean: L.lean * DEG }, handbrake: B && { ...B, at: m(B.at), lean: B.lean * DEG }, belt: card.belt && Object.fromEntries(Object.entries(card.belt).map(([k, p]) => [k, m(p)])), buttons: card.buttons.map((b) => ({ ...b, at: m(b.at), fingers: m(b.fingers), palm: m(b.palm), push: b.push && m(b.push), turn: b.turn && (mirror ? -b.turn : b.turn) })) });
}
const LEATHER = 0.0004;
export const rimPoint = (a, phi = 0, off = 0, zc = -car.z) => V(car.wheel.x, car.wheel.y, zc).addScaledVector(radial(a), car.wheel.r + off * Math.cos(phi)).addScaledVector(FACE, off * Math.sin(phi));
const radial = (a) => UP.clone().multiplyScalar(Math.cos(a)).addScaledVector(SIDE, Math.sin(a));
export const toRim = (p, zc) => { const d = p.clone().sub(V(car.wheel.x, car.wheel.y, zc)), h = d.dot(FACE); return Math.hypot(d.addScaledVector(FACE, -h).length() - car.wheel.r, h); };

export const style = { diagonal: 13, bar: [0.0735, 0.0300], elbow: [-0.1, -0.84, 0.60], phi: 1.62, spread: 0.22 };
export const L1 = 0.31, L2 = 0.275;
/** Shoulder to elbow to wrist. The elbow hangs out to the side. `s` is +1 for the right arm. */
export function solveArm(shoulder, wrist, s2 = 1, hint = style.elbow) {
  const d = wrist.clone().sub(shoulder), dist = Math.min(d.length(), L1 + L2 - 0.002); d.normalize();
  const along = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist), up = Math.sqrt(Math.max(0, L1 * L1 - along * along)), h = V(hint[0], hint[1], s2 * hint[2]);
  h.addScaledVector(d, -h.dot(d)).normalize(); return shoulder.clone().addScaledVector(d, along).addScaledVector(h, up);
}
/** The seat is on the left of the car, so in right-hand space the right hand's wheel centre is at car.z and the left hand's at -car.z. */
export const SHOULDER = (zc, side) => V(car.shoulders[0], car.shoulders[1], zc + 0.2 * side);
export const wristOf = (pos, quat) => V(0.002, -0.05, 0).applyQuaternion(quat).add(pos);

/** Hand on the rim at an angle from twelve o'clock (outwards positive), with its shoulder on the same side. */
export function onRim(angle, zc) {
  const P = rimPoint(angle, 0, 0, zc), t0 = rimPoint(angle - 0.1, 0, 0, zc).sub(P), t = radial(angle).cross(FACE).normalize(); if (t.dot(t0) < 0) t.negate();
  const pos = V(), quat = new T.Quaternion(), shoulder = SHOULDER(zc, 1); let e = shoulder.clone().add(V(0.2, -0.23, 0.07)), turn = 0;
  for (let i = 0; i < 8; i++) {
    const x = t.clone(), d = P.clone().sub(e).normalize(), along = d.dot(x), y = d.addScaledVector(x, -along).normalize(), z = x.clone().cross(y);
    turn = Math.min(style.diagonal * DEG, Math.max(-style.diagonal * DEG, Math.asin(along)));
    const q = new T.Quaternion().setFromAxisAngle(z, -turn); x.applyQuaternion(q); y.applyQuaternion(q);
    quat.setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, z)); pos.copy(P).addScaledVector(y, -style.bar[0]).addScaledVector(z, -style.bar[1]);
    e = solveArm(shoulder, wristOf(pos, quat));
  }
  const wrist = wristOf(pos, quat), bend = V(0, 1, 0).applyQuaternion(quat).angleTo(wrist.clone().sub(e)) / DEG;
  return { pos, quat, turn: turn / DEG, bend, elbow: e };
}
const curl = (a, b) => [a, b, 0.62 * b].map((v) => v * DEG), none = [[1, 0, 0], [1, 0, 0], [1, 0, 0]];
/** One natural curl for the whole row: the last joint always bends with the middle one, neighbours bend alike, nobody enters the bar. gap(point) is the distance to the bar's surface. */
export function closeFingers(world, gap, spread = style.spread, first = [58, 66], range = [16, 92, 30, 102]) {
  const gaps = (i, x) => { const flex = FINGERS.map(() => x), j = joints({ flex, thumb: none, spread })[i].map(world), out = []; for (let k = 0; k < 3; k++) for (const u of [0.35, 0.7, 1]) out.push(gap(j[k].clone().lerp(j[k + 1], u)) - FINGERS[i].r[k] * 0.95 - LEATHER); return out; };
  const table = FINGERS.map((_, i) => { const m = []; for (let a = range[0]; a <= range[1]; a += 3) for (let b = range[2]; b <= range[3]; b += 3) { let e = 0; for (const g of gaps(i, curl(a, b))) e += g < 0 ? (g * 1000) ** 2 * 9 : (g * 1000) ** 2 * 0.35; m.push([a, b, e + ((a - first[0]) / 9) ** 2 + ((b - first[1]) / 9) ** 2]); } return m; });
  let row = table.map((m) => m.reduce((p, q) => (q[2] < p[2] ? q : p)));
  for (let n = 0; n < 5; n++) row = table.map((m, i) => { const near = [row[i - 1], row[i + 1]].filter(Boolean), cost = (q) => q[2] + near.reduce((x, r) => x + ((q[0] - r[0]) / 4) ** 2 + ((q[1] - r[1]) / 6) ** 2, 0); return m.reduce((p, q) => (cost(q) < cost(p) ? q : p)); });
  return { flex: row.map((r) => curl(r[0], r[1])), degrees: row.map((r) => r.slice(0, 2)), inside: Math.min(...row.flatMap((r, i) => gaps(i, curl(r[0], r[1])))) };
}
/** The thumb: the smoothest line from its root on to the rim's face, pointing up along it. */
function layThumb(hand, zc, angle) {
  const world = (p) => V(...p).applyQuaternion(hand.quat).add(hand.pos), back = hand.quat.clone().invert(), p0 = world(THUMB.base), R = [1, 2, 2].map((k) => car.wheel.tube + THUMB.r[k] * 0.98 + LEATHER), rest = V(0.62, 0.68, 0.38).normalize().applyQuaternion(hand.quat); let best = 1e9, dirs = null;
  const step = (p, l, phi, off, from) => { let e0 = 1e9, at = null; for (let a = from; a > from - 0.6; a -= 0.01) { const q = rimPoint(a, phi, off, zc), e = Math.abs(q.distanceTo(p) - l); if (e < e0) { e0 = e; at = [q, a]; } } return [at[0].sub(p).normalize(), at[1], e0]; };
  for (let f1 = 1.2; f1 < 2.5; f1 += 0.1) { const A = step(p0, THUMB.len[0], f1, R[0], angle + 0.12), p1 = p0.clone().addScaledVector(A[0], THUMB.len[0]);
    for (let f2 = f1 - 0.4; f2 <= f1 + 0.45; f2 += 0.1) { const B = step(p1, THUMB.len[1], f2, R[1], A[1]), p2 = p1.clone().addScaledVector(B[0], THUMB.len[1]);
      for (let f3 = f2 - 0.4; f3 <= f2 + 0.45; f3 += 0.1) { const C = step(p2, THUMB.len[2], f3, R[2], B[1]);
        const w = (A[2] + B[2] + C[2]) * 700, e = w * w + (A[0].angleTo(B[0]) * 5) ** 2 + (B[0].angleTo(C[0]) * 5) ** 2 + (A[0].angleTo(rest) * 1.2) ** 2 + ((f1 - style.phi) * 2) ** 2 + ((f2 - style.phi) * 3.5) ** 2 + ((f3 - style.phi) * 5) ** 2; if (e < best) { best = e; dirs = [A[0], B[0], C[0]]; } } } }
  return dirs.map((d) => d.clone().applyQuaternion(back).toArray());
}
export function holdRim(angle, zc) {
  const h = onRim(angle, zc), world = (p) => V(...p).applyQuaternion(h.quat).add(h.pos), f = closeFingers(world, (p) => toRim(p, zc) - car.wheel.tube);
  return { ...h, pose: { flex: f.flex, thumb: layThumb(h, zc, angle), spread: style.spread }, degrees: f.degrees, inside: f.inside };
}

/** How far a point is from the rim with a solid plate behind it, as if spokes were everywhere. */
export function toPlate(p, zc) { const d = p.clone().sub(V(car.wheel.x, car.wheel.y, zc)), h = -d.dot(FACE), r = Math.sqrt(Math.max(0, d.lengthSq() - h * h)); return Math.min(toRim(p, zc) - car.wheel.tube, Math.max(r - car.wheel.r + 0.004, h - car.spokes.back, -h - 0.012)); }
/** The same hand where a spoke meets the rim: the fingers pass the rim and lie flat on the back of the spoke. */
export function holdSpoke(angle, zc) {
  const h = onRim(angle, zc), world = (p) => V(...p).applyQuaternion(h.quat).add(h.pos), f = closeFingers(world, (p) => toPlate(p, zc), style.spread, [64, 26], [30, 100, 0, 80]);
  return { ...h, pose: { flex: f.flex, thumb: layThumb(h, zc, angle), spread: style.spread }, degrees: f.degrees, inside: f.inside };
}
/** 0 where the rim is free, 1 where a spoke or the plate meets it. `a`: a place on the rim, clockwise from the wheel's own top. It rises before the edge, so that a finger is out of the way when the spoke comes. */
export const SPOKE = { early: 0.07, sure: 0.025 };
export function spokeAt(a) { let w = 0; for (const [p, q] of car.spokes.arcs) { const half = (q - p) / 2, d = Math.abs(((a - (p + q) / 2 + Math.PI * 5) % (2 * Math.PI)) - Math.PI) - half, t = Math.min(1, Math.max(0, (SPOKE.early - d) / (SPOKE.early - SPOKE.sure))); w = Math.max(w, t * t * (3 - 2 * t)); } return w; }

/** Where the four fingers lie along the rim, seen from the hand's own place (outwards positive). */
export const PLACES = [-0.23, -0.095, 0.045, 0.16];
/** Places on the turned wheel where a hand would have some fingers on the free rim and some behind a spoke: [middle, half width], clockwise from the wheel's top. */
export function avoid(side) {
  const lo = side > 0 ? PLACES[0] : -PLACES[3], hi = side > 0 ? PLACES[3] : -PLACES[0], E = SPOKE.early, S = 0.15, list = []; // S: so far behind the edge no finger shows above it
  for (const [p, q] of car.spokes.arcs) { const a = [p - E - hi, p + S - lo], b = [q - S - hi, q + E - lo]; if (b[0] <= a[1]) list.push([a[0], b[1]]); else list.push(a, b); }
  return list.map(([a, b]) => [(a + b) / 2, (b - a) / 2]);
}
/** The nearest place where the whole hand lies the same way. Angles outwards positive; `turn` is the wheel's. */
export function goodHold(a, turn, side, from = 0.62, to = 2.2) {
  for (const [m, h] of avoid(side)) { const d = (((side * a - turn - m + Math.PI * 7) % (2 * Math.PI)) - Math.PI); if (Math.abs(d) >= h) continue; const near = a + side * (d >= 0 ? h - d : -h - d), far = a + side * (d >= 0 ? -h - d : h - d); return near >= from && near <= to ? near : far >= from && far <= to ? far : a; }
  return a;
}
/** The hand on a turned wheel: every finger holds the free rim or lies behind the spoke that is there. `turn`: the wheel's angle, clockwise; `side`: +1 right hand, -1 left. */
export function holdTurned(angle, zc, turn = 0, side = 1) {
  const A = holdRim(angle, zc), B = holdSpoke(angle, zc), w = PLACES.map((p) => spokeAt(side * (angle + p) - turn));
  return { ...A, weights: w, pose: { ...A.pose, flex: A.pose.flex.map((q, i) => q.map((v, k) => v + (B.pose.flex[i][k] - v) * w[i])) } };
}

const X = V(), Y = V(), Z = V(), ACROSS = V(1, 0, 0), PALM = V(0.35, 0, 0.94);
const frame = (a, b, ref) => { Y.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize(); X.copy(ref).addScaledVector(Y, -ref.dot(Y)).normalize(); Z.crossVectors(X, Y); return new T.Matrix4().makeBasis(X, Y, Z).setPosition(a[0], a[1], a[2]); };
const frames = (pose) => joints(pose).flatMap((p, k) => [0, 1, 2].map((i) => frame(p[i], p[i + 1], k < 4 ? ACROSS : PALM)));
const restInverse = frames(REST).map((m) => m.invert());
/** What each of the 15 finger bones does to the rest shape, in the hand's own space. */
export const deltas = (pose) => frames(pose).map((m, i) => m.multiply(restInverse[i]));
/** Rest shape bent into a pose: positions and normals in hand space. */
export function bend(g, pose) {
  const M = [new T.Matrix4(), ...deltas(pose)], n = g.position.length / 3, P = new Float32Array(n * 3), N = new Float32Array(n * 3), Q = new Float32Array(n * 3), p = V(), q = V(), v = V();
  for (let i = 0; i < n; i++) for (let k = 0; k < 2; k++) {
    const w = g.weights[i * 4 + k]; if (!w) continue; const m = M[g.bones[i * 4 + k]];
    p.fromArray(g.position, i * 3).applyMatrix4(m); q.fromArray(g.normal, i * 3).transformDirection(m); v.fromArray(g.tangent, i * 4).transformDirection(m);
    P[i * 3] += p.x * w; P[i * 3 + 1] += p.y * w; P[i * 3 + 2] += p.z * w; N[i * 3] += q.x * w; N[i * 3 + 1] += q.y * w; N[i * 3 + 2] += q.z * w; Q[i * 3] += v.x * w; Q[i * 3 + 1] += v.y * w; Q[i * 3 + 2] += v.z * w;
  }
  return { position: P, normal: N, tangent: Q };
}
sitIn(niva);
