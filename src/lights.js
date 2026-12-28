// Lamp logic: beams, indicators, hazards and the high-beam flash. Pure state, no rendering.
import { clamp } from './noise.js';

const PERIOD = 0.7; // seconds per blink
export const BEAMS = ['Sönülü', 'Yaxın işıq', 'Uzaq işıq'];

export class Lights {
  constructor() { this.beam = 1; this.signal = 0; this.hazard = false; this.reset(); }
  reset() { this.signal = 0; this.hazard = false; this.phase = 0; this.lit = false; this.held = false; this.flash = 0; this.armed = 0; }
  /** L: dipped → main → off. */
  cycleBeam() { this.beam = this.beam === 1 ? 2 : this.beam === 2 ? 0 : 1; }
  /** Z: left → right → off. */
  cycleSignal() { this.setSignal(this.signal === 0 ? -1 : this.signal === -1 ? 1 : 0); }
  setSignal(dir) { this.signal = dir; this.armed = 0; if (!this.hazard) this.phase = 0; }
  toggleSignal(dir) { this.setSignal(this.signal === dir ? 0 : dir); }
  toggleHazard() { this.hazard = !this.hazard; this.phase = 0; }
  /** Q: a tap gives one short flash, holding keeps the main beam on. */
  pull(on) { this.held = on; if (on) this.flash = 0.2; }
  get active() { return this.hazard || this.signal !== 0; }
  get flashing() { return this.held || this.flash > 0; }
  get high() { return this.beam === 2 || this.flashing; }
  get left() { return this.lit && (this.hazard || this.signal === -1); }
  get right() { return this.lit && (this.hazard || this.signal === 1); }
  /** steer: -1..1. Returns true when the relay clicks. */
  update(dt, steer = 0) {
    this.flash = Math.max(0, this.flash - dt);
    // like a real stalk: cancels itself once the wheel comes back after a turn
    if (this.signal) {
      if (steer * this.signal > 0.45) this.armed += dt;
      else if (this.armed > 0.3 && Math.abs(steer) < 0.12) this.setSignal(0);
    }
    const was = this.lit;
    if (this.active) { this.lit = this.phase % PERIOD < PERIOD / 2; this.phase += clamp(dt, 0, 0.1); } else { this.lit = false; this.phase = 0; }
    return was !== this.lit;
  }
}
