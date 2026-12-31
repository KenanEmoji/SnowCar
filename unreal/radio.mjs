// Three pieces of music for the car radio, written here note by note: nobody else's songs. Each is a loop whose last sounds ring on into its beginning.
import { rng } from '../src/noise.js';
const PI2 = Math.PI * 2, hz = (n) => 440 * 2 ** ((n - 69) / 12); // MIDI note -> frequency
class Tape {
  constructor(rate, seconds) { this.rate = rate; this.n = Math.round(rate * seconds); this.y = new Float64Array(this.n); }
  /** Adds a sound at a time; what runs over the end comes back at the start. */
  add(at, length, f, gain = 1) { const s = Math.round(at * this.rate), n = Math.round(length * this.rate); for (let i = 0; i < n; i++) this.y[(s + i) % this.n] += f(i / this.rate, i) * gain; }
}
const env = (t, a, d) => Math.min(1, t / a) * Math.exp(-t / d);
const piano = (f, d = 0.9) => (t) => env(t, 0.004, d) * (Math.sin(PI2 * f * t + 0.9 * Math.exp(-t * 5) * Math.sin(PI2 * f * 2 * t)) + 0.22 * Math.sin(PI2 * f * 3 * t) * Math.exp(-t * 4) + 0.10 * Math.sin(PI2 * f * 7.01 * t) * Math.exp(-t * 16));
const pad = (f, len) => (t) => Math.sin(Math.PI * Math.min(1, t / len)) ** 0.7 * (Math.sin(PI2 * f * t) + 0.5 * Math.sin(PI2 * f * 1.004 * t + 1) + 0.35 * Math.sin(PI2 * f * 2.003 * t) + 0.12 * Math.sin(PI2 * f * 3 * t));
const bass = (f, len) => (t) => Math.min(1, t / 0.008) * Math.max(0, 1 - t / len) ** 0.6 * (Math.sin(PI2 * f * t) + 0.35 * Math.sin(PI2 * f * 2 * t) + 0.12 * Math.sin(PI2 * f * 3 * t));
const saw = (f, len) => (t) => { let v = 0; for (let k = 1; k < 9; k++) v += Math.sin(PI2 * f * k * t) / k * Math.exp(-k * t * 2.2); return Math.min(1, t / 0.005) * Math.max(0, 1 - t / len) * v; };
/** A plucked string: a burst of noise running round in a short delay that softens it. */
function string(tape, at, f, len, gain, seed, bright = 0.5) {
  const r = rng(seed), P = tape.rate / f, n = Math.floor(P), frac = P - n, d = new Float64Array(n + 2); let last = 0; for (let i = 0; i < d.length; i++) { const w = r() * 2 - 1; last = bright * w + (1 - bright) * last; d[i] = last; } let k = 0;
  tape.add(at, len, (t) => { const a = d[k % d.length], b = d[(k + 1) % d.length], c = d[(k + 2) % d.length], v = a + (b - a) * frac; d[k % d.length] = 0.9965 * (0.5 * v + 0.5 * (b + (c - b) * frac)); k++; return v * Math.min(1, (len - t) / 0.05); }, gain);
}
const kick = (t) => Math.sin(PI2 * (48 * t + 9 * (1 - Math.exp(-t * 32)))) * Math.exp(-t * 9);
function hiss(seed, d, high) { const r = rng(seed); let p = 0; return (t) => { const w = r() * 2 - 1, v = w - high * p; p = w; return v * Math.exp(-t / d); }; }
/** Through a small loudspeaker: no deep bass, no glitter, a little warmth. */
function speaker(tape, filter) { let y = filter(filter(tape.y, 'highpass', 150, 0.5), 'lowpass', 5200, 0.5); let m = 0; for (const v of y) m = Math.max(m, Math.abs(v)); return y.map((v) => Math.tanh(v / m * 1.7) / Math.tanh(1.7)); }

