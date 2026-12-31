// The rest of the driver, seen when looking down: jacket front, jeans and winter boots. Car space. The right lower leg turns around the knee, so it is a part of its own.
import { capsule, clamp, smax, smin, surfaceNets } from '../../src/sdf.js';
import { car } from './grip.js';
const step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
// taken from the card when the body is built: the driver's middle, how far this seat is from the Niva's, knees and feet
let D, SX, SY, KNEE, FEET;
function sit() { const P = car.pedals; D = car.z; SX = car.shoulders[0] + 0.5; SY = car.shoulders[1] - 1.15; KNEE = [P.knees[0], P.knees[1], D + 0.125]; FEET = { R: [P.right[0], P.right[1], D + P.right[2]], L: [P.left[0], P.left[1], D + P.left[2]] }; }
export const knee = () => { sit(); return KNEE; };
const crease = (u, w, k) => { const s = 0.5 + 0.5 * Math.sin(u + w); return k * (s * s * (3 - 2 * s) - 0.5); };
function torso(x, y, z) {
  x -= SX; y -= SY; const w = z - D, az = Math.abs(w); // pelvis, belly, chest, shoulders under one jacket
  let d = capsule(x, y * 1.0, w * 0.66, [-0.485, 0.835, 0], [-0.515, 1.02, 0], 0.128, 0.122); d = smin(d, capsule(x, y, w * 0.62, [-0.515, 1.02, 0], [-0.545, 1.20, 0], 0.122, 0.112), 0.08);
  d = smin(d, capsule(x, y, az, [-0.54, 1.185, 0.10], [-0.515, 1.155, 0.195], 0.088, 0.082), 0.07); if (d > 0.06) return d;
  d = smax(d, 0.800 - y, 0.03); d += crease(y * 95, 1.6 * Math.sin(w * 13) + Math.sin(x * 21 + w * 7), 0.0085) * step(1.06, 0.86, y) + crease(y * 48, 2.2 * Math.sin(w * 9 + 1), 0.0045); // the jacket piles up in the lap
  const zip = Math.exp(-((w / 0.006) ** 2)) * step(-0.52, -0.40, x); return d - 0.0035 * zip;
}
const thigh = (x, y, z, s) => capsule(x, y, z, [KNEE[0] - 0.012, KNEE[1], D + s * 0.125], [-0.47 + SX, 0.848 + SY, D + s * 0.088], 0.0655, 0.0900);
const shin = (x, y, z, s, foot) => capsule(x, y, z, foot, [KNEE[0], KNEE[1] - 0.004, D + s * 0.125], 0.0500, 0.0620);
const jeans = (d, x, y, z, along) => d + crease(along * 60, 1.7 * Math.sin(z * 31 + x * 11) + 1.1 * Math.sin(y * 27), 0.0050) + 0.0022 * Math.sin(x * 23 + z * 41) * Math.sin(y * 19 + z * 13);
const thighs = (x, y, z) => { let d = Math.min(thigh(x, y, z, -1), thigh(x, y, z, 1)); d = smin(d, capsule(x, y, z, [-0.49 + SX, 0.835 + SY, D - 0.08], [-0.49 + SX, 0.835 + SY, D + 0.08], 0.095), 0.05); return d > 0.05 ? d : smax(jeans(d, x, y, z, x + 0.4 * Math.abs(z - D)), -0.58 + SX - x, 0.02); };
const lower = (s, foot) => (x, y, z) => { const d = shin(x, y, z, s, foot); return d > 0.05 ? d : jeans(d, x, y, z, y * 1.3 - x * 0.7); };
/** A laced winter boot: sole, toe, ankle and a padded collar. */
const boot = (foot) => (x, y, z) => {
  const a = 0.34, c = Math.cos(a), s = Math.sin(a), px = x - foot[0], py = y - foot[1], w = z - foot[2], u = (px * c + py * s) - 0.020, v = py * c - px * s; // along the foot and up from the ankle
  let d = capsule(u, v, w * 0.92, [-0.050, -0.052, 0], [0.085, -0.060, 0], 0.040, 0.034); d = smin(d, capsule(u, v, w * 0.86, [0.085, -0.060, 0], [0.142, -0.062, 0], 0.035, 0.032), 0.03); d = smin(d, capsule(x, y, z, foot.map((q, i) => q - (i === 0 ? 0.0 : i === 1 ? 0.030 : 0)), foot.map((q, i) => q + [-0.050, 0.042, 0][i]), 0.0530, 0.0590), 0.045);
  d -= 0.0028 * Math.exp(-(((v + 0.004 + 0.12 * u) / 0.004) ** 2)) * step(-0.02, 0.03, u); for (let i = 0; i < 5; i++) d = Math.min(d, capsule(u, v, w, [0.032 + i * 0.017, 0.006 - i * 0.0085, -0.020], [0.032 + i * 0.017, 0.006 - i * 0.0085, 0.020], 0.0030)); // laces
  const su = u - clamp(u, -0.050, 0.132), sole = smax(Math.hypot(su, w * (1 + 0.9 * Math.max(0, 0.03 - u))) - 0.0465, Math.abs(v + 0.091) - 0.0125, 0.008); return smin(d, sole, 0.004);
};
/** Distance to the jacket and the jeans: what a belt lies on. */
export const bodyAt = (x, y, z) => { if (D === undefined) sit(); return Math.min(torso(x, y, z), thighs(x, y, z)); };
export function buildBody() {
  sit(); const leg = (s, f) => net(lower(s, f), [KNEE[0] - 0.09, f[1] - 0.085, D + (s < 0 ? -0.24 : 0.02)], [f[0] + 0.085, KNEE[1] + 0.095, D + (s < 0 ? -0.04 : 0.22)], 0.0052), shoe = (f) => net(boot(f), [f[0] - 0.136, f[1] - 0.142, f[2] - 0.09], [f[0] + 0.224, f[1] + 0.128, f[2] + 0.092], 0.0036);
  const net = (f, lo, hi, h) => { const m = surfaceNets(f, lo, hi, h), g = { ...m, uv: new Float32Array((m.position.length / 3) * 2) }; return g; };
  return {
    torso: net(torso, [-0.72 + SX, 0.76 + SY, D - 0.32], [-0.33 + SX, 1.32 + SY, D + 0.32], 0.0058), thighs: net(thighs, [-0.62 + SX, 0.72 + Math.min(SY, KNEE[1] - 0.905), D - 0.22], [KNEE[0] + 0.09, 1.00 + Math.max(SY, KNEE[1] - 0.905), D + 0.22], 0.0056),
    shinL: leg(-1, FEET.L), bootL: shoe(FEET.L), shinR: leg(1, FEET.R), bootR: shoe(FEET.R),
  };
}
