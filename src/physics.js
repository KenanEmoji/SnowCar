// Arcade snow handling for the Niva. Pure logic, no rendering.
import { clamp, lerp } from './noise.js';
import { ground, nearest, track, WORLD_SIZE } from './world.js';

export const WHEELBASE = 2.2;
export const TRACK_WIDTH = 1.46;
export const TOP_SPEED = 43; // m/s, about 155 km/h
const G = 9.81;
/** Top speed of gears 1-5 in m/s: about 32, 58, 86, 119 and 155 km/h. */
export const GEARS = [9, 16, 24, 33, 46];
const SHIFT_TIME = 0.42;

const SURFACE = {
  road: { grip: 11.5, drive: 7.6, drag: 0.05, yaw: 7 },
  ice: { grip: 5.2, drive: 5.2, drag: 0.02, yaw: 3.4 },
  deep: { grip: 10.2, drive: 7.8, drag: 0.135, yaw: 8 },
};

export class Car {
  constructor(obstacles) {
    this.obstacles = obstacles;
    this.manual = false;
    this.loose = 0; // metres of loose snow in front of the tyres
    this.wheels = [0, 1, 2, 3].map(() => ({ y: 0, ice: false, road: true }));
    this.reset(0);
  }

  /** Put the car on the road at sample `i`, facing forward. */
  reset(i) {
    const t = track;
    i = t.wrap(i);
    this.x = t.x[i]; this.z = t.z[i];
    this.heading = Math.atan2(t.tz[i], t.tx[i]); // forward = (cos h, sin h)
    this.place(this.x, this.z, this.heading, i);
  }

  place(x, z, heading, i = -1) {
    Object.assign(this, { x, z, heading, lastMean: undefined });
    this.vx = this.vz = this.vy = 0;
    this.yawRate = this.steer = this.spin = 0;
    this.pitch = this.roll = 0;
    this.bodyPitch = this.bodyRoll = this.bodyPitchV = this.bodyRollV = 0;
    this.q = nearest(this.x, this.z, i);
    this.y = ground(this.x, this.z, i).y;
    this.airborne = false;
    this.slip = 0; this.hit = 0; this.throttle = 0; this.braking = false;
    this.surface = 'road';
    this.gear = this.lastGear = 0; this.shift = 0; this.rest = 0; this.rpm = 880;
    this.sampleWheels();
  }

  // ---------- gearbox: -1 reverse, 0 neutral, 1-5. `shift` runs from 1 to 0 while the lever moves.
  get gearName() { return this.gear === -1 ? 'R' : this.gear === 0 ? 'N' : String(this.gear); }
  get nextShiftSpeed() { return GEARS[Math.max(0, this.gear - 1)]; }
  shiftTo(gear) {
    if (gear === this.gear) return;
    this.lastGear = this.gear; this.gear = gear; this.shift = 1;
  }
  /** Driver shifts by hand. The box stays manual until `manual` is cleared. */
  shiftBy(d) {
    this.manual = true;
    const next = clamp(this.gear + d, 0, GEARS.length);
    if (this.gear < 0 || this.shift > 0.5) return false;
    if (next < this.gear && next > 0 && Math.abs(this.forwardSpeed) > GEARS[next - 1] * 1.25) return false; // would over-rev
    this.shiftTo(next);
    return true;
  }
  gearbox(dt, vf, input, brake) {
    const pulling = this.lastGear === 0 || this.gear === 0; // leaving or entering neutral is quicker
    this.shift = Math.max(0, this.shift - dt / (pulling ? 0.2 : SHIFT_TIME));
    const gas = this.throttle;
    this.rest = Math.abs(vf) < 0.35 && !gas && !brake ? this.rest + dt : 0;
    if (input.clutch) this.shiftTo(1);
    else if (vf < -0.3 || (brake && vf < 0.4 && !gas)) this.shiftTo(-1);
    else if (this.rest > 0.7) this.shiftTo(0);
    else if (this.gear < 1 && (gas || vf > 1)) this.shiftTo(1);
    else if (!this.manual && this.gear > 0 && this.shift === 0) {
      if (this.gear < 5 && vf > GEARS[this.gear - 1]) this.shiftTo(this.gear + 1);
      else if (this.gear > 1 && vf < GEARS[this.gear - 2] * 0.73) this.shiftTo(this.gear - 1);
    }
    const top = GEARS[Math.max(1, this.gear) - 1], load = this.shift > 0 ? 0.1 : gas;
    const free = this.gear === 0 || input.clutch;
    const target = free ? 880 + gas * 3300 : 880 + (Math.abs(vf) / (this.gear === -1 ? 7 : top)) * 3800 + load * (this.airborne ? 1550 : 540);
    this.rpm += (clamp(target, 850, 5450) - this.rpm) * Math.min(1, dt * (this.shift > 0 ? 9 : 16));
    // pull: nothing while the clutch is down, weak when lugging, cut at the limiter
    if (free || (this.shift > 0.12 && !pulling)) return 0;
    const x = vf / top;
    return x > 1.06 ? 0 : x > 1 ? 1 - (x - 1) / 0.06 : this.gear > 1 ? clamp(0.3 + x * 1.9, 0.3, 1) : 1;
  }