/** 104.5: a slow winter evening. */
function evening(rate) {
  const beat = 60 / 74, bars = 8, T = new Tape(rate, beat * 4 * bars), chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 69]], r = rng(12); let seed = 40;
  for (let b = 0; b < bars; b++) {
    const c = chords[b % 4], t = b * 4 * beat; c.forEach((n, i) => T.add(t, beat * 4.3, pad(hz(n), beat * 4.3), 0.055)); T.add(t, beat * 1.9, bass(hz(c[0] - 12), beat * 1.9), 0.30); T.add(t + beat * 2.5, beat * 1.4, bass(hz(c[0] - 12), beat * 1.4), 0.22);
    [0, 1, 2, 3, 2, 1, 3, 2].forEach((k, i) => { if (r() < 0.9) T.add(t + i * beat / 2 + (i % 2) * 0.02, 2.2, piano(hz(c[k] + 12)), 0.10 + 0.05 * r()); });
    T.add(t + beat, 0.2, hiss(seed++, 0.05, 0.6), 0.05); T.add(t + beat * 3, 0.2, hiss(seed++, 0.05, 0.6), 0.05); T.add(t, 0.35, kick, 0.22); T.add(t + beat * 2, 0.35, kick, 0.16);
  }
  [[0, 76, 2], [2.5, 74, 0.5], [3, 72, 1], [4, 69, 3], [8, 72, 1.5], [9.5, 74, 0.5], [10, 76, 2], [12, 71, 3.5], [16, 76, 1.5], [17.5, 79, 0.5], [18, 81, 2], [20, 77, 1], [21, 76, 1], [22, 72, 2], [24, 74, 1.5], [25.5, 76, 0.5], [26, 72, 2], [28, 71, 1], [29, 69, 3]].forEach(([b, n, l]) => T.add(b * beat, l * beat + 1.2, piano(hz(n), 1.3), 0.20));
  return T;
}
/** 106.3: a quick one for the road. */
function road(rate) {
  const beat = 60 / 116, bars = 12, T = new Tape(rate, beat * 4 * bars), roots = [50, 46, 53, 48], minor = [[0, 3, 7], [0, 4, 7], [0, 4, 7], [0, 4, 7]]; let seed = 90;
  for (let b = 0; b < bars; b++) {
    const root = roots[b % 4], t = b * 4 * beat, c = minor[b % 4].map((k) => root + 12 + k); for (let i = 0; i < 8; i++) T.add(t + i * beat / 2, beat * 0.45, saw(hz(root - 12), beat * 0.45), 0.20); for (let i = 0; i < 4; i++) { T.add(t + i * beat, 0.3, kick, 0.55); T.add(t + (i + 0.5) * beat, 0.08, hiss(seed++, 0.02, 0.9), 0.10); }
    for (const k of [1, 3]) { T.add(t + k * beat, 0.25, hiss(seed++, 0.07, 0.35), 0.24); T.add(t + k * beat, 0.15, (x) => Math.sin(PI2 * 190 * x) * Math.exp(-x * 30), 0.25); }
    c.forEach((n) => T.add(t, beat * 4.1, pad(hz(n), beat * 4.1), 0.05)); [0, 1, 2, 1, 2, 0, 1, 2].forEach((k, i) => T.add(t + i * beat / 2 + beat / 4, 0.3, saw(hz(c[k] + 12), 0.28), 0.07));
  }
  [[0, 74, 1], [1, 77, 1], [2, 81, 1.5], [3.5, 79, 0.5], [4, 77, 2], [6, 74, 2], [8, 72, 1], [9, 77, 1], [10, 76, 1], [11, 74, 1], [12, 76, 3], [16, 74, 0.5], [16.5, 77, 0.5], [17, 81, 1], [18, 86, 2], [20, 82, 1], [21, 81, 1], [22, 77, 2], [24, 81, 1.5], [25.5, 79, 0.5], [26, 77, 1], [27, 76, 1], [28, 79, 2], [30, 76, 2], [32, 74, 1], [33, 77, 1], [34, 81, 2], [36, 82, 2], [38, 81, 2], [40, 84, 1.5], [41.5, 82, 0.5], [42, 81, 2], [44, 79, 1], [45, 76, 1], [46, 74, 2]].forEach(([b, n, l]) => T.add(b * beat, l * beat + 0.15, (t) => saw(hz(n) * (1 + 0.004 * Math.sin(PI2 * 5.4 * t) * Math.min(1, t * 3)), l * beat + 0.15)(t), 0.17));
  return T;
}
/** 88.2: plucked strings over a drone, free in time, in a mode of our mountains (half and three-quarter steps near the tonic). */
function mountain(rate) {
  const T = new Tape(rate, 30), tonic = 57, scale = [0, 1.5, 3, 5, 7, 8, 10, 12, 13.5, 15], r = rng(77); let seed = 200, t = 0.2, at = 4;
  for (let k = 0; k < 15; k++) { string(T, k * 2, hz(tonic - 12), 3.2, 0.13, seed++, 0.25); string(T, k * 2 + 0.03, hz(tonic - 5), 3.0, 0.08, seed++, 0.25); }
  const phrases = [[4, 5, 4, 3, 2, 3, 1, 0], [2, 3, 4, 4, 5, 6, 5, 4], [7, 6, 5, 6, 4, 5, 3, 4], [4, 3, 2, 1, 2, 1, 0, 0], [7, 8, 7, 6, 7, 5, 6, 4], [5, 4, 3, 2, 3, 1, 2, 0]];
  for (const p of phrases) { p.forEach((k, i) => { const last = i === p.length - 1, d = last ? 1.35 : [0.26, 0.40, 0.52, 0.22][Math.floor(r() * 4)]; at = k; if (last || r() < 0.22) for (let q = 0; q * 0.085 < d - 0.1; q++) string(T, t + q * 0.085, hz(tonic + scale[at]), 0.5, 0.30 * (0.75 + 0.25 * r()), seed++, 0.75); else string(T, t, hz(tonic + scale[at]), 1.4, 0.42, seed++, 0.8); if (!last && r() < 0.25) string(T, t + d * 0.6, hz(tonic + scale[Math.min(9, at + 1)]), 0.4, 0.22, seed++, 0.8); t += d; }); t += 0.55; if (t > 28) break; }
  return T;
}
export const stations = (rate, filter) => [evening, road, mountain].map((f) => speaker(f(rate), filter));
