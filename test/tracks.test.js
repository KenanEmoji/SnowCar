import assert from 'node:assert/strict';
import { test } from 'node:test';
import { autopilot, Car } from '../src/physics.js';
import { MAX_DEPTH, TILE, TrackLog } from '../src/tracks.js';

const STEP = 1 / 60, go = { steer: 0, throttle: 0.7, brake: 0, handbrake: false };
const drive = (log, car, s, fall = 0, input = go) => { let n = 0; for (let t = 0; t < s; t += STEP) { log.weather(STEP, fall); car.loose = log.looseUnder(car); for (let k = 0; k < 2; k++) car.step(STEP / 2, input); n += log.roll(car).length; } return n; };

test('snow piles up while it falls, stops at a limit and settles afterwards', () => {
  const log = new TrackLog();
  for (let i = 0; i < 600; i++) log.weather(1 / 30, 1);
  assert.ok(log.depth > 0.04 && log.depth < 0.08, `20 s: ${log.depth}`);
  for (let i = 0; i < 9000; i++) log.weather(1 / 30, 1);
  assert.equal(log.depth, MAX_DEPTH);
  for (let i = 0; i < 30 * 60; i++) log.weather(1 / 30, 0);
  assert.ok(log.depth < MAX_DEPTH && log.depth > MAX_DEPTH * 0.8);
});

test('wheels leave marks that are still there after driving away, until snow buries them', () => {
  const log = new TrackLog(), car = new Car(null);
  drive(log, car, 1.2);
  const n = log.total, spot = [Math.floor(car.x / TILE), Math.floor(car.z / TILE)];
  assert.ok(n > 8, `marks ${n}`);
  drive(log, car, 12);
  const kept = log.inTile(...spot);
  assert.ok(kept.length > 0); assert.equal(log.left(kept[0]), 1);
  for (let i = 0; i < 1800; i++) log.weather(1 / 30, 1);
  assert.ok(log.left(kept[0]) < 0.5, `left ${log.left(kept[0])}`);
});

test('a sideways slide leaves a wider mark than straight driving', () => {
  const log = new TrackLog(), base = { heading: 0, steer: 0, speed: 8, slip: 0, airborne: false, z: 0 };
  log.roll({ ...base, x: 0 }); const [a] = log.roll({ ...base, x: 0.5 });
  const log2 = new TrackLog(); log2.roll({ ...base, x: 0 }); const [b] = log2.roll({ ...base, x: 0, z: 0.5, slip: 8 });
  assert.ok(log2.data[b * 8 + 4] > log.data[a * 8 + 4] * 1.8);
});

test('deep fresh snow slows the car, its own track is firmer', () => {
  const run = (prepare) => { const log = new TrackLog(), car = new Car(null); log.depth = MAX_DEPTH; prepare?.(log); drive(log, car, 4); return car.speed; };
  const clean = new Car(null); for (let i = 0; i < 480; i++) clean.step(1 / 120, go);
  const deep = run(), rutted = run((log) => { const c = new Car(null); drive(log, c, 4.4); log.time += 5; });
  assert.ok(deep < clean.speed - 0.5, `${deep} vs ${clean.speed}`); assert.ok(rutted > deep + 0.2, `${rutted} vs ${deep}`);
});

test('a full lap is possible in the deepest snow', () => {
  const log = new TrackLog(), car = new Car(null); log.depth = MAX_DEPTH;
  let last = car.q.i, done = 0, worst = 0, t = 0;
  for (; t < 220 && done < 1340; t += STEP) { car.loose = log.looseUnder(car); const a = autopilot(car, 0.9); car.step(STEP / 2, a); car.step(STEP / 2, a); log.roll(car); let d = car.q.i - last; if (d < -600) d += 1347; done += d; last = car.q.i; worst = Math.max(worst, car.q.dist); }
  assert.ok(done >= 1300, `samples ${done} in ${t}s`); assert.ok(worst < 6, `offset ${worst}`);
});
