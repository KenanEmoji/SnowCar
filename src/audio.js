// Engine, wind and snow, synthesised. Starts only after a click or key press.
import { clamp } from './noise.js';

export class Sound {
  constructor() { this.muted = localStorage.getItem('snowcar.muted') === '1'; }
  start() {
    if (this.ctx) return this.ctx.resume();
    const c = (this.ctx = new AudioContext());
    this.out = c.createGain(); this.out.gain.value = this.muted ? 0 : 0.5; this.out.connect(c.destination);
    const noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const hiss = (type, f, q) => {
      const s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain();
      s.buffer = noise; s.loop = true; b.type = type; b.frequency.value = f; b.Q.value = q; g.gain.value = 0;
      s.connect(b).connect(g).connect(this.out); s.start(); return { b, g };
    };
    this.wind = hiss('bandpass', 500, 0.6); this.snow = hiss('lowpass', 900, 0.4); this.skid = hiss('bandpass', 2300, 1.2);
    this.engine = c.createGain(); this.engine.gain.value = 0; this.tone = c.createBiquadFilter(); this.tone.type = 'lowpass'; this.tone.frequency.value = 500;
    this.tone.connect(this.engine).connect(this.out);
    this.osc = [[0.5, 'sawtooth', 0.5], [1, 'sawtooth', 0.35], [1.51, 'square', 0.12], [0.25, 'triangle', 0.6]].map(([k, type, v]) => {
      const o = c.createOscillator(), g = c.createGain(); o.type = type; g.gain.value = v; o.connect(g).connect(this.tone); o.start(); return { o, k };
    });
  }
  beep(f, len = 0.14) {
    if (!this.ctx) return;
    const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
    o.frequency.value = f; g.gain.setValueAtTime(0.22, t); g.gain.exponentialRampToValueAtTime(0.001, t + len);
    o.connect(g).connect(this.out); o.start(); o.stop(t + len);
  }
  toggle() {
    this.muted = !this.muted; localStorage.setItem('snowcar.muted', this.muted ? '1' : '0');
    if (this.ctx) this.out.gain.setTargetAtTime(this.muted ? 0 : 0.5, this.ctx.currentTime, 0.05);
    return this.muted;
  }
  update(car, active) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime, v = car.speed, set = (p, x, k = 0.06) => p.setTargetAtTime(x, t, k), on = active ? 1 : 0;
    const gears = [0, 8, 15, 23, 32, 60]; let g = 0; while (v > gears[g + 1]) g++;
    const rpm = 0.28 + 0.72 * clamp((v - gears[g] * 0.55) / (gears[g + 1] - gears[g] * 0.55), 0, 1), f = 45 + rpm * 125;
    for (const { o, k } of this.osc) set(o.frequency, f * k, 0.05);
    set(this.tone.frequency, 260 + rpm * 700 + car.throttle * 900); set(this.engine.gain, on * (0.1 + 0.13 * car.throttle + 0.05 * rpm));
    set(this.wind.g.gain, on * clamp(v / 45, 0, 1) ** 2 * 0.3); set(this.wind.b.frequency, 350 + v * 22);
    set(this.snow.g.gain, on * (car.airborne ? 0 : clamp(v / 25, 0, 1) * (car.surface === 'deep' ? 0.42 : car.surface === 'ice' ? 0.07 : 0.2)));
    set(this.skid.g.gain, on * clamp(car.slip / 9, 0, 1) * 0.16);
  }
}
