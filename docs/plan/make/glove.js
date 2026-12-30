// The planned driving glove and jacket, shown in the browser game. The same shape and texture code will be baked for Unreal.
import * as THREE from 'three';
import { cabinMaterial } from '../../../src/cabin-material.js';
import { shapeGeometry } from '../../../src/cabin.js';
import { hand, handJoints, handWeights, REST, FINGERS, THUMB } from '../../../src/cabin-shapes.js';
import { smin, smax, surfaceNets } from '../../../src/sdf.js';
import { lerp } from '../../../src/noise.js';

const J = handJoints(REST), PI = Math.PI;
const f3 = (p) => `vec3(${p.map((v) => v.toFixed(5)).join(',')})`;

/** The game's hand with real glove details: thicker leather, folds at the joints, a strap and a turned hem. */
function gloveShape(x, y, z) {
  let d = hand(x, y, z) - 0.0007;
  if (d > 0.012) return d;
  // folds where the leather bunches at each joint
  for (let c = 0; c < 5; c++) for (let k = 0; k < 3; k++) {
    const p = J[c][k], q = J[c][k + 1], l = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]);
    const dx = x - p[0], dy = y - p[1], dz = z - p[2], t = (dx * (q[0] - p[0]) + dy * (q[1] - p[1]) + dz * (q[2] - p[2])) / l, r2 = dx * dx + dy * dy + dz * dz;
    if (r2 < 0.0009 && !(c < 4 && k === 0)) d += (c === 4 ? 0.00014 : 0.00034) * Math.sin(t * 1300 + 2.0 * Math.sin((x + z) * 260 + c)) * Math.exp(-r2 / 0.00016);
    if (c < 4 && k === 0) d -= 0.0016 * Math.exp(-(dx * dx + dy * dy + (z + 0.012) ** 2) / 0.00007); // knuckles
  }
  const round = Math.hypot(x - 0.002, z * 1.24);
  d = smin(d, smax(Math.abs(round - 0.0305) - 0.0021, Math.abs(y + 0.026) - 0.0088, 0.0018), 0.0012); // strap
  return smin(d, Math.hypot(round - 0.0325, y + 0.047) - 0.0026, 0.002);
}
export const gloveGeometry = () => shapeGeometry(surfaceNets(gloveShape, [-0.055, -0.062, -0.036], [0.095, 0.21, 0.09], 0.00125, handWeights));

const NOISE = `
float gh(vec3 p){ p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419)); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float gn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(mix(gh(i),gh(i+vec3(1,0,0)),f.x),mix(gh(i+vec3(0,1,0)),gh(i+vec3(1,1,0)),f.x),f.y),mix(mix(gh(i+vec3(0,0,1)),gh(i+vec3(1,0,1)),f.x),mix(gh(i+vec3(0,1,1)),gh(i+vec3(1,1,1)),f.x),f.y),f.z); }
float gf(vec3 p){ return 0.5*gn(p)+0.25*gn(p*2.03+3.1)+0.125*gn(p*4.1+7.7)+0.0625*gn(p*8.3+1.3); }
float gr(vec3 p){ return 1.0 - abs(2.0*gn(p)-1.0); }`;
const SEGS = J.flatMap((p, c) => [0, 1, 2].map((k) => ({ a: p[k], b: p[k + 1], c, k })));

