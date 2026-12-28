// Things the car leaves behind: snow spray, tyre prints, headlight beams, falling snow.
import * as THREE from 'three';
import { fx } from './fx.js';
import { clamp, GLSL_NOISE } from './noise.js';
import { FLAT_SKY, GLSL_SKY } from './sky.js';
import { treadNormal } from './snow.js';

const MAX = 1500, BALLS = 170;

export class Spray {
  constructor(scene) {
    this.p = Array.from({ length: MAX }, () => ({ life: 0, max: 1, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, s: 1, a: 1, g: 1 }));
    this.next = 0; this.debt = 0;
    const g = new THREE.BufferGeometry();
    this.pos = new THREE.BufferAttribute(new Float32Array(MAX * 3), 3).setUsage(THREE.DynamicDrawUsage);
    this.data = new THREE.BufferAttribute(new Float32Array(MAX * 4), 4).setUsage(THREE.DynamicDrawUsage); // size, alpha, seed, height above ground
    g.setAttribute('position', this.pos); g.setAttribute('data', this.data);
    this.mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      uniforms: { uH: { value: 800 }, uOn: fx.particles, uSky: fx.sky, uFlat: { value: FLAT_SKY } },
      vertexShader: `attribute vec4 data; varying float vA, vSeed, vUp; varying vec3 vDir; uniform float uH;
        void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vDir = position - cameraPosition;
          vA = data.y * smoothstep(0.7, 2.6, -mv.z); vSeed = data.z; vUp = data.w / max(data.x, 0.01);
          gl_Position = projectionMatrix * mv; gl_PointSize = min(data.x * uH * projectionMatrix[1][1] * 0.5 / max(0.1, -mv.z), 900.0); }`,
      fragmentShader: `${GLSL_NOISE}${GLSL_SKY}
        varying float vA, vSeed, vUp; varying vec3 vDir; uniform float uOn, uSky;
        void main(){
          vec2 c = gl_PointCoord - 0.5; float r = length(c) * 2.0; if (r > 1.0) discard;
          float n = sc_fbm(c * 3.4 + vSeed * 40.0), body = pow(max(1.0 - r, 0.0), 1.3) * smoothstep(0.18, 0.75, n + 0.28 * (1.0 - r));
          float grit = step(0.93, sc_noise(c * 58.0 + vSeed * 90.0)) * (1.0 - r) * 0.7;
          float mu = max(dot(normalize(vDir), SC_SUN), 0.0);
          vec3 lit = vec3(0.56, 0.63, 0.80) + vec3(0.62, 0.36, 0.16) + vec3(2.4, 1.25, 0.55) * pow(mu, 5.0) * (0.35 + 0.65 * n);
          gl_FragColor = vec4(mix(vec3(0.95), lit, uSky), clamp((body + grit) * vA * uOn, 0.0, 1.0) * smoothstep(0.0, 0.3, vUp - c.y));
        }`,
    });
    this.points = new THREE.Points(g, this.mat); this.points.frustumCulled = false; this.points.renderOrder = 8;
    // effect off: the honest first attempt, plain white spheres
    this.balls = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.7 }), BALLS);
    this.balls.frustumCulled = false;
    this.m = new THREE.Matrix4();
    scene.add(this.points, this.balls);
  }

  emit(x, y, z, vx, vy, vz, size, life, alpha, gravity, floor = y) {
    const p = this.p[this.next]; this.next = (this.next + 1) % MAX;
    Object.assign(p, { life, max: life, x, y, z, vx, vy, vz, s: size, a: alpha, g: gravity, f: floor });
  }

  update(dt, car, height) {
    const v = car.speed, c = Math.cos(car.heading), s = Math.sin(car.heading), R = Math.random;
    if (!car.airborne && v > 1.5) {
      const deep = car.surface === 'deep' ? 1.7 : car.surface === 'ice' ? 0.45 : 1;
      this.debt += dt * clamp(v * 7 + car.slip * 55 + car.throttle * 30, 0, 460) * deep;
      const side = clamp(-car.lateral, -9, 9);
      while (this.debt > 1) {
        this.debt--;
        const k = Math.floor(R() * 4), lx = k < 2 ? 1.0 : -1.25, lz = (k % 2 ? 1 : -1) * (0.73 + (R() - 0.5) * 0.24);
        const x = car.x + c * lx - s * lz, z = car.z + s * lx + c * lz;
        const back = -0.1 - R() * 0.16, kick = side * (0.35 + R() * 0.5) + (R() - 0.5) * 1.6 + Math.sign(lz) * v * 0.035;
        const chunk = R() < 0.25;
        this.emit(x, car.wheels[k].y + 0.08, z,
          car.vx * (chunk ? 0.5 : 0.42) + c * back * v - s * kick, 0.5 + R() * (0.9 + v * 0.055 + car.slip * 0.28), car.vz * (chunk ? 0.5 : 0.42) + s * back * v + c * kick,
          chunk ? 0.22 : 0.5 + R() * 0.55, chunk ? 0.55 : 0.8 + R() * 1.1, clamp(0.16 + v * 0.011 + car.slip * 0.07, 0, 0.72) * (chunk ? 1.3 : 0.8), chunk ? 6 : 0.9, car.wheels[k].y);
      }
    }
    if (car.hit > 3) for (let i = 0; i < 70; i++) this.emit(car.x + c * 1.6 + (R() - 0.5) * 2, car.y + 0.6 + R() * 2.5, car.z + s * 1.6 + (R() - 0.5) * 2, (R() - 0.5) * 6, R() * 3, (R() - 0.5) * 6, 0.8, 1.6, 0.7, 2.5, car.y);
    const drag = Math.exp(-dt * 1.9);
    let b = 0;
    for (let i = 0; i < MAX; i++) {
      const p = this.p[i];
      if (p.life > 0) {
        p.life -= dt; p.vx *= drag; p.vz *= drag; p.vy = p.vy * drag - p.g * dt;
        p.x += p.vx * dt; p.y = Math.max(p.f + 0.05, p.y + p.vy * dt); p.z += p.vz * dt;
      }
      const t = clamp(p.life / p.max, 0, 1), alive = p.life > 0;
      this.pos.setXYZ(i, p.x, p.y, p.z);
      this.data.setXYZW(i, p.s * (0.55 + (1 - t) * 2.3), alive ? p.a * t * Math.min(1, (1 - t) * 9) : 0, (i % 97) / 97, p.y - (p.f ?? 0));
      if (alive && i % 5 === 0 && b < BALLS) this.balls.setMatrixAt(b++, this.m.makeScale(0.07, 0.07, 0.07).setPosition(p.x, p.y, p.z));
    }
    this.pos.needsUpdate = this.data.needsUpdate = true;
    this.points.visible = fx.particles.value > 0.01;
    this.balls.visible = fx.particles.value < 0.5;
    this.balls.count = b; this.balls.instanceMatrix.needsUpdate = true;
    this.mat.uniforms.uH.value = height;
  }
}

