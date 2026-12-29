// The driver: skinned leather gloves that grip whatever they hold, and jacket arms solved with two-bone IK.
import * as THREE from 'three';
import { cabinMaterial } from './cabin-material.js';
import { DRIVER_Z, FINGERS, handJoints, REST, THUMB, WHEEL } from './cabin-shapes.js';
import { clamp, lerp, noise2, smoothstep } from './noise.js';
import { cyl, gridGeometry, withAO } from './parts.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), PI = Math.PI;

/** Close the fingers around a round bar lying across the palm (bar centre y, z; radius per finger). */
function grip(y, z, radius) {
  const flex = FINGERS.map((f, i) => {
    const R = radius(f.x), out = [];
    let p = [f.y, 0], a = 0;
    f.len.forEach((l, k) => {
      let turn = -0.15;
      for (; turn < [1.45, 1.8, 1.2][k]; turn += 0.02) {
        const c = Math.cos(a + turn + 0.02), s = Math.sin(a + turn + 0.02), t = clamp((y - p[0]) * c + (z - p[1]) * s, 0, l);
        if (Math.hypot(p[0] + c * t - y, p[1] + s * t - z) < R + f.r[k] - 0.0012 && t > 0.002) break;
      }
      out.push(turn); a += turn; p = [p[0] + Math.cos(a) * l, p[1] + Math.sin(a) * l];
    });
    return out;
  });
  return flex;
}
/** Wrist on the door sill, in the mirrored space of the left hand. */
const SILL = V(0.005, 1.262, 0.765);
const RIM = { y: 0.083, z: 0.0305 }, BALL = { y: 0.066, z: 0.04 };
const POSES = {
  wheel: { flex: grip(RIM.y, RIM.z, () => WHEEL.tube + 0.001), thumb: [[0.62, 0.6, 0.5], [0.72, 0.12, 0.68], [0.5, 0.25, 0.83]] },
  ball: { flex: grip(BALL.y, BALL.z, (x) => Math.sqrt(Math.max(0.00012, 0.0268 ** 2 - x * x))), thumb: [[0.66, 0.6, 0.5], [0.12, 0.72, 0.7], [-0.2, 0.7, 0.72]] },
  brake: { flex: grip(0.078, 0.03, () => 0.0165), thumb: [[0.7, 0.55, 0.5], [0.5, 0.45, 0.8], [0.1, 0.3, 0.95]] },
  sill: { flex: FINGERS.map((_, i) => [0.42 + i * 0.05, 0.5, 0.3]), thumb: [[0.75, 0.6, 0.3], [0.55, 0.8, 0.25], [0.4, 0.88, 0.25]] },
  open: { flex: FINGERS.map((_, i) => [0.22 + i * 0.03, 0.34, 0.2]), thumb: [[0.8, 0.6, 0.25], [0.7, 0.75, 0.2], [0.62, 0.8, 0.22]] },
};
const mix = (a, b, t) => ({ flex: a.flex.map((f, i) => f.map((v, k) => lerp(v, b.flex[i][k], t))), thumb: a.thumb.map((d, i) => d.map((v, k) => lerp(v, b.thumb[i][k], t))) });

const X = V(), Y = V(), Z = V(), basis = new THREE.Matrix4();
function frame(out, a, b, ref) {
  Y.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize();
  X.copy(ref).addScaledVector(Y, -ref.dot(Y)).normalize(); Z.crossVectors(X, Y);
  return out.makeBasis(X, Y, Z).setPosition(a[0], a[1], a[2]);
}
const ACROSS = V(1, 0, 0), PALM = V(0.35, 0, 0.94);
function setPose(bones, pose) {
  handJoints(pose).forEach((p, c) => {
    for (let k = 0; k < 3; k++) { const b = bones[1 + c * 3 + k]; frame(b.matrix, p[k], p[k + 1], c < 4 ? ACROSS : PALM); b.matrixWorldNeedsUpdate = true; }
  });
}

