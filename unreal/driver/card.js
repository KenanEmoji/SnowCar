// Turns a cabin card into the numbers the game's driver needs: how the hand holds this rim at every angle, this lever, this handbrake and these buttons.
import * as T from 'three';
import { avoid, car, deltas, holdRim, holdSpoke, L1, L2, PLACES, SHOULDER, sitIn, SPOKE, V } from './grip.js';
import { BONES, joints } from './hand.js';
import { brake, brakeRest, FREE, lever, leverRest, pinch, reach } from './poses.js';
import { knee } from './body.js';
import { beltHands } from './belt.js';
const V3 = (v) => [v.x, v.y, v.z], Q4 = (q) => [q.x, q.y, q.z, q.w], round = (a) => a.map((v) => +v.toFixed(6));
/** The 15 finger bones of a pose: place and turn relative to the rest pose, in the hand's space. */
const fingers = (pose) => { const J = joints(pose), D = deltas(pose), q = new T.Quaternion(), p = V(), s = V(); return D.map((m, i) => { m.decompose(p, q, s); return round([...J[Math.floor(i / 3)][i % 3], ...Q4(q)]); }); };
const hand = (h) => round([...V3(h.pos), ...Q4(h.quat)]);
/** A hand in the space of the part it holds, so that it goes where the part goes. */
const local = (m, h) => { const q = m.clone().invert().multiply(new T.Matrix4().compose(h.pos, h.quat, V(1, 1, 1))), p = V(), r = new T.Quaternion(); q.decompose(p, r, V()); return round([...V3(p), ...Q4(r)]); };
export const tip = joints(FREE.point)[0][3].map((v, i) => v + joints(FREE.point)[0].slice(2).reduce((a, p, k) => a + (k ? 1 : -1) * p[i], 0) * 0.36); // the leather reaches a little past the last joint
export function cardData(card) {
  sitIn(card); const { gates, gears } = card.gearbox, L = car.lever && lever(), B = car.handbrake && brake(), free = { hand: [0, 0, 0, 0, 0, 0, 1], fingers: fingers(FREE.open) };
  // the rim, seen by a right hand whose wheel stands in the middle of the car (side offset 0). Angles from twelve o'clock, outwards positive
  const rim = [], from = -1.4, step = 0.1, notes = []; for (let i = 0; i <= 44; i++) { const a = from + i * step, h = holdRim(a, 0); rim.push({ hand: hand(h), fingers: fingers(h.pose), behind: fingers(holdSpoke(a, 0).pose) }); if (i % 6 === 0) notes.push(`${a.toFixed(1)}: ${h.degrees.map((d) => d.join('/')).join(' ')} wrist ${h.bend.toFixed(0)}`); }
  const degrees = (list) => list.map(([m, h]) => [m * 180 / Math.PI, h * 180 / Math.PI]);
  return { notes, data: {
    name: card.name, mirror: car.mirror, side: car.z, shoulder: V3(SHOULDER(0, 1)), elbow: [-0.1, -0.84, 0.60], L1, L2, wrist: [0.002, -0.05, 0], knee: knee(), eye: card.seat.eye, look: card.seat.look, view: card.seat.view, swing: card.pedals.brake,
    turn: car.wheel.turn * Math.PI / 180, ratio: car.wheel.ratio * Math.PI / 180, gears, ready: card.gearbox.ready ?? 9999, gates: car.lever ? [gates.R, gates.N, ...gates.forward] : [], rim: { from, step, table: rim }, places: PLACES, spokes: { arcs: degrees(car.spokes.arcs.map(([a, b]) => [(a + b) / 2, (b - a) / 2])), early: SPOKE.early * 180 / Math.PI, sure: SPOKE.sure * 180 / Math.PI, avoidR: degrees(avoid(1)), avoidL: degrees(avoid(-1)) },
    lever: L ? { hand: local(leverRest(), L), fingers: fingers(L.pose) } : free, brake: B ? { hand: local(brakeRest(), B), fingers: fingers(B.pose) } : free, hasBrake: !!B,
    open: { fingers: fingers(FREE.open) }, point: { fingers: fingers(FREE.point), tip }, pinch: { fingers: fingers(FREE.pinch), at: pinch() }, belt: car.belt && { ...car.belt, hands: Object.fromEntries(Object.entries(beltHands()).map(([k, h]) => [k, hand(h)])) }, buttons: car.buttons.map((b) => { const r = reach(b, tip); return { name: b.name, side: r.hand, knob: r.knob, from: hand(r.from), to: hand(r.to) }; }),
    // what can be looked at, in the car's own space (not mirrored): a point with a size, or a window with half its width and height. do: a button's number, -2 belt, -3 buckle, -4 handbrake
    spots: [...card.buttons.map((b, i) => ({ do: i, at: b.at, size: b.size ?? 0.03 })), ...(card.spots ?? []).map((q) => ({ do: { belt: -2, unbelt: -3, handbrake: -4 }[q.do] ?? card.buttons.findIndex((b) => b.name === q.do), at: q.at ?? q.area, size: q.size ?? 0, half: q.half }))], bones: BONES.map((o) => `F${o.c}${o.k}`),
  } };
}
