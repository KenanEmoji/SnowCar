// Track, terrain height and tree layout. No three.js here, so it runs in tests.
import { clamp, fbm2, lerp, noise2, rng, smoothstep } from './noise.js';

export const WORLD_SIZE = 1500;
export const ROAD_HALF = 4.8;
export const RIBBON_HALF = 14;
export const STEP = 2; // metres between track samples
export const LAKE = { x: 35, z: -200, rx: 125, rz: 88, y: 0 };

export const PONDS = [
  { x: 123, z: 64, rx: 77, rz: 48 },
  { x: -42, z: 169, rx: 52, rz: 36 },
];
export const SPAWN = { x: 125, z: 185, heading: -Math.PI / 2 };

// Unploughed wheel tracks between the settlements, lake and rally circuit.
export const TRAILS = [
  [[140,332],[146,267],[131,227],[125,185],[126,155],[109,126],[64,106],[22,77],[19,26],[66,-20],[117,-54],[94,-106],[35,-200]],
  [[-150,82],[-108,69],[-56,97],[22,77],[64,106],[109,126],[159,123],[220,99],[296,90]],
  [[-120,322],[-79,255],[-6,224],[46,188],[86,168],[125,185],[189,207],[254,198],[342,200]],
  [[-178,-4],[-124,-38],[-91,-85],[-49,-111],[94,-106],[212,-94],[295,-63],[358,-20]],
];
export const VILLAGE = [
  [112,172,0.20],[108,152,-0.15],[143,162,0.42],[151,144,-0.18],[95,184,0.12],
  [-16,107,0.14],[-34,111,-0.24],[-52,81,0.37],[209,77,-0.12],[231,80,0.27],
];

function basin(x, z, p) {
  const u = (x - p.x) / p.rx, v = (z - p.z) / p.rz;
  return Math.hypot(u, v) + 0.09 * Math.sin(5*u + 2*v) * Math.cos(4*v);
}

// Wide passes between trees lead out of the valley.
function clearing(x, z) {
  return Math.hypot((x - 52) / 218, (z - 56) / 219) < 1 ||
    Math.abs(x - 90 - 45 * Math.sin(z / 64)) < 30 ||
    Math.abs(z - 130 - 60 * Math.sin(x / 90)) < 29 ||
    Math.abs(x + z - 65) < 37;
}

const CONTROL = [
  [-260, 300], [-120, 322], [20, 288], [140, 332], [272, 300], [342, 200],
  [296, 90], [358, -20], [318, -140], [205, -192], [120, -206], [35, -200],
  [-55, -190], [-150, -218], [-250, -272], [-352, -232], [-374, -120],
  [-290, -40], [-178, -4], [-150, 82], [-240, 138], [-352, 162], [-388, 244], [-340, 296],
];

const lakeR = (x, z) => {
  const a = Math.atan2(z - LAKE.z, x - LAKE.x);
  const wobble = 1 + 0.09 * Math.sin(a * 3 + 1) + 0.05 * Math.sin(a * 7);
  return Math.hypot((x - LAKE.x) / LAKE.rx, (z - LAKE.z) / LAKE.rz) / wobble;
};

/** Natural terrain before the road is cut into it. */
export function baseHeight(x, z) {
  const r = Math.hypot(x, z);
  const hills = 10 + fbm2(x / 210 + 3.7, z / 210 - 1.3, 3) * 34;
  const bumps = fbm2(x / 46, z / 46, 2) * 3.2;
  const rim = smoothstep(396, 745, r);
  const ridge = 1 - Math.abs(fbm2(x / 330 + 9, z / 330, 3)) * 1.7; // crests, not domes
  const mountains = rim * (28 + 117 * Math.max(0, ridge) ** 1.5 + 9 * fbm2(x / 70, z / 70, 3));
  const h = Math.max(3.5, hills) + bumps + mountains;
  const lr = lakeR(x, z);
  const natural = lerp(-2.5, h, smoothstep(0.93, 2.1, lr)) + smoothstep(0.98, 1.12, lr) * 1.3;
  const valley = smoothstep(1, 1.55, Math.hypot((x-55)/188, (z-70)/168));
  const field = lerp(3.4 + 2.4 * noise2(x/78, z/76) + bumps * 0.43, natural, valley);
  const shore = Math.min(basin(x,z,PONDS[0]), basin(x,z,PONDS[1]));
  return lerp(-0.85, field, smoothstep(0.78, 1.6, shore));
}

