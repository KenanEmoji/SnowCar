// Moulded cabin parts of the Bronto, laid out from factory photos of the real interior.
// Body space: +x forward, +y up, +z passenger side. No three.js here, so it runs in a worker and in tests.
import { capsule, clamp, groove, poly, rbox, rrect, smax, smin, surfaceNets } from './sdf.js';
import { halfWidth } from './niva-shell.js';

export const DRIVER_Z = -0.33;
export const WHEEL = { x: 0.1, y: 1.092, z: DRIVER_Z, tilt: 0.42, r: 0.1765, tube: 0.0162 };
export const STACK_Z = 0.03;
export const stackX = (y) => 0.235 - (y - 1) * 0.09; // front face of the centre stack
export const LEVER = { x: 0.088, y: 0.765, z: 0.04, length: 0.222 };

// ---------- dashboard

const PROFILE = [[0.62, 0.78], [0.62, 1.226], [0.5, 1.212], [0.37, 1.2], [0.296, 1.184], [0.266, 1.156], [0.272, 1.116], [0.294, 1.102], [0.284, 1.086], [0.296, 0.94], [0.335, 0.872], [0.46, 0.8]];

export function dash(x, y, z) {
  const az = Math.abs(z), zs = z - STACK_Z, xs = x - stackX(y);
  let d = smax(poly(PROFILE, x, y), az - 0.742, 0.03);
  // glove box: shut line, latch pocket, soft pad groove
  d = smax(d, -rbox(x - 0.28, y - 1.048, z - 0.36, 0.022, 0.022, 0.036, 0.01), 0.005);
  // instrument binnacle
  d = smin(d, rbox(x - 0.372, y - 1.118, z - DRIVER_Z, 0.126, 0.1, 0.204, 0.045), 0.04);
  d = smax(d, -rbox(x - 0.22, y - 1.124, z - DRIVER_Z, 0.096, 0.066, 0.166, 0.03), 0.014);
  // corner vents in rounded pods
  d = smin(d, rbox(x - 0.322, y - 1.128, az - 0.658, 0.074, 0.052, 0.07, 0.026), 0.02);
  d = smax(d, -rbox(x - 0.25, y - 1.13, az - 0.658, 0.034, 0.034, 0.051, 0.013), 0.006);
  // centre stack
  let s = rbox(xs - 0.17, y - 0.995, zs, 0.17, 0.212, 0.143, 0.024);
  s = smax(s, -rbox(xs, y - 1.142, zs, 0.007, 0.047, 0.127, 0.016), 0.006);
  for (const k of [-1, 1]) s = smax(s, -rbox(xs - 0.01, y - 1.142, zs - k * 0.0595, 0.036, 0.034, 0.053, 0.008), 0.003);
  s = smax(s, -rbox(xs, y - 1.066, zs, 0.009, 0.0185, 0.128, 0.007), 0.004);
  for (const k of [-1, 0, 1]) s = smax(s, -Math.max(Math.hypot(y - 0.988, zs - k * 0.088) - 0.0415, Math.abs(xs) - 0.0085), 0.007);
  s = smax(s, -rbox(xs, y - 0.888, zs, 0.022, 0.0295, 0.095, 0.006), 0.004);
  return smin(d, s, 0.012);
}

// ---------- floor console

export function console_(x, y, z) {
  const zc = z - 0.025;
  let d = rbox(x + 0.1, y - 0.655, zc, 0.33, 0.105, 0.112, 0.03);
  d = smin(d, rbox(x - 0.24, y - 0.7, zc, 0.1, 0.1, 0.1, 0.03), 0.05);
  d = smax(d, -Math.max(Math.hypot(x + 0.13, z - 0.082) - 0.037, 0.69 - y), 0.006); // cup holder
  d = smax(d, -rbox(x - 0.0, y - 0.765, z + 0.035, 0.14, 0.022, 0.036, 0.014), 0.006); // transfer lever tray
  d = smax(d, -rbox(x + 0.31, y - 0.765, zc, 0.07, 0.026, 0.078, 0.014), 0.008);
  return smin(d, rbox(x + 0.62, y - 0.64, zc, 0.24, 0.055, 0.085, 0.03), 0.04);
}

// ---------- steering wheel, in its own space: -x faces the driver

