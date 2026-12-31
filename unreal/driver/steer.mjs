// usage: node unreal/driver/steer.mjs [car = niva] [frames per second = 90] [log=file]. The hands at the wheel without the game: the same rules and numbers as TurnL/R, HoldL/R and SleeveL/R in py/driver.py. RULES='{"home":0.92}' tries others.
// Turns the wheel to every angle and back, throws it from side to side and shifts gears meanwhile, and measures the gap between the two arms. Below zero they go through each other.
import * as T from 'three';
import { car, goodHold, holdRim, holdSpoke, onRim, PLACES, SHOULDER, sitIn, solveArm, spokeAt, V, wristOf, style, L2 } from './grip.js';
import { FINGERS, joints } from './hand.js';
import { brake, lever, reach } from './poses.js';
import { tip } from './card.js';
import { beltHands } from './belt.js';
import fs from 'node:fs';
let FPS = 90, DT = 1 / FPS, TURN = 3.4, LEFT = [], JOBS = [], table = [];
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), to = (a, b, k) => a + (b - a) * clamp(DT * k, 0, 1), ease = (t) => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) ** 2);
let SOLID = null, bones = [];
/** How deep the fingers of one hand are in the wheel, in metres (negative). SOLID is the wheel's own shape: distance from a point in the wheel's space, x away from the driver, y up, z right. */
function inWheel(h, turn) {
  const x = clamp((h.a + 1.4) / 0.1, 0, 43.999), i = Math.floor(x), t = x - i, tilt = car.wheel.tilt, C = Math.cos(tilt), S = Math.sin(tilt); let deep = 0;
  for (let f = 0; f < 4; f++) { const w = spokeAt(h.side * (h.a + PLACES[f]) - turn); for (let k = 0; k < 9; k++) {
    const q = (n, j) => bones[n][j][f][k], mix = (n) => q(n, 0).clone().lerp(q(n, 1), w), p = mix(i).lerp(mix(i + 1), t), dx = p.x - car.wheel.x, dy = p.y - car.wheel.y, z = h.side * (p.z - car.z), X = dx * C - dy * S, Y = dx * S + dy * C, r = Math.hypot(Y, z), a = Math.atan2(z, Y) - turn;
    deep = Math.min(deep, SOLID(X, r * Math.cos(a), r * Math.sin(a)) - FINGERS[f].r[Math.floor(k / 3)] * 0.95); } }
  return deep;
}
/** Puts the hands into the car of a card. */
function prepare(card, fps, solid = null) {
  SOLID = solid;
  sitIn(card); FPS = fps; DT = 1 / FPS; TURN = car.wheel.turn * Math.PI / 180; table = []; for (let i = 0; i <= 44; i++) table.push(onRim(-1.4 + i * 0.1, car.z));
  if (solid) { bones = []; for (let i = 0; i <= 44; i++) bones.push([holdRim, holdSpoke].map((hold) => { const h = hold(-1.4 + i * 0.1, car.z), J = joints(h.pose).map((c) => c.map((p) => V(...p).applyQuaternion(h.quat).add(h.pos))); return [0, 1, 2, 3].map((f) => [0, 1, 2].flatMap((k) => [0.3, 0.65, 1].map((u) => J[f][k].clone().lerp(J[f][k + 1], u)))); })); }
  const B = car.buttons.map((b) => reach(b, tip)); LEFT = [...(car.belt ? Object.values(beltHands()) : []), ...B.filter((b) => b.hand < 0).map((b) => b.from)];
  JOBS = [null, car.lever && lever(), car.handbrake && brake(), ...B.filter((b) => b.hand > 0).map((b) => b.from)];
}
const rim = (a) => { const x = clamp((a + 1.4) / 0.1, 0, 43.999), i = Math.floor(x), p = table[i], q = table[i + 1]; return { pos: p.pos.clone().lerp(q.pos, x - i), quat: p.quat.clone().slerp(q.quat, x - i) }; };
const THICK = [[0, 0.036], [0.034, 0.048], [0.06, 0.050], [0.13, 0.0525], [0.22, 0.058], [L2, 0.062]], thick = (d) => { for (let i = 1; i < THICK.length; i++) if (d <= THICK[i][0]) { const [a, b] = [THICK[i - 1], THICK[i]]; return a[1] + (b[1] - a[1]) * (d - a[0]) / (b[0] - a[0]); } return 0.062; };
const text = fs.readFileSync(new URL('../py/driver.py', import.meta.url), 'utf8').match(/RULES = dict\((.*?)\)/)[1]; // the game's own numbers
export const RULES = { ...Object.fromEntries(text.split(',').map((p) => p.split('=')).map(([k, v]) => [k.trim(), +v])), ...JSON.parse(process.env.RULES ?? '{}') };
/** One hand. `a` is its place on the rim from twelve o'clock towards its own side, so both hands obey the same rules. */
class Hand {
  constructor(side) { Object.assign(this, { side, a: RULES.home, go: 1, time: 0.3, job: 0, loose: 0 }); this.place = this.a; this.now = rim(this.a); this.from = this.now; }
  send(job, a, time) { this.from = { pos: this.now.pos.clone(), quat: this.now.quat.clone() }; this.job = job; this.go = 0; this.time = time; if (job === 0) { this.a = a; this.place = goodHold(a, this.wheel ?? 0, this.side); } }
  turn(dw, o, w) {
    this.wheel = w.now;
    if (this.job !== 0 || this.go < 1) return;
    const da = this.side * dw, alone = o.job !== 0 || o.go < 1, R = RULES;
    // the other hand is back on the wheel: the top is no longer free
    if (!alone && this.a < R.top - 0.06) { this.send(0, R.home, 0.30); return; }
    // never both hands high up: the higher one goes down
    if (!alone && this.a < R.side && o.a < R.side && this.a <= o.a) { this.send(0, da < 0 && Math.abs(w.target - w.now) > 0.45 ? R.drop : R.home, 0.27); return; }
    if (Math.abs(w.target) < 0.25 && Math.abs(w.now) > 0.12) { this.loose = to(this.loose, 1, 14); this.a = to(this.a, R.home, 5); return; }
    this.loose = to(this.loose, 0, 10); const far = R.low, near = o.job !== 0 ? R.alone : o.go < 1 && o.a < R.side ? R.wait : R.top, next = this.a + da;
    if ((da > 0 && next > far) || (da < 0 && next < near)) {
      if (!alone && (da < 0 || o.a > R.free) && Math.abs(w.target - w.now) > 0.45) this.send(0, da > 0 ? R.reach : R.drop, 0.27);
      else { this.a = to(this.a, clamp(this.a, near, far), 12); this.loose = to(this.loose, 1, 20); }
    } else { this.a = next; if (w.steady > (this.side > 0 ? 0.45 : 0.75) && Math.abs(this.a - goodHold(R.home, w.now, this.side)) > 0.3 && !alone) this.send(0, R.home, 0.42);
      else if (w.steady > 0.05) this.a = to(this.a, goodHold(this.a, w.now, this.side), 7); } // the rim slipped and stopped under half a hand: it slides on a little
  }
  hold() {
    // on its way to the rim the hand looks for a place where all its fingers lie the same way
    if (this.job === 0 && this.go < 1) this.place = to(this.place, goodHold(this.a, this.wheel ?? 0, this.side), 20); else this.place = this.a;
    this.go = Math.min(1, this.go + DT / Math.max(0.05, this.time)); if (this.job === 0 && this.go >= 1) this.a = this.place; let aim = this.job ? (this.side > 0 ? JOBS : [null, ...LEFT])[this.job] : rim(this.place); aim = { pos: aim.pos.clone(), quat: aim.quat.clone() };
    if (this.go < 1) { const t = ease(this.go), lift = Math.sin(Math.PI * t); aim.pos.lerpVectors(this.from.pos, aim.pos, t); aim.quat.slerpQuaternions(this.from.quat, aim.quat, t); aim.pos.addScaledVector(this.job ? (this.side < 0 ? (this.job === 2 ? V(0.15, 0.03, 0) : V(0.02, 0.04, 0.05)) : V(-0.03, 0.05, 0)) : V(-0.11, 0.06, 0), lift); }
    this.now = aim; this.points = arm(aim, this.side);
  }
}
/** Points along the hand and the arm with their thickness. */
function arm(aim, side) {
    const wrist = wristOf(aim.pos, aim.quat), shoulder = SHOULDER(car.z, 1), elbow = solveArm(shoulder, wrist, 1, style.elbow), P = [];
    const flip = (v) => (side > 0 ? v : V(v.x, v.y, 2 * car.z - v.z)); // the left arm is the mirror image in the plane of the wheel's middle
    for (let i = 0; i <= 4; i++) P.push([flip(V(0, -0.05 + 0.12 * i / 4, 0.012).applyQuaternion(aim.quat).add(aim.pos)), 0.040, 'hand']);
    for (let i = 1; i <= 12; i++) P.push([flip(wrist.clone().lerp(elbow, i / 12)), thick(L2 * i / 12), 'forearm']); for (let i = 1; i <= 8; i++) P.push([flip(elbow.clone().lerp(shoulder, i / 8)), 0.064 + 0.014 * i / 8, 'upper arm']); return P;
}
const gap = (L, R) => { let best = [9]; for (const p of L.points) for (const q of R.points) { const d = p[0].distanceTo(q[0]) - p[1] - q[1]; if (d < best[0]) best = [d, p[2], q[2]]; } return best; };
/** path(t) is where the front wheels want the steering wheel; jobs is a list of [time, job, how long] for the right hand. */
export function run(path, seconds, jobs = [], belt = -1, press = 0) {
  const L = new Hand(-1), R = new Hand(1), w = { target: 0, soft: 0, now: 0, steady: 0 }; let worst = [9], covered = 0, both = 0, deep = 0, touching = 0, n = 0, jump = 0; const queue = jobs.map((j) => [...j]); let back = 0, step = 0;
  for (let t = 0; t < seconds; t += DT, n++) {
    if (queue.length && t >= queue[0][0] && R.go >= 1) { const [, job, wait] = queue.shift(); R.send(job, 0, 0.3); back = t + 0.3 + wait; }
    // the left hand fetches the tongue, pulls it across, holds it for a moment and comes back
    if (press && L.go >= 1) { if (step === 0 && t >= belt) { L.send(press, 0, 0.34); step = 1; } else if (step === 1 && t > belt + 0.6) { L.send(0, RULES.home, 0.36); step = 2; } } else if (belt >= 0 && L.go >= 1) { if (step === 0 && t >= belt) { L.send(1, 0, 0.5); step = 1; } else if (step === 1) { L.send(2, 0, 0.75); step = 2; } else if (step === 2 && t > belt + 1.4) { L.send(0, RULES.home, 0.42); step = 3; } }
    if (R.job && t > back && R.go >= 1) R.send(0, RULES.home, 0.36);
    w.target += clamp(path(t) - w.target, -14 * DT, 14 * DT); w.soft = to(w.soft, w.target, 11); const was = w.now; w.now += clamp(w.soft - w.now, -8 * DT, 8 * DT); const dw = w.now - was; w.steady = Math.abs(dw) < 0.35 * DT ? w.steady + DT : 0;
    const pl = L.now.pos.clone(), pr = R.now.pos.clone(); L.turn(dw, R, w); R.turn(dw, L, w); L.hold(); R.hold();
    if (SOLID) { const d = Math.min(...[L, R].filter((h) => h.job === 0 && h.go >= 1).map((h) => inWheel(h, w.now)), 0); deep = Math.min(deep, d); if (d < -0.0065) touching++; }
    jump = Math.max(jump, pl.distanceTo(L.now.pos) / DT, pr.distanceTo(R.now.pos) / DT); const g = gap(L, R); if (g[0] < worst[0]) worst = [...g, t, w.now, -L.a, R.a, L.job, R.job, L.go, R.go]; if (Math.min(L.a, R.a) < 0.35) covered++; const h = (o) => o.job === 0 && o.now.pos.distanceTo(rim(0).pos) < 0.155; if (h(L) && h(R)) both++;
  }
  return { worst, covered: covered / n, both: both / n, jump, deep, touching: touching / n };
}
/** The same measurement on the hands of the real game, from 'getall BP_Driver_C NowL' and NowR in a log of acts.sh. */
function checkLog(log) {
  const F = new Map(); for (const m of fs.readFileSync(log, 'utf8').matchAll(/\[ *(\d+)\][^\n]*\.(NowL|NowR|SteerNow|JobR|WheelTurn) = ([^\r\n]*)/g)) { if (!F.has(+m[1])) F.set(+m[1], {}); F.get(+m[1])[m[2]] = m[3]; }
  const read = (x, shift = 0) => { const n = (k) => { const m = x.match(new RegExp(`${k}=\\(([^)]*)\\)`)); return m[1].match(/-?[\d.]+(?:e-?\d+)?/gi).map(Number); }, q = n('Rotation'), p = n('Translation'); return { pos: V(p[0] / 100, p[2] / 100, p[1] / 100 + shift), quat: new T.Quaternion(-q[0], -q[2], -q[1], q[3]) }; };
  { const r = [...F.values()].find((o) => o.NowL && o.NowR), off = Math.max(read(r.NowL, 2 * car.z).pos.distanceTo(rim(RULES.home).pos), read(r.NowR).pos.distanceTo(rim(RULES.home).pos)); console.log(`at rest the hands are ${(off * 1000).toFixed(1)} mm from where they should be`); } // the left hand lives in a mirrored car: shifted to the driver's wheel
  let worst = [9], most = 0; for (const [k, r] of F) { if (!r.NowL || !r.NowR) continue; most = Math.max(most, Math.abs(+r.SteerNow)); const g = gap({ points: arm(read(r.NowL, 2 * car.z), -1) }, { points: arm(read(r.NowR), 1) }); if (g[0] < worst[0]) worst = [...g, k, r.SteerNow]; if (process.argv.includes('all')) console.log(k, r.SteerNow, r.JobR, (g[0] * 100).toFixed(1)); }
  console.log(`${F.size} frames, wheel up to ${most.toFixed(2)}: least gap ${(worst[0] * 100).toFixed(1)} cm, ${worst[1]}/${worst[2]} at frame ${worst[3]}, wheel ${worst[4]}`); return worst[0];
}
let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const show = (name, r) => { const [g, p, q, t, w, a, b, ja, jb] = r.worst; console.log(`${name.padEnd(34)} gap ${(g * 100).toFixed(1).padStart(5)} cm  ${p}/${q} at ${t.toFixed(2)} s, wheel ${w.toFixed(2)}, hands ${a.toFixed(2)} ${b.toFixed(2)}${ja || jb ? ` job ${jb}` : ''}  over the gauges ${(r.covered * 100).toFixed(0)} %, both hands on top ${(r.both * 100).toFixed(0)} %${SOLID ? `, fingers ${(-r.deep * 1000).toFixed(1)} mm in the wheel, more than the leather gives ${(r.touching * 100).toFixed(1)} % of the time` : ''}  fastest hand ${r.jump.toFixed(1)} m/s`); return g; };
/** Drives the car of a card in every way that is hard on the arms. Returns the least air between them in metres. */
export function checkArms(card, fps = 90, solid = null) {
  prepare(card, fps, solid); let deepest = 0, share = 0; seed = 7; let low = 9; const keep = (g) => { low = Math.min(low, g); }, M = TURN, jobs = JOBS.map((o, i) => (o ? i : 0)).filter(Boolean);
  const angles = []; for (let i = 0; i < 35; i++) if (i !== 17) angles.push(M * (i / 17 - 1));
  const worstOf = (name, list) => { const r = list.reduce((p, q) => (q.worst[0] < p.worst[0] ? q : p)); r.jump = Math.max(...list.map((q) => q.jump)); r.covered = Math.max(...list.map((q) => q.covered)); r.both = Math.max(...list.map((q) => q.both)); r.deep = Math.min(...list.map((q) => q.deep)); r.touching = Math.max(...list.map((q) => q.touching)); deepest = Math.min(deepest, r.deep); share = Math.max(share, r.touching); keep(show(`${name} (${list.length})`, r)); };
  worstOf('turn, wait, back', angles.map((x) => run((t) => (t < 0.3 || t > 2.6 ? 0 : x), 4)));
  worstOf('turn slowly', angles.map((x) => run((t) => x * clamp(t / 3, 0, 1), 4)));
  worstOf('from one side to the other', angles.map((x) => run((t) => (t < 0.3 ? 0 : t < 1.6 ? x : -x), 4)));
  worstOf('left-right without a pause', [0.3, 0.45, 0.6, 0.8, 1.1, 1.5, 2.2].flatMap((p) => [0.35 * M, 0.68 * M, M].map((x) => run((t) => (Math.floor(t / p) % 2 ? -x : x), 8))));
  worstOf('driving at random', Array.from({ length: 12 }, () => { const s = Array.from({ length: 40 }, () => (rnd() * 2 - 1) * M), l = 0.25 + rnd() * 0.9; return run((t) => s[Math.floor(t / l) % 40], 12); }));
  worstOf('shifting and pressing in a turn', jobs.flatMap((job) => [-M, -0.6 * M, -0.3 * M, 0.3 * M, 0.6 * M, M].flatMap((x) => [0.2, 0.45, 0.8].map((d) => run((t) => (t < 0.3 ? 0 : t < 2.6 ? x : -x), 5, [[0.3 + d, job, 0.5], [2.7 + d, job, 0.5]])))));
  if (LEFT.length) worstOf('putting the belt on while driving', [-0.3, -0.1, 0, 0.1, 0.3].flatMap((x) => [0.4, 0.8].map((b) => run((t) => (t < 0.3 ? 0 : x * M), 4, [], b))));
  const other = car.belt ? 2 : 0; if (LEFT.length > other) worstOf('the left hand at its buttons', LEFT.slice(other).flatMap((_, i) => [-0.3, 0, 0.3].map((x) => run((t) => (t < 0.3 ? 0 : x * M), 3, [], 0.5, other + 1 + i))));
  console.log(low > 0 ? `the arms never touch: at least ${(low * 100).toFixed(1)} cm of air` : `THE ARMS TOUCH: ${(low * 100).toFixed(1)} cm`); checkArms.deepest = deepest; checkArms.share = share; return low;
}
if (process.argv[1]?.replaceAll('\\', '/').endsWith('driver/steer.mjs')) {
  const args = process.argv.slice(2), log = args.find((a) => a.startsWith('log='))?.slice(4), fps = +(args.find((a) => /^\d+$/.test(a)) ?? 90), name = args.find((a) => /^[a-z][\w-]*$/.test(a) && a !== 'all') ?? 'niva', card = (await import(`../cars/${name}.js`)).default;
  prepare(card, fps); process.exitCode = (log ? checkLog(log) : checkArms(card, fps, name === 'niva' ? (await import('../../src/cabin-shapes.js')).wheel : null)) > 0 ? 0 : 1;
}