function buildTrack() {
  const n = CONTROL.length;
  const at = (i) => CONTROL[((i % n) + n) % n];
  const dense = [];
  for (let i = 0; i < n; i++) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    for (let k = 0; k < 200; k++) {
      const t = k / 200, t2 = t * t, t3 = t2 * t;
      const c = (a) => 0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t +
        (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2 + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t3);
      dense.push([c(0), c(1)]);
    }
  }
  let total = 0;
  const cum = [0];
  for (let i = 0; i < dense.length; i++) {
    const a = dense[i], b = dense[(i + 1) % dense.length];
    total += Math.hypot(b[0] - a[0], b[1] - a[1]);
    cum.push(total);
  }
  const count = Math.round(total / STEP);
  const step = total / count;
  const x = new Float32Array(count), z = new Float32Array(count);
  for (let i = 0, j = 0; i < count; i++) {
    const s = i * step;
    while (cum[j + 1] < s) j++;
    const t = (s - cum[j]) / (cum[j + 1] - cum[j]);
    const a = dense[j], b = dense[(j + 1) % dense.length];
    x[i] = lerp(a[0], b[0], t);
    z[i] = lerp(a[1], b[1], t);
  }
  const wrap = (i) => ((i % count) + count) % count;
  const tx = new Float32Array(count), tz = new Float32Array(count), curv = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    const a = wrap(i - 1), b = wrap(i + 1);
    const dx = x[b] - x[a], dz = z[b] - z[a], l = Math.hypot(dx, dz);
    tx[i] = dx / l; tz[i] = dz / l;
  }
  for (let i = 0; i < count; i++) {
    const a = wrap(i - 3), b = wrap(i + 3);
    curv[i] = (tx[a] * tz[b] - tz[a] * tx[b]) / (6 * step);
  }
  const smooth = (src, w) => src.map((_, i) => {
    let sum = 0;
    for (let k = -w; k <= w; k++) sum += src[wrap(i + k)];
    return sum / (2 * w + 1);
  });
  let y = Float32Array.from(x, (_, i) => baseHeight(x[i], z[i]));
  for (let pass = 0; pass < 3; pass++) y = smooth(y, 16);
  const lake = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    const r = lakeR(x[i], z[i]);
    lake[i] = 1 - smoothstep(0.92, 1.18, r);
    y[i] = lerp(Math.max(y[i], 0.5), -0.9, 1 - smoothstep(0.9, 1.5, r));
  }
  // Cut hills down until nothing is steeper than 14 %, then round the crests.
  const rise = 0.14 * step;
  for (let i = 0; i < count * 2; i++) y[wrap(i + 1)] = Math.min(y[wrap(i + 1)], y[wrap(i)] + rise);
  for (let i = count * 2; i > 0; i--) y[wrap(i - 1)] = Math.min(y[wrap(i - 1)], y[wrap(i)] + rise);
  y = smooth(y, 6);
  return { count, step, length: total, x, z, y, tx, tz, curv, lake, wrap };
}

export const track = buildTrack();

/** Closest point on the road. `hint` is the last known sample index (or -1). */
export function nearest(px, pz, hint = -1) {
  const t = track;
  let best = -1, bd = Infinity;
  const test = (i) => {
    const dx = px - t.x[i], dz = pz - t.z[i], d = dx * dx + dz * dz;
    if (d < bd) { bd = d; best = i; }
  };
  if (hint >= 0) for (let k = -25; k <= 25; k++) test(t.wrap(hint + k));
  if (hint < 0 || bd > 60 * 60) for (let i = 0; i < t.count; i++) test(i);
  const along = clamp((px - t.x[best]) * t.tx[best] + (pz - t.z[best]) * t.tz[best], -t.step, t.step);
  const f = along / t.step, j = t.wrap(best + (f < 0 ? -1 : 1)), a = Math.abs(f);
  const cx = lerp(t.x[best], t.x[j], a), cz = lerp(t.z[best], t.z[j], a);
  const nx = -t.tz[best], nz = t.tx[best];
  const lat = (px - cx) * nx + (pz - cz) * nz;
  return {
    i: best, s: (best + f) * t.step, lat, dist: Math.max(Math.abs(lat), Math.hypot(px - cx, pz - cz)),
    y: lerp(t.y[best], t.y[j], a), lake: lerp(t.lake[best], t.lake[j], a),
  };
}

/** Height of the cut road relative to its centreline. */
export function roadProfile(dist, lat, s, lake) {
  const dry = 1 - lake;
  const ruts = -0.05 * Math.exp(-(((dist - 0.78) / 0.24) ** 2));
  const size = 0.72 + 0.45 * noise2(s * 0.11, lat > 0 ? 5 : 45);
  const bank = 0.19 * size * Math.exp(-(((dist - 6.7) / 1.05) ** 2));
  return (ruts + bank + 0.12 * smoothstep(5, 8, dist)) * dry;
}