export function wheel(x, y, z) {
  const r = Math.hypot(y, z), ang = Math.abs(Math.atan2(z, y)), th = Math.PI - ang; // th: angle from the bottom
  const swell = 0.0026 * (Math.exp(-(((ang - 1.12) / 0.17) ** 2)) + 0.7 * Math.exp(-(((ang - 1.95) / 0.16) ** 2)));
  const rim = Math.hypot(r - WHEEL.r, x * 0.94) - WHEEL.tube - swell;
  const front = -0.025 + 0.72 * r * r;
  let pad = r - 0.171;
  pad = smax(pad, (y - (0.05 - 1.55 * z * z)) * 0.86, 0.02);
  const side = rrect(r - 0.13, (th - 0.95) * r, 0.0245, 0.0345, 0.014);
  const low = rrect(r - 0.139, th * r, 0.02, 0.041, 0.013);
  pad = smax(smax(pad, -side, 0.012), -low, 0.012);
  let d = smax(pad, Math.abs(x - front - 0.0135) - 0.0135, 0.011);
  d = smin(d, rim, 0.011);
  return smin(d, Math.max(r - 0.036, Math.abs(x - 0.03) - 0.036), 0.02); // boss behind the hub
}

// ---------- seats, in seat space: origin on the floor of the cushion, x forward

const BACK = { x: -0.215, y: 0.1, a: 0.24 }, cb = Math.cos(BACK.a), sb = Math.sin(BACK.a);
export const backSpace = (x, y) => { const dx = x - BACK.x, dy = y - BACK.y; return [dx * cb + dy * sb, dy * cb - dx * sb]; };

const valley = (t) => 0.0075 * Math.exp(-((t / 0.0095) ** 2));
function seatWith(width, bolster, head, drop = 0) {
  return (x, y, z) => {
    const az = Math.abs(z), [bx, by] = backSpace(x, y);
    let c = rbox(x - 0.02, y - 0.07 - 0.05 * x, z, 0.262, 0.074, width, 0.055);
    c += 0.007 * clamp((width - 0.1 - az) / 0.02, 0, 1);
    c = smin(c, capsule(x, y, az, [-0.18, 0.118, width - 0.045], [0.2, 0.128, width - 0.045], bolster), 0.05);
    c += valley(az - (width - 0.1)) + (az < width - 0.1 ? valley(x - 0.11) : 0);
    const w = width - 0.045 * clamp((by - 0.34) / 0.3, 0, 1);
    let b = rbox(bx, by - 0.3, z, 0.062, 0.315, w, 0.055);
    b += 0.007 * clamp((w - 0.1 - az) / 0.02, 0, 1) * clamp(bx / 0.03, 0, 1);
    b = smin(b, capsule(bx, by, az, [0.045, 0.08, w - 0.045], [0.032, 0.45, w - 0.05], bolster, bolster * 0.72), 0.05);
    if (bx > 0) b += valley(az - (w - 0.1)) + (az < w - 0.1 ? valley(by - 0.43) : 0);
    let d = smin(c, b, 0.02);
    for (const h of head) {
      let q = rbox(bx - 0.004, by - 0.735 + drop, z - h, 0.05, 0.078 - drop * 0.3, 0.132, 0.044);
      q += 0.5 * valley(Math.abs(z - h) - 0.088);
      d = Math.min(d, q);
    }
    return d;
  };
}
export const seat = seatWith(0.248, 0.043, [0]);
export const bench = seatWith(0.35, 0.02, [-0.19, 0.19], 0.075);
const seatZone = (x, y, z) => { const [bx, by] = backSpace(x, y); return by > 0.06 && x < 0 && (bx < 0.09 || by > 0.2) ? [by, z, 1] : [x, z, 0]; };

// ---------- door and rear side trim for the +z side

export function sideTrim(x, y, z) {
  const inner = halfWidth(x, y) - 0.034, face = z - inner;
  const door = rrect(x + 0.02, y - 0.9, 0.482, 0.285, 0.04), rear = rrect(x + 0.935, y - 0.985, 0.42, 0.2, 0.04);
  const region = Math.min(door, rear);
  let slab = smax(Math.abs(face + 0.008) - 0.016, region, 0.014);
  // thick top rail
  slab = smin(slab, smax(Math.max(Math.abs(face + 0.014) - 0.024, Math.abs(y - 1.135) - 0.042), region + 0.004, 0.014), 0.012);
  // raised inner panel
  const card = poly([[-0.42, 0.96], [-0.42, 1.075], [0.05, 1.075], [0.1, 1.045], [0.1, 0.96]], x, y) - 0.012;
  slab = smin(slab, smax(Math.abs(face + 0.022) - 0.01, card, 0.008), 0.006);
  // armrest that sweeps up into the grab handle
  const path = [[-0.43, 0.885], [-0.2, 0.89], [0.06, 0.9], [0.165, 0.94], [0.2, 1.02], [0.195, 1.09]];
  let arm = 1;
  for (let i = 0; i < path.length - 1; i++) {
    const [a, b] = [path[i], path[i + 1]], w = i < 2 ? 0.055 : 0.036;
    arm = smin(arm, capsule(x, y, face * 0.62, [a[0], a[1], -w * 0.62], [b[0], b[1], -(i < 1 ? 0.055 : 0.036) * 0.62], i < 2 ? 0.024 : 0.019), 0.012);
  }
  arm = Math.max(arm, face + 0.002);
  let d = smin(slab, arm, 0.014);
  d = smax(d, -rbox(x + 0.2, y - 0.912, face + 0.045, 0.085, 0.02, 0.02, 0.012), 0.008); // pull cup
  return Math.max(d, face - 0.004);
}

