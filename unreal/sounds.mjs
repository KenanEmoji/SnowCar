// usage: node unreal/sounds.mjs <output folder>. Writes the game's sounds as WAV files for Unreal.
// src/audio.js makes most of them live with Web Audio filters; here the same filters run once, into loops without a seam.
import fs from 'node:fs';
import path from 'node:path';
import { rng } from '../src/noise.js';
import { stations } from './radio.mjs';

const RATE = 48000, dest = path.resolve(process.argv[2] ?? 'unreal-export/snd'), PI2 = Math.PI * 2, info = {};
fs.mkdirSync(dest, { recursive: true });

/** Biquad with the Web Audio formulas: lowpass Q is in dB, bandpass Q is plain. */
function filter(x, type, f, q) {
  const w = (PI2 * f) / RATE, c = Math.cos(w), a = Math.sin(w) / (2 * (type === 'lowpass' ? 10 ** (q / 20) : q));
  const b = type === 'lowpass' ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : type === 'highpass' ? [(1 + c) / 2, -1 - c, (1 + c) / 2] : [a, 0, -a], a0 = 1 + a, a1 = -2 * c, a2 = 1 - a, y = new Float64Array(x.length);
  for (let i = 0, x1 = 0, x2 = 0, y1 = 0, y2 = 0; i < x.length; i++) { const v = (b[0] * x[i] + b[1] * x1 + b[2] * x2 - a1 * y1 - a2 * y2) / a0; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; }
  return y;
}
/** 16-bit mono. Loud enough to keep the detail; info keeps the factor so the level can be put back. */
function save(name, y, loop) {
  const peak = y.reduce((m, v) => Math.max(m, Math.abs(v)), 0), k = 0.89 / peak, n = y.length, b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(RATE, 24); b.writeUInt32LE(RATE * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(y[i] * k * 32767), 44 + i * 2);
  fs.writeFileSync(path.join(dest, `${name}.wav`), b); info[name] = { gain: k, loop, seconds: +(n / RATE).toFixed(3), seam: loop ? +(Math.abs(y[0] - y[n - 1]) * k).toFixed(4) : 0 };
}
const noise = (seed, n) => { const r = rng(seed); return Float64Array.from({ length: n }, () => r() * 2 - 1); };
/** The second pass over a repeating input ends exactly where it began. */
const seamless = (x, ...f) => { const n = x.length, two = new Float64Array(n * 2); two.set(x); two.set(x, n); return filter(two, ...f).slice(n); };