  get speed() { return Math.hypot(this.vx, this.vz); }
  get forwardSpeed() { return this.vx * Math.cos(this.heading) + this.vz * Math.sin(this.heading); }

  sampleWheels() {
    const c = Math.cos(this.heading), s = Math.sin(this.heading);
    const a = WHEELBASE / 2, b = TRACK_WIDTH / 2;
    // order: front-left, front-right, rear-left, rear-right (left = -z side in car space)
    [[a, -b], [a, b], [-a, -b], [-a, b]].forEach(([lx, lz], k) => {
      const g = ground(this.x + c * lx - s * lz, this.z + s * lx + c * lz, this.q.i);
      Object.assign(this.wheels[k], { y: g.y, ice: g.ice, road: g.road });
    });
  }

  step(dt, input) {
    const c = Math.cos(this.heading), s = Math.sin(this.heading);
    let vf = this.vx * c + this.vz * s;
    let vl = -this.vx * s + this.vz * c;
    const speed = Math.abs(vf);

    const w = this.wheels;
    const ice = w.filter((k) => k.ice).length, road = w.filter((k) => k.road).length;
    this.surface = ice >= 2 ? 'ice' : road >= 2 ? 'road' : 'deep';
    const surf = SURFACE[this.surface];

    const steerMax = lerp(0.6, 0.17, clamp(speed / 34, 0, 1));
    this.steer += (clamp(input.steer, -1, 1) * steerMax - this.steer) * Math.min(1, dt * 12);

    const prevF = vf;
    this.throttle = clamp(input.throttle, 0, 1);
    const brake = clamp(input.brake, 0, 1);
    this.braking = brake > 0.05 && vf > 0.5;
    const pull = this.gearbox(dt, vf, input, brake);
    if (!this.airborne) {
      if (this.throttle) vf += surf.drive * pull * this.throttle * Math.max(0, 1 - (Math.max(0, vf) / TOP_SPEED) ** 1.7) * dt;
      if (brake) {
        if (vf > 0.4) vf = Math.max(0, vf - 12 * brake * (surf === SURFACE.ice ? 0.55 : 1) * dt);
        else vf = Math.max(-9, vf - 5 * brake * dt);
      }
      if (input.handbrake) vf -= Math.sign(vf) * Math.min(Math.abs(vf), 7 * dt);
      vf -= vf * (surf.drag + this.loose * 0.5 + (this.throttle || brake ? 0 : 0.22)) * dt;
      if (this.gear > 0 && vf > GEARS[this.gear - 1] * 1.06) vf -= 3.4 * dt; // engine braking past the limiter
      vf -= G * Math.sin(this.pitch) * 0.55 * dt;
      if (!brake && !this.throttle && Math.abs(vf) < 0.15) vf = 0;

      const grip = surf.grip * (1 - this.loose * 0.8) * (input.handbrake ? 0.42 : 1) * (1 - 0.18 * this.throttle * Math.abs(input.steer));
      const side = clamp(-vl * 6.5, -grip, grip) * dt;
      vl += Math.abs(side) > Math.abs(vl) ? -vl : side;

      // Keep steering authority on ice and ease yaw once the rear slides out.
      const yawGrip = surf === SURFACE.ice ? 7.8 : surf.grip;
      const maxYaw = yawGrip * (input.handbrake ? 2.35 : 1.35) / Math.max(8, speed);
      const target = clamp((vf * Math.tan(this.steer)) / WHEELBASE, -maxYaw, maxYaw);
      const assist = input.handbrake ? 0 : clamp(vl * 0.085, -0.52, 0.52) * Math.sign(vf);
      this.yawRate += (target + assist - this.yawRate) * Math.min(1, dt * (surf.yaw + 3));
    }
    this.vx = vf * c - vl * s;
    this.vz = vf * s + vl * c;
    this.heading += this.yawRate * dt;
    const bound = WORLD_SIZE / 2 - 30;
    this.x = clamp(this.x + this.vx * dt, -bound, bound);
    this.z = clamp(this.z + this.vz * dt, -bound, bound);
    if (Math.abs(this.x) === bound && this.vx*this.x > 0) this.vx = 0;
    if (Math.abs(this.z) === bound && this.vz*this.z > 0) this.vz = 0;
    this.hit = 0;
    this.collide();

    this.q = nearest(this.x, this.z, this.q.i);
    this.sampleWheels();
    const mean = (w[0].y + w[1].y + w[2].y + w[3].y) / 4;
    this.vy -= G * 1.5 * dt;
    this.y += this.vy * dt;
    if (this.y <= mean) {
      if (this.airborne && this.vy < -3) this.bodyPitchV += this.vy * 0.05;
      this.vy = Math.max(this.vy, this.climbRate(mean, dt));
      this.y = mean;
      this.airborne = false;
    } else if (this.y - mean > 0.12) this.airborne = true;
    this.lastMean = mean;

    if (!this.airborne) {
      const p = Math.atan2((w[0].y + w[1].y - w[2].y - w[3].y) / 2, WHEELBASE);
      const r = Math.atan2((w[1].y + w[3].y - w[0].y - w[2].y) / 2, TRACK_WIDTH);
      const k = Math.min(1, dt * 14);
      this.pitch += (p - this.pitch) * k;
      this.roll += (r - this.roll) * k;
    }

    // Soft Bronto springs: the body leans against acceleration.
    const accF = (vf - prevF) / dt, accL = this.yawRate * vf;
    const spring = (x, v, t) => v + ((t - x) * 95 - v * 9) * dt;
    this.bodyPitchV = spring(this.bodyPitch, this.bodyPitchV, clamp(accF * 0.0055, -0.06, 0.05));
    this.bodyRollV = spring(this.bodyRoll, this.bodyRollV, clamp(accL * 0.0075, -0.09, 0.09));
    this.bodyPitch += this.bodyPitchV * dt;
    this.bodyRoll += this.bodyRollV * dt;

    this.slip = this.airborne ? 0 : Math.abs(vl);
    this.lateral = vl;
    this.spin += ((input.handbrake ? 0 : vf) / 0.385) * dt;
  }

