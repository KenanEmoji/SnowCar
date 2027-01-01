// The car against something, built the way such a sound comes about: a blow sets the sheet metal ringing in its own tones, the metal folds in many small cracks, plastic snaps, glass breaks and falls, the place answers.
// Used by sounds.mjs: three versions of every strength, so that two hits in a row do not sound alike, and the loop of metal dragged along a wall.
import { rng } from '../src/noise.js';
const TAU = Math.PI * 2;
/** rate: samples a second, filter: the one of sounds.mjs. */
export function crashes(rate, filter) {
  const S = (t) => Math.floor(rate * t), noise = (r, n) => Float64Array.from({ length: n }, () => r() * 2 - 1);
  /** A tone that begins at once and dies away. bend: how much higher it starts while the metal is still giving way. */
  const ring = (y, at, f, k, decay, bend = 0, phase = 0) => { const a = S(at), n = Math.min(y.length - a, S(decay * 7)); let p = phase; for (let i = 0; i < n; i++) { const t = i / rate; p += (TAU * f * (1 + bend * Math.exp(-t * 45))) / rate; y[a + i] += k * Math.sin(p) * Math.exp(-t / decay) * Math.min(1, t / 0.0004); } };
  const burst = (y, r, at, k, decay, type, f, q) => { const n = S(decay * 7), z = filter(noise(r, n + 600), type, f, q), a = S(at); for (let i = 0; i < n && a + i < y.length; i++) y[a + i] += k * z[600 + i] * Math.exp(-i / rate / decay) * Math.min(1, i / (rate * 0.0003)); };
  /** The tones of one sheet: crowded and out of tune with each other. The high ones die first. */
  const sheet = (r, count, lo, hi, long) => Array.from({ length: count }, () => { const f = lo * (hi / lo) ** r(); return { f, k: (0.35 + 0.65 * r()) * (lo / f) ** 0.42, d: long * (lo / f) ** 0.55 * (0.5 + r()) }; });
  const heavy = (r) => Math.min(6, 0.25 / (1 - 0.985 * r()) ** 0.7); // a few big cracks among many small ones
  function hit(seed, { long, boom, panel, folds, plastic, glass, drive, bright }) {
    const r = rng(seed), y = new Float64Array(S(long));
    // the blow itself: the weight of the car, felt more than heard, and the short slap of the contact
    { const [f, k, d] = boom; let p = 0; for (let i = 0; i < y.length; i++) { const t = i / rate; p += (TAU * f * (1 + 0.9 * Math.exp(-t * 38))) / rate; y[i] += k * Math.sin(p) * Math.exp(-t / d) * Math.min(1, t / 0.0012); } burst(y, r, 0, k * 1.5, 0.018, 'lowpass', 420, 1); burst(y, r, 0, k * 0.55 * bright, 0.0045, 'bandpass', 2400, 0.5); }
    const [count, lo, hi, d, k] = panel, M = sheet(r, count, lo, hi, d); for (const m of M) ring(y, r() * 0.003, m.f * (1 + 0.012 * (r() - 0.5)), m.k * k, m.d, 0.05 * r(), r() * TAU);
    // folding: every crack wakes a few tones of the same sheet for a moment
    const [many, span, fk] = folds; for (let c = 0; c < many; c++) { const at = 0.004 + span * r() ** 1.9, a = heavy(r) * fk * Math.exp((-1.6 * at) / span); burst(y, r, at, a * 0.9, 0.0012 + 0.0045 * r(), 'bandpass', 700 + 3600 * r() ** 1.6, 0.8); for (let j = 0; j < 5; j++) { const m = M[Math.floor(r() * M.length)]; ring(y, at, m.f * (0.8 + 0.5 * r()), a * m.k * 0.55, 0.005 + 0.022 * r(), 0.08, r() * TAU); } }
    // bumper, grille, lamp housings: dull, and gone at once
    for (let c = 0; c < plastic[0]; c++) { const at = c ? plastic[1] * r() ** 1.4 : 0.001, a = plastic[2] * (c ? 0.3 + 0.5 * r() : 1); burst(y, r, at, a, 0.002 + 0.002 * r(), 'bandpass', 1700 + 1900 * r(), 0.9); for (let j = 0; j < 4; j++) ring(y, at, 230 + 820 * r(), a * 0.34, 0.007 + 0.011 * r(), 0.1, r() * TAU); }
    if (glass) { const [pieces, gk] = glass; burst(y, r, 0.012, gk * 2.6, 0.030, 'highpass', 3800, 0.7); // the pane goes, then its pieces land and jump
      for (let c = 0; c < pieces; c++) { let at = 0.02 + 0.06 * r() + (r() < 0.4 ? 0 : 0.16 + 0.55 * r() ** 0.8), a = gk * (0.2 + 0.8 * r() ** 2); const f = 2600 * 3.4 ** r(), size = 0.006 + 0.022 * r(); for (let j = 0; j < 3 && at < long - 0.1; j++) { for (const q of [1, 1.47, 2.09, 2.56]) if (f * q < 15000) ring(y, at, f * q * (1 + 0.02 * (r() - 0.5)), (a * 0.5) / q, size / q ** 0.7, 0, r() * TAU); burst(y, r, at, a * 0.3, 0.0008, 'highpass', 4500, 0.7); at += 0.035 + 0.07 * r(); a *= 0.45; } } }
    // steel and air: loud peaks are rounded off, then the answer of the place, soft and without its heights
    const top = y.reduce((m, v) => Math.max(m, Math.abs(v)), 0); let x = y.map((v) => Math.tanh((drive * v) / top)); const wet = filter(x, 'lowpass', 1500, 0.5), out = Float64Array.from(x); for (const [t, g] of [[0.0113, 0.16], [0.0191, 0.12], [0.0317, 0.10], [0.0473, 0.075], [0.0689, 0.05], [0.0971, 0.035]]) for (let i = S(t), o = i; i < out.length; i++) out[i] += g * wet[i - o];
    x = filter(out, 'highpass', 32, 0.7); const e = S(0.06); for (let i = 0; i < e; i++) x[x.length - 1 - i] *= i / e; return x;
  }
  const KIND = [ // a knock on the bumper, a dent, a crash
    { long: 0.38, boom: [84, 0.60, 0.028], panel: [34, 170, 2100, 0.040, 0.085], folds: [7, 0.05, 0.05], plastic: [3, 0.05, 0.62], glass: null, drive: 1.4, bright: 0.7 },
    { long: 0.85, boom: [66, 0.62, 0.045], panel: [64, 120, 3400, 0.085, 0.110], folds: [80, 0.20, 0.21], plastic: [9, 0.16, 0.60], glass: null, drive: 2.3, bright: 1.0 },
    { long: 1.7, boom: [50, 0.85, 0.080], panel: [96, 85, 4600, 0.150, 0.120], folds: [250, 0.46, 0.27], plastic: [20, 0.34, 0.62], glass: [46, 0.30], drive: 3.4, bright: 1.25 }];
  const files = {}; KIND.forEach((c, i) => { for (let v = 0; v < 3; v++) files[`S_Hit${i}${v}`] = hit(4001 + 97 * i + 13 * v, { ...c, boom: [c.boom[0] * (0.94 + 0.06 * v), c.boom[1], c.boom[2]] }); });
  { // dragged along a wall: the metal catches and lets go many times a second, and every time the sheet answers
    const r = rng(4999), n = rate * 4, y = new Float64Array(n), M = sheet(r, 40, 420, 6200, 0.016), put = (at, g) => { const s = S(at); for (let i = 0; i < g.length; i++) y[(s + i) % n] += g[i]; };
    for (let t = 0; t < 4;) { const wave = 0.55 + 0.45 * Math.sin((TAU * 3 * t) / 4 + 2 * Math.sin((TAU * t) / 4)), g = new Float64Array(S(0.06)), a = heavy(r) * (0.35 + wave); burst(g, r, 0, a * 0.8, 0.0009 + 0.002 * r(), 'bandpass', 1500 + 3600 * r(), 0.7); for (let j = 0; j < 5; j++) { const m = M[Math.floor(r() * M.length)]; ring(g, 0, m.f * (0.97 + 0.06 * r()), a * m.k * 0.5, m.d, 0.02, r() * TAU); } for (let i = 0; i < 300; i++) g[g.length - 1 - i] *= i / 300; put(t, g); t += (0.003 + 0.011 * r()) / (0.6 + wave); }
    const top = y.reduce((m, v) => Math.max(m, Math.abs(v)), 0); files.S_Scrape = y.map((v) => Math.tanh((2.6 * v) / top)); }
  return files;
}
