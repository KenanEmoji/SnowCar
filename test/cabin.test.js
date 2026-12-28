import assert from 'node:assert/strict';
import { test } from 'node:test';
import { buildCabinShapes, handJoints, REST } from '../src/cabin-shapes.js';
import { Lights } from '../src/lights.js';
import { Car, GEARS } from '../src/physics.js';

const DT = 1 / 120, run = (car, s, input) => { for (let t = 0; t < s; t += DT) car.step(DT, { steer: 0, throttle: 0, brake: 0, handbrake: false, ...input }); };

test('automatic gearbox goes 1-2-3-4-5 and comes back down', () => {
  const car = new Car(null), seen = [];
  car.step(DT, { steer: 0, throttle: 1, brake: 0 });
  assert.equal(car.gear, 1);
  for (let i = 0; i < 120 * 30; i++) {
    // hold the car on a level spot so only the gearbox is under test
    const f = car.forwardSpeed; car.reset0 ??= { x: car.x, z: car.z, h: car.heading };
    car.step(DT, { steer: 0, throttle: 1, brake: 0 });
    Object.assign(car, { x: car.reset0.x, z: car.reset0.z, heading: car.reset0.h, pitch: 0 });
    if (seen.at(-1) !== car.gear) seen.push(car.gear);
    assert.ok(car.rpm >= 840 && car.rpm <= 5500, `rpm ${car.rpm}`);
    assert.ok(Number.isFinite(f));
  }
  assert.deepEqual(seen, [1, 2, 3, 4, 5]);
  run(car, 6, { brake: 0.5 });
  assert.ok(car.gear <= 1, `gear ${car.gear}`);
});

test('neutral at rest, reverse under brake, first when pulling away', () => {
  const car = new Car(null);
  run(car, 1.2, {}); assert.equal(car.gearName, 'N');
  run(car, 1, { brake: 1 }); assert.equal(car.gearName, 'R'); assert.ok(car.forwardSpeed < -0.5);
  run(car, 1.5, { throttle: 1 }); assert.ok(car.gear >= 1); assert.ok(car.forwardSpeed > 0);
});

test('manual gears hold, respect the limiter and refuse an over-rev', () => {
  const car = new Car(null);
  run(car, 0.6, { throttle: 1 });
  car.manual = true;
  run(car, 5, { throttle: 1 });
  assert.equal(car.gear, 1); assert.ok(car.forwardSpeed < GEARS[0] * 1.15, `speed ${car.forwardSpeed}`);
  for (const g of [2, 3, 4]) { assert.ok(car.shiftBy(1)); assert.equal(car.gear, g); assert.equal(car.shift, 1); run(car, 2.5, { throttle: 1 }); assert.equal(car.shift, 0); }
  car.shiftBy(-1); run(car, 0.5, { throttle: 1 });
  const fast = car.forwardSpeed; car.gear = 2; car.vx = Math.cos(car.heading) * 24; car.vz = Math.sin(car.heading) * 24;
  assert.equal(car.shiftBy(-1), false, `dropped into first at ${fast}`);
});

test('indicators: Z cycles left, right, off; X blinks all four; relay ticks', () => {
  const l = new Lights();
  l.cycleSignal(); l.update(0.01); assert.ok(l.left && !l.right);
  l.cycleSignal(); l.update(0.01); assert.ok(l.right && !l.left);
  l.cycleSignal(); l.update(0.01); assert.ok(!l.left && !l.right);
  l.toggleHazard();
  let ticks = 0, both = 0; for (let i = 0; i < 280; i++) { if (l.update(0.01)) ticks++; if (l.left && l.right) both++; }
  assert.ok(ticks >= 7 && ticks <= 9, `ticks ${ticks}`); assert.ok(both > 120 && both < 160, `lit ${both}`);
});

test('indicator cancels itself after the turn, not before it', () => {
  const l = new Lights(); l.setSignal(1);
  for (let i = 0; i < 100; i++) l.update(0.02, 0); assert.equal(l.signal, 1);
  for (let i = 0; i < 40; i++) l.update(0.02, 1); assert.equal(l.signal, 1);
  l.update(0.02, 0); assert.equal(l.signal, 0);
});

test('L cycles dipped, main, off; a tap on Q flashes and lets go', () => {
  const l = new Lights(); assert.equal(l.beam, 1);
  l.cycleBeam(); assert.ok(l.high); l.cycleBeam(); assert.equal(l.beam, 0); assert.ok(!l.high);
  l.pull(true); l.pull(false); assert.ok(l.high); for (let i = 0; i < 20; i++) l.update(0.02); assert.ok(!l.high);
  l.pull(true); for (let i = 0; i < 100; i++) l.update(0.02); assert.ok(l.high, 'held'); l.pull(false); l.update(0.02); assert.ok(!l.high);
});

test('cabin meshes are closed, finite and inside the car', () => {
  const parts = buildCabinShapes(['wheel', 'mirror', 'hand', 'seat', 'bench']);
  for (const [name, p] of Object.entries(parts)) {
    const n = p.position.length / 3, edges = new Map();
    assert.ok(n > 2000, name);
    for (const v of p.position) assert.ok(Number.isFinite(v));
    for (let i = 0; i < p.index.length; i += 3) for (let k = 0; k < 3; k++) { const a = p.index[i + k], b = p.index[i + ((k + 1) % 3)]; assert.ok(a < n && b < n); const key = a < b ? a * n + b : b * n + a; edges.set(key, (edges.get(key) ?? 0) + 1); }
    let open = 0; for (const c of edges.values()) if (c === 1) open++;
    assert.equal(open, 0, `${name} has ${open} open edges`);
  }
  const w = parts.hand.extra;
  for (let i = 0; i < w.length; i += 4) assert.ok(Math.abs(w[i + 2] + w[i + 3] - 1) < 1e-4);
  assert.equal(handJoints(REST).length, 5);
});
