// The Bronto cabin: moulded parts from the worker plus instruments, switches, radio, levers, seats and trim.
import * as THREE from 'three';
import { cabinMaterial } from './cabin-material.js';
import { DRIVER_Z, LEVER, STACK_Z, stackX, WHEEL } from './cabin-shapes.js';
import { clamp, lerp } from './noise.js';
import { box, canvas, cyl, Kit, lathe, tube, withAO } from './parts.js';

const PI = Math.PI, FONT = '"Barlow Condensed", sans-serif';

export function shapeGeometry(p) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(p.position, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(p.normal, 3));
  g.setAttribute('ao', new THREE.BufferAttribute(p.ao, 1));
  if (p.extra) g.setAttribute('extra', new THREE.BufferAttribute(p.extra, p.width));
  g.setIndex(new THREE.BufferAttribute(p.index, 1));
  return g;
}

/** Geometry mirrored to the other side of the car, winding kept. */
function mirrored(g) {
  const m = g.clone(); m.scale(1, 1, -1);
  const i = m.index.array;
  for (let k = 0; k < i.length; k += 3) [i[k + 1], i[k + 2]] = [i[k + 2], i[k + 1]];
  return m;
}

export function cabinMaterials() {
  const leather = ['r', 11, 0.2], plastic = ['r', 17, 0.09];
  // shut lines that are finer than the mesh
  const LINES = `float cl_box(vec2 p, vec2 h, float r){ vec2 q = abs(p) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
    float cl_cut(float d){ return smoothstep(0.0021, 0.0009, abs(d)); }`;
  const cutBy = (e) => `{ float c = ${e}; diffuseColor.rgb *= 1.0 - 0.88 * c; cRough = mix(cRough, 0.95, c); cBump -= 0.0009 * c; }`;
  return {
    dash: cabinMaterial({ color: 0x2b2e32, roughness: 0.6, grain: plastic, key: 'dash', pars: LINES, glsl: cutBy(`step(vRest.x, 0.36) * step(vRestN.x, -0.3) * max(max(cl_cut(cl_box(vRest.zy - vec2(0.415, 1.0), vec2(0.198, 0.082), 0.02)), cl_cut(cl_box(vRest.zy - vec2(-0.52, 0.965), vec2(0.1, 0.05), 0.014))), step(abs(vRest.z - 0.03), 0.142) * max(cl_cut(vRest.y - 0.931), cl_cut(vRest.y - 0.844)))`) }),
    trim: cabinMaterial({ color: 0x282b2f, roughness: 0.62, grain: plastic, key: 'trim', pars: LINES, glsl: cutBy(`max(cl_cut(cl_box(vRest.xy - vec2(-0.93, 0.96), vec2(0.34, 0.1), 0.03)), cl_cut(cl_box(vRest.xy - vec2(-0.185, 1.013), vec2(0.27, 0.052), 0.02)))`) }),
    hard: cabinMaterial({ color: 0x1d2023, roughness: 0.5, grain: ['g', 7, 0.03] }),
    satin: cabinMaterial({ color: 0x4b4f55, roughness: 0.4, metalness: 0.25, grain: ['g', 6, 0.012] }),
    black: cabinMaterial({ color: 0x090a0b, roughness: 0.75, grain: ['g', 6, 0.02] }),
    piano: cabinMaterial({ color: 0x050607, roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.03, grain: ['g', 4, 0] }),
    chrome: cabinMaterial({ color: 0xd5d9dd, roughness: 0.16, metalness: 1, grain: ['g', 6, 0.002] }),
    rubber: cabinMaterial({ color: 0x15171a, roughness: 0.82, grain: ['g', 7, 0.03] }),
    carpet: cabinMaterial({ color: 0x1c1e22, roughness: 1, grain: ['g', 3.4, 0.9] }),
    liner: cabinMaterial({ color: 0xa6a9ad, roughness: 0.96, grain: ['g', 8, 0.12] }),
    marker: cabinMaterial({ color: 0xf2f4f5, emissive: 0xffffff, emissiveIntensity: 0.25, roughness: 0.5, grain: ['g', 4, 0] }),
    red: cabinMaterial({ color: 0xb3140f, emissive: 0xff2a14, emissiveIntensity: 0.12, roughness: 0.4, grain: ['g', 4, 0] }),
    needle: new THREE.MeshBasicMaterial({ color: new THREE.Color(1.9, 0.42, 0.12) }),
    // rim: leather with a stitched inner seam, hub: satin moulding
    wheel: cabinMaterial({
      color: 0x131517, roughness: 0.56, grain: ['r', 19, 0.07], key: 'wheel',
      glsl: `{
        float r = length(vRest.yz), a = atan(vRest.z, vRest.y), rim = smoothstep(0.1585, 0.1625, r);
        diffuseColor.rgb = mix(vec3(0.036, 0.039, 0.043), vec3(0.0165, 0.0170, 0.0180), rim);
        cRough = mix(0.46, 0.52, rim);
        float seam = smoothstep(0.0013, 0.0007, abs(r - 0.1632)); // hand-stitched seam on the inside of the rim
        float st = smoothstep(0.35, 0.5, abs(fract(a * 34.0) - 0.5) * 2.0) * seam * step(vRest.x, 0.004);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.10, 0.045), st * 0.85);
        cBump += st * 0.0005;
        float cap = smoothstep(0.0016, 0.0006, abs(r - 0.0475)) * step(vRestN.x, -0.4); // airbag cap
        diffuseColor.rgb *= 1.0 - 0.8 * cap; cBump -= 0.0007 * cap;
        float cut = smoothstep(0.0022, 0.0, abs(abs(a) - 0.62)) + smoothstep(0.0022, 0.0, abs(abs(a) - 2.42));
        diffuseColor.rgb *= 1.0 - 0.7 * cut * rim; cBump -= 0.0006 * cut * rim;
      }`,
    }),
    // black leather, brown side panels and the herringbone centre of the Bronto trim
    seat: cabinMaterial({
      color: 0x1f2124, roughness: 0.52, grain: leather, key: 'seat', attributes: 'attribute vec3 extra; varying vec3 vZone;', varyings: 'vZone = extra;', pars: 'varying vec3 vZone; uniform float uSeat;',
      glsl: `{
        float a = abs(vZone.y), l = vZone.x, back = step(0.5, vZone.z), w = SEAT_W - 0.1;
        float front = step(0.0, mix(1.0, vRestN.x, back)) * step(0.0, mix(vRestN.y, 1.0, back));
        float len = back > 0.5 ? step(l, 0.43) : step(l, 0.11);
        float centre = smoothstep(w, w - 0.002, a) * len * front;
        float strip = smoothstep(w - 0.001, w + 0.001, a) * smoothstep(w + 0.047, w + 0.044, a) * front * (back > 0.5 ? step(l, 0.56) : 1.0);
        // herringbone: columns of slanted threads
        float col = floor(vZone.y / 0.021), flip = mod(col, 2.0) * 2.0 - 1.0, f = fract(vZone.y / 0.021);
        float thread = fract((l + flip * (f - 0.5) * 0.021) / 0.0084), t = smoothstep(0.12, 0.32, thread) * smoothstep(0.88, 0.68, thread);
        vec3 brown = vec3(0.175, 0.075, 0.036), cloth = mix(vec3(0.020, 0.018, 0.018), brown * 1.15, t);
        diffuseColor.rgb = mix(diffuseColor.rgb, brown, strip);
        diffuseColor.rgb = mix(diffuseColor.rgb, cloth, centre);
        cRough = mix(mix(cRough, 0.55, strip), 0.95, centre);
        cBump += t * 0.0003 * centre;
        float seamLine = max(smoothstep(0.0017, 0.0006, abs(a - w)), smoothstep(0.0017, 0.0006, abs(l - mix(0.11, 0.43, back))) * step(a, w)) * front;
        diffuseColor.rgb *= 1.0 - 0.75 * seamLine; cBump -= 0.0006 * seamLine;
        // twin stitching beside each seam
        float s1 = abs(abs(a - w) - 0.0062), run = step(0.42, fract(l * 170.0));
        float stitch = smoothstep(0.0011, 0.0005, s1) * run * front * step(0.0, len + strip);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.34, 0.20, 0.11), stitch * 0.9); cBump += stitch * 0.0004;
        float fold = sc_fold(vec2(l, vZone.y)); cBump += fold * 0.0003 * (1.0 - centre);
      }`.replace('SEAT_W', '0.248'),
    }),
  };
}

