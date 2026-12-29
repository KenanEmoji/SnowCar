// The Niva Bronto: SDF body shell plus hand-placed parts.
import * as THREE from 'three';
import { fx } from './fx.js';
import { GLSL_NOISE, lerp } from './noise.js';
import { box, canvas, cyl, gridGeometry, Kit, tube } from './parts.js';
import { shapeGeometry } from './cabin.js';
import { buildCockpit } from './cockpit.js';
import { cabinU, CABIN_LIGHT, GLSL_CABIN } from './cabin-material.js';
import { ARCH_R, ARCH_Y, AXLE, halfWidth, project, REAR_WINDOW, SIDE_WINDOWS, WINDSHIELD } from './niva-shell.js';

export const PLATE = '77-CU-234';
export const PAINT = 0x060a16; // near-black navy, as in the photos
export const WHEEL_R = 0.385;
const WHEEL_Z = 0.73, PI = Math.PI;

// ---------- drawn detail: shut lines (red), bright trim (green), black trim (blue)

const R = '#f00', G = '#0f0', B = '#00f';
function decal(w, h, unitsX, unitsY, ox, oy, draw) {
  return canvas(w, h, (g) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = 'lighter';
    g.setTransform(w / unitsX, 0, 0, -h / unitsY, (-ox * w) / unitsX, h + (oy * h) / unitsY);
    const line = (color, width, pts, close) => {
      g.strokeStyle = color; g.lineWidth = width; g.lineJoin = 'round'; g.lineCap = 'round';
      g.beginPath();
      pts.forEach((p, i) => (p.length === 2 ? (i ? g.lineTo(...p) : g.moveTo(...p)) : g.bezierCurveTo(...p)));
      if (close) g.closePath();
      g.stroke();
    };
    const fill = (color, pts) => {
      g.fillStyle = color; g.beginPath();
      pts.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p)));
      g.fill();
    };
    const text = (color, str, x, y, size, mirror = 1, weight = '800') => {
      g.save(); g.translate(x, y); g.scale(mirror * size / 100, -size / 100);
      g.fillStyle = color; g.font = `${weight} 100px "Barlow Condensed", sans-serif`;
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(str, 0, 0); g.restore();
    };
    draw(line, fill, text, g);
  });
}

const sideDecal = () => decal(4096, 2048, 4, 2, -2, 0, (line, fill, text) => {
  // door
  line(R, 0.007, [[-0.52, 1.6], [-0.52, 0.62], [-0.52, 0.57, -0.49, 0.535, -0.44, 0.535], [0.38, 0.535],
    [0.44, 0.535, 0.475, 0.58, 0.475, 0.65], [0.475, 1.1], [0.47, 1.17, 0.44, 1.2, 0.41, 1.235]]);
  // clamshell bonnet edge and front wing
  line(R, 0.007, [[0.62, 1.2], [0.66, 1.13], [0.69, 1.05, 0.71, 1.025, 0.78, 1.022], [1.6, 1.008]]);
  line(R, 0.004, [[0.475, 0.62], [0.64, 0.56]]);
  // fuel flap
  line(R, 0.006, [[-0.75, 0.812], [-0.6, 0.812], [-0.6, 0.922], [-0.75, 0.922]], true);
  // bright crease line
  line(G, 0.006, [[-1.71, 0.972], [0.66, 0.972]]);
  // three vents on the rear pillar
  for (const [x, y] of [[-1.385, 1.475], [-1.432, 1.408], [-1.478, 1.332]]) {
    fill(B, [[x - 0.03, y - 0.03], [x + 0.012, y - 0.03], [x + 0.036, y + 0.026], [x - 0.004, y + 0.026]]);
  }
});
const sideText = (mirror) => decal(1024, 512, 4, 2, -2, 0, (l, f, text) => text(G, '4x4', 0.575, 1.055, 0.05, mirror));
const topDecal = () => decal(2048, 1024, 4, 2, -2, -1, (line, fill) => {
  line(R, 0.008, [[0.64, -0.69], [0.67, -0.3], [0.67, 0.3], [0.64, 0.69]]);
  for (let i = 0; i < 9; i++) fill(B, [[0.7 + i * 0.012, -0.2], [0.7 + i * 0.012, 0.2], [0.706 + i * 0.012, 0.2], [0.706 + i * 0.012, -0.2]]);
  line(R, 0.006, [[-1.3, -0.56], [-1.3, 0.56]]);
});
const rearDecal = () => decal(2048, 2048, 2, 2, -1, 0, (line, fill, text) => { // text mirrored: seen from behind, +z is on the right
  line(R, 0.008, [[-0.6, 1.62], [-0.665, 1.12], [-0.665, 1.02], [-0.55, 1.0], [-0.54, 0.72], [0.54, 0.72], [0.55, 1.0], [0.665, 1.02], [0.665, 1.12], [0.6, 1.62]]);
  text(G, 'LADA', -0.4, 0.8, 0.052);
  text(G, 'BRONTO', 0.415, 0.8, 0.046);
  fill(B, [[-0.17, 1.075], [-0.155, 1.075], [-0.155, 1.09], [-0.17, 1.09]]);
});
const frontDecal = () => decal(1024, 1024, 2, 2, -1, 0, (line) => {
  line(R, 0.008, [[-0.75, 1.012], [0.75, 1.012]]);
  line(R, 0.006, [[-0.47, 0.965], [0.47, 0.965]]);
});