/** Light snowfall that wraps around the camera. */
export class Flakes {
  constructor(scene, n = 2600) {
    const g = new THREE.BufferGeometry(), a = new Float32Array(n * 3);
    for (let i = 0; i < a.length; i++) a[i] = Math.random();
    g.setAttribute('position', new THREE.BufferAttribute(a, 3));
    this.u = { uT: { value: 0 }, uH: { value: 800 }, uOn: fx.particles, uSky: fx.sky };
    this.points = new THREE.Points(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: this.u,
      vertexShader: `uniform float uT, uH; varying float vA; varying vec3 vDir;
        void main(){ vec3 box = vec3(44.0, 22.0, 44.0);
          vec3 p = position * box + vec3(uT * 1.1 + sin(uT * 0.7 + position.y * 40.0) * 0.6, -uT * (0.9 + position.x * 0.6), uT * 0.5);
          p = mod(p - cameraPosition + box * 0.5, box) - box * 0.5; vDir = p; vec4 mv = viewMatrix * vec4(cameraPosition + p, 1.0);
          vA = smoothstep(22.0, 12.0, length(p)) * smoothstep(0.8, 2.5, length(p));
          gl_Position = projectionMatrix * mv; gl_PointSize = clamp(0.03 * uH / max(0.5, -mv.z), 1.2, 9.0); }`,
      fragmentShader: `${GLSL_SKY} varying float vA; varying vec3 vDir; uniform float uOn, uSky;
        void main(){ float r = length(gl_PointCoord - 0.5) * 2.0; float mu = max(dot(normalize(vDir), SC_SUN), 0.0);
          gl_FragColor = vec4(vec3(0.85, 0.9, 1.0) + vec3(2.0, 1.0, 0.4) * pow(mu, 6.0) * uSky, smoothstep(1.0, 0.2, r) * vA * 0.62 * uOn); }`,
    }));
    this.points.frustumCulled = false; this.points.renderOrder = 9; scene.add(this.points);
  }
  update(time, height) { this.u.uT.value = time; this.u.uH.value = height; this.points.visible = fx.particles.value > 0.01; }
}