export function gloveMaterial() {
  return cabinMaterial({
    color: 0x5a3721, roughness: 0.5, grain: ['r', 34, 0.035], key: 'glove-new', pars: NOISE,
    glsl: `{
      vec3 p = vRest, n = normalize(vRestN);
      vec3 A[15] = vec3[15](${SEGS.map((s) => f3(s.a)).join(',')});
      vec3 B[15] = vec3[15](${SEGS.map((s) => f3(s.b)).join(',')});
      float best = 1.0, along = 0.0, seg = 0.0, joint = 0.0, folds = 0.0; vec3 dir = vec3(0,1,0);
      for (int i = 0; i < 15; i++) {
        vec3 e = B[i]-A[i]; float l = length(e); e /= l; vec3 q = p - A[i]; float t = clamp(dot(q,e),0.0,l), d = length(q - e*t);
        if (d < best) { best = d; along = t; seg = float(i); dir = e; }
        float w = exp(-dot(q,q)/0.00013); joint = max(joint, w);
        folds += w * sin(dot(q,e)*2300.0 + 3.5*gn(p*230.0) + float(i));
      }
      float back = smoothstep(0.15, -0.35, n.z), finger = smoothstep(0.092, 0.104, p.y);
      float thumb = step(11.5, seg) * smoothstep(0.045, 0.055, length(p - vec3(-0.005, 0.02, 0.0)));
      float palm = 1.0 - max(finger, thumb);
      // leather: fine pores over broad soft creases that follow the hand
      float pores = texture2D(tGrain, cab_uv(vRest, vRestN) * 36.0).r, fine = texture2D(tGrain, cab_uv(vRest, vRestN) * 83.0).r;
      vec3 w3 = p + 0.004 * vec3(gn(p*70.0), gn(p*70.0+5.0), gn(p*70.0+9.0));
      float crease = pow(gr(w3*vec3(120.0, 55.0, 120.0)), 7.0) + 0.6*pow(gr(w3*vec3(60.0, 190.0, 80.0)+4.0), 9.0);
      float web = exp(-pow(length(p - vec3(0.03, 0.045, 0.006))/0.024, 2.0));
      // seams: welts on the sides of the fingers, three points on the back, hem at the strap
      float welt = smoothstep(0.043, 0.052, p.x) * smoothstep(0.075, 0.03, abs(n.z - 0.05));
      welt *= 0.55;
      float side = finger * (1.0 - smoothstep(0.04, 0.10, abs(dot(n, normalize(cross(dir, vec3(1.0,0.0,0.0)))) + 0.12))); side = max(side, welt);
      float th = 0.0, st = 0.0;
      { // the back panel is sewn on: a welt runs around the knuckles
        float yk = 0.0885 - 9.0*p.x*p.x - 0.10*(p.x < 0.0 ? -p.x : 0.0), dk = p.y - yk, on = back * palm * (1.0 - smoothstep(0.55, 0.9, abs(p.x)/0.045));
        th += 0.8 * smoothstep(0.0016, 0.0002, abs(dk)) * on; st += smoothstep(0.00065, 0.00025, abs(dk + 0.0022)) * smoothstep(0.30, 0.45, abs(fract(p.x*330.0)-0.5)*2.0) * on;
      }
      st += (side - welt) * 0.35 * smoothstep(0.35, 0.5, abs(fract(dot(p, dir)*370.0)-0.5)*2.0) * 0.8;
      for (int i = 0; i < 3; i++) {
        float x0 = i == 0 ? 0.0205 : (i == 1 ? 0.0 : -0.0205), xc = x0 * mix(0.70, 1.02, clamp((p.y-0.0)/0.085, 0.0, 1.0)), d = abs(p.x - xc);
        float on = smoothstep(0.004, 0.010, p.y) * smoothstep(0.075, 0.067, p.y) * back;
        th += smoothstep(0.0021, 0.0002, d) * on;
        st += smoothstep(0.00065, 0.00025, abs(d - 0.0027)) * smoothstep(0.30, 0.45, abs(fract(p.y*330.0)-0.5)*2.0) * on;
      }
      float strap = smoothstep(0.0098, 0.0090, abs(p.y + 0.026)), edge = strap * smoothstep(0.0009, 0.0004, abs(abs(p.y + 0.026) - 0.0068));
      st += edge * smoothstep(0.35, 0.5, abs(fract(atan(p.z, p.x)*22.0)-0.5)*2.0);
      float hem = smoothstep(-0.040, -0.042, p.y);
      st = clamp(st, 0.0, 1.0);
      // colour: oiled dark in the folds, polished lighter where it rubs
      float wear = smoothstep(0.36, 0.66, gf(p*48.0)), rub = exp(-pow((p.y-0.094)/0.013, 2.0)) * back * palm + 0.45*smoothstep(0.55,0.0,joint)*finger*back;
      vec3 c = diffuseColor.rgb;
      c *= mix(0.70, 1.22, wear);
      c = mix(c, vec3(0.20, 0.115, 0.062), clamp(rub, 0.0, 1.0) * 0.55);
      c *= 1.0 - 0.32 * clamp(crease * (0.25 + 0.7*joint + web), 0.0, 1.0);
      c *= mix(0.58, 1.10, smoothstep(0.05, 0.75, pores)) * mix(0.88, 1.04, fine);
      c *= 1.0 - 0.6 * side * (1.0 - st);
      c = mix(c, c * 0.52, strap);
      c = mix(c, vec3(0.50, 0.36, 0.21), st * 0.85);
      c = mix(c, vec3(0.022, 0.018, 0.016), hem);
      diffuseColor.rgb = c;
      cRough = mix(0.44, 0.66, wear) + 0.18 * crease - 0.10 * rub; cRough = mix(cRough, 0.40, strap); cRough = mix(cRough, 0.75, st);
      cBump += -0.00024 * crease * (0.22 + 0.7*joint + 1.0*web) * (1.0 - strap) + 0.00006 * folds * (1.0 - strap);
      cBump += 0.0010 * th + 0.00028 * st - 0.0005 * side * (1.0 - st) + 0.00050 * gf(p * 85.0);
      cBump += (smoothstep(0.0, 0.7, pores) - 0.5) * 0.00010 * (1.0 - 0.5*strap);
    }`,
  });
}