/** Door mirror housing, +z side, glass pocket facing the rear. */
export const SIDE_MIRROR = { x: 0.3, y: 1.248, z: 0.9, w: 0.196, h: 0.138 };
export function mirrorHousing(x, y, z) {
  const u = x - SIDE_MIRROR.x, v = y - SIDE_MIRROR.y, w = z - SIDE_MIRROR.z;
  const dome = clamp((u + 0.01) / 0.085, 0, 1), k = 1 - 0.42 * dome * dome;
  let d = smax(rrect(w, v, 0.112 * k, 0.083 * k, 0.045 * k), -u - 0.012, 0.007);
  d = smax(d, u - 0.072, 0.045);
  const base = capsule(x, y, z, [0.33, 1.178, 0.82], [0.31, 1.168, 0.735], 0.021, 0.026);
  d = smin(smin(d, capsule(x, y, z, [0.345, 1.19, 0.868], [0.34, 1.178, 0.82], 0.019), 0.03), base, 0.02);
  return smax(d, -Math.max(rrect(w, v, 0.1025, 0.0735, 0.036), u - 0.03), 0.0065);
}

// ---------- gloved right hand in a relaxed pose. +y towards the fingertips, +z out of the palm, +x thumb side

export const FINGERS = [
  { x: 0.0305, y: 0.092, len: [0.045, 0.027, 0.0235], r: [0.0118, 0.0106, 0.0096], fan: -0.07 },
  { x: 0.0103, y: 0.097, len: [0.049, 0.031, 0.0245], r: [0.0121, 0.0109, 0.0098], fan: -0.015 },
  { x: -0.0103, y: 0.092, len: [0.046, 0.029, 0.024], r: [0.0117, 0.0105, 0.0095], fan: 0.045 },
  { x: -0.0295, y: 0.082, len: [0.036, 0.022, 0.0215], r: [0.0107, 0.0095, 0.0086], fan: 0.12 },
];
export const THUMB = { base: [0.024, 0.026, 0.013], len: [0.041, 0.031, 0.0265], r: [0.0168, 0.0136, 0.0118] };
/** flex: 4 fingers x 3 joints (radians); thumb: 3 directions. Returns joint positions per chain. */
export const REST = {
  flex: FINGERS.map(() => [0.3, 0.42, 0.26]),
  thumb: [[0.62, 0.68, 0.38], [0.5, 0.78, 0.4], [0.42, 0.82, 0.42]],
};
export function handJoints(pose) {
  const chains = FINGERS.map((f, i) => {
    const pts = [[f.x, f.y, 0]];
    let a = 0;
    f.len.forEach((l, k) => {
      a += pose.flex[i][k];
      const p = pts[k], side = Math.sin(f.fan) * Math.cos(a);
      pts.push([p[0] - side * l, p[1] + Math.cos(a) * Math.cos(f.fan) * l, p[2] + Math.sin(a) * l]);
    });
    return pts;
  });
  const t = [THUMB.base];
  THUMB.len.forEach((l, k) => { const d = pose.thumb[k], n = Math.hypot(...d); t.push(t[k].map((v, c) => v + (d[c] / n) * l)); });
  return [...chains, t];
}
const restJoints = handJoints(REST);
const wristA = [0.002, -0.052, 0], wristB = [0.002, 0.012, 0.001];