export function heightFrom(px, pz, q) {
  const base = baseHeight(px, pz);
  return lerp(q.y + roadProfile(q.dist, q.lat, q.s, q.lake), base, smoothstep(8, 46, q.dist));
}

/** What a wheel stands on at (px, pz). */
export function ground(px, pz, hint) {
  const q = nearest(px, pz, hint);
  const h = heightFrom(px, pz, q);
  const ice = h < LAKE.y;
  return { y: ice ? LAKE.y : h, ice, road: q.dist < ROAD_HALF + 0.4, q };
}

/** Deterministic forest: { x, z, y, h (height), rot, lean, r (trunk radius) }. */
export function buildTrees(count = 7200) {
  const rand = rng(77);
  const out = [];
  let tries = 0;
  while (out.length < count && tries++ < count * 12) {
    let x, z;
    if (rand() < 0.46) {
      const i = Math.floor(rand() * track.count);
      const side = rand() < 0.5 ? -1 : 1;
      const d = side * (10.5 + 62 * rand() ** 1.7);
      x = track.x[i] - track.tz[i] * d + (rand() - 0.5) * 6;
      z = track.z[i] + track.tx[i] * d + (rand() - 0.5) * 6;
    } else {
      x = (rand() - 0.5) * 1360;
      z = (rand() - 0.5) * 1360;
    }
    if (clearing(x,z) || lakeR(x, z) < 1.12) continue;
    if (noise2(x / 60 + 40, z / 60) < -0.42) continue; // clearings
    const q = nearest(x, z);
    if (q.dist < 9.6) continue;
    const y = heightFrom(x, z, q);
    if (y > 120) continue;
    const h = 5.5 + 9.5 * rand() ** 1.3;
    out.push({ x, z, y: y - 0.15, h, rot: rand() * 6.283, lean: (rand() - 0.5) * 0.07, r: 0.16 + h * 0.017 });
  }
  // Small groups mark the shore without closing the open approaches.
  for (const [cx, cz] of [[97,160],[159,170],[147,201],[111,199],[167,135],[88,197],[-86,38],[28,180],[-53,58],[39,-15],[-103,-144],[68,137],[187,145],[22,60],[214,19],[-105,119],[-29,-28],[65,-66],[169,-34]]) {
    for (let j = 0; j < 13; j++) {
      const angle = j * 2.4 + rand(), radius = Math.sqrt(j) * (2.8 + rand());
      const x = cx + Math.cos(angle)*radius, z = cz + Math.sin(angle)*radius;
      const g = ground(x,z);
      if (Math.abs(x - SPAWN.x) < 10 || g.ice || g.q.dist < 12 || g.y < 0.8) continue;
      const h = 6 + rand()*8;
      out.push({ x, z, y: g.y - 0.15, h, rot: rand()*6.28, lean: 0.04*(rand()-0.5), r: 0.16 + h*0.017 });
    }
  }
  return out;
}

export function buildRocks(count = 420) {
  const rand = rng(991);
  const out = [];
  let tries = 0;
  while (out.length < count && tries++ < count * 10) {
    const i = Math.floor(rand() * track.count);
    const d = (rand() < 0.5 ? -1 : 1) * (10.5 + 50 * rand() ** 2);
    const x = track.x[i] - track.tz[i] * d, z = track.z[i] + track.tx[i] * d;
    const q = nearest(x, z);
    if (clearing(x,z) || q.dist < 9.8 || lakeR(x, z) < 1.02) continue;
    const r = 0.5 + 1.9 * rand() ** 2.2;
    out.push({ x, z, y: heightFrom(x, z, q) - r * 0.2, r, rot: rand() * 6.283, sx: 0.8 + rand() * 0.7, sy: 0.6 + rand() * 0.4 });
  }
  return out;
}

/** Spatial hash of round obstacles for collisions. */
export class Obstacles {
  constructor(items, cell = 12) {
    this.cell = cell;
    this.map = new Map();
    for (const o of items) {
      const k = this.key(o.x, o.z);
      if (!this.map.has(k)) this.map.set(k, []);
      this.map.get(k).push(o);
    }
  }
  key(x, z) { return Math.floor(x / this.cell) * 4096 + Math.floor(z / this.cell); }
  near(x, z, fn) {
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
      const list = this.map.get(this.key(x + a * this.cell, z + b * this.cell));
      if (list) for (const o of list) fn(o);
    }
  }
}
