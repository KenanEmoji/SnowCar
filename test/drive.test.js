import assert from 'node:assert/strict';
import { test } from 'node:test';
import { autopilot, Car, TOP_SPEED } from '../src/physics.js';
import { buildRocks, buildTrees, ground, nearest, Obstacles, PONDS, SPAWN, RIBBON_HALF, track } from '../src/world.js';

const DT = 1 / 120;
const trees = buildTrees(), rocks = buildRocks();

test('track is a drivable closed loop', () => {
  const t = track;
  assert.ok(t.length > 2000 && t.length < 4000, `length ${t.length}`);
  for (let i = 0; i < t.count; i++) {
    const j = t.wrap(i + 1);
    assert.ok(Math.hypot(t.x[i] - t.x[j], t.z[i] - t.z[j]) < t.step * 1.05, `gap at ${i}`);
    assert.ok(1 / Math.abs(t.curv[i]) > RIBBON_HALF + 1, `radius ${1 / Math.abs(t.curv[i])} at ${i}`);
    assert.ok(Math.abs(t.y[i] - t.y[j]) / t.step < 0.22, `grade at ${i}`);
  }
});

test('road crosses the lake on ice', () => {
  const ice = Array.from({ length: track.count }, (_, i) => ground(track.x[i], track.z[i], i).ice).filter(Boolean).length;
  assert.ok(ice * track.step > 120, `ice length ${ice * track.step}`);
});

test('nothing solid stands on the road', () => {
  for (const o of [...trees, ...rocks]) assert.ok(nearest(o.x, o.z).dist > 9 + (o.sx ? 0 : o.r));
  assert.ok(trees.length > 3000, `trees ${trees.length}`);
});

test('autopilot finishes a lap on the road', () => {
  const car = new Car(new Obstacles([...trees, ...rocks]));
  let travelled = 0, last = car.q.i, time = 0, worst = 0, top = 0;
  while (travelled < track.count && time < 240) {
    car.step(DT, autopilot(car));
    let d = car.q.i - last;
    if (d > track.count / 2) d -= track.count;
    if (d < -track.count / 2) d += track.count;
    travelled += d; last = car.q.i; time += DT;
    worst = Math.max(worst, car.q.dist); top = Math.max(top, car.speed);
  }
  console.log(`lap ${time.toFixed(1)}s, worst offset ${worst.toFixed(1)}m, top ${(top * 3.6).toFixed(0)} km/h, length ${track.length.toFixed(0)}m`);
  assert.ok(travelled >= track.count, 'lap not finished');
  assert.ok(worst < 6, `left the road by ${worst}`);
});

test('full throttle never exceeds top speed or produces NaN', () => {
  const car = new Car(new Obstacles([...trees, ...rocks]));
  for (let i = 0; i < 120 * 40; i++) {
    car.step(DT, { throttle: 1, brake: 0, steer: Math.sin(i / 90), handbrake: i % 400 < 60 });
    assert.ok(Number.isFinite(car.x + car.y + car.z + car.heading + car.bodyRoll));
    assert.ok(car.speed < TOP_SPEED * 1.15, `speed ${car.speed}`);
  }
});

test('car stops, then reverses', () => {
  const car = new Car(null);
  for (let i = 0; i < 360; i++) car.step(DT, { throttle: 1, brake: 0, steer: 0, handbrake: false });
  assert.ok(car.forwardSpeed > 10);
  for (let i = 0; i < 600; i++) car.step(DT, { throttle: 0, brake: 1, steer: 0, handbrake: false });
  assert.ok(car.forwardSpeed < -2);
});

test('free drive crosses a frozen pond and returns to snow without obstacles', () => {
  for (const p of PONDS) assert.ok(ground(p.x, p.z).ice);
  const car = new Car(new Obstacles([...trees, ...rocks]));
  car.place(SPAWN.x, SPAWN.z, SPAWN.heading);
  const surfaces = [];
  for (let i = 0; i < 1200; i++) {
    car.step(DT, { steer: 0, throttle: 1, brake: 0, handbrake: false });
    assert.equal(car.hit, 0);
    if (surfaces.at(-1) !== car.surface) surfaces.push(car.surface);
  }
  assert.deepEqual(surfaces, ['deep', 'ice', 'deep']);
  assert.ok(car.z < 0);
  car.place(SPAWN.x, SPAWN.z, SPAWN.heading);
  assert.equal(car.speed, 0);
  assert.equal(car.airborne, false);
});
