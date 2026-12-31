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
for (const [name, file] of [['S_EngineIdle', 'idle'], ['S_EngineLoad', 'load']]) { fs.copyFileSync(new URL(`../src/sounds/${file}.wav`, import.meta.url), path.join(dest, `${name}.wav`)); info[name] = { gain: 1, loop: true, seconds: 5 }; }
fs.writeFileSync(path.join(dest, 'sounds.json'), JSON.stringify(info, null, 1)); console.log(info);
