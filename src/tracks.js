// Memory of every wheel mark in the fresh snow. No rendering here, so it runs in tests.
import { clamp } from './noise.js';

export const TILE = 6; // metres. Marks are filed by tile so any patch of ground can be redrawn later
export const FLOATS = 8; // x0 z0 x1 z1 | half width, strength, berm, lean
export const MAX_DEPTH = 0.24; // metres of fresh snow
export const BASE = 0.1; // loose snow that always lies off the road
const RATE = 0.0027, SETTLE = MAX_DEPTH / 480, CELL = 0.4;

const key = (i, j) => (i + 4096) * 8192 + j + 4096;

export class TrackLog {
  constructor(capacity = 48000) {
    this.cap = capacity; this.data = new Float32Array(capacity * FLOATS); this.born = new Float64Array(capacity);
    this.tiles = new Map(); this.cells = new Map();
    this.total = 0; this.depth = 0; this.fill = 1; this.time = 0;
    this.last = [null, null, null, null];
  }

  /** Snow falls and buries old marks, or slowly settles once the sky clears. */
  weather(dt, strength) {
    this.time += dt;
    const before = this.depth;
    if (strength > 0.05) this.depth = Math.min(MAX_DEPTH, before + strength * RATE * dt);
    else this.depth = Math.max(0, before - SETTLE * dt);
    // a mark keeps its floor while the snow around it and inside it rises together
    if (strength > 0.05) this.fill *= (BASE + before) / (BASE + before + strength * RATE * dt);
  }

  /** Move the four wheels. Returns indices of the marks added by this call. */
  roll(car) {
    const added = [], c = Math.cos(car.heading), s = Math.sin(car.heading);
    for (let k = 0; k < 4; k++) {
      const lx = k < 2 ? 1.1 : -1.1, lz = k % 2 ? 0.73 : -0.73, x = car.x + c * lx - s * lz, z = car.z + s * lx + c * lz, p = this.last[k];
      if (car.airborne || !p) { this.last[k] = car.airborne ? null : [x, z]; continue; }
      const dx = x - p[0], dz = z - p[1], d = Math.hypot(dx, dz);
      if (d < 0.22) continue;
      this.last[k] = [x, z];
      if (d > 4) continue; // teleported
      const wheel = car.heading + (k < 2 ? car.steer : 0), across = (-Math.sin(wheel) * dx + Math.cos(wheel) * dz) / d; // sideways share
      const half = 0.5 * (0.25 * Math.sqrt(1 - across * across) + 0.56 * Math.abs(across));
      added.push(this.add(p[0], p[1], x, z, half, 0.96, clamp(0.34 + car.speed * 0.008 + car.slip * 0.09, 0, 1), clamp(across * 1.4, -1, 1)));
    }
    return added;
  }

  add(x0, z0, x1, z1, half, strength, berm, lean) {
    const i = this.total % this.cap;
    this.data.set([x0, z0, x1, z1, half, strength, berm, lean], i * FLOATS); this.born[i] = this.fill;
    for (const t of this.tilesOf(i)) { const k = key(...t); let list = this.tiles.get(k); if (!list) this.tiles.set(k, (list = [])); list.push(this.total); }
    const cell = key(Math.floor((x0 + x1) / 2 / CELL), Math.floor((z0 + z1) / 2 / CELL)), old = this.cells.get(cell);
    if (!old || this.time - old.t > 1) this.cells.set(cell, { t: this.time, fill: this.fill, seen: old ? old.fill : 0 });
    this.total++;
    return i;
  }

  tilesOf(i) {
    const o = i * FLOATS, d = this.data, r = d[o + 4] + 0.3, lo = (a, b) => Math.floor((Math.min(a, b) - r) / TILE), hi = (a, b) => Math.floor((Math.max(a, b) + r) / TILE), out = [];
    for (let a = lo(d[o], d[o + 2]); a <= hi(d[o], d[o + 2]); a++) for (let b = lo(d[o + 1], d[o + 3]); b <= hi(d[o + 1], d[o + 3]); b++) out.push([a, b]);
    return out;
  }

  /** Marks still remembered in a tile, oldest first. */
  inTile(a, b) {
    const k = key(a, b), list = this.tiles.get(k);
    if (!list) return [];
    if (list[0] < this.total - this.cap) { const kept = list.filter((n) => n >= this.total - this.cap); this.tiles.set(k, kept); return kept.map((n) => n % this.cap); }
    return list.map((n) => n % this.cap);
  }

  /** 0..1: how much of a mark is left after the snow that fell on it since. */
  left(i) { return this.fill / this.born[i]; }

  /** Loose snow in front of the tyres, in metres. Ground that was already driven on is firm. */
  looseUnder(car) {
    const c = Math.cos(car.heading), s = Math.sin(car.heading);
    let sum = 0;
    for (const lz of [-0.73, 0.73]) {
      const m = this.cells.get(key(Math.floor((car.x + c * 1.3 - s * lz) / CELL), Math.floor((car.z + s * 1.3 + c * lz) / CELL)));
      const was = m ? (this.time - m.t > 0.6 ? m.fill : m.seen) : 0;
      sum += this.depth * (1 - 0.85 * (was ? this.fill / was : 0));
    }
    return sum / 2;
  }
}