function plateTexture() {
  return canvas(1024, 224, (g, w, h) => {
    g.fillStyle = '#f4f4f0'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#111'; g.lineWidth = 8; g.beginPath(); g.roundRect(8, 8, w - 16, h - 16, 18); g.stroke();
    // flag
    const fxp = 38, fy = 44, fw = 84, fh = 54;
    ['#0092bc', '#e4002b', '#00ae65'].forEach((c, i) => { g.fillStyle = c; g.fillRect(fxp, fy + (i * fh) / 3, fw, fh / 3 + 1); });
    g.fillStyle = '#fff'; g.beginPath(); g.arc(fxp + 40, fy + 27, 7.5, 0, 7); g.fill();
    g.fillStyle = '#e4002b'; g.beginPath(); g.arc(fxp + 43, fy + 27, 6, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(fxp + 50, fy + 27, 3.4, 0, 7); g.fill();
    g.fillStyle = '#111'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '600 64px "Barlow Condensed", sans-serif'; g.fillText('AZ', fxp + 42, 150);
    g.font = '600 208px "Barlow Condensed", sans-serif';
    g.fillText(PLATE, 588, 122, 800);
  }, { srgb: true });
}

function tailLightTexture() {
  return canvas(256, 384, (g, w, h) => {
    // u = 0 is the outer edge of the car
    g.fillStyle = '#b30a0c'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#ff7a12'; g.fillRect(0, h * 0.36, w * 0.56, h * 0.34);
    g.fillStyle = '#e9e6de'; g.fillRect(0, h * 0.7, w * 0.56, h * 0.3);
    g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 5;
    g.strokeRect(0, h * 0.36, w * 0.56, h * 0.34); g.strokeRect(w * 0.56, 0, w * 0.44, h);
    g.strokeStyle = 'rgba(255,255,255,.10)'; g.lineWidth = 2;
    for (let y = 0; y < h; y += 9) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
  }, { srgb: true });
}

export function tailLamp(map) {
  const lamp = { value: new THREE.Vector4() }; // tail, brake, indicator, reverse
  const mat = new THREE.MeshPhysicalMaterial({ map, roughness: 0.2, clearcoat: 1, side: THREE.DoubleSide });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uLamp = lamp;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 uLamp;')
      .replace('#include <emissivemap_fragment>', `{
        vec2 p = vMapUv; float prism = 0.72 + 0.28 * sin(p.y * 250.0) * sin(p.x * 140.0);
        float outer = smoothstep(0.565, 0.55, p.x), amber = outer * smoothstep(0.295, 0.31, p.y) * smoothstep(0.645, 0.63, p.y), clear = outer * smoothstep(0.31, 0.295, p.y), red = 1.0 - max(amber, clear);
        float g1 = exp(-dot((p - vec2(0.78, 0.5)) * vec2(3.2, 1.9), (p - vec2(0.78, 0.5)) * vec2(3.2, 1.9))) + 0.8 * exp(-dot((p - vec2(0.28, 0.82)) * vec2(3.0, 4.2), (p - vec2(0.28, 0.82)) * vec2(3.0, 4.2)));
        float g2 = exp(-dot((p - vec2(0.28, 0.47)) * vec2(3.4, 5.0), (p - vec2(0.28, 0.47)) * vec2(3.4, 5.0))), g3 = exp(-dot((p - vec2(0.28, 0.15)) * vec2(3.4, 5.0), (p - vec2(0.28, 0.15)) * vec2(3.4, 5.0)));
        totalEmissiveRadiance += prism * (red * vec3(1.0, 0.035, 0.02) * (uLamp.x * (0.22 + 0.6 * g1) + uLamp.y * (1.1 + 4.6 * g1)) + amber * vec3(1.0, 0.36, 0.03) * uLamp.z * (1.6 + 7.0 * g2) + clear * vec3(1.0, 0.95, 0.86) * uLamp.w * (1.2 + 5.0 * g3));
      }`);
  };
  mat.customProgramCacheKey = () => 'tail-lamp';
  return { mat, v: lamp.value };
}

function emblemTexture() {
  return canvas(512, 256, (g, w, h) => {
    g.fillStyle = '#0a0c10'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#e8ecef'; g.lineCap = 'round'; g.lineJoin = 'round';
    g.lineWidth = 24; g.beginPath(); g.ellipse(w / 2, h / 2, 232, 106, 0, 0, 7); g.stroke();
    g.lineWidth = 26; // sail boat in one stroke
    g.beginPath(); g.moveTo(128, 168); g.lineTo(300, 168); g.quadraticCurveTo(356, 160, 392, 110); g.stroke();
    g.fillStyle = '#e8ecef'; g.beginPath(); g.moveTo(214, 158); g.quadraticCurveTo(224, 84, 306, 52); g.quadraticCurveTo(330, 108, 272, 158); g.fill();
  }, { srgb: true });
}

function lensTexture() {
  return canvas(256, 256, (g, w, h) => {
    g.fillStyle = '#808080'; g.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 16) {
      const l = g.createLinearGradient(x, 0, x + 16, 0);
      l.addColorStop(0, '#555'); l.addColorStop(0.5, '#ddd'); l.addColorStop(1, '#555');
      g.fillStyle = l; g.fillRect(x, 0, 16, h);
    }
    g.fillStyle = 'rgba(40,40,40,.6)'; for (let y = 28; y < h; y += 50) g.fillRect(0, y, w, 3);
  });
}

// ---------- materials

