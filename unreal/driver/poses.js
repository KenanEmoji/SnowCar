// Where the hands go besides the rim, and how the fingers lie there. Right-hand space (the car's space).
import * as T from 'three';
import { FINGERS, joints } from './hand.js';
import { car, closeFingers, V } from './grip.js';
export const place = (centre, y, z, hold) => { y = y.clone().normalize(); z = z.clone(); z.addScaledVector(y, -z.dot(y)).normalize(); const quat = new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(y.clone().cross(z), y, z)); return { quat, pos: centre.clone().addScaledVector(y, -hold[0]).addScaledVector(z, -hold[1]) }; };
const worldOf = (h) => (p) => V(...p).applyQuaternion(h.quat).add(h.pos), flat = (a, b, c) => FINGERS.map((_, i) => [a + i * 0.03, b, c]);
const seg = (p, a, b) => { const d = b.clone().sub(a), t = Math.min(1, Math.max(0, p.clone().sub(a).dot(d) / d.lengthSq())); return p.distanceTo(a.clone().addScaledVector(d, t)); };
const rest = (o) => new T.Matrix4().compose(V(...o.at), new T.Quaternion().setFromEuler(new T.Euler(0, 0, o.lean)), V(1, 1, 1));
export const leverRest = () => rest(car.lever), brakeRest = () => rest(car.handbrake);
export function lever() { // the palm lies over the knob, fingers down its far side
  const ball = V(0, car.lever.length, 0).applyMatrix4(leverRest()), h = place(ball, V(0.88, -0.05, 0.36), V(0.22, -0.95, 0.06), [0.070, car.lever.knob + 0.0117]);
  const f = closeFingers(worldOf(h), (p) => p.distanceTo(ball) - car.lever.knob, 0.75, [38, 46]); return { ...h, pose: { flex: f.flex, thumb: [[0.70, 0.58, 0.46], [0.20, 0.72, 0.66], [-0.10, 0.72, 0.70]], spread: 0.75 }, degrees: f.degrees, inside: f.inside };
}
export function brake() {
  const o = car.handbrake, at = (p) => V(p[0], p[1], 0).applyMatrix4(brakeRest()), a = at(o.grip[0]), b = at(o.grip[1]), h = place(at(o.hold), V(0.12, -0.10, 1), V(0.08, -1, 0), [0.074, o.thick + 0.0128]);
  const f = closeFingers(worldOf(h), (p) => seg(p, a, b) - o.thick, 0.2); return { ...h, pose: { flex: f.flex, thumb: [[0.62, 0.55, 0.56], [0.34, 0.60, 0.74], [0.02, 0.56, 0.83]], spread: 0.2 }, degrees: f.degrees, inside: f.inside };
}
export const FREE = { // hands in the air
  open: { flex: [[0.20, 0.34, 0.20], [0.26, 0.38, 0.22], [0.30, 0.40, 0.23], [0.34, 0.40, 0.24]], thumb: [[0.72, 0.62, 0.32], [0.60, 0.76, 0.26], [0.52, 0.82, 0.24]], spread: 0.8 },
  point: { flex: [[0.22, 0.26, 0.14], [1.02, 1.22, 0.76], [1.12, 1.30, 0.80], [1.15, 1.30, 0.80]], thumb: [[0.58, 0.62, 0.52], [0.10, 0.80, 0.58], [-0.22, 0.86, 0.46]], spread: 0.35 },
  pinch: { flex: [[0.78, 0.86, 0.40], [0.92, 0.98, 0.50], [1.02, 1.08, 0.60], [1.08, 1.12, 0.62]], thumb: [[0.62, 0.52, 0.58], [0.40, 0.74, 0.54], [0.16, 0.90, 0.40]], spread: 0.25 }, // thumb against the first finger: the tongue of the belt
};
/** Fingertip of the pressing finger in hand space: a press target minus this is the hand's place. */
export function press(target, y, z) { return place(target, y, z, [0, 0]); }
/** Pressing a button with the forefinger: where the hand is while its tip touches the target. */
export const touch = (target, y, z, tip) => { const h = place(target, y, z, [0, 0]); h.pos.sub(V(...tip).applyQuaternion(h.quat)); return h; };
/** Thumb and first finger meet here, in hand space. */
export const pinch = () => { const j = joints(FREE.pinch), a = j[0][3], b = j[4][3]; return a.map((v, i) => (v + b[i]) / 2); };
/** The hand at a button of the card: when it arrives and when it has pushed or turned. The left hand lives in a mirrored car. */
export function reach(b, tip) {
  const left = b.hand === 'left', m = (p) => (left ? V(p[0], p[1], -p[2]) : V(...p)), knob = b.turn !== undefined, at = m(b.at), from = touch(at, m(b.fingers), m(b.palm), knob ? pinch() : tip), to = { pos: from.pos.clone(), quat: from.quat.clone() };
  if (knob) { const q = new T.Quaternion().setFromAxisAngle(V(1, 0, 0), (left ? -1 : 1) * b.turn * Math.PI / 180 / 2), back = q.clone().invert(); to.pos.sub(at).applyQuaternion(q).add(at); to.quat.premultiply(q); from.pos.sub(at).applyQuaternion(back).add(at); from.quat.premultiply(back); } else to.pos.add(m(b.push ?? [0, 0, 0]));
  return { hand: left ? -1 : 1, knob, from, to };
}
