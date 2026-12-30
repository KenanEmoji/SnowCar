// How a hand really holds the rim. The forearm runs into the hand, the four fingers close together as one row, the thumb lies up along the rim's face.
import * as THREE from 'three';
import { DRIVER_Z, FINGERS, handJoints, THUMB, WHEEL } from '../../../src/cabin-shapes.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), c = Math.cos(WHEEL.tilt), s = Math.sin(WHEEL.tilt), DEG = Math.PI / 180;
const UP = V(s, c, 0), SIDE = V(0, 0, 1), FACE = V(-c, s, 0); // in the rim's plane: up and to the side; FACE looks at the driver
const LEATHER = 0.0010;
const centre = (zc) => V(WHEEL.x, WHEEL.y, zc), radial = (a) => UP.clone().multiplyScalar(Math.cos(a)).addScaledVector(SIDE, Math.sin(a));
const point = (zc, a, phi, off) => centre(zc).addScaledVector(radial(a), WHEEL.r + off * Math.cos(phi)).addScaledVector(FACE, off * Math.sin(phi));
/** Distance from a point to the middle line of the rim. */
const toRim = (p, zc) => { const d = p.clone().sub(centre(zc)), h = d.dot(FACE); return Math.hypot(d.addScaledVector(FACE, -h).length() - WHEEL.r, h); };

// diagonal: how far the rim may lie across the palm, degrees; elbow: where the elbow points (back, down, out)
export const style = { diagonal: 20, bar: [0.071, 0.0300], elbow: [-0.1, -0.84, 0.60], phi: 1.62 };