/** Unit-length sleeve along +y: heavier cloth with deep folds near the elbow and a flat cuff. */
function sleeve(r0, r1, seed, bunch) {
  const U = 120, W = 200, pos = [], idx = [], n = (a, b) => Math.sin(a * 1.7 + seed) * Math.cos(b * 1.3 - seed * 0.7) + 0.5 * Math.sin(a * 3.1 - b * 2.2 + seed);
  for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) {
    const v = j / W, a = (i / U) * 2 * PI, near = Math.exp(-(((v - bunch) / 0.34) ** 2)), wave = Math.sin(v * 38 + 2.6 * Math.sin(a + seed) + 1.7 * n(a, v * 7));
    const fold = (1 - Math.abs(wave)) ** 2 * (0.0012 + 0.0062 * near) + 0.0028 * n(a, v * 5) * (0.35 + near);
    const cuff = v < 0.10 ? 0.0022 : 0, r = lerp(r0, r1, v ** 0.85) + fold * THREE.MathUtils.smoothstep(v, 0.08, 0.2) + cuff;
    pos.push(Math.cos(a) * r, v, -Math.sin(a) * r * 0.93);
    if (i < U && j < W) { const k = j * (U + 1) + i; idx.push(k, k + 1, k + U + 1, k + 1, k + U + 2, k + U + 1); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  g.setAttribute('ao', new THREE.Float32BufferAttribute(new Float32Array(pos.length / 3).fill(1), 1)); return g;
}
const jacket = (stripe) => cabinMaterial({
  color: 0x1d232e, roughness: 0.9, side: THREE.DoubleSide, grain: ['b', 3, 0.02], key: `jacket${stripe}`, pars: NOISE,
  glsl: `{
    float v = vRest.y, a = atan(vRest.z, vRest.x);
    float weave = sin((v*0.30 + a*0.055)*2600.0) * 0.6, dirt = gf(vec3(vRest.xz*34.0, v*9.0));
    diffuseColor.rgb *= mix(0.72, 1.22, dirt) * (0.94 + 0.06*weave);
    cBump += weave * 0.00004;
    float band = ${stripe ? 'smoothstep(0.052, 0.048, abs(v - 0.36))' : '0.0'}, line = ${stripe ? 'smoothstep(0.005, 0.002, abs(abs(v - 0.36) - 0.044)) + smoothstep(0.004, 0.0015, abs(v - 0.088)) + smoothstep(0.004, 0.0015, abs(v - 0.075))' : '0.0'};
    float dots = smoothstep(0.35, 0.55, abs(fract(a*16.0)-0.5)*2.0);
    vec3 tape = vec3(0.50, 0.51, 0.49) * (0.86 + 0.14*sin(a*150.0)*sin(v*520.0)) * mix(0.75, 1.05, dirt);
    diffuseColor.rgb = mix(diffuseColor.rgb, tape, band); cRough = mix(cRough, 0.42, band); cBump += band * 0.0004;
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.30, 0.33, 0.38), clamp(line, 0.0, 1.0) * dots * 0.7); cBump -= clamp(line, 0.0, 1.0) * 0.0004;
  }`,
});

/** Dress the running game's driver in the new glove and jacket. */
export function wear(driver) {
  const g = gloveGeometry(), e = g.attributes.extra.array, n = g.attributes.position.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { si[i * 4] = e[i * 4]; si[i * 4 + 1] = e[i * 4 + 1]; sw[i * 4] = e[i * 4 + 2]; sw[i * 4 + 1] = e[i * 4 + 3]; }
  g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); g.deleteAttribute('extra');
  const leather = gloveMaterial(), metal = cabinMaterial({ color: 0xb9b4a8, metalness: 1, roughness: 0.28, grain: ['g', 30, 0.02], key: 'buckle' });
  for (const h of [driver.left, driver.right]) {
    h.mesh.geometry = g; h.mesh.material = leather;
    const s = new THREE.Shape(), hole = new THREE.Path(), rr = (o, w, t, r) => { o.moveTo(-w + r, -t); o.lineTo(w - r, -t); o.quadraticCurveTo(w, -t, w, -t + r); o.lineTo(w, t - r); o.quadraticCurveTo(w, t, w - r, t); o.lineTo(-w + r, t); o.quadraticCurveTo(-w, t, -w, t - r); o.lineTo(-w, -t + r); o.quadraticCurveTo(-w, -t, -w + r, -t); };
    rr(s, 0.0088, 0.0112, 0.003); rr(hole, 0.0063, 0.0087, 0.0018); s.holes.push(hole);
    const b = new THREE.ExtrudeGeometry(s, { depth: 0.0012, bevelSize: 0.0005, bevelThickness: 0.0005, bevelSegments: 3, curveSegments: 8 }), pin = new THREE.CylinderGeometry(0.0009, 0.0009, 0.0165, 12).rotateZ(PI / 2);
    for (const q of [b, pin]) q.setAttribute('ao', new THREE.Float32BufferAttribute(new Float32Array(q.attributes.position.count).fill(1), 1));
    for (const [q, dz] of [[b, -0.0300], [pin, -0.0303]]) { const m = new THREE.Mesh(q, metal); m.position.set(0.006, -0.026, dz); m.frustumCulled = false; h.root.add(m); }
  }
  const knit = cabinMaterial({ color: 0x15171b, roughness: 0.95, grain: ['g', 6, 0.1], key: 'knit-new' }), U = 220, cuff = new THREE.CylinderGeometry(0.0425, 0.0365, 0.056, U, 24, true), cp = cuff.attributes.position;
  for (let i = 0; i < cp.count; i++) { const a = Math.atan2(cp.getZ(i), cp.getX(i)), k = 1 + 0.035 * Math.sin(a * 44) + 0.03 * Math.sin(cp.getY(i) * 190); cp.setX(i, cp.getX(i) * k); cp.setZ(i, cp.getZ(i) * k); }
  cuff.computeVertexNormals(); cuff.setAttribute('ao', new THREE.Float32BufferAttribute(new Float32Array(cp.count).fill(1), 1));
  const fore = sleeve(0.0475, 0.0665, 3, 0.95), upper = sleeve(0.065, 0.08, 8, 0.05), a = jacket(true), b = jacket(false);
  for (const arm of driver.arms) { arm.fore.geometry = fore; arm.fore.material = a; arm.upper.geometry = upper; arm.upper.material = b; arm.joint.material = b; arm.ring.visible = false; arm.cuff.geometry = cuff; arm.cuff.material = knit; }
}

/** The new cuff leaves the strap in sight: it and the sleeve start further up the arm than in the game. */
export function tuck(driver) {
  for (const arm of driver.arms) { const d = arm.elbow.clone().sub(arm.wrist).normalize(); arm.cuff.position.copy(arm.wrist).addScaledVector(d, 0.019); driver.stretch(arm.fore, arm.wrist.clone().addScaledVector(d, 0.036), arm.elbow); }
}
