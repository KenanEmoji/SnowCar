// Two generated petrol engine loops, with procedural tire and wind layers.
import idleURL from './sounds/idle.wav';
import loadURL from './sounds/load.wav';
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
    this.noise = noise; this.lastGear = 0;
    this.layers = [];
    this.tone = c.createBiquadFilter();
    this.tone.type = 'lowpass';
    this.tone.connect(this.out);
    this.ready = Promise.all([idleURL, loadURL].map(async url => {
      const response = await fetch(url);
      const src = c.createBufferSource(), gain = c.createGain();
      src.buffer = await c.decodeAudioData(await response.arrayBuffer());
      src.loop = true;
      gain.gain.value = 0;
      src.connect(gain).connect(this.tone);
      src.start();
      return {src, gain};
    })).then(layers => { this.layers = layers; }).catch(console.error);
  }
  beep(f, len = 0.14) {
    if (!this.ctx) return;
    const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
    o.frequency.value = f; g.gain.setValueAtTime(0.22, t); g.gain.exponentialRampToValueAtTime(0.001, t + len);
    o.connect(g).connect(this.out); o.start(); o.stop(t + len);
  }
  /** Electric window motor. */
  winding(on) {
    if (!this.ctx) return;
    if (!this.motor) {
      const c = this.ctx, o = c.createOscillator(), f = c.createBiquadFilter(), g = c.createGain();
      o.type = 'sawtooth'; o.frequency.value = 96; f.type = 'bandpass'; f.frequency.value = 420; f.Q.value = 1.4; g.gain.value = 0;
      o.connect(f).connect(g).connect(this.out); o.start(); this.motor = g.gain;
    }
    this.motor.setTargetAtTime(on ? 0.11 : 0, this.ctx.currentTime, 0.03);
  }
  /** Short mechanical tick: relay, stalk, gear lever. */
  click(f = 1900, gain = 0.3, len = 0.018, delay = 0) {
    if (!this.ctx) return;
    const c = this.ctx, t = c.currentTime + delay, s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain();
    s.buffer = this.noise; b.type = 'bandpass'; b.frequency.value = f; b.Q.value = 3.2;
    g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(0.0008, t + len);
    s.connect(b).connect(g).connect(this.out); s.start(t, Math.random()); s.stop(t + len);
  }
  toggle() {
    this.muted = !this.muted; localStorage.setItem('snowcar.muted', this.muted ? '1' : '0');
    if (this.ctx) this.out.gain.setTargetAtTime(this.muted ? 0 : 0.5, this.ctx.currentTime, 0.05);
    return this.muted;
  }
  update(car, active, storm = 0, inside = false, open = 0) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime, v = car.speed, set = (p, x, k = 0.06) => p.setTargetAtTime(x, t, k), on = active ? 1 : 0;
    const load = car.shift > 0 ? 0.1 : car.throttle, rpm = car.rpm;
    if (car.gear !== this.lastGear) { if (car.gear) { this.click(420, 0.5, 0.05); this.click(190, 0.55, 0.08, 0.12); } this.lastGear = car.gear; }
    const mix = clamp((rpm - 1050) / 1550, 0, 1);
    if (this.layers.length) {
      const [idle, run] = this.layers;
      set(idle.src.playbackRate, Math.min(1.85, rpm / 900), 0.09);
      set(run.src.playbackRate, Math.max(0.53, rpm / 3100), 0.09);
      set(idle.gain.gain, on * Math.sqrt(1 - mix) * 1.55);
      set(run.gain.gain, on * Math.sqrt(mix) * (1.45 + load * 1.5));
      set(this.tone.frequency, (1100 + rpm * 0.46 + load * 3900) * (inside ? 0.45 + 0.42 * open : 1));
    }
    set(this.wind.g.gain, on * (clamp(v / 45, 0, 1) ** 2 * 0.16 + storm * (0.42 + 0.12 * Math.sin(t * 1.8))) * (inside ? 0.46 + 0.75 * open : 1)); set(this.wind.b.frequency, 350 + v * 22);
    set(this.snow.g.gain, on * (car.airborne ? 0 : clamp(v / 25, 0, 1) * (car.surface === 'deep' ? 0.42 : car.surface === 'ice' ? 0.07 : 0.2) * (1 + (car.loose ?? 0) * 4)));
    set(this.skid.g.gain, on * clamp(car.slip / 9, 0, 1) * 0.16);
  }
}