/** Tyre prints pressed behind the rear wheels. */
export class Trails {
  constructor(scene, n = 700) {
    this.n = n; this.lines = [];
    const mat = new THREE.MeshStandardMaterial({ color: 0x8d9bb0, roughness: 0.5, normalMap: treadNormal(), normalScale: new THREE.Vector2(1.5, 1.5), transparent: true, vertexColors: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 });
    this.mat = mat;
    for (let k = 0; k < 2; k++) {
      const g = new THREE.BufferGeometry(), idx = [];
      const attr = (name, size) => { const a = new THREE.BufferAttribute(new Float32Array(n * 2 * size), size).setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; };
      const line = { pos: attr('position', 3), nor: attr('normal', 3), uv: attr('uv', 2), col: attr('color', 4), i: 0, len: 0, x: null, z: null };
      for (let i = 0; i < n; i++) { const a = i * 2, b = ((i + 1) % n) * 2; idx.push(a, a + 1, b, b, a + 1, b + 1); }
      for (let i = 0; i < n * 2; i++) line.nor.setXYZ(i, 0, 1, 0);
      g.setIndex(idx);
      const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.receiveShadow = true; m.renderOrder = 1; scene.add(m);
      this.lines.push(line);
    }
  }
  update(car) {
    this.mat.opacity = fx.normal.value * 0.85; this.mat.visible = fx.normal.value > 0.01;
    const c = Math.cos(car.heading), s = Math.sin(car.heading);
    this.lines.forEach((l, k) => {
      const lz = (k ? 1 : -1) * 0.73, x = car.x - c * 1.1 - s * lz, z = car.z - s * 1.1 + c * lz;
      if (l.x === null || Math.hypot(x - l.x, z - l.z) > 8) { l.x = x; l.z = z; l.cut = true; }
      const dx = x - l.x, dz = z - l.z, d = Math.hypot(dx, dz);
      if (d < 0.28) return;
      const nx = (-dz / d) * 0.125, nz = (dx / d) * 0.125, y = car.wheels[k + 2].y + 0.025, i = l.i * 2;
      const a = car.airborne || l.cut ? 0 : { road: 0.8, deep: 1, ice: 0.22 }[car.surface];
      l.cut = false; l.len += d;
      for (const [o, e] of [[0, -1], [1, 1]]) {
        l.pos.setXYZ(i + o, x + nx * e, y, z + nz * e); l.uv.setXY(i + o, o, l.len / 1.1); l.col.setXYZW(i + o, 1, 1, 1, a);
      }
      const after = ((l.i + 1) % this.n) * 2; // hide the seam of the ring buffer
      l.col.setW(after, 0); l.col.setW(after + 1, 0);
      l.pos.setXYZ(after, x, y, z); l.pos.setXYZ(after + 1, x, y, z);
      l.i = (l.i + 1) % this.n; l.x = x; l.z = z;
      for (const q of [l.pos, l.uv, l.col]) q.needsUpdate = true;
    });
  }
}

/** Real spot lights, always on, plus visible shafts for "volumetric light". */
export function buildHeadlights(niva) {
  const time = { value: 0 }, len = 17;
  const geo = new THREE.CylinderGeometry(3.5, 0.085, len, 48, 24, true).translate(0, len / 2, 0).rotateZ(-Math.PI / 2);
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    uniforms: { uOn: fx.beams, uT: time, uSky: fx.sky },
    vertexShader: `varying float vL; varying vec3 vN, vV, vP; void main(){ vL = position.x / ${len.toFixed(1)}; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz;
      vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `${GLSL_NOISE} varying float vL; varying vec3 vN, vV, vP; uniform float uOn, uT, uSky;
      void main(){ float e = pow(clamp(abs(dot(normalize(vN), normalize(vV))), 0.0, 1.0), 2.4);
        float n = 0.5 + 0.9 * sc_fbm(vP.xz * 0.9 + vec2(uT * 0.8, vP.y * 1.7 - uT * 0.5));
        float a = pow(clamp(1.0 - vL, 0.0, 1.0), 2.3) * smoothstep(0.004, 0.09, vL) * e * n;
        gl_FragColor = vec4(vec3(1.0, 0.83, 0.58) * a * 0.5 * uOn * mix(0.4, 1.0, uSky), 1.0); }`,
  });
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), f = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  f.addColorStop(0, 'rgba(255,255,255,1)'); f.addColorStop(0.15, 'rgba(255,225,170,.55)'); f.addColorStop(1, 'rgba(255,190,110,0)');
  g.fillStyle = f; g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c), glows = [];
  for (const p of niva.headlights) {
    const spot = new THREE.SpotLight(0xffdca8, 150, 110, 0.4, 1, 1.55);
    spot.position.copy(p).setX(p.x + 0.42); // ahead of the bumper, or it lights itself
    spot.target.position.set(p.x + 20, p.y - 1.15, p.z * 1.6);
    niva.body.add(spot, spot.target);
    const beam = new THREE.Mesh(geo, mat); beam.position.copy(p); beam.rotation.set(0, p.z > 0 ? -0.035 : 0.035, -0.05); beam.renderOrder = 7; beam.frustumCulled = false;
    niva.body.add(beam);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0xffd9a0 }));
    glow.position.copy(p).setX(p.x + 0.08); glow.scale.setScalar(0.85); glow.renderOrder = 7; niva.body.add(glow); glows.push(glow);
  }
  return { update(t, camera) {
    time.value = t; mat.visible = fx.beams.value > 0.01;
    const e = niva.body.matrixWorld.elements, d = camera.getWorldDirection(new THREE.Vector3());
    const facing = clamp(-(e[0] * d.x + e[1] * d.y + e[2] * d.z), 0, 1);
    for (const s of glows) { s.material.opacity = fx.beams.value * facing ** 2 * 0.8; s.visible = s.material.opacity > 0.01; }
  } };
}