  /** Vertical speed of the ground under the car, so crests launch it. */
  climbRate(mean, dt) {
    return this.lastMean === undefined ? 0 : clamp((mean - this.lastMean) / dt, -12, 9);
  }

  collide() {
    const c = Math.cos(this.heading), s = Math.sin(this.heading);
    for (const off of [0.95, -0.95]) {
      const px = this.x + c * off, pz = this.z + s * off;
      this.obstacles?.near(px, pz, (o) => {
        const dx = px - o.x, dz = pz - o.z, min = 0.86 + o.r, d = Math.hypot(dx, dz);
        if (d >= min || d === 0) return;
        const nx = dx / d, nz = dz / d;
        this.x += nx * (min - d); this.z += nz * (min - d);
        const into = this.vx * nx + this.vz * nz;
        if (into < 0) {
          this.vx -= nx * into * 1.35; this.vz -= nz * into * 1.35;
          this.vx *= 0.8; this.vz *= 0.8;
          this.yawRate += (nx * s - nz * c) * into * 0.06 * Math.sign(off);
          this.hit = Math.max(this.hit, -into);
        }
      });
    }
  }
}

/** Follows the road. Drives the showcase and proves in tests that a lap is possible. */
export function autopilot(car, pace = 1) {
  const t = track, v = car.speed;
  const ahead = t.wrap(car.q.i + Math.round((7 + v * 0.55) / t.step));
  let err = Math.atan2(t.z[ahead] - car.z, t.x[ahead] - car.x) - car.heading;
  err = Math.atan2(Math.sin(err), Math.cos(err));
  let limit = TOP_SPEED;
  for (let k = 0; k < 45; k++) {
    const i = t.wrap(car.q.i + k);
    const grip = t.lake[i] > 0.5 ? 4.6 : 8.6;
    const corner = Math.sqrt(grip / Math.max(1e-4, Math.abs(t.curv[i])));
    limit = Math.min(limit, Math.sqrt(corner * corner + 2 * 7 * k * t.step));
  }
  limit *= pace;
  return {
    steer: clamp(err * 2.6, -1, 1),
    throttle: v < limit ? clamp((limit - v) * 0.5, 0.15, 1) : 0,
    brake: v > limit + 1.5 ? clamp((v - limit) * 0.25, 0, 1) : 0,
    handbrake: false,
  };
}