class Hand {
  constructor(parent, geometry, material, mirror) {
    this.space = new THREE.Group(); this.space.scale.z = mirror ? -1 : 1; parent.add(this.space);
    this.root = new THREE.Group(); this.space.add(this.root);
    this.bones = Array.from({ length: 16 }, () => { const b = new THREE.Bone(); b.matrixAutoUpdate = false; this.root.add(b); return b; });
    setPose(this.bones, REST);
    const inverses = this.bones.map((b) => b.matrix.clone().invert());
    this.mesh = new THREE.SkinnedMesh(geometry, material);
    this.mesh.frustumCulled = false; this.root.add(this.mesh);
    this.mesh.bind(new THREE.Skeleton(this.bones, inverses), new THREE.Matrix4());
    this.pos = V(); this.quat = new THREE.Quaternion();
  }
  apply(pose) { this.root.position.copy(this.pos); this.root.quaternion.copy(this.quat); setPose(this.bones, pose); }
}

function gloveMaterial() {
  return cabinMaterial({
    color: 0x3a2417, roughness: 0.62, grain: ['r', 24, 0.055], key: 'glove',
    glsl: `{
      vec3 p = vRest; float back = smoothstep(0.1, -0.35, vRestN.z);
      // three raised points on the back of the hand, stitched
      float pts = 0.0, st = 0.0;
      for (int i = 0; i < 3; i++) {
        float x0 = float(i) == 0.0 ? 0.0195 : (float(i) == 1.0 ? 0.0 : -0.0195), x = x0 * mix(0.72, 1.04, clamp((p.y - 0.02) / 0.07, 0.0, 1.0));
        float d = abs(p.x - x), on = smoothstep(0.014, 0.022, p.y) * smoothstep(0.086, 0.078, p.y) * back;
        pts += smoothstep(0.0021, 0.0004, d) * on;
        st += smoothstep(0.0007, 0.0003, abs(d - 0.0022)) * step(0.45, fract(p.y * 420.0)) * on;
      }
      // side seams of the fingers and creases at the joints
      float side = smoothstep(0.10, 0.02, abs(vRestN.z)) * smoothstep(0.094, 0.104, p.y);
      st += side * step(0.5, fract(p.y * 380.0)) * 0.55;
      float crease = 0.0;
      for (int j = 0; j < 3; j++) { float y0 = 0.1 + float(j) * 0.034; crease += sin((p.y - y0) * 1900.0) * smoothstep(0.009, 0.0, abs(p.y - y0)) * back; }
      float wear = smoothstep(0.3, 0.7, texture2D(tGrain, p.xy * 0.9).g * 0.5 + texture2D(tGrain, p.yz * 0.7).g * 0.5);
      diffuseColor.rgb *= mix(0.72, 1.18, wear);
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.42, 0.27, 0.15), clamp(st, 0.0, 1.0) * 0.8);
      diffuseColor.rgb *= 1.0 - 0.35 * smoothstep(0.02, -0.02, p.y) * 0.5;
      cBump += pts * 0.0011 + crease * 0.00016 + clamp(st, 0.0, 1.0) * 0.00025;
      cBump += (sin(p.x * 520.0 + p.y * 160.0) * sin(p.y * 210.0 - p.x * 90.0)) * 0.00016 * (1.0 - back);
      // knitted cuff lining
      float knit = smoothstep(-0.046, -0.049, p.y);
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.018), knit);
      cRough = mix(mix(0.54, 0.7, wear), 0.95, knit);
    }`,
  });
}

/** Unit-length sleeve along +y with cloth folds that bunch up near one end. */
function sleeve(r0, r1, seed, bunch) {
  return withAO(gridGeometry(44, 56, (u, v) => {
    const a = u * 2 * PI, near = Math.exp(-(((v - bunch) / 0.3) ** 2));
    const n = (s) => { const c = Math.cos(a), q = Math.sin(a); return noise2(c * 1.4 * s + seed, v * 9 * s + q * 1.4 * s); };
    const folds = Math.sin(v * 46 + 2.4 * Math.sin(a + seed) + n(1) * 2.2) * (0.0016 + 0.0042 * near) + n(1.8) * 0.0034;
    const r = lerp(r0, r1, v ** 0.9) + folds * smoothstep(0, 0.05, v);
    return [Math.cos(a) * r, v, -Math.sin(a) * r * 0.93];
  }));
}