save('S_Wind', seamless(noise(3, RATE * 7), 'bandpass', 700, 0.6), true); // played at 0.5 to 2 times the speed: 350 to 1400 Hz
save('S_Snow', seamless(noise(5, RATE * 5), 'lowpass', 900, 0.4), true);
save('S_Skid', seamless(noise(9, RATE * 4), 'bandpass', 2300, 1.2), true);
save('S_WindowMotor', seamless(Float64Array.from({ length: RATE }, (_, i) => 2 * ((i * 96 / RATE) % 1) - 1), 'bandpass', 420, 1.4), true);
/** Mechanical ticks: [frequency, gain, length, delay]. */
const tick = (name, seed, ...hits) => {
  const y = new Float64Array(Math.ceil(RATE * (Math.max(...hits.map((h) => h[2] + (h[3] ?? 0))) + 0.01)));
  hits.forEach(([f, gain, len, delay = 0], k) => { const n = Math.floor(RATE * len), s = Math.floor(RATE * delay), z = filter(noise(seed + k, n + 2000), 'bandpass', f, 3.2); for (let i = 0; i < n; i++) y[s + i] += z[2000 + i] * gain * (0.0008 / gain) ** (i / n); });
  save(name, y, false);
};
tick('S_Gear', 21, [420, 0.5, 0.05], [190, 0.55, 0.08, 0.12]); tick('S_RelayOn', 31, [2300, 0.34, 0.012]); tick('S_RelayOff', 41, [1750, 0.34, 0.012]);
tick('S_Switch', 51, [1500, 0.4, 0.03]); tick('S_Hazard', 61, [900, 0.4, 0.03]); tick('S_WindowKey', 71, [1200, 0.3, 0.02]); tick('S_NoShift', 81, [260, 0.4, 0.05]);
// ---- the heater's fan, and what the radio plays
{ const n = RATE * 4, x = seamless(noise(17, n), 'lowpass', 620, 0.3), y = Float64Array.from(x, (v, i) => v + 0.05 * Math.sin(PI2 * 118 * i / RATE) + 0.03 * Math.sin(PI2 * 236 * i / RATE)); save('S_Fan', y, true); }
stations(RATE, seamless).forEach((y, i) => save(`S_Radio${i}`, y, true));
// ---- seat belt: the strap running out of its reel, the tongue snapping in and springing out, and the reminder
{ const n = Math.floor(RATE * 0.72), z = filter(noise(91, n + 2000), 'bandpass', 2600, 0.8), y = new Float64Array(n); for (let i = 0; i < n; i++) { const t = i / RATE, tooth = (t * (70 + 60 * Math.sin(Math.min(1, t / 0.6) * Math.PI))) % 1; y[i] = z[2000 + i] * (0.35 + 0.65 * Math.exp(-tooth * 7)) * Math.sin(Math.min(1, t / 0.72) * Math.PI) ** 0.6 * 0.30; } save('S_BeltPull', y, false); }
tick('S_BeltClick', 101, [3100, 0.55, 0.018], [1250, 0.60, 0.035, 0.006], [2300, 0.35, 0.02, 0.030]); tick('S_BeltOff', 111, [1700, 0.5, 0.025], [2900, 0.35, 0.05, 0.028], [640, 0.30, 0.06, 0.05]);
{ const n = Math.floor(RATE * 0.62), y = new Float64Array(n); for (let i = 0; i < n; i++) { const t = i / RATE; y[i] = (Math.sin(PI2 * 1046 * t) + 0.42 * Math.sin(PI2 * 2093 * t) * Math.exp(-t * 9) + 0.16 * Math.sin(PI2 * 3140 * t) * Math.exp(-t * 18)) * Math.exp(-t * 6.2) * Math.min(1, t / 0.003) * 0.20; } save('S_Chime', y, false); }
// ---- stage 9: what the ground, the cabin and the hands say
const mixIn = (y, x, at, k = 1) => { const s = Math.floor(at * RATE); for (let i = 0; i < x.length && s + i < y.length; i++) y[s + i] += x[i] * k; };
const around = (y, x, at, k = 1) => { const s = Math.floor(at * RATE); for (let i = 0; i < x.length; i++) y[(s + i) % y.length] += x[i] * k; }; // into a loop: what hangs over the end begins it
/** Snow is many small breaks. count: how many in a second, low and high: the pitch of the grains, len: how long one lasts. */
function crunch(seed, seconds, count, low, high, len, bed) {
  const r = rng(seed), n = Math.floor(RATE * seconds), y = new Float64Array(n), z = noise(seed + 1, RATE);
  for (let k = 0; k < count * seconds; k++) { const m = Math.floor(RATE * len * (0.4 + 1.2 * r())), o = Math.floor(r() * (RATE - m - 1)), g = new Float64Array(m); for (let i = 0; i < m; i++) g[i] = z[o + i] * Math.exp((-5 * i) / m); around(y, filter(g, 'bandpass', low * (high / low) ** r(), 1.6), r() * seconds, 0.35 + 0.65 * r() ** 2); }
  const b = seamless(noise(seed + 2, n), 'lowpass', low * 0.9, 0.4); for (let i = 0; i < n; i++) y[i] += b[i] * bed; return y;
}
save('S_SnowDeep', crunch(201, 6, 46, 120, 420, 0.12, 0.22), true); // heavy and dull: the wheels push the snow aside
save('S_SnowThin', crunch(211, 5, 150, 900, 3400, 0.028, 0.05), true); // dry, squeaking: a thin layer over the ground
{ const n = RATE * 4, a = seamless(noise(221, n), 'bandpass', 3100, 5), b = seamless(noise(223, n), 'bandpass', 620, 2.2); save('S_IceRoll', Float64Array.from(a, (v, i) => v * (0.55 + 0.45 * Math.sin((PI2 * 7 * i) / RATE) * Math.sin((PI2 * 3 * i) / RATE)) + 0.5 * b[i]), true); } // a glassy hiss
save('S_Tarmac', seamless(noise(231, RATE * 5), 'bandpass', 210, 0.7), true); // tyres on concrete
{ // the lever: out of one gate, a rub, into the next
  const y = new Float64Array(Math.floor(RATE * 0.36)), hit = (seed, fr, len, q = 3.2) => { const n = Math.floor(RATE * len), z = filter(noise(seed, n + 2000), 'bandpass', fr, q); return Float64Array.from({ length: n }, (_, i) => z[2000 + i] * 0.002 ** (i / n)); }; mixIn(y, hit(241, 760, 0.035), 0, 0.5); const rub = filter(noise(243, Math.floor(RATE * 0.12)), 'bandpass', 1500, 0.9); mixIn(y, rub.map((v, i) => v * Math.sin((Math.PI * i) / rub.length) ** 2), 0.045, 0.04); mixIn(y, hit(245, 330, 0.085, 1.8), 0.165, 1.25); mixIn(y, hit(247, 1450, 0.03), 0.168, 0.42); save('S_Shift', y, false);
  for (const [name, seed, fr] of [['S_Knob', 251, 2600], ['S_Lever', 257, 900]]) { const k = new Float64Array(Math.floor(RATE * 0.11)); mixIn(k, hit(seed, fr, 0.022), 0, 0.5); mixIn(k, hit(seed + 1, fr * 0.6, 0.03), 0.045, 0.35); save(name, k, false); }
  const ratchet = new Float64Array(Math.floor(RATE * 0.42)); for (let i = 0; i < 7; i++) mixIn(ratchet, hit(261 + i, 1300 + 90 * i, 0.022), 0.02 + i * 0.047, 0.42 + 0.05 * i); save('S_Ratchet', ratchet, false); const drop = new Float64Array(Math.floor(RATE * 0.2)); mixIn(drop, hit(271, 1700, 0.02), 0, 0.4); mixIn(drop, hit(273, 280, 0.09, 1.8), 0.05, 0.8); save('S_RatchetOff', drop, false); }
{ // leather on the rim, louder while the wheel turns
  const n = RATE * 3, z = seamless(noise(281, n), 'bandpass', 1350, 0.8), r = rng(283), y = Float64Array.from(z, (v, i) => v * (0.6 + 0.25 * Math.sin((PI2 * 2 * i) / n * 3) + 0.15 * Math.sin((PI2 * 11 * i) / n))); for (let k = 0; k < 10; k++) { const m = Math.floor(RATE * (0.02 + 0.03 * r())), fr = 380 + 260 * r(); around(y, Float64Array.from({ length: m }, (_, i) => Math.sin((PI2 * fr * i) / RATE) * Math.sin((Math.PI * i) / m) ** 2), r() * 3, 0.045); } save('S_Leather', y, true); }
{ // the rubber of a wiper: there, a knock at the turn, and back. One stroke lasts 1.19 s in the game
  const n = Math.floor(RATE * 1.19), z = filter(noise(291, n + 2000), 'bandpass', 780, 1.4), hi = filter(noise(293, n + 2000), 'bandpass', 2500, 4), y = new Float64Array(n); for (let i = 0; i < n; i++) { const t = i / n, v = Math.abs(Math.sin(PI2 * t)); y[i] = v * (0.30 * z[2000 + i] + 0.16 * hi[2000 + i] * (0.5 + 0.5 * Math.sin(PI2 * 31 * t + 4 * Math.sin(PI2 * t)))); } const th = (at, k) => { const m = Math.floor(RATE * 0.06), q = filter(noise(297, m + 2000), 'bandpass', 170, 1.6); mixIn(y, Float64Array.from({ length: m }, (_, i) => q[2000 + i] * 0.002 ** (i / m)), at, k); }; th(0.585, 0.75); th(1.12, 0.5); save('S_WiperStroke', y, false); }