/** Shoulder, elbow and wrist. The elbow hangs out to the side instead of straight down. */
function arm(a, hand) {
  const L1 = 0.31, L2 = 0.275; if (a.s < 0) a.shoulder.set(-0.5, 1.15, DRIVER_Z - 0.2);
  a.wrist.set(0.002, -0.05, 0).applyQuaternion(hand.quat).add(hand.pos); if (a.s < 0) a.wrist.z *= -1;
  const d = a.wrist.clone().sub(a.shoulder), dist = Math.min(d.length(), L1 + L2 - 0.002); d.normalize();
  const along = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist), up = Math.sqrt(Math.max(0, L1 * L1 - along * along)), hint = V(style.elbow[0], style.elbow[1], a.s * style.elbow[2]);
  hint.addScaledVector(d, -hint.dot(d)).normalize(); a.elbow.copy(a.shoulder).addScaledVector(d, along).addScaledVector(hint, up);
}
export function dressArm(driver, a) {
  driver.stretch(a.fore, a.wrist, a.elbow); driver.stretch(a.upper, a.elbow, a.shoulder); a.joint.position.copy(a.elbow);
  a.cuff.quaternion.setFromUnitVectors(V(0, 1, 0), a.elbow.clone().sub(a.wrist).normalize());
}
/** Places a hand on the rim at an angle from twelve o'clock and sets the arm behind it. */
export function hold(driver, side, angle) {
  const hand = side < 0 ? driver.left : driver.right, a = driver.arms.find((q) => q.s === side), zc = side * DRIVER_Z; // the left hand lives in a mirrored space
  const P = point(zc, angle, 0, 0), T = radial(angle).cross(FACE).normalize(); if (T.dot(point(zc, angle - 0.1, 0, 0).sub(P)) < 0) T.negate(); // towards twelve o'clock
  let e = V(-0.3, 0.92, zc + 0.27), turn = 0;
  for (let i = 0; i < 6; i++) {
    const t = T.clone(), d = P.clone().sub(e).normalize(), along = d.dot(t), yy = d.addScaledVector(t, -along).normalize(), zz = t.clone().cross(yy);
    turn = Math.min(style.diagonal * DEG, Math.max(-style.diagonal * DEG, Math.asin(along)));
    const q = new THREE.Quaternion().setFromAxisAngle(zz, -turn); t.applyQuaternion(q); yy.applyQuaternion(q);
    hand.quat.setFromRotationMatrix(new THREE.Matrix4().makeBasis(t, yy, zz)); hand.pos.copy(P).addScaledVector(yy, -style.bar[0]).addScaledVector(zz, -style.bar[1]);
    arm(a, hand); e = a.elbow.clone(); if (side < 0) e.z *= -1;
  }
  const pose = close(hand, zc, angle), f = a.wrist.clone().sub(a.elbow).normalize(); if (side < 0) f.z *= -1;
  dressArm(driver, a);
  return { ...pose, diagonal: Math.round(turn / DEG), elbow: [a.elbow.y, Math.abs(a.elbow.z)].map((v) => Math.round(v * 100)), wrist: Math.round(V(0, 1, 0).applyQuaternion(hand.quat).angleTo(f) / DEG) };
}
/** Finds one natural curl for the whole row: the last joint always bends with the middle one, neighbours bend alike, nobody enters the rim. */
function close(hand, zc, angle) {
  const world = (p) => V(...p).applyQuaternion(hand.quat).add(hand.pos), back = hand.quat.clone().invert(), none = [[1, 0, 0], [1, 0, 0], [1, 0, 0]];
  const gaps = (i, x) => { const flex = FINGERS.map(() => x), j = handJoints({ flex, thumb: none })[i].map(world), out = []; for (let k = 0; k < 3; k++) for (const u of [0.35, 0.7, 1]) out.push(toRim(j[k].clone().lerp(j[k + 1], u), zc) - WHEEL.tube - FINGERS[i].r[k] - LEATHER); return out; };
  const curl = (a, b) => [a, b, 0.62 * b].map((v) => v * DEG);
  const table = FINGERS.map((_, i) => { const m = []; for (let a = 20; a <= 88; a += 4) for (let b = 36; b <= 96; b += 4) { let e = 0; for (const g of gaps(i, curl(a, b))) e += g < 0 ? (g * 1000) ** 2 * 9 : (g * 1000) ** 2 * 0.35; m.push([a, b, e + ((a - 58) / 9) ** 2 + ((b - 66) / 9) ** 2]); } return m; });
  let row = table.map((m) => m.reduce((p, q) => (q[2] < p[2] ? q : p)));
  for (let n = 0; n < 5; n++) row = table.map((m, i) => { const near = [row[i - 1], row[i + 1]].filter(Boolean), cost = (q) => q[2] + near.reduce((x, r) => x + ((q[0] - r[0]) / 6) ** 2 + ((q[1] - r[1]) / 8) ** 2, 0); return m.reduce((p, q) => (cost(q) < cost(p) ? q : p)); });
  // the thumb: the smoothest line from its root on to the rim's face
  const p0 = world(THUMB.base), R = [1, 2, 2].map((k) => WHEEL.tube + THUMB.r[k] + LEATHER), rest = V(0.62, 0.68, 0.38).normalize().applyQuaternion(hand.quat); let best = 1e9, dirs = null;
  const step = (p, l, phi, off, from) => { let e0 = 1e9, at = null; for (let a = from; a > from - 0.6; a -= 0.01) { const q = point(zc, a, phi, off), e = Math.abs(q.distanceTo(p) - l); if (e < e0) { e0 = e; at = [q, a]; } } return [at[0].sub(p).normalize(), at[1], e0]; };
  for (let f1 = 1.2; f1 < 2.5; f1 += 0.1) { const A = step(p0, THUMB.len[0], f1, R[0], angle + 0.12), p1 = p0.clone().addScaledVector(A[0], THUMB.len[0]);
    for (let f2 = f1 - 0.4; f2 <= f1 + 0.45; f2 += 0.1) { const B = step(p1, THUMB.len[1], f2, R[1], A[1]), p2 = p1.clone().addScaledVector(B[0], THUMB.len[1]);
      for (let f3 = f2 - 0.4; f3 <= f2 + 0.45; f3 += 0.1) { const C = step(p2, THUMB.len[2], f3, R[2], B[1]);
        const w = (A[2] + B[2] + C[2]) * 700, e = w * w + (A[0].angleTo(B[0]) * 5) ** 2 + (B[0].angleTo(C[0]) * 5) ** 2 + (A[0].angleTo(rest) * 1.2) ** 2 + ((f1 - style.phi) * 2) ** 2 + ((f2 - style.phi) * 3.5) ** 2 + ((f3 - style.phi) * 5) ** 2; if (e < best) { best = e; dirs = [A[0], B[0], C[0]]; } } } }
  hand.apply({ flex: row.map((r) => curl(r[0], r[1])), thumb: dirs.map((d) => d.clone().applyQuaternion(back).toArray()) });
  return { fingers: row.map((r) => r.slice(0, 2)), inside: Math.round(Math.min(...row.flatMap((r, i) => gaps(i, curl(r[0], r[1])))) * 10000) / 10, thumb: [dirs[0].angleTo(dirs[1]), dirs[1].angleTo(dirs[2])].map((v) => Math.round(v / DEG)) };
}