// ---------- drawn faces

const ring = (g, x, y, r, a0, a1, w, color) => { g.strokeStyle = color; g.lineWidth = w; g.beginPath(); g.arc(x, y, r, a0, a1); g.stroke(); };
const GAUGE = { z: 0.0905, r: 0.0555, from: -2.28, to: 2.28 }; // needle sweep in radians, 0 is straight up
const FACE = { w: 0.33, h: 0.13, k: 4400 };

function clusterFace() {
  return canvas(Math.round(FACE.w * FACE.k), Math.round(FACE.h * FACE.k), (g, w, h) => {
    g.fillStyle = '#060708'; g.fillRect(0, 0, w, h);
    const dial = (cx, max, step, minor, red, unit) => {
      const cy = h * 0.5, R = GAUGE.r * FACE.k;
      const shade = g.createRadialGradient(cx, cy, R * 0.1, cx, cy, R);
      shade.addColorStop(0, '#15181b'); shade.addColorStop(1, '#090a0c');
      g.fillStyle = shade; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
      const at = (v) => GAUGE.from + (GAUGE.to - GAUGE.from) * (v / max) - PI / 2;
      ring(g, cx, cy, R * 0.93, at(0), at(max), 7, '#f0a51d');
      ring(g, cx, cy, R * 0.93, at(red), at(max), 13, '#e5281b');
      for (let v = 0; v <= max + 1e-6; v += step / minor) {
        const major = Math.abs(v / step - Math.round(v / step)) < 1e-6, a = at(v), hot = v >= red - 1e-6;
        g.strokeStyle = hot ? '#ff5a45' : major ? '#ffffff' : '#cfd3d6'; g.lineWidth = major ? 7 : 3;
        g.beginPath(); g.moveTo(cx + Math.cos(a) * R * (major ? 0.79 : 0.855), cy + Math.sin(a) * R * (major ? 0.79 : 0.855)); g.lineTo(cx + Math.cos(a) * R * 0.915, cy + Math.sin(a) * R * 0.915); g.stroke();
        if (major) {
          g.fillStyle = hot ? '#ff7a68' : '#f6f7f8'; g.font = `600 ${max > 20 ? 40 : 52}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
          g.fillText(String(Math.round(v)), cx + Math.cos(a) * R * 0.62, cy + Math.sin(a) * R * 0.62);
        }
      }
      g.fillStyle = '#aeb4b9'; g.font = `600 30px ${FONT}`; g.fillText(unit, cx, cy + R * 0.72);
    };
    dial(w / 2 - GAUGE.z * FACE.k, 8, 1, 4, 6, 'x1000 rpm');
    dial(w / 2 + GAUGE.z * FACE.k, 180, 20, 4, 180, 'km/h');
  }, { srgb: true });
}

/** A canvas that is only redrawn and uploaded when its content changes. */
class Screen {
  constructor(w, h, draw) {
    this.c = document.createElement('canvas'); this.c.width = w; this.c.height = h;
    this.g = this.c.getContext('2d'); this.draw = draw; this.key = null;
    this.map = new THREE.CanvasTexture(this.c); this.map.colorSpace = THREE.SRGBColorSpace; this.map.anisotropy = 8;
  }
  show(key, data) {
    if (key === this.key) return;
    this.key = key; this.g.clearRect(0, 0, this.c.width, this.c.height); this.draw(this.g, this.c.width, this.c.height, data); this.map.needsUpdate = true;
  }
}

const icon = {
  arrow(g, x, y, s, dir) { g.beginPath(); g.moveTo(x + dir * s, y); g.lineTo(x, y - s * 0.86); g.lineTo(x, y - s * 0.36); g.lineTo(x - dir * s, y - s * 0.36); g.lineTo(x - dir * s, y + s * 0.36); g.lineTo(x, y + s * 0.36); g.lineTo(x, y + s * 0.86); g.closePath(); g.fill(); },
  beam(g, x, y, s, high) {
    g.lineWidth = s * 0.17; g.beginPath(); g.moveTo(x + s * 0.08, y - s * 0.72); g.bezierCurveTo(x + s * 1.1, y - s * 0.72, x + s * 1.1, y + s * 0.72, x + s * 0.08, y + s * 0.72); g.closePath(); g.stroke();
    for (let i = 0; i < 4; i++) { const yy = y - s * 0.6 + i * s * 0.4; g.beginPath(); g.moveTo(x - s * 0.18, yy); g.lineTo(x - s * 1.02, yy + (high ? 0 : s * 0.3)); g.stroke(); }
  },
  brake(g, x, y, s) { g.lineWidth = s * 0.17; g.beginPath(); g.arc(x, y, s * 0.62, 0, 7); g.stroke(); g.beginPath(); g.arc(x, y, s, -0.62, 0.62); g.stroke(); g.beginPath(); g.arc(x, y, s, PI - 0.62, PI + 0.62); g.stroke(); g.font = `800 ${s}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('!', x, y + s * 0.04); },
  hazard(g, x, y, s) { g.lineJoin = 'round'; for (const [k, w] of [[1, 0.17], [0.48, 0.15]]) { g.lineWidth = s * w; g.beginPath(); g.moveTo(x, y - s * k); g.lineTo(x + s * k * 0.98, y + s * k * 0.68); g.lineTo(x - s * k * 0.98, y + s * k * 0.68); g.closePath(); g.stroke(); } },
};

const lcd = () => new Screen(420, 900, (g, w, h, d) => {
  g.textAlign = 'center'; g.textBaseline = 'middle';
  const lamp = (on, color) => { const c = on ? color : 'rgba(255,255,255,.055)'; g.fillStyle = c; g.strokeStyle = c; };
  lamp(d.left, '#38ff6a'); icon.arrow(g, 78, 92, 52, -1);
  lamp(d.right, '#38ff6a'); icon.arrow(g, w - 78, 92, 52, 1);
  // liquid crystal block
  g.fillStyle = '#0d1a1f'; g.beginPath(); g.roundRect(26, 196, w - 52, 452, 22); g.fill();
  g.fillStyle = '#e9f6ff'; g.font = `800 250px ${FONT}`; g.fillText(d.gear, w / 2, 350);
  g.fillStyle = '#9fc0cf'; g.font = `600 58px ${FONT}`; g.fillText(`${d.clock}   ${d.temp}°`, w / 2, 520);
  g.fillText(`${d.km} km`, w / 2, 596);
  lamp(d.low, '#38ff6a'); icon.beam(g, 82, 744, 40, false);
  lamp(d.high, '#4d9bff'); icon.beam(g, w / 2, 744, 40, true);
  lamp(d.brake, '#ff3b2c'); icon.brake(g, w - 82, 744, 40);
  lamp(d.slip, '#ffb020'); g.font = `800 64px ${FONT}`; g.fillText('4×4', w / 2, 850);
});

const radioScreen = () => new Screen(1024, 300, (g, w, h, d) => {
  const back = g.createLinearGradient(0, 0, w, h); back.addColorStop(0, '#04121c'); back.addColorStop(1, '#0a0f1f');
  g.fillStyle = back; g.fillRect(0, 0, w, h);
  g.textBaseline = 'middle'; g.textAlign = 'left';
  g.fillStyle = '#7ecbff'; g.font = `600 44px ${FONT}`; g.fillText('FM1   ST', 34, 46);
  g.textAlign = 'right'; g.fillStyle = '#dff1ff'; g.fillText(d.clock, w - 34, 46);
  g.textAlign = 'left'; g.fillStyle = '#ffffff'; g.font = `800 136px ${FONT}`; g.fillText('104.5', 28, 144);
  g.fillStyle = '#ff8a4a'; g.font = `600 50px ${FONT}`; g.fillText('QAR FM', 318, 170);
  for (let i = 0; i < 15; i++) for (let k = 0; k < 9; k++) {
    g.fillStyle = k < d.bars[i] ? (k > 6 ? '#ff4d4d' : k > 4 ? '#ffb347' : '#41c7ff') : 'rgba(120,170,210,.10)';
    g.fillRect(520 + i * 32, 206 - k * 15, 25, 10);
  }
  for (let i = 0; i < 6; i++) { g.fillStyle = i === 2 ? '#ff8a4a' : 'rgba(140,190,230,.18)'; g.beginPath(); g.roundRect(30 + i * 162, 236, 148, 48, 9); g.fill(); g.fillStyle = i === 2 ? '#101010' : '#cfe6f8'; g.font = `600 36px ${FONT}`; g.textAlign = 'center'; g.fillText(['88.2', '94.0', '104.5', '105.7', '106.3', '107.7'][i], 104 + i * 162, 261); }
});

function knobFace(kind) {
  return canvas(384, 384, (g, w) => {
    const c = w / 2; g.fillStyle = '#0c0d0f'; g.fillRect(0, 0, w, w); g.translate(c, c);
    g.strokeStyle = g.fillStyle = '#eef2f4'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `600 46px ${FONT}`;
    const at = (a, r) => [Math.sin(a) * r, -Math.cos(a) * r];
    if (kind === 0) {
      for (let i = 0; i < 6; i++) for (const [r, cold, hot] of [[158, '#8fd0ee', '#e98a4a'], [136, '#8fd0ee', '#e98a4a']]) if (r === 158 ? i < 5 : i > 0) {
        g.strokeStyle = i < 3 ? cold : hot; g.lineWidth = 13; g.beginPath(); g.arc(0, 0, r, -PI / 2 + (i - 3) * 0.62 + 0.05, -PI / 2 + (i - 2) * 0.62 - 0.05); g.stroke();
      }
    } else if (kind === 1) {
      ['0', '1', '2', '3', '4'].forEach((t, i) => g.fillText(t, ...at((i - 2) * 0.68, 144)));
      const [x, y] = at(-2.05, 144); for (let k = 0; k < 4; k++) { g.save(); g.translate(x, y); g.rotate(k * PI / 2); g.beginPath(); g.ellipse(0, -13, 8, 13, 0.4, 0, 7); g.fill(); g.restore(); }
    } else {
      for (let i = 0; i < 5; i++) { // simple figures with air arrows
        const [x, y] = at((i - 2.4) * 0.66, 144); g.lineWidth = 6; g.beginPath(); g.arc(x - 6, y - 14, 8, 0, 7); g.fill(); g.beginPath(); g.moveTo(x - 8, y - 2); g.lineTo(x - 8, y + 14); g.lineTo(x + 12, y + 16); g.stroke();
        g.lineWidth = 5; g.beginPath(); const up = i % 2 ? -1 : 1; g.moveTo(x + 24, y - 16 * up); g.lineTo(x + 8, y - 6 * up); g.stroke();
      }
    }
  }, { srgb: true });
}

const switchFace = () => canvas(1600, 220, (g, w, h) => {
  g.clearRect(0, 0, w, h); g.strokeStyle = g.fillStyle = '#e8edf0'; g.lineWidth = 7; g.lineCap = g.lineJoin = 'round';
  const cx = (i) => [112, 332, 552, 0, 1048, 1268, 1488][i];
  const glass = (x) => { g.beginPath(); g.roundRect(x - 44, 92, 88, 60, 10); g.stroke(); };
  glass(cx(0)); g.beginPath(); g.moveTo(cx(0) - 6, 176); g.lineTo(cx(0) - 26, 118); g.stroke();
  glass(cx(1)); g.setLineDash([10, 12]); g.beginPath(); g.moveTo(cx(1), 78); g.lineTo(cx(1), 170); g.stroke(); g.setLineDash([]);
  glass(cx(2)); for (const k of [-20, 0, 20]) { g.beginPath(); g.moveTo(cx(2) + k, 176); g.quadraticCurveTo(cx(2) + k + 14, 150, cx(2) + k, 132); g.quadraticCurveTo(cx(2) + k - 12, 118, cx(2) + k, 104); g.stroke(); }
  for (let k = 0; k < 6; k++) { g.save(); g.translate(cx(4), 128); g.rotate(k * PI / 3); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -40); g.moveTo(-10, -34); g.lineTo(0, -22); g.lineTo(10, -34); g.stroke(); g.restore(); }
  g.beginPath(); g.moveTo(cx(5) - 58, 150); g.quadraticCurveTo(cx(5) - 50, 122, cx(5) - 30, 120); g.quadraticCurveTo(cx(5) - 10, 92, cx(5) + 22, 96); g.lineTo(cx(5) + 40, 120); g.lineTo(cx(5) + 58, 128); g.lineTo(cx(5) + 58, 150); g.closePath(); g.stroke();
  g.font = `800 52px ${FONT}`; g.textAlign = 'center'; g.fillText('4×4', cx(6), 146);
  g.fillStyle = 'rgba(255,255,255,.55)'; for (const i of [0, 2, 4, 5]) g.fillRect(cx(i) - 30, 40, 60, 10);
}, { srgb: true });

const shiftPattern = () => canvas(256, 256, (g, w) => {
  g.fillStyle = '#101214'; g.fillRect(0, 0, w, w); g.strokeStyle = g.fillStyle = '#eef1f3'; g.lineWidth = 9; g.lineCap = 'round';
  for (const x of [70, 128, 186]) { g.beginPath(); g.moveTo(x, 92); g.lineTo(x, 164); g.stroke(); }
  g.beginPath(); g.moveTo(70, 128); g.lineTo(186, 128); g.stroke();
  g.font = `800 48px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
  ['1', '3', '5'].forEach((t, i) => g.fillText(t, 70 + i * 58, 60)); ['2', '4', 'R'].forEach((t, i) => g.fillText(t, 70 + i * 58, 200));
}, { srgb: true });

// ---------- assembly

/** Lever tilt for each gear: [towards passenger, forward]. */
const GATE = { '-1': [0.2, -0.17], 0: [0, 0], 1: [-0.2, 0.17], 2: [-0.2, -0.17], 3: [0, 0.17], 4: [0, -0.17], 5: [0.2, 0.17] };

export function buildCabin(body, shapes, emblem) {
  const M = cabinMaterials(), root = new THREE.Group(), kit = new Kit({ ao: true });
  body.add(root);
  const mesh = (geo, mat, parent = root) => { const m = new THREE.Mesh(withAO(geo), mat); parent.add(m); return m; };
  // a flat drawn face looking at the driver (-x)
  const face = (map, w, h, x, y, z, { lit = 0.8, tilt = 0, parent = root, clear = false, rough = 0.5 } = {}) => {
    const mat = cabinMaterial({ color: 0xffffff, map, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: lit, roughness: rough, transparent: clear, depthWrite: !clear, grain: ['g', 4, 0], key: `face${clear}` });
    const m = mesh(new THREE.PlaneGeometry(w, h).rotateY(-PI / 2), mat, parent);
    m.position.set(x, y, z); m.rotation.z = tilt; if (clear) m.renderOrder = 6;
    return m;
  };

  // soft folds shared by the leather
  M.seat.onBeforeCompile = ((old) => (s, r) => { old(s, r); s.fragmentShader = s.fragmentShader.replace('varying vec3 vZone; uniform float uSeat;', 'varying vec3 vZone; float sc_fold(vec2 p){ return 0.5 * sin(p.x * 46.0 + sin(p.y * 31.0) * 1.6) * sin(p.y * 38.0 + sin(p.x * 23.0) * 1.9); }'); })(M.seat.onBeforeCompile);

  mesh(shapeGeometry(shapes.dash), M.dash);
  mesh(shapeGeometry(shapes.console), M.hard);
  const trim = shapeGeometry(shapes.trim), seat = shapeGeometry(shapes.seat);
  for (const g of [trim, mirrored(trim)]) mesh(g, M.trim);
  for (const z of [DRIVER_Z, -DRIVER_Z]) { const s = mesh(seat, M.seat); s.position.set(-0.32, 0.645, z); for (const p of [-0.052, 0.052]) kit.add(M.chrome, cyl(0.0065, 0.16, 12), -0.32 - 0.385, 0.645 + 0.725, z + p, 0, 0, 0.24); }
  const bench = mesh(shapeGeometry(shapes.bench), M.seat); bench.position.set(-1.13, 0.545, 0);

  // floor, mats, pedals
  kit.add(M.carpet, box(2.0, 0.02, 1.42, 0.004), -0.42, 0.627, 0);
  for (const z of [DRIVER_Z, -DRIVER_Z]) { kit.add(M.rubber, box(0.5, 0.014, 0.4, 0.006), 0.2, 0.643, z); for (let i = 0; i < 11; i++) kit.add(M.rubber, box(0.4, 0.008, 0.008, 0.003), 0.2, 0.653, z - 0.15 + i * 0.03); }
  kit.add(M.carpet, box(0.02, 0.32, 1.42, 0.004), 0.5, 0.74, 0, 0, 0, -0.35);
  for (const [z, w, y] of [[-0.44, 0.07, 0.76], [-0.335, 0.075, 0.76], [-0.235, 0.05, 0.73]]) { kit.add(M.rubber, box(0.012, w === 0.05 ? 0.13 : 0.058, w, 0.004), 0.35, y, z, 0, 0, -0.5); for (let i = 0; i < 4; i++) kit.add(M.black, box(0.006, 0.004, w * 0.86, 0.001), 0.343, y - 0.018 + i * 0.012, z, 0, 0, -0.5); kit.add(M.satin, box(0.012, 0.16, 0.014), 0.385, y + 0.07, z, 0, 0, -0.5); }

  // ---- instrument cluster
  const cluster = new THREE.Group(); cluster.position.set(0.308, 1.124, DRIVER_Z); root.add(cluster);
  face(clusterFace(), FACE.w, FACE.h, 0, 0, 0, { lit: 0.72, parent: cluster, rough: 0.7 });
  const needles = [-1, 1].map((s) => {
    const ck = new Kit({ ao: true }), g = new THREE.Group(), n = new THREE.Group();
    ck.add(M.satin, new THREE.TorusGeometry(GAUGE.r + 0.002, 0.0026, 10, 72).rotateY(PI / 2), -0.002, 0, 0);
    ck.add(M.black, cyl(0.0098, 0.008, 28, 0.0112).rotateZ(PI / 2), -0.0085, 0, 0);
    ck.build(g, false); g.position.z = s * GAUGE.z; cluster.add(g);
    const shape = new THREE.Shape([[-0.0014, -0.012], [0.0014, -0.012], [0.0004, 0.0475], [-0.0004, 0.0475]].map((p) => new THREE.Vector2(...p)));
    n.add(new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.0012, bevelEnabled: false }).rotateY(-PI / 2), M.needle)); n.position.x = -0.0055; g.add(n);
    return n;
  });
  const info = lcd(), infoMat = new THREE.MeshBasicMaterial({ map: info.map, transparent: true, depthWrite: false });
  const infoFace = new THREE.Mesh(new THREE.PlaneGeometry(0.0565, 0.121).rotateY(-PI / 2), infoMat); infoFace.position.set(-0.0015, 0, 0); infoFace.renderOrder = 6; cluster.add(infoFace);
  const cover = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.14).rotateY(-PI / 2), new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0.05, transparent: true, opacity: 0.06, depthWrite: false, envMapIntensity: 0.6 }));
  cover.position.set(-0.05, 0, 0); cover.rotation.z = -0.24; cover.renderOrder = 7; cluster.add(cover);

  // ---- vents
  const bezel = (mat, x, y, z, w, h, r, t, depth = 0.006, lean = 0) => {
    const path = (P, a, b, q) => { P.moveTo(-a + q, -b); P.lineTo(a - q, -b); P.quadraticCurveTo(a, -b, a, -b + q); P.lineTo(a, b - q); P.quadraticCurveTo(a, b, a - q, b); P.lineTo(-a + q, b); P.quadraticCurveTo(-a, b, -a, b - q); P.lineTo(-a, -b + q); P.quadraticCurveTo(-a, -b, -a + q, -b); return P; };
    const s = path(new THREE.Shape(), w / 2 + t, h / 2 + t, r + t); s.holes.push(path(new THREE.Path(), w / 2, h / 2, r));
    kit.add(mat, new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: 0.0014, bevelThickness: 0.0018, bevelSegments: 3, curveSegments: 10 }).rotateY(-PI / 2), x, y, z, 0, 0, lean);
  };
  const lean = 0.09;
  const vent = (x, y, z, w, h, n) => {
    kit.add(M.black, box(0.004, h, w, 0.001), x + 0.03, y, z);
    for (let i = 0; i < n; i++) kit.add(M.hard, box(0.017, 0.0024, w - 0.004, 0.001), x + 0.006, y - h / 2 + ((i + 0.5) * h) / n, z, 0, 0, 0.42);
    for (let i = 1; i < 6; i++) kit.add(M.black, box(0.012, h - 0.004, 0.0016, 0.0006), x + 0.02, y, z - w / 2 + (i * w) / 6);
    kit.add(M.satin, box(0.012, 0.0062, 0.026, 0.002), x - 0.001, y + 0.002, z);
  };
  for (const s of [-1, 1]) { const vx = stackX(1.142); vent(vx + 0.008, 1.142, STACK_Z + s * 0.0595, 0.1, 0.06, 5); bezel(M.hard, vx + 0.009, 1.142, STACK_Z + s * 0.0595, 0.1, 0.06, 0.006, 0.0045, 0.006, lean); vent(0.254, 1.13, s * 0.658, 0.094, 0.06, 5); bezel(M.satin, 0.254, 1.13, s * 0.658, 0.094, 0.06, 0.01, 0.006, 0.007); }
  bezel(M.satin, stackX(1.142) + 0.0045, 1.142, STACK_Z, 0.236, 0.076, 0.014, 0.0035, 0.004, lean);
  bezel(M.hard, stackX(1.066) + 0.003, 1.066, STACK_Z, 0.25, 0.0345, 0.005, 0.003, 0.004, lean);

  // ---- switch row with the hazard button
  const sx = stackX(1.066);
  for (const [z, w] of [[-0.105, 0.036], [-0.0675, 0.036], [-0.03, 0.036], [0.054, 0.036], [0.091, 0.036]].map(([z, w]) => [z - 0.002, w]).concat([[0.1195, 0.018]])) kit.add(M.hard, box(0.016, 0.031, w - 0.002, 0.003, 3), sx + 0.006, 1.066, STACK_Z + z);
  face(switchFace(), 0.25, 0.0344, sx - 0.0026, 1.066, STACK_Z, { clear: true, lit: 0.6 });
  const hazardMap = canvas(256, 160, (g, w, h) => { g.fillStyle = '#17090a'; g.fillRect(0, 0, w, h); g.strokeStyle = '#ff5147'; icon.hazard(g, w / 2, h / 2 + 8, 56); }, { srgb: true });
  const hazardKey = mesh(box(0.017, 0.033, 0.048, 0.004, 3), M.hard); hazardKey.position.set(sx + 0.005, 1.066, STACK_Z + 0.012);
  const hazardFace = face(hazardMap, 0.043, 0.027, -0.0091, 0, 0, { parent: hazardKey, lit: 0.6 });

  // ---- heater knobs
  const kx = stackX(0.988);
  [-1, 0, 1].forEach((k, i) => {
    const z = STACK_Z + k * 0.088, dial = mesh(new THREE.CircleGeometry(0.0395, 48).rotateY(-PI / 2), cabinMaterial({ color: 0xffffff, map: knobFace(i), emissive: 0xffffff, emissiveMap: null, roughness: 0.6, emissiveIntensity: 0, grain: ['g', 4, 0], key: 'knob' }));
    dial.material.emissiveMap = dial.material.map; dial.material.emissiveIntensity = 1.0; dial.position.set(kx + 0.0035, 0.988, z); dial.rotation.z = lean;
    kit.add(M.hard, cyl(0.0205, 0.024, 40, 0.0215).rotateZ(PI / 2), kx - 0.006, 0.988, z);
    for (let q = 0; q < 30; q++) { const a = (q / 30) * 2 * PI; kit.add(M.hard, box(0.016, 0.0022, 0.0022, 0.0008), kx - 0.003, 0.988 + Math.cos(a) * 0.0212, z + Math.sin(a) * 0.0212); }
    kit.add(M.chrome, new THREE.TorusGeometry(0.0202, 0.0011, 8, 48).rotateY(PI / 2), kx - 0.0178, 0.988, z);
    const a = [-0.85, -0.7, -1.45][i]; kit.add(M.marker, box(0.0012, 0.009, 0.0024, 0.0005), kx - 0.0186, 0.988 + Math.cos(a) * 0.0135, z + Math.sin(a) * 0.0135, a, 0, 0);
  });

  // ---- radio: glossy single-DIN unit with a colour display
  const rx = stackX(0.888);
  kit.add(M.piano, box(0.03, 0.0545, 0.186, 0.005, 3), rx + 0.013, 0.888, STACK_Z);
  kit.add(M.satin, box(0.03, 0.0562, 0.1885, 0.0055, 3), rx + 0.0145, 0.888, STACK_Z);
  const rz = STACK_Z - 0.069;
  kit.add(M.chrome, new THREE.TorusGeometry(0.0168, 0.0013, 10, 48).rotateY(PI / 2), rx - 0.004, 0.889, rz);
  kit.add(M.hard, cyl(0.0142, 0.016, 40, 0.0152).rotateZ(PI / 2), rx - 0.009, 0.889, rz);
  for (let q = 0; q < 28; q++) { const a = (q / 28) * 2 * PI; kit.add(M.satin, box(0.012, 0.0014, 0.0014, 0.0005), rx - 0.009, 0.889 + Math.cos(a) * 0.015, rz + Math.sin(a) * 0.015); }
  kit.add(M.marker, box(0.0012, 0.0055, 0.0016, 0.0004), rx - 0.0174, 0.889 + 0.0095, rz);
  const radioRing = new THREE.Mesh(new THREE.TorusGeometry(0.0186, 0.0007, 8, 48).rotateY(PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 0.42, 0.12) })); radioRing.position.set(rx - 0.0032, 0.889, rz); root.add(radioRing);
  const radio = radioScreen();
  const radioFace = new THREE.Mesh(new THREE.PlaneGeometry(0.116, 0.034).rotateY(-PI / 2), new THREE.MeshBasicMaterial({ map: radio.map, color: 0xd8d8d8 })); radioFace.position.set(rx - 0.0026, 0.8915, STACK_Z + 0.0165); root.add(radioFace);
  for (let i = 0; i < 5; i++) kit.add(M.satin, box(0.005, 0.005, 0.0195, 0.0016), rx - 0.0028, 0.8675, STACK_Z - 0.031 + i * 0.0235);
  kit.add(M.black, box(0.004, 0.007, 0.0125, 0.0008), rx - 0.0024, 0.868, STACK_Z + 0.0855);
  for (const y of [0.908, 0.896, 0.884]) kit.add(M.satin, box(0.005, 0.0085, 0.0125, 0.0016), rx - 0.0028, y, STACK_Z + 0.0835);

  // ---- 12 V sockets
  for (const s of [-1, 1]) { const x = stackX(0.813); kit.add(M.hard, cyl(0.0165, 0.014, 32).rotateZ(PI / 2), x, 0.813, STACK_Z + s * 0.034); kit.add(M.chrome, new THREE.TorusGeometry(0.0162, 0.0012, 8, 40).rotateY(PI / 2), x - 0.0072, 0.813, STACK_Z + s * 0.034); kit.add(M.rubber, box(0.004, 0.012, 0.012, 0.002), x - 0.009, 0.8, STACK_Z + s * 0.034); }

  // ---- glove box latch, badge, light switch, vents tabs
  kit.add(M.satin, box(0.012, 0.028, 0.062, 0.006, 3), 0.281, 1.043, 0.36);
  face(canvas(512, 128, (g) => { g.fillStyle = '#dfe4e8'; g.font = `italic 800 104px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('BRONTO', 256, 68); }, { srgb: true }), 0.098, 0.0245, 0.2905, 0.978, 0.5, { clear: true, lit: 0.12, tilt: -0.08, rough: 0.3 });
  const lampKnob = new THREE.Group(); lampKnob.position.set(0.276, 1.045, -0.635); root.add(lampKnob);
  { const k = new Kit({ ao: true }); k.add(M.hard, cyl(0.019, 0.02, 36, 0.021).rotateZ(PI / 2)); k.add(M.chrome, new THREE.TorusGeometry(0.0188, 0.0011, 8, 40).rotateY(PI / 2), -0.0098, 0, 0); k.add(M.marker, box(0.0012, 0.01, 0.002, 0.0005), -0.0108, 0.011, 0); k.build(lampKnob, false); }

  // ---- steering column, stalks
  const tilt = (x, y) => [WHEEL.x + x * Math.cos(WHEEL.tilt) + y * Math.sin(WHEEL.tilt), WHEEL.y - x * Math.sin(WHEEL.tilt) + y * Math.cos(WHEEL.tilt)];
  { const [x, y] = tilt(0.135, -0.012); kit.add(M.hard, box(0.165, 0.092, 0.098, 0.03, 4), x, y, DRIVER_Z, 0, 0, -WHEEL.tilt); }
  const stalks = [-1, 1].map((s) => {
    const g = new THREE.Group(), [x, y] = tilt(0.082, 0.012); g.position.set(x, y, DRIVER_Z + s * 0.04); root.add(g);
    const k = new Kit({ ao: true });
    k.add(M.hard, tube([[0, 0, 0], [-0.004, 0.012, s * 0.05], [-0.012, 0.026, s * 0.1]], 0.0062, 20, 12));
    k.add(M.hard, cyl(0.0088, 0.05, 20, 0.0076).rotateX(PI / 2 * s), -0.0165, 0.034, s * 0.126, s * -0.25, 0, 0);
    k.add(M.satin, cyl(0.0091, 0.005, 20).rotateX(PI / 2), -0.0145, 0.029, s * 0.108, s * -0.25, 0, 0);
    k.add(M.marker, box(0.001, 0.0022, 0.013, 0.0005), -0.0255, 0.034, s * 0.128);
    k.build(g, false); return g;
  });

  // ---- steering wheel
  const column = new THREE.Group(), rim = new THREE.Group(); column.position.set(WHEEL.x, WHEEL.y, WHEEL.z); column.rotation.z = -WHEEL.tilt; column.add(rim); root.add(column);
  mesh(shapeGeometry(shapes.wheel), M.wheel, rim);
  { const k = new Kit({ ao: true });
    k.add(M.chrome, new THREE.TorusGeometry(1, 0.085, 10, 56).scale(0.0235, 0.0118, 0.02).rotateY(-PI / 2), -0.0262, 0, 0);
    for (const s of [-1, 1]) { k.add(M.satin, box(0.012, 0.031, 0.035, 0.005, 3), -0.0128, 0.004, s * 0.108, 0, s * 0.155, 0); }
    k.build(rim, false);
    const badge = face(emblem, 0.0465, 0.0234, -0.0258, 0, 0, { parent: rim, lit: 0.05, rough: 0.25 }); badge.material.metalness = 0.6;
    badge.geometry = withAO(new THREE.CircleGeometry(1, 48).scale(0.0235, 0.0118, 1).rotateY(-PI / 2)); // oval, no corners
    const keys = canvas(128, 128, (g) => { g.strokeStyle = g.fillStyle = '#eef2f4'; g.lineWidth = 9; g.lineJoin = 'round'; g.beginPath(); g.moveTo(34, 52); g.lineTo(52, 52); g.lineTo(76, 32); g.lineTo(76, 96); g.lineTo(52, 76); g.lineTo(34, 76); g.closePath(); g.stroke(); g.beginPath(); g.arc(78, 64, 26, -0.8, 0.8); g.stroke(); }, { srgb: true });
    for (const s of [-1, 1]) { const f = face(keys, 0.019, 0.019, -0.0202, 0.004, s * 0.1078, { parent: rim, clear: true, lit: 0.35 }); f.rotation.y = s * 0.155; }
  }

  // ---- gear lever and transfer case levers
  const bellows = (r0, r1, h, n) => lathe(Array.from({ length: n * 4 + 1 }, (_, i) => { const t = i / (n * 4), wave = Math.sin(t * n * 2 * PI) * 0.5 + 0.5; return [lerp(r0, r1, t ** 0.8) + wave * 0.0052 * (1 - t * 0.5), t * h]; }), 36);
  const lever = new THREE.Group(); lever.position.set(LEVER.x, LEVER.y, LEVER.z); root.add(lever);
  { const k = new Kit({ ao: true }), L = LEVER.length;
    k.add(M.rubber, bellows(0.043, 0.0115, 0.085, 5), 0, 0, 0);
    k.add(M.chrome, cyl(0.0052, L - 0.07, 16), 0, L / 2 + 0.018, 0);
    k.add(M.satin, cyl(0.0105, 0.022, 24, 0.0085), 0, L - 0.03, 0);
    k.add(M.piano, new THREE.SphereGeometry(0.0268, 40, 28), 0, L, 0);
    k.build(lever, false);
    const cap = mesh(new THREE.CircleGeometry(0.0155, 40).rotateX(-PI / 2).rotateY(-PI / 2), cabinMaterial({ map: shiftPattern(), roughness: 0.25, grain: ['g', 4, 0], key: 'cap' }), lever); cap.position.y = L + 0.0223;
    const ringGeo = new THREE.TorusGeometry(0.0158, 0.0011, 8, 40).rotateX(PI / 2); mesh(ringGeo, M.chrome, lever).position.y = L + 0.0217;
  }
  for (const [x, z, h, lean] of [[0.045, -0.034, 0.125, 0.1], [-0.055, -0.034, 0.1, -0.16]]) { kit.add(M.rubber, bellows(0.03, 0.009, 0.062, 4), x, 0.744, z, 0, 0, lean); const top = [x - Math.sin(lean) * h, 0.744 + Math.cos(lean) * h]; kit.add(M.chrome, cyl(0.004, h, 12), (x + top[0]) / 2, (0.744 + top[1]) / 2, z, 0, 0, lean); kit.add(M.piano, new THREE.SphereGeometry(0.0205, 32, 22), top[0], top[1], z); }
  for (const s of [-1, 1]) kit.add(M.hard, box(0.026, 0.01, 0.022, 0.003), -0.215, 0.761, 0.085 + s * 0.013);
  const brake = new THREE.Group(); brake.position.set(-0.6, 0.695, 0.03); root.add(brake);
  { const k = new Kit({ ao: true }); k.add(M.satin, box(0.2, 0.02, 0.014, 0.005), 0.1, 0.008, 0); k.add(M.dash, tube([[0.1, 0.008, 0], [0.17, 0.011, 0], [0.25, 0.012, 0]], 0.0155, 24, 16)); k.add(M.chrome, cyl(0.0068, 0.02, 16).rotateZ(PI / 2), 0.262, 0.012, 0); k.build(brake, false); }

  // ---- headlining: visors, dome lamp, handles, belts
  for (const s of [-1, 1]) { kit.add(M.liner, box(0.155, 0.017, 0.37, 0.008, 3), 0.035, 1.598, s * 0.315, 0, 0, -0.42); kit.add(M.liner, box(0.02, 0.012, 0.05, 0.004), 0.1, 1.588, s * 0.1); }
  kit.add(M.liner, box(0.17, 0.045, 0.15, 0.02, 4), 0.0, 1.622, 0); kit.add(M.marker, box(0.05, 0.012, 0.1, 0.005, 3), -0.03, 1.598, 0);
  kit.pair(M.liner, tube([[-0.22, 1.6, 0.6], [-0.2, 1.555, 0.61], [-0.1, 1.548, 0.61], [-0.0, 1.555, 0.61], [0.02, 1.6, 0.6]], 0.0095, 40, 10));
  kit.pair(M.black, box(0.004, 0.66, 0.045, 0.001), -0.545, 1.16, 0.7, 0.13, 0, 0); kit.pair(M.hard, box(0.03, 0.05, 0.03, 0.008), -0.54, 1.47, 0.655);
  for (const s of [-1, 1]) { kit.add(M.hard, box(0.03, 0.09, 0.028, 0.008), -0.5, 0.82, s * 0.07); kit.add(M.red, box(0.018, 0.012, 0.02, 0.003), -0.496, 0.866, s * 0.07); }
  // door release, window winder, speaker, screw caps
  const inner = 0.728;
  kit.pair(M.hard, box(0.075, 0.034, 0.012, 0.008, 3), -0.06, 1.02, inner - 0.012); kit.pair(M.chrome, box(0.062, 0.012, 0.012, 0.005, 3), -0.066, 1.021, inner - 0.022);
  for (const x of [-0.36, -0.08, 0.2]) kit.pair(M.hard, cyl(0.011, 0.006, 24).rotateX(PI / 2), x, 1.137, inner - 0.012);
  kit.pair(M.hard, cyl(0.066, 0.012, 48).rotateX(PI / 2), 0.29, 0.77, inner + 0.004); for (let i = 1; i < 6; i++) kit.pair(M.black, new THREE.TorusGeometry(i * 0.011, 0.0018, 6, 40), 0.29, 0.77, inner - 0.004);
  kit.build(root, false);

  // ---- a little pennant hangs from the mirror, as in the real car
  const charm = new THREE.Group(); root.add(charm);
  const flag = canvas(128, 256, (g, w, h) => { g.fillStyle = '#f3f3ef'; g.fillRect(0, 0, w, h); g.fillStyle = '#0092bc'; g.fillRect(0, 0, w, 34); g.fillStyle = '#e4002b'; g.fillRect(0, 34, w, 34); g.fillStyle = '#00ae65'; g.fillRect(0, 68, w, 34); g.fillStyle = '#15181c'; g.font = `800 58px ${FONT}`; g.textAlign = 'center'; g.fillText('NIVA', w / 2, 170); g.fillText('4×4', w / 2, 228); }, { srgb: true });
  const card = mesh(box(0.0022, 0.05, 0.026, 0.001), cabinMaterial({ color: 0xffffff, roughness: 0.6, grain: ['g', 4, 0], key: 'card' }), charm); card.position.y = -0.082;
  for (const s of [-1, 1]) { const f = mesh(new THREE.PlaneGeometry(0.0255, 0.0495).rotateY((s * PI) / 2), cabinMaterial({ map: flag, roughness: 0.6, grain: ['g', 4, 0], key: 'cardface' }), charm); f.position.set(s * 0.0013, -0.082, 0); }
  mesh(cyl(0.0006, 0.058, 6), M.black, charm).position.y = -0.029;

  const swing = { x: 0, z: 0, vx: 0, vz: 0 }, gate = [0, 0], start = Date.now(), bars = new Float32Array(15);
  let km = 24680.4, pull = 0;
  return {
    root, rim, column, lever, brake, charm, M,
    ballLocal: new THREE.Vector3(0, LEVER.length, 0),
    /** Moves everything the driver sees. `st` is the shared drive state. */
    update(dt, car, st, time) {
      rim.rotation.x = st.wheel;
      needles[0].rotation.x = lerp(GAUGE.from, GAUGE.to, clamp(car.rpm / 8000, 0, 1));
      needles[1].rotation.x = lerp(GAUGE.from, GAUGE.to, clamp((car.speed * 3.6) / 180, 0, 1));
      km += (car.speed * dt) / 1000;
      const now = new Date(), clock = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
      const L = st.lights, d = { left: L.left, right: L.right, low: L.beam > 0, high: L.high, brake: st.handbrake, slip: car.slip > 2.2, gear: car.gearName, clock, temp: st.storm ? -14 : -6, km: km.toFixed(1) };
      info.show(Object.values(d).join('|'), d);
      const beat = Math.floor(time * 9);
      for (let i = 0; i < 15; i++) bars[i] = Math.round(clamp(4.2 + 3.4 * Math.sin(beat * 0.9 + i * 1.7) * Math.cos(beat * 0.37 + i * 0.6) - Math.abs(i - 5) * 0.14, 1, 9));
      radio.show(`${clock}|${beat}`, { clock, bars });
      hazardFace.material.emissiveIntensity = L.hazard ? (L.lit ? 5 : 0.35) : 0.6; hazardKey.position.x = sx + (L.hazard ? 0.009 : 0.005);
      lampKnob.rotation.x += ([-0.7, 0, 0.7][L.beam] - lampKnob.rotation.x) * Math.min(1, dt * 16);
      const s0 = stalks[0]; s0.rotation.x += (L.signal * -0.2 - s0.rotation.x) * Math.min(1, dt * 18); s0.rotation.y += ((L.flashing ? -0.13 : L.beam === 2 ? 0.08 : 0) - s0.rotation.y) * Math.min(1, dt * 22);
      stalks[1].rotation.x += ((st.storm ? 0.16 : 0) - stalks[1].rotation.x) * Math.min(1, dt * 12);
      // lever: out of the old gate, across neutral, into the new one
      const from = GATE[car.lastGear] ?? GATE[0], to = GATE[car.gear] ?? GATE[0], p = 1 - car.shift;
      const out = clamp(1 - p / 0.34, 0, 1), into = clamp((p - 0.62) / 0.38, 0, 1), across = clamp((p - 0.28) / 0.4, 0, 1);
      const side = lerp(from[0], to[0], across), fore = car.shift > 0 ? from[1] * out + to[1] * into : to[1];
      const buzz = Math.sin(time * 95) * 0.0016 * (car.rpm / 5000);
      gate[0] += (side - gate[0]) * Math.min(1, dt * 34); gate[1] += (fore - gate[1]) * Math.min(1, dt * 34);
      lever.rotation.set(gate[0], 0, 0.13 - gate[1] + buzz);
      pull += ((st.handbrake ? 1 : 0) - pull) * Math.min(1, dt * 14); brake.rotation.z = 0.1 + pull * 0.42;
      // pennant: a pendulum driven by acceleration
      const h = Math.min(dt, 0.033), ax = clamp(st.accel, -14, 14), az = clamp(car.yawRate * car.speed, -14, 14);
      swing.vx += (-88 * swing.x - 1.7 * swing.vx - ax * 5.4) * h; swing.vz += (-88 * swing.z - 1.7 * swing.vz - az * 5.4) * h;
      swing.x = clamp(swing.x + swing.vx * h, -1, 1); swing.z = clamp(swing.z + swing.vz * h, -1, 1);
      charm.rotation.set(-swing.z, 0.5 + swing.vz * 0.05, swing.x);
    },
  };
}