export class Driver {
  constructor(parent, cabin, geometry) {
    this.cabin = cabin;
    const g = new THREE.Group(); parent.add(g); this.group = g;
    // surfaceNets weights: extra = [bone, bone, weight, weight]
    const e = geometry.attributes.extra.array, n = geometry.attributes.position.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) { si[i * 4] = e[i * 4]; si[i * 4 + 1] = e[i * 4 + 1]; sw[i * 4] = e[i * 4 + 2]; sw[i * 4 + 1] = e[i * 4 + 3]; }
    geometry.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); geometry.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); geometry.deleteAttribute('extra');
    const leather = gloveMaterial();
    this.left = new Hand(g, geometry, leather, true); this.right = new Hand(g, geometry, leather, false);

    const cloth = cabinMaterial({ color: 0x262a30, roughness: 0.8, side: THREE.DoubleSide, grain: ['b', 7, 0.05], key: 'cloth' });
    const denim = cabinMaterial({ color: 0x141a26, roughness: 0.95, side: THREE.DoubleSide, grain: ['b', 5, 0.12], key: 'denim' });
    const knit = cabinMaterial({ color: 0x0c0e11, roughness: 0.95, grain: ['g', 6, 0.1], key: 'knit', glsl: 'cBump += 0.0007 * sin(atan(vRest.z, vRest.x) * 46.0);' });
    const pipe = cabinMaterial({ color: 0xb8481a, roughness: 0.6, emissive: 0xe8662a, emissiveIntensity: 0.03, grain: ['g', 4, 0], key: 'pipe' });
    const add = (geo, mat) => { const m = new THREE.Mesh(withAO(geo), mat); m.frustumCulled = false; g.add(m); return m; };
    const fore = sleeve(0.0495, 0.0635, 3, 0.95), upper = sleeve(0.062, 0.078, 8, 0.05);
    const cuff = withAO(cyl(0.0405, 0.05, 40, 0.0385)), ring = withAO(new THREE.TorusGeometry(0.0512, 0.0024, 8, 44).rotateX(PI / 2)), joint = withAO(new THREE.SphereGeometry(0.0625, 28, 20));
    this.arms = [-1, 1].map((s) => ({ s, fore: add(fore, cloth), upper: add(upper, cloth), cuff: add(cuff, knit), ring: add(ring, pipe), joint: add(joint, cloth), elbow: V(), wrist: V(), shoulder: V(-0.5, 1.15, DRIVER_Z + s * 0.2) }));
    // legs and jacket front, for when you look down
    const limb = (mat, a, b, r0, r1, seed) => { const m = add(sleeve(r0, r1, seed, 0.9), mat); this.stretch(m, a, b); return m; };
    for (const s of [-1, 1]) { limb(denim, V(0.02, 0.905, DRIVER_Z + s * 0.125), V(-0.46, 0.855, DRIVER_Z + s * 0.095), 0.066, 0.088, s + 5); limb(denim, V(0.3, 0.69, DRIVER_Z + s * 0.12), V(0.03, 0.905, DRIVER_Z + s * 0.125), 0.048, 0.064, s + 9); add(new THREE.SphereGeometry(0.066, 24, 18), denim).position.set(0.022, 0.905, DRIVER_Z + s * 0.125); }
    const front = limb(cloth, V(-0.47, 0.86, DRIVER_Z), V(-0.52, 1.07, DRIVER_Z), 0.145, 0.15, 2); this.torso = [front];
    for (const [r, p, m] of [[0.151, V(-0.52, 1.07, DRIVER_Z), cloth], [0.09, V(-0.46, 0.855, DRIVER_Z - 0.095), denim], [0.09, V(-0.46, 0.855, DRIVER_Z + 0.095), denim]]) { const b = add(new THREE.SphereGeometry(r, 28, 20), m); b.position.copy(p); if (m === cloth) this.torso.push(b); }

    this.reach = 0; this.pull = 0; this.linger = 0; this.lean = 0; this.busy = 0;
    this.tmp = { a: V(), b: V(), c: V(), q: new THREE.Quaternion(), p: V(), q2: new THREE.Quaternion(), m: new THREE.Matrix4() };
  }

  stretch(m, a, b) {
    m.position.copy(a); const d = V().subVectors(b, a), l = d.length();
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.divideScalar(l)); m.scale.set(1, l, 1);
  }

  /** Hand on the rim. Works in right-hand space; the left hand lives in a mirrored group. */
  onRim(angle, zc, outP, outQ) {
    const c = Math.cos(WHEEL.tilt), s = Math.sin(WHEEL.tilt), y = Math.cos(angle) * WHEEL.r, z = Math.sin(angle) * WHEEL.r;
    const P = V(WHEEL.x + y * s, WHEEL.y + y * c, zc + z);
    const t = V(Math.sin(angle) * s, Math.sin(angle) * c, -Math.cos(angle));
    const d = V(P.x + 0.3, P.y - 0.86, P.z - (zc + 0.27)); // from the resting elbow
    const yy = d.addScaledVector(t, -d.dot(t)).normalize(), zz = V().crossVectors(t, yy);
    outQ.setFromRotationMatrix(basis.makeBasis(t, yy, zz));
    outP.copy(P).addScaledVector(yy, -RIM.y).addScaledVector(zz, -RIM.z).addScaledVector(t, 0.004);
  }

  update(dt, car, st) {
    const T = this.tmp, wheel = st.wheel;
    for (const m of this.torso) m.visible = Math.abs(st.look) < 1.25;
    // the hand is on the lever before the gear moves, and waits there between quick changes
    const v = car.speed, next = car.nextShiftSpeed, soon = car.gear > 0 && car.gear < 5 && car.throttle > 0.4 && v > next * 0.62 && v < next * 1.08;
    if (car.shift > 0 || (soon && !car.manual)) this.linger = 0.4; else this.linger -= dt;
    const want = this.linger > 0 && !st.handbrake ? 1 : 0, grab = st.handbrake ? 1 : 0;
    this.reach = clamp(this.reach + Math.sign(want - this.reach) * dt * 5.2 * (Math.abs(want - this.reach) > 0.001 ? 1 : 0), 0, 1);
    this.pull = clamp(this.pull + Math.sign(grab - this.pull) * dt * 5.6 * (Math.abs(grab - this.pull) > 0.001 ? 1 : 0), 0, 1);

    this.onRim(1.42 - wheel, -DRIVER_Z, this.left.pos, this.left.quat);
    // left arm on the window sill, elbow out. A hard turn brings the hand back to the wheel
    if (Math.abs(wheel) > 0.62) this.busy = 0.9; else this.busy -= dt;
    const rest = st.armOut && this.busy <= 0 ? 1 : 0;
    this.lean = clamp(this.lean + Math.sign(rest - this.lean) * Math.min(Math.abs(rest - this.lean), dt * (rest ? 1.5 : 3.2)), 0, 1);
    let grip2 = POSES.wheel;
    if (this.lean > 0) {
      const t = smoothstep(0, 1, this.lean), up = Math.sin(t * PI), L = this.left, sway = Math.sin(performance.now() * 0.0007) * 0.012;
      const yy = T.a.set(0.95, -0.14 + sway, 0.2).normalize(), zz = T.b.set(-0.12, -0.96, 0.24); zz.addScaledVector(yy, -zz.dot(yy)).normalize();
      T.q2.setFromRotationMatrix(basis.makeBasis(T.c.crossVectors(yy, zz), yy, zz));
      T.p.set(0.002, -0.05, 0).applyQuaternion(T.q2).negate().add(SILL); // the wrist lies on the sill
      L.pos.lerp(T.p, t); L.pos.y += up * 0.09; L.pos.z -= up * 0.03; L.quat.slerp(T.q2, t);
      grip2 = t < 0.5 ? mix(POSES.wheel, POSES.open, smoothstep(0, 0.4, t)) : mix(POSES.open, POSES.sill, smoothstep(0.55, 1, t));
    }
    this.left.apply(grip2);
    this.arms[0].lean = smoothstep(0, 1, this.lean);
    const R = this.right;
    this.onRim(1.42 + wheel, DRIVER_Z, R.pos, R.quat);
    let pose = POSES.wheel;
    const go = (amount, p, q, target) => {
      if (amount <= 0) return;
      const t = smoothstep(0, 1, amount), lift = Math.sin(t * PI) * 0.045;
      R.pos.lerp(p, t); R.pos.y += lift; R.pos.x -= lift * 0.6; R.quat.slerp(q, t);
      pose = t < 0.5 ? mix(pose, POSES.open, smoothstep(0, 0.32, t)) : mix(POSES.open, target, smoothstep(0.62, 1, t));
    };
    const place = (centre, yy, zz, hold) => {
      zz.addScaledVector(yy, -zz.dot(yy)).normalize(); const xx = T.c.crossVectors(yy, zz);
      T.q2.setFromRotationMatrix(basis.makeBasis(xx, yy, zz)); T.p.copy(centre).addScaledVector(yy, -hold.y).addScaledVector(zz, -hold.z);
    };
    const lever = this.cabin.lever; lever.updateMatrix();
    place(T.a.copy(this.cabin.ballLocal).applyMatrix4(lever.matrix), V(0.86, 0.1, 0.42).normalize(), V(0.32, -0.93, 0.02), BALL);
    go(this.reach, T.p, T.q2, POSES.ball);
    const brake = this.cabin.brake; brake.updateMatrix();
    place(T.a.set(0.2, 0.012, 0).applyMatrix4(brake.matrix), V(0.25, -0.12, 1).normalize(), V(0.1, -1, 0), { y: 0.078, z: 0.03 });
    go(this.pull, T.p, T.q2, POSES.brake);
    R.apply(pose);

    for (const arm of this.arms) this.solve(arm, arm.s < 0 ? this.left : this.right);
  }

  solve(arm, hand) {
    const T = this.tmp, L1 = 0.31, L2 = 0.275, s = arm.s, lean = arm.lean ?? 0;
    if (s < 0) arm.shoulder.set(-0.5 + 0.04 * lean, 1.15 + 0.045 * lean, DRIVER_Z - 0.2 - 0.05 * lean);
    arm.wrist.set(0.002, -0.05, 0).applyQuaternion(hand.quat).add(hand.pos); if (s < 0) arm.wrist.z *= -1;
    const d = T.a.subVectors(arm.wrist, arm.shoulder), dist = Math.min(d.length(), L1 + L2 - 0.002); d.normalize();
    const along = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist), up = Math.sqrt(Math.max(0, L1 * L1 - along * along));
    const hint = T.b.set(-0.1 * (1 - lean), -1 + 1.12 * lean, s * (0.55 + 0.45 * lean)); hint.addScaledVector(d, -hint.dot(d)).normalize();
    arm.elbow.copy(arm.shoulder).addScaledVector(d, along).addScaledVector(hint, up);
    this.stretch(arm.fore, arm.wrist, arm.elbow); this.stretch(arm.upper, arm.elbow, arm.shoulder); arm.joint.position.copy(arm.elbow);
    const dir = T.c.subVectors(arm.elbow, arm.wrist).normalize(), q = T.q.setFromUnitVectors(V(0, 1, 0), dir);
    arm.cuff.quaternion.copy(q); arm.ring.quaternion.copy(q);
    arm.cuff.position.copy(arm.wrist).addScaledVector(dir, -0.006); arm.ring.position.copy(arm.wrist).addScaledVector(dir, 0.03);
  }
}