for (const [i, [a, b, c]] of [[2350, 3420, 0.16], [1880, 4100, 0.13], [2900, 5200, 0.10]].entries()) { // keys, coins, a loose bolt in the tray
  const n = Math.floor(RATE * 0.34), y = new Float64Array(n), r = rng(301 + i); for (let k = 0; k < 5; k++) { const at = k === 0 ? 0 : 0.02 + 0.16 * r(), f1 = a * (0.9 + 0.2 * r()), f2 = b * (0.9 + 0.2 * r()), m = Math.floor(RATE * c); mixIn(y, Float64Array.from({ length: m }, (_, q) => { const t = q / RATE; return (Math.sin(PI2 * f1 * t) * Math.exp(-t * 34) + 0.6 * Math.sin(PI2 * f2 * t) * Math.exp(-t * 52)) * Math.min(1, t / 0.0006); }), at, (k ? 0.55 : 1) * (0.5 + 0.5 * r())); } save(`S_Rattle${i}`, y, false); }
{ const n = Math.floor(RATE * 0.5), z = filter(noise(321, n + 2000), 'lowpass', 95, 6), k = filter(noise(323, n + 2000), 'bandpass', 420, 1.5); save('S_Thump', Float64Array.from({ length: n }, (_, i) => { const t = i / RATE; return z[2000 + i] * Math.exp(-t * 13) * Math.min(1, t / 0.004) + 0.25 * k[2000 + i] * Math.exp(-t * 34); }), false); } // the springs hit their stops
{ const n = Math.floor(RATE * 0.95), z = filter(noise(331, n + 2000), 'lowpass', 520, 0.5), g = crunch(333, 0.95, 60, 260, 900, 0.05, 0), y = new Float64Array(n); for (let i = 0; i < n; i++) { const t = i / RATE; y[i] = 0.5 * z[2000 + i] * Math.exp(-((t - 0.24) ** 2) / 0.035) + (g[i] ?? 0) * 0.5 * Math.exp(-((t - 0.34) ** 2) / 0.05) + 0.9 * z[2000 + i] * Math.exp(-Math.max(0, t - 0.42) * 15) * (t > 0.42 ? Math.min(1, (t - 0.42) / 0.006) : 0); } save('S_SnowFall', y, false); } // a slab slides off the roof and lands
{ // the car against something: a knock, a crunch, a crash. thud: its weight, metal: the sheet ringing, bits: what breaks
  const blow = (seed, seconds, thud, metal, bits, glass) => { const n = Math.floor(RATE * seconds), y = new Float64Array(n), lo = filter(noise(seed, n + 2000), 'lowpass', thud[0], 4), r = rng(seed + 5); for (let i = 0; i < n; i++) { const t = i / RATE; y[i] = thud[1] * lo[2000 + i] * Math.exp(-t * thud[2]) * Math.min(1, t / 0.003); }
    for (const [fr, k, q, d] of metal) { const z = filter(noise(seed + Math.round(fr), n + 2000), 'bandpass', fr, q); for (let i = 0; i < n; i++) y[i] += k * z[2000 + i] * Math.exp((-i / RATE) * d); }
    for (let c = 0; c < bits; c++) { const len = Math.floor(RATE * (0.006 + 0.02 * r())), fr = 500 + 2600 * r() ** 2, z = filter(noise(seed + 50 + c, len + 800), 'bandpass', fr, 2.5), at = seconds * 0.55 * r() ** 2, k = 0.9 * Math.exp(-at * 7); mixIn(y, Float64Array.from({ length: len }, (_, i) => z[800 + i] * Math.exp((-5 * i) / len)), at, k); }
    for (let c = 0; c < glass; c++) { const fr = 3200 + 4200 * r(), len = Math.floor(RATE * 0.09), at = 0.06 + seconds * 0.6 * r(); mixIn(y, Float64Array.from({ length: len }, (_, i) => Math.sin((PI2 * fr * i) / RATE) * Math.exp((-i / RATE) * 55)), at, 0.05 + 0.05 * r()); } return y; };
  save('S_Hit0', blow(401, 0.35, [150, 1.0, 26], [[520, 0.35, 3, 30], [1450, 0.12, 4, 42]], 3, 0), false);
  save('S_Hit1', blow(431, 0.8, [110, 1.6, 15], [[310, 0.8, 4, 13], [780, 0.5, 6, 16], [1900, 0.2, 5, 24]], 26, 0), false);
  save('S_Hit2', blow(461, 1.5, [80, 2.6, 9], [[210, 1.2, 4, 7], [560, 0.8, 7, 9], [1240, 0.45, 8, 12], [2600, 0.25, 4, 18]], 70, 26), false);
  const n = RATE * 3, a = seamless(noise(491, n), 'bandpass', 1150, 3), b = seamless(noise(493, n), 'bandpass', 2700, 6); save('S_Scrape', Float64Array.from(a, (v, i) => v * (0.6 + 0.4 * Math.sin((PI2 * 13 * i) / RATE) * Math.sin((PI2 * 5 * i) / RATE)) + 0.35 * b[i]), true); }
for (const [name, file] of [['S_EngineIdle', 'idle'], ['S_EngineLoad', 'load']]) { fs.copyFileSync(new URL(`../src/sounds/${file}.wav`, import.meta.url), path.join(dest, `${name}.wav`)); info[name] = { gain: 1, loop: true, seconds: 5 }; }
fs.writeFileSync(path.join(dest, 'sounds.json'), JSON.stringify(info, null, 1)); console.log(info);