export function hand(x, y, z) {
  // palm: metacarpals under one skin, thumb and little-finger pads
  let d = capsule(x, y, z * 1.28, wristA, wristB, 0.031, 0.0285);
  for (const f of FINGERS) d = smin(d, capsule(x, y, z, [f.x * 0.62, 0.012, 0.001], [f.x, f.y, -0.0005], 0.0158, f.r[0] + 0.0022), 0.017);
  d = smin(d, capsule(x, y, z, [0.017, 0.016, 0.009], restJoints[4][1], 0.0195, 0.0158), 0.017);
  d = smin(d, capsule(x, y, z, [-0.021, 0.018, 0.009], [-0.026, 0.068, 0.008], 0.0155, 0.0125), 0.016);
  let digits = 1;
  FINGERS.forEach((f, i) => {
    const p = restJoints[i];
    let q = capsule(x, y, z, p[0], p[1], f.r[0], f.r[1]);
    q = smin(q, capsule(x, y, z, p[1], p[2], f.r[1] + 0.0002, f.r[2]), 0.005);
    q = smin(q, capsule(x, y, z, p[2], p[3], f.r[2] + 0.0002, f.r[2] - 0.0012), 0.005);
    digits = Math.min(digits, q);
  });
  const t = restJoints[4];
  const thumb = smin(capsule(x, y, z, t[1], t[2], THUMB.r[1] + 0.001, THUMB.r[2] + 0.0008), capsule(x, y, z, t[2], t[3], THUMB.r[2] + 0.001, THUMB.r[2] - 0.0016), 0.006);
  d = smin(smin(d, digits, 0.0075), thumb, 0.009);
  // cuff hem and wrist strap
  const cuff = Math.hypot(x - 0.002, z * 1.28);
  d = smin(d, Math.hypot(cuff - 0.0315, y + 0.05) - 0.0035, 0.003);
  d = groove(d, Math.abs(y + 0.006) - 0.0011, 0.0016);
  return smax(groove(d, Math.abs(y + 0.03) - 0.0011, 0.0016), -0.057 - y, 0.004);
}

/** Skin weights: two strongest bones per vertex. Bones: 0 palm, then 3 per chain. */
export function handWeights(x, y, z) {
  let best = 1e9, chain = 0;
  const seg = (a, b) => capsule(x, y, z, a, b, 0);
  restJoints.forEach((p, c) => { const d = Math.min(seg(p[0], p[1]), seg(p[1], p[2]), seg(p[2], p[3])); if (d < best) { best = d; chain = c; } });
  const p = restJoints[chain], r = chain < 4 ? FINGERS[chain].r : THUMB.r;
  let palm = 1e9;
  for (const f of FINGERS) palm = Math.min(palm, seg([f.x * 0.62, 0, 0], [f.x, f.y - 0.006, 0]));
  if (chain === 4) palm = Math.min(palm, seg([0.0, 0.0, 0], [0.012, 0.03, 0.006]));
  const list = [[0, palm + (chain === 4 ? 0.001 : 0)], ...[0, 1, 2].map((k) => [1 + chain * 3 + k, seg(p[k], p[k + 1])])];
  const w = list.map(([b, d]) => [b, 1 / (Math.max(d - r[1] * 0.75, 0) + 0.0016) ** 4]).sort((a, b) => b[1] - a[1]).slice(0, 2);
  const sum = w[0][1] + w[1][1];
  return [w[0][0], w[1][0], w[0][1] / sum, w[1][1] / sum];
}

export function buildCabinShapes(only = null) {
  const jobs = {
    dash: () => surfaceNets(dash, [0.17, 0.75, -0.76], [0.64, 1.25, 0.76], 0.0075),
    console: () => surfaceNets(console_, [-0.9, 0.56, -0.13], [0.36, 0.82, 0.18], 0.007),
    wheel: () => surfaceNets(wheel, [-0.05, -0.205, -0.205], [0.075, 0.205, 0.205], 0.0036),
    seat: () => surfaceNets(seat, [-0.52, -0.03, -0.31], [0.32, 0.98, 0.31], 0.0105, seatZone),
    bench: () => surfaceNets(bench, [-0.52, -0.03, -0.41], [0.32, 0.98, 0.41], 0.015, seatZone),
    trim: () => surfaceNets(sideTrim, [-1.39, 0.59, 0.55], [0.49, 1.21, 0.81], 0.0095),
    mirror: () => surfaceNets(mirrorHousing, [0.27, 1.13, 0.7], [0.39, 1.35, 1.03], 0.006),
    hand: () => surfaceNets(hand, [-0.055, -0.062, -0.034], [0.095, 0.21, 0.09], 0.0023, handWeights),
  };
  const out = {};
  for (const k of only ?? Object.keys(jobs)) out[k] = jobs[k]();
  return out;
}