/** Snow spatter and road dirt in object space, driven by the noise effect. */
function addGrime(mat, amount = 1, extra = null) {
  mat.onBeforeCompile = (s) => {
    s.uniforms.uNoise = fx.noise;
    s.uniforms.uAO = fx.ao;
    s.uniforms.uRough = fx.rough;
    if (extra) Object.assign(s.uniforms, extra.uniforms, cabinU);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vObj; varying vec3 vObjN;${extra ? ' attribute float inside; varying float vInside; varying vec3 vCab;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvObj = position; vObjN = normal;${extra ? ' vInside = inside; vCab = position;' : ''}`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vObj; varying vec3 vObjN; uniform float uNoise, uAO, uRough; float gGrime = 0.0;
        ${GLSL_NOISE}
        ${extra ? extra.pars : ''}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec3 on = normalize(vObjN);
          vec2 q = abs(on.y) > 0.7 ? vObj.xz : (abs(on.x) > 0.7 ? vObj.zy : vObj.xy);
          float n = sc_fbm(q * 9.0 + vObj.x * 2.0), fine = 0.5 * sc_noise(q * 83.0) + 0.5 * sc_noise(q.yx * 191.0 + 7.3);
          float low = smoothstep(0.98, 0.42, vObj.y);
          float behind = max(smoothstep(0.75, 0.1, length(vObj.xy - vec2(0.72, 0.52))), smoothstep(0.7, 0.1, length(vObj.xy - vec2(-1.5, 0.55))));
          float g = low * 0.62 + behind * 0.34 - smoothstep(-1.7, -1.76, vObj.x) * 0.22;
          float grit = 0.35 + 0.65 * smoothstep(0.3, 0.75, fine);
          g = 0.62 * smoothstep(0.62, 1.25, g + n * 0.7) * grit + 0.5 * smoothstep(0.7, 0.86, fine) * smoothstep(0.42, 0.95, g + n * 0.4);
          float ledge = smoothstep(0.8, 1.0, on.y) * smoothstep(0.5, 0.75, n) * 0.16 * grit;
          float cowl = smoothstep(0.8, 1.0, on.y) * smoothstep(0.80, 0.66, vObj.x) * step(0.6, vObj.x) * smoothstep(0.4, 0.6, n) * 0.75;
          gGrime = clamp(g + ledge + cowl, 0.0, 0.9) * uNoise * ${amount.toFixed(2)};
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.66, 0.70, 0.76), gGrime);
          ${extra ? extra.color : ''}
        }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = mix(roughnessFactor, 0.92, gGrime);
        roughnessFactor = mix(0.55, roughnessFactor, uRough);
        ${extra ? extra.rough : ''}`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
        metalnessFactor *= 1.0 - gGrime; ${extra ? extra.metal : ''}`);
    if (extra) {
      s.fragmentShader = s.fragmentShader
        .replace('void main() {', `${GLSL_CABIN}\nvoid main() {`)
        .replace('#include <lights_fragment_begin>', `scCabin = vInside > 0.01 ? cab_sun(vCab) : 1.0;\n${CABIN_LIGHT('vInside')}`)
        .replace('#include <aomap_fragment>', `{
          float day = mix(0.9, 1.35, smoothstep(0.7, 1.35, vCab.y));
          reflectedLight.indirectDiffuse *= mix(1.0, day, vInside); reflectedLight.indirectSpecular *= mix(1.0, 0.15, vInside);
        }`)
        .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
          material.clearcoat *= (1.0 - gGrime) * (1.0 - gTrim) * mix(0.35, 1.0, uRough);`);
    }
  };
  mat.customProgramCacheKey = () => `grime${amount}${extra ? 'body' : ''}`;
  return mat;
}

function bodyMaterial() {
  const uniforms = {
    tSide: { value: sideDecal() }, tTextR: { value: sideText(1) }, tTextL: { value: sideText(-1) },
    tTop: { value: topDecal() }, tRear: { value: rearDecal() }, tFront: { value: frontDecal() },
  };
  const mat = new THREE.MeshPhysicalMaterial({ color: PAINT, metalness: 0.35, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.035, envMapIntensity: 1.25 });
  return addGrime(mat, 1, {
    uniforms,
    pars: `
      varying float vInside; float gTrim = 0.0;
      uniform sampler2D tSide, tTextL, tTextR, tTop, tRear, tFront; varying vec3 vCab; float scCabin = 1.0;
      vec3 bodyDetail(vec3 p, vec3 n){
        vec3 a = abs(n); // sample first, choose after: keeps mip levels clean at the seams
        vec2 us = vec2((p.x + 2.0) / 4.0, p.y / 2.0), uf = vec2((p.z + 1.0) / 2.0, p.y / 2.0);
        vec3 side = texture2D(tSide, us).rgb, tr = texture2D(tTextR, us).rgb, tl = texture2D(tTextL, us).rgb;
        vec3 top = texture2D(tTop, vec2((p.x + 2.0) / 4.0, (p.z + 1.0) / 2.0)).rgb;
        vec3 rear = texture2D(tRear, uf).rgb, front = texture2D(tFront, uf).rgb;
        if (a.z > 0.42 && a.z >= a.x * 0.8) return side + (n.z > 0.0 ? tr : tl);
        if (a.y > 0.62 && p.y > 0.95) return top;
        if (n.x < -0.3) return rear;
        if (n.x > 0.5) return front;
        return vec3(0.0);
      }`,
    color: `
          vec3 det = bodyDetail(vObj, on) * (1.0 - vInside);
          gTrim = max(max(det.r, det.b), vInside);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62, 0.64, 0.66), det.g * (1.0 - gGrime));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.0025), max(det.r, det.b) * 0.96);
          float roofed = smoothstep(1.185, 1.2, vObj.y) * (1.0 - smoothstep(-0.14, -0.10, vObj.x) * smoothstep(1.565, 1.55, vObj.y)) * (1.0 - smoothstep(0.062, 0.058, abs(vObj.x + 0.507)) * smoothstep(1.60, 1.59, vObj.y));
          diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(0.024, 0.026, 0.029), vec3(0.36, 0.365, 0.375), roofed), vInside);`,
    rough: 'roughnessFactor = mix(roughnessFactor, 0.95, gTrim);',
    metal: 'metalnessFactor *= 1.0 - gTrim;',
  });
}

function materials() {
  const std = (o) => new THREE.MeshStandardMaterial(o);
  return {
    body: bodyMaterial(),
    plastic: addGrime(std({ color: 0x0c0d0f, roughness: 0.62 }), 1.0),
    trim: std({ color: 0x08090a, roughness: 0.7 }),
    rubber: std({ color: 0x050506, roughness: 0.88 }),
    tire: addGrime(std({ color: 0x0b0b0c, roughness: 0.93 }), 0.0),
    rim: new THREE.MeshPhysicalMaterial({ color: 0x050506, metalness: 0.5, roughness: 0.28, clearcoat: 0.8, clearcoatRoughness: 0.1 }),
    alu: addGrime(std({ color: 0xb4b8bc, metalness: 0.9, roughness: 0.34 }), 0.7),
    chrome: std({ color: 0xe6e9ec, metalness: 1, roughness: 0.09 }),
    steel: std({ color: 0x24211f, metalness: 0.6, roughness: 0.7 }),
    interior: std({ color: 0x0d0e11, roughness: 0.9 }),
    glass: new THREE.MeshPhysicalMaterial({ color: 0x05080c, metalness: 0, roughness: 0.04, clearcoat: 1, clearcoatRoughness: 0.02, transparent: true, opacity: 0.66, envMapIntensity: 1.6, side: THREE.DoubleSide, depthWrite: false }),
    mirror: std({ color: 0xaab4be, metalness: 1, roughness: 0.06, side: THREE.DoubleSide }),
    lens: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.08, transparent: true, opacity: 0.16, clearcoat: 1, bumpMap: lensTexture(), bumpScale: 1.5, depthWrite: false }),
    bulb: std({ color: 0xffffff, emissive: 0xffd9a0, emissiveIntensity: 9 }),
    amber: std({ color: 0xff6a08, emissive: 0xff5a00, emissiveIntensity: 0.35, roughness: 0.2 }),
    clear: std({ color: 0xdfe3e6, emissive: 0xfff0d8, emissiveIntensity: 0.25, roughness: 0.18, metalness: 0.2 }),
  };
}

const bilerp = (q, u, v) => [0, 1].map((k) => lerp(lerp(q[0][k], q[1][k], u), lerp(q[3][k], q[2][k], u), v));

/** Outline of a window with rounded corners, as 2D points. */
function outline(q, r = 0.045, per = 5) {
  const out = [];
  q.forEach((p, i) => {
    const a = q[(i + 3) % 4], b = q[(i + 1) % 4];
    const da = Math.hypot(a[0] - p[0], a[1] - p[1]), db = Math.hypot(b[0] - p[0], b[1] - p[1]);
    const s = [p[0] + ((a[0] - p[0]) / da) * r, p[1] + ((a[1] - p[1]) / da) * r];
    const e = [p[0] + ((b[0] - p[0]) / db) * r, p[1] + ((b[1] - p[1]) / db) * r];
    for (let k = 0; k <= per; k++) {
      const t = k / per, m = 1 - t;
      out.push([0, 1].map((c) => m * m * s[c] + 2 * m * t * p[c] + t * t * e[c]));
    }
    for (let k = 1; k < 7; k++) out.push([0, 1].map((c) => lerp(e[c], b[c] + ((p[c] - b[c]) / db) * r, k / 7)));
  });
  return out;
}

// ---------- wheel

function buildWheel(M) {
  const kit = new Kit(), W = 0.24, rO = WHEEL_R - 0.013;
  const prof = [[0.176, -0.085], [0.2, -0.108], [0.25, -0.121], [0.31, -0.122], [0.345, -0.114], [0.364, -0.1], [rO, -0.082], [rO + 0.001, 0], [rO, 0.082], [0.364, 0.1], [0.345, 0.114], [0.31, 0.122], [0.25, 0.121], [0.2, 0.108], [0.176, 0.085]];
  const lathe = (p, n = 72) => new THREE.LatheGeometry(p.map(([r, y]) => new THREE.Vector2(r, y)), n).rotateX(PI / 2);
  kit.add(M.tire, lathe(prof));
  // all-terrain blocks, five staggered rows plus shoulder lugs
  const N = 46;
  for (let i = 0; i < N; i++) {
    const a0 = (i / N) * 2 * PI;
    for (const [row, z, w, len, off, skew] of [[0, 0, 0.034, 0.04, 0, 0.35], [1, 0.043, 0.036, 0.038, 0.5, -0.3], [-1, -0.043, 0.036, 0.038, 0.5, 0.3], [2, 0.088, 0.04, 0.034, 0.12, 0.1], [-2, -0.088, 0.04, 0.034, 0.12, -0.1]]) {
      const a = a0 + (off / N) * 2 * PI, edge = Math.abs(row) === 2, r = rO + (edge ? 0.0005 : 0.004);
      const g = new THREE.BoxGeometry(len, 0.018, w); g.rotateY(skew);
      if (edge) g.rotateX(Math.sign(row) * 0.2);
      g.translate(0, r, z); g.rotateZ(a);
      kit.add(M.tire, g);
      if (edge && i % 2 === 0) {
        const s = new THREE.BoxGeometry(0.03, 0.034, 0.012); s.rotateX(Math.sign(row) * -0.35); s.translate(0, 0.348, Math.sign(row) * 0.116); s.rotateZ(a);
        kit.add(M.tire, s);
      }
    }
  }
  for (const s of [-1, 1]) for (const r of [0.225, 0.3]) kit.add(M.tire, new THREE.TorusGeometry(r, 0.0035, 6, 72), 0, 0, s * 0.121);
  // rim: barrel, lip and six split spokes (outboard = +z)
  kit.add(M.rim, lathe([[0.186, 0.1], [0.19, 0.104], [0.182, 0.107], [0.172, 0.098], [0.166, 0.07], [0.158, 0.0], [0.166, -0.09], [0.186, -0.1]]));
  const face = new THREE.Shape(); face.absarc(0, 0, 0.17, 0, 2 * PI);
  const hole = (r0, r1, a, w0, w1) => {
    const p = new THREE.Path();
    const at = (r, t) => [Math.cos(t) * r, Math.sin(t) * r];
    const pts = [];
    for (let k = 0; k <= 5; k++) pts.push(at(r1, a - w1 + (2 * w1 * k) / 5));
    for (let k = 0; k <= 3; k++) pts.push(at(r0, a + w0 - (2 * w0 * k) / 3));
    pts.forEach((q, i) => (i ? p.lineTo(...q) : p.moveTo(...q)));
    p.closePath(); face.holes.push(p);
  };
  for (let k = 0; k < 6; k++) {
    const a = (k / 6) * 2 * PI;
    hole(0.082, 0.153, a + PI / 6, 0.2, 0.245);
    hole(0.092, 0.148, a, 0.035, 0.055);
  }
  kit.add(M.rim, new THREE.ExtrudeGeometry(face, { depth: 0.018, bevelEnabled: true, bevelSize: 0.005, bevelThickness: 0.007, bevelSegments: 2, curveSegments: 48 }), 0, 0, 0.045);
  kit.add(M.rim, cyl(0.052, 0.03, 32, 0.06).rotateX(PI / 2), 0, 0, 0.078);
  kit.add(M.trim, cyl(0.038, 0.012, 32).rotateX(PI / 2), 0, 0, 0.096);
  for (let k = 0; k < 5; k++) kit.add(M.steel, cyl(0.0085, 0.018, 6).rotateX(PI / 2), Math.cos((k / 5) * 2 * PI) * 0.069, Math.sin((k / 5) * 2 * PI) * 0.069, 0.076);
  kit.add(M.steel, cyl(0.135, 0.05, 36).rotateX(PI / 2), 0, 0, 0);
  return kit.build(new THREE.Group());
}

// ---------- assembly

/** Cabin parts are meshed in two more workers so nothing waits on one core. */
export async function loadCabin() {
  const run = (names) => new Promise((resolve, reject) => {
    const w = new Worker(new URL('./cabin-worker.js', import.meta.url), { type: 'module' });
    w.onmessage = (e) => { resolve(e.data); w.terminate(); };
    w.onerror = (e) => reject(new Error(`Salon qurulmadı: ${e.message}`));
    w.postMessage(names);
  });
  return Object.assign({}, ...await Promise.all([run(['dash', 'wheel', 'mirror']), run(['hand', 'trim', 'console', 'seat', 'bench'])]));
}

export function loadShell() {
  return new Promise((resolve, reject) => {
    const w = new Worker(new URL('./shell-worker.js', import.meta.url), { type: 'module' });
    w.onmessage = (e) => { resolve(e.data); w.terminate(); };
    w.onerror = (e) => reject(new Error(`Niva kuzovu qurulmadı: ${e.message}`));
  });
}

export function buildNiva(shell, shapes) {
  const M = materials(), kit = new Kit();
  const car = new THREE.Group(), body = new THREE.Group(), axles = new THREE.Group();
  car.add(body, axles);

  const sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.BufferAttribute(shell.position, 3));
  sg.setAttribute('normal', new THREE.BufferAttribute(shell.normal, 3));
  sg.setAttribute('inside', new THREE.BufferAttribute(shell.inside, 1));
  sg.setIndex(new THREE.BufferAttribute(shell.index, 1));
  const shellMesh = new THREE.Mesh(sg, M.body);
  shellMesh.castShadow = shellMesh.receiveShadow = true;
  body.add(shellMesh);

  // glass and rubber seals
  const sideAt = (x, y, off) => { const p = project(2, x, y, 0, 1, -1); p[2] += off; return p; };
  const frontAt = (z, y, off) => { const p = project(0, 0, y, z, 1.9, -1); p[0] += off * 0.7; p[1] += off * 0.7; return p; };
  const rearAt = (z, y, off) => { const p = project(0, 0, y, z, -2.1, 1); p[0] -= off * 0.85; p[1] += off * 0.5; return p; };
  const grow = (q, a) => {
    const c = [0, 1].map((k) => q.reduce((s, p) => s + p[k], 0) / 4);
    return q.map((p) => [p[0] + Math.sign(p[0] - c[0]) * a, p[1] + Math.sign(p[1] - c[1]) * a]);
  };
  for (const q of Object.values(SIDE_WINDOWS)) {
    if (q !== SIDE_WINDOWS.door) kit.pair(M.glass, gridGeometry(14, 10, (u, v) => sideAt(...bilerp(grow(q, 0.012), u, v), -0.013)), 0, 0, 0);
    kit.pair(M.rubber, tube(outline(q).map(([x, y]) => sideAt(x, y, 0.001)), 0.0145, 160, 8, true), 0, 0, 0);
  }
  // door glass winds down: the sheet always fills the opening up to its own top edge
  M.doorGlass = M.glass.clone();
  M.glassEdge = new THREE.MeshStandardMaterial({ color: 0x8fc4b8, roughness: 0.15, transparent: true, opacity: 0.8, side: THREE.DoubleSide });
  const doorGlass = [-1, 1].map((s) => {
    const q = grow(SIDE_WINDOWS.door, 0.012), at = (u, v, off) => { const p = sideAt(...bilerp(q, u, v), off); p[2] *= s; return p; };
    const make = (nu, nv, mat, order) => { const m = new THREE.Mesh(gridGeometry(nu, nv, (u, v) => at(u, v, -0.013)), mat); m.renderOrder = order; m.frustumCulled = false; body.add(m); return m; };
    const sheet = make(14, 10, M.doorGlass, 5), edge = make(14, 1, M.glassEdge, 6);
    const shape = (m, nu, nv, f) => { const p = m.geometry.attributes.position; let k = 0; for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) p.setXYZ(k++, ...f(i / nu, j / nv)); p.needsUpdate = true; m.geometry.computeVertexNormals(); };
    edge.visible = false;
    return (open) => {
      const top = 1 - open; sheet.visible = top > 0.02; edge.visible = open > 0.01 && top > 0.02;
      shape(sheet, 14, 10, (u, v) => at(u, v * top, -0.013)); shape(edge, 14, 1, (u, v) => at(u, top, -0.010 - v * 0.007));
    };
  });
  const pane = gridGeometry(24, 10, (u, v) => frontAt(...bilerp(grow(WINDSHIELD, 0.012), u, v), -0.013));
  kit.add(M.glass, pane);
  kit.add(M.rubber, tube(outline(WINDSHIELD).map(([z, y]) => frontAt(z, y, 0.002)), 0.0165, 180, 8, true));
  kit.add(M.glass, gridGeometry(24, 10, (u, v) => rearAt(...bilerp(grow(REAR_WINDOW, 0.012), 1 - u, v), -0.013)));
  kit.add(M.rubber, tube(outline(REAR_WINDOW).map(([z, y]) => rearAt(z, y, 0.002)), 0.0165, 180, 8, true));

  // window frames as seen from the seats, in cabin material so outside lamps do not tint them
  const cockpit = buildCockpit(body, M, pane, shapes, emblemTexture()), frames = new Kit({ ao: true }), inner = cockpit.materials.hard;
  for (const q of Object.values(SIDE_WINDOWS)) frames.pair(inner, tube(outline(q).map(([x, y]) => sideAt(x, y, -0.036)), 0.0135, 160, 8, true));
  frames.add(inner, tube(outline(WINDSHIELD).map(([z, y]) => frontAt(z, y, -0.036)), 0.0165, 180, 8, true));
  frames.add(inner, tube(outline(REAR_WINDOW).map(([z, y]) => rearAt(z, y, -0.036)), 0.0165, 180, 8, true));
  frames.build(cockpit.root, false);

  // drip rail along the roof
  const drip = [[0.52, 1.235], [0.36, 1.385], [0.2, 1.53], [0.09, 1.6], [-0.1, 1.622], [-0.6, 1.63], [-1.15, 1.612], [-1.33, 1.55], [-1.42, 1.44]];
  kit.pair(M.trim, tube(drip.map(([x, y]) => sideAt(x, y, 0.004)), 0.0085, 70, 6), 0, 0, 0);

  // wheel arch flares
  for (const ax of [AXLE, -AXLE]) {
    const prof = [[-0.012, -0.05], [-0.01, 0.045], [0.004, 0.058], [0.03, 0.052], [0.072, 0.026], [0.09, 0.004], [0.092, -0.03]];
    kit.pair(M.plastic, gridGeometry(48, prof.length - 1, (u, v) => {
      const t = lerp(0.05, PI - 0.05, u), k = Math.round(v * (prof.length - 1)), r = ARCH_R + prof[k][0];
      const x = ax + Math.cos(t) * r, y = ARCH_Y + Math.sin(t) * r;
      return [x, y, halfWidth(x, Math.max(0.46, y)) + prof[k][1]];
    }), 0, 0, 0);
    // inner arch liner
    kit.pair(M.trim, gridGeometry(32, 1, (u, v) => {
      const t = lerp(0, PI, u);
      return [ax + Math.cos(t) * 0.45, ARCH_Y + Math.sin(t) * 0.45, lerp(0.77, 0.38, v)];
    }), 0, 0, 0);
    kit.pair(M.rubber, box(0.012, 0.27, 0.25, 0.004), ax - 0.475, 0.41, 0.72, 0, 0, 0.05);
  }

  // bumpers: aluminium bar between black corners
  const bumper = (dir, x0, y) => {
    const end = new THREE.Shape();
    [[0, 0.57], [0.012, 0.6], [0, 0.72], [-0.07, 0.835], [-0.24, 0.86], [-0.24, 0.80], [-0.12, 0.76], [-0.11, 0.57]].forEach((p, i) => (i ? end.lineTo(p[0] * dir, p[1]) : end.moveTo(p[0] * dir, p[1])));
    const g = new THREE.ExtrudeGeometry(end, { depth: 0.125, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.008, bevelSegments: 3 });
    g.rotateX(PI / 2);
    kit.pair(M.plastic, g, x0, y + 0.0625, 0);
    kit.add(M.alu, box(0.1, 0.062, 1.2, 0.012, 3), x0 - dir * 0.046, y + 0.036, 0);
    kit.add(M.plastic, box(0.104, 0.074, 1.2, 0.01, 3), x0 - dir * 0.052, y - 0.03, 0);
    kit.pair(M.steel, box(0.16, 0.06, 0.06), x0 - dir * 0.14, y, 0.42);
  };
  bumper(1, 1.765, 0.615);
  bumper(-1, -1.915, 0.64);

  // front face: black panel, slats, emblem, lamps
  const FX = 1.6, HZ = 0.578, HY = 0.823, HR = 0.094;
  const panel = new THREE.Shape(), pw = 0.718, ph = 0.12, pr = 0.05;
  panel.moveTo(-pw + pr, -ph); panel.lineTo(pw - pr, -ph); panel.quadraticCurveTo(pw, -ph, pw, -ph + pr); panel.lineTo(pw, ph - pr); panel.quadraticCurveTo(pw, ph, pw - pr, ph);
  panel.lineTo(-pw + pr, ph); panel.quadraticCurveTo(-pw, ph, -pw, ph - pr); panel.lineTo(-pw, -ph + pr); panel.quadraticCurveTo(-pw, -ph, -pw + pr, -ph);
  for (const s of [-1, 1]) { const h = new THREE.Path(); h.absarc(s * HZ, HY - 0.826, HR + 0.012, 0, 2 * PI, true); panel.holes.push(h); }
  const gap = new THREE.Path(); [[-0.44, -0.098], [-0.44, 0.098], [0.44, 0.098], [0.44, -0.098]].forEach((p, i) => (i ? gap.lineTo(...p) : gap.moveTo(...p))); gap.closePath(); panel.holes.push(gap);
  kit.add(M.plastic, new THREE.ExtrudeGeometry(panel, { depth: 0.03, bevelEnabled: true, bevelSize: 0.008, bevelThickness: 0.01, bevelSegments: 3, curveSegments: 40 }), FX - 0.012, 0.826, 0, 0, PI / 2, 0);
  kit.add(M.trim, box(0.01, 0.21, 0.9, 0.002), FX + 0.004, 0.826, 0);
  for (let i = 0; i < 5; i++) kit.add(M.plastic, box(0.03, 0.017, 0.885, 0.005), FX + 0.017, 0.75 + i * 0.038, 0, 0, 0, -0.25);
  for (const z of [-0.22, 0, 0.22]) kit.add(M.trim, box(0.016, 0.19, 0.008, 0.002), FX + 0.012, 0.826, z);
  for (const s of [1, -1]) {
    const bowl = new THREE.LatheGeometry([[0.0, -0.05], [0.045, -0.04], [0.078, -0.012], [HR, 0.016]].map((p) => new THREE.Vector2(...p)), 40);
    kit.add(M.mirror, bowl, FX + 0.004, HY, s * HZ, 0, 0, -PI / 2);
    kit.add(M.chrome, new THREE.TorusGeometry(HR + 0.004, 0.0075, 12, 56), FX + 0.026, HY, s * HZ, 0, PI / 2, 0);
    kit.add(M.bulb, new THREE.SphereGeometry(0.024, 16, 12), FX - 0.002, HY, s * HZ);
    const lens = new THREE.SphereGeometry(0.2, 40, 12, 0, 2 * PI, 0, Math.asin((HR + 0.001) / 0.2)); lens.translate(0, -0.176, 0);
    kit.add(M.lens, lens, FX + 0.022, HY, s * HZ, 0, 0, -PI / 2);
  }
  // indicator pods: amber outside, clear inside
  kit.pair(M.plastic, box(0.05, 0.072, 0.222, 0.012), 1.568, 0.983, 0.603);
  const amber = [M.amber, M.amber.clone()]; // left, right
  for (const [i, s] of [[0, -1], [1, 1]]) {
    kit.add(amber[i], box(0.05, 0.058, 0.112, 0.012, 3), 1.577, 0.983, s * 0.655);
    kit.add(amber[i], box(0.115, 0.05, 0.022, 0.008), 1.455, 0.925, s * (halfWidth(1.455, 0.925) + 0.002));
  }
  kit.pair(M.clear, box(0.05, 0.058, 0.092, 0.012, 3), 1.577, 0.983, 0.551);

  // tail
  const lampMap = tailLightTexture(), tails = [tailLamp(lampMap), tailLamp(lampMap)];
  for (const s of [-1, 1]) {
    kit.add(M.plastic, box(0.05, 0.268, 0.185, 0.014), -1.772, 0.852, s * 0.652);
    const lamp = gridGeometry(6, 4, (u, v) => [-1.802 + 0.03 * Math.max(0, 0.35 - u) ** 2 * 6, lerp(0.728, 0.976, v), s * lerp(0.738, 0.566, u)]);
    if (s > 0) { const i = lamp.index.array; for (let k = 0; k < i.length; k += 3) [i[k + 1], i[k + 2]] = [i[k + 2], i[k + 1]]; lamp.computeVertexNormals(); }
    body.add(new THREE.Mesh(lamp, tails[s < 0 ? 0 : 1].mat));
  }
  kit.add(M.plastic, box(0.05, 0.056, 0.66, 0.014, 3), -1.787, 0.972, 0);
  kit.add(M.plastic, box(0.03, 0.026, 0.13, 0.008), -1.782, 0.755, 0);
  kit.pair(M.trim, box(0.1, 0.03, 0.055, 0.008), -1.345, 1.655, 0.37, 0, 0, 0.6);

  // number plates
  const plateMat = new THREE.MeshStandardMaterial({ map: plateTexture(), roughness: 0.45 });
  const plate = (x, y, ry, tilt) => {
    const holder = new THREE.Group(); holder.position.set(x, y, 0); holder.rotation.set(0, ry, 0);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(0.52, 0.113), plateMat); p.position.z = 0.0085; p.rotation.x = tilt;
    const b = new THREE.Mesh(box(0.535, 0.127, 0.012, 0.005), M.plastic); b.rotation.x = tilt; p.receiveShadow = true;
    holder.add(b, p); body.add(holder);
  };
  plate(1.782, 0.618, PI / 2, 0);
  plate(-1.782, 0.866, -PI / 2, 0);
  const emblem = new THREE.Mesh(new THREE.CircleGeometry(1, 48).scale(0.076, 0.035, 1), new THREE.MeshStandardMaterial({ map: emblemTexture(), metalness: 0.85, roughness: 0.2 }));
  emblem.position.set(FX + 0.0415, 0.826, 0); emblem.rotation.y = PI / 2; body.add(emblem);
  kit.add(M.chrome, new THREE.TorusGeometry(1, 0.075, 10, 56).scale(0.075, 0.0345, 0.05), FX + 0.04, 0.826, 0, 0, PI / 2, 0);

  // mirrors, handles, rails, wipers, aerial
  const housing = shapeGeometry(shapes.mirror); housing.deleteAttribute('ao');
  const housings = new THREE.Group(); { const k = new Kit(); k.pair(M.plastic, housing); k.build(housings); } body.add(housings);
  kit.pair(M.trim, box(0.175, 0.055, 0.012, 0.005), -0.395, 1.065, halfWidth(-0.395, 1.065) + 0.002);
  kit.pair(M.plastic, box(0.15, 0.026, 0.026, 0.01, 3), -0.395, 1.07, halfWidth(-0.395, 1.065) + 0.018);
  kit.pair(M.trim, tube([[0.1, 1.652, 0.53], [0.02, 1.71, 0.54], [-0.12, 1.735, 0.545], [-0.6, 1.742, 0.548], [-1.05, 1.735, 0.545], [-1.2, 1.708, 0.54], [-1.27, 1.65, 0.53]], 0.0165, 90, 10), 0, 0, 0);
  for (const x of [0.02, -1.18]) kit.pair(M.trim, box(0.16, 0.06, 0.05, 0.02, 3), x, 1.683, 0.535);
  const blade = (a, b, at, pivot) => {
    const p = [0, 0.33, 0.66, 1].map((t) => at(lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0.022));
    kit.add(M.trim, tube(p, 0.0075, 20, 6));
    const m = at(lerp(a[0], b[0], 0.5), lerp(a[1], b[1], 0.5), 0.036), s = at(...pivot, 0.018);
    kit.add(M.trim, tube([s, [(s[0] + m[0]) / 2 + (s[0] > 0 ? 0.008 : -0.008), (s[1] + m[1]) / 2 + 0.008, (s[2] + m[2]) / 2], m], 0.0065, 12, 6));
    kit.add(M.trim, new THREE.SphereGeometry(0.018, 12, 8), ...s);
  };

  blade([0.08, 1.2], [0.4, 1.455], rearAt, [0, 1.12]);
  kit.add(M.trim, cyl(0.0022, 0.24, 6), -0.05, 1.77, 0, 0, 0, 0.75);
  kit.add(M.trim, box(0.05, 0.02, 0.04, 0.008), 0.03, 1.677, 0);

  // exhaust and tow eye
  kit.add(M.steel, tube([[-1.0, 0.43, -0.3], [-1.35, 0.44, -0.38], [-1.62, 0.5, -0.5], [-1.9, 0.5, -0.56]], 0.025, 30, 10));
  kit.add(M.steel, cyl(0.075, 0.5, 20).rotateX(PI / 2), -1.6, 0.47, -0.1);
  kit.add(M.steel, new THREE.TorusGeometry(0.03, 0.009, 8, 20), 1.66, 0.53, 0.35, 0, 0, 0);
  kit.build(body);

  // axles and springs move with the wheels
  const ak = new Kit();
  for (const x of [AXLE, -AXLE]) {
    if (x < 0) {
      ak.add(M.steel, cyl(0.036, 1.3, 14).rotateX(PI / 2), x, WHEEL_R, 0);
      ak.add(M.steel, new THREE.SphereGeometry(0.115, 20, 14), x, WHEEL_R, 0.02);
    } else {
      for (const [y, dx] of [[0.31, 0.09], [0.31, -0.09], [0.5, 0]]) ak.pair(M.steel, box(0.045, 0.035, 0.4, 0.01), x + dx, y, 0.47, 0.12, 0, 0);
      ak.pair(M.steel, cyl(0.018, 0.5, 10).rotateX(PI / 2), x, WHEEL_R + 0.02, 0.4);
      ak.add(M.steel, box(0.5, 0.02, 0.56, 0.008), x + 0.12, 0.4, 0, 0, 0, 0.2);
    }
    const helix = Array.from({ length: 60 }, (_, i) => [Math.cos(i * 0.62) * 0.058, i * 0.0052, Math.sin(i * 0.62) * 0.058]);
    ak.pair(M.steel, tube(helix, 0.0085, 160, 6), x, WHEEL_R + 0.02, 0.46);
    ak.pair(M.steel, box(0.62, 0.03, 0.03), x - Math.sign(x) * 0.33, WHEEL_R + 0.03, 0.4, 0, 0, 0);
  }
  ak.build(axles);

  const wheelBase = buildWheel(M);
  const wheels = [[AXLE, -1], [AXLE, 1], [-AXLE, -1], [-AXLE, 1]].map(([x, side]) => {
    const steer = new THREE.Group(), spin = new THREE.Group();
    const w = wheelBase.clone();
    if (side < 0) w.rotation.y = PI;
    spin.add(w); steer.add(spin);
    steer.position.set(x, WHEEL_R, side * WHEEL_Z);
    car.add(steer);
    return { steer, spin, x, z: side * WHEEL_Z };
  });

  return {
    group: car, body, axles, wheels, housings, materials: M, cockpit,
    headlights: [[FX + 0.06, HY, -HZ], [FX + 0.06, HY, HZ]].map((p) => new THREE.Vector3(...p)),
    /** side 0 left, 1 right. open 0..1 */
    setWindow(side, open) { doorGlass[side](open); },
    /** Bulbs follow the lamp state; filaments warm up and cool down. */
    setLamps(L, car, dt) {
      const k = Math.min(1, dt * 26), to = (o, key, v) => { o[key] += (v - o[key]) * k; };
      tails.forEach((t, i) => { to(t.v, 'x', L.beam ? 1 : 0.12); to(t.v, 'y', car.braking ? 1 : 0); to(t.v, 'z', (i ? L.right : L.left) ? 1 : 0); to(t.v, 'w', car.gear === -1 ? 1 : 0); });
      amber.forEach((m, i) => to(m, 'emissiveIntensity', (i ? L.right : L.left) ? 9 : 0.12));
      to(M.bulb, 'emissiveIntensity', L.high ? 26 : L.beam ? 9 : 0.02); to(M.clear, 'emissiveIntensity', L.beam ? 0.9 : 0.05);
      return tails;
    },
  };
}
