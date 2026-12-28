// Pines (near: branch cards, far: baked impostors, effect off: plain cones), rocks, props.
import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { fx } from './fx.js';
import { fbm2, lerp, rng } from './noise.js';
import { heightFrom, nearest, track, VILLAGE, TRAILS } from './world.js';

const NEAR = 105, MAX_NEAR = 900;

function branchTexture() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d'), r = rng(5);
  const twig = (x, y, a, len, depth) => {
    const ex = x + Math.cos(a) * len, ey = y + Math.sin(a) * len;
    g.strokeStyle = '#2b2119'; g.lineWidth = 2 + depth * 2.4; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke();
    const n = len / 2.1;
    for (let i = 0; i < n; i++) {
      const t = i / n, px = lerp(x, ex, t), py = lerp(y, ey, t);
      for (const s of [-1, 1]) {
        const na = a + s * (0.55 + r() * 0.5), nl = (17 + r() * 13) * (1 - t * 0.35);
        const l = 13 + r() * 20;
        g.strokeStyle = `hsl(${128 + r() * 30} ${26 + r() * 16}% ${l * 0.78}%)`; g.lineWidth = 1.9;
        g.beginPath(); g.moveTo(px, py); g.lineTo(px + Math.cos(na) * nl, py + Math.sin(na) * nl); g.stroke();
      }
    }
    if (depth > 0) for (let i = 1; i < 8; i++) {
      const t = i / 8.2;
      for (const s of [-1, 1]) twig(lerp(x, ex, t), lerp(y, ey, t), a + s * (0.72 + r() * 0.2), len * 0.5 * (1.08 - t), depth - 1);
    }
  };
  twig(256, 508, -Math.PI / 2, 470, 1);
  // snow lying on the needles
  g.globalCompositeOperation = 'source-atop';
  for (let i = 0; i < 520; i++) {
    const y = r() * 512, x = 256 + (r() - 0.5) * 420, s = 5 + r() * 19;
    g.fillStyle = `rgba(226,234,246,${0.25 + r() * 0.6})`; g.beginPath(); g.ellipse(x, y, s, s * 0.55, r() * 3, 0, 7); g.fill();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

/** Unit-height pine. uv.x < 0 marks bark. */
function pineGeometry(seed) {
  const r = rng(seed), pos = [], nor = [], uv = [], idx = [];
  const tiers = 21;
  for (let k = 0; k < tiers; k++) {
    const t = k / (tiers - 1), y = lerp(0.1, 0.975, t ** 0.94), rad = 0.215 * (1 - t) ** 0.8 + 0.026;
    const n = Math.round(lerp(10, 5, t)), spin = r() * 6.28;
    for (let i = 0; i < n; i++) {
      const a = spin + ((i + r() * 0.5) / n) * 6.283, len = rad * (0.82 + r() * 0.36), w = len * 0.78 + 0.014;
      const ca = Math.cos(a), sa = Math.sin(a), droop = lerp(0.62, 0.34, t) * (0.8 + r() * 0.5), roll = (r() - 0.5) * 1.5;
      const base = pos.length / 3;
      for (let s = 0; s <= 2; s++) {
        const f = s / 2, d = f * len, yy = y + 0.012 - droop * len * f * f * 1.25 + 0.02 * f;
        for (const e of [-1, 1]) {
          pos.push(ca * d - sa * e * w * 0.5 * Math.cos(roll), yy + e * w * 0.5 * Math.sin(roll) - Math.abs(e) * w * 0.12, sa * d + ca * e * w * 0.5 * Math.cos(roll));
          const nx = ca * 0.7, ny = 0.62, nz = sa * 0.7, l = Math.hypot(nx, ny, nz);
          nor.push(nx / l, ny / l, nz / l); uv.push(e * 0.5 + 0.5, f);
        }
      }
      for (let s = 0; s < 2; s++) { const b = base + s * 2; idx.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); }
    }
  }
  // dark ragged core so the crown is not see-through
  for (const [y0, y1, r0] of [[0.13, 0.62, 0.105], [0.34, 0.8, 0.072], [0.6, 0.97, 0.04]]) {
    const base = pos.length / 3, seg = 9;
    for (let i = 0; i <= seg; i++) {
      const a = (i / seg) * 6.283, k = r0 * (i % 2 ? 0.72 : 1.1), c = Math.cos(a), s = Math.sin(a);
      pos.push(c * k, y0, s * k, 0, y1, 0); nor.push(c * 0.8, 0.6, s * 0.8, c * 0.5, 0.86, s * 0.5); uv.push(0.47 + 0.06 * (i % 2), 0.2, 0.5, 0.85);
      if (i < seg) { const b = base + i * 2; idx.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

/** Depth shading inside the crown and a snow tint, shared by near and far trees. */
function crownMaterial(map, far) {
  const mat = new THREE.MeshStandardMaterial({ map, alphaTest: far ? 0.32 : 0.42, side: THREE.DoubleSide, roughness: 0.9, alphaToCoverage: true });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uAO = fx.ao;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vTree;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvTree = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTree; uniform float uAO;')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);')
      .replace('#include <aomap_fragment>', far ? 'reflectedLight.directDiffuse *= 0.42;' : `
        float crown = clamp(length(vTree.xz) / (0.215 * pow(max(1.0 - vTree.y, 0.0), 0.8) + 0.03), 0.0, 1.0);
        float occ = mix(1.0, mix(0.28, 1.0, crown) * mix(0.62, 1.0, smoothstep(0.05, 0.5, vTree.y)), uAO);
        reflectedLight.indirectDiffuse *= occ; reflectedLight.directDiffuse *= mix(1.0, occ, 0.7);`);
  };
  mat.customProgramCacheKey = () => `crown${far}`;
  return mat;
}

function bakeImpostor(renderer, geo, trunk, map, overhead = false) {
  const target = new THREE.WebGLRenderTarget(512, 1024, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8, colorSpace: THREE.SRGBColorSpace });
  const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-0.26, 0.26, 1.01, -0.01, -2, 2);
  if (overhead) {
    cam.top=.26; cam.bottom=-.26;
    cam.rotation.x=-Math.PI/2;
    cam.updateProjectionMatrix();
  }
  const mat = new THREE.MeshBasicMaterial({ map, alphaTest: 0.35, side: THREE.DoubleSide });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vT;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvT = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vT;')
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb *= mix(0.4, 1.0, clamp(length(vT.xz) / (0.215 * pow(max(1.0 - vT.y, 0.0), 0.8) + 0.03), 0.0, 1.0));');
  };
  scene.add(new THREE.Mesh(geo, mat), new THREE.Mesh(trunk, new THREE.MeshBasicMaterial({ color: 0x2a2019 })));
  const col = new THREE.Color(), a = renderer.getClearAlpha(); renderer.getClearColor(col);
  renderer.setClearColor(0x39443f, 0); renderer.setRenderTarget(target); renderer.clear(); renderer.render(scene, cam);
  renderer.setRenderTarget(null); renderer.setClearColor(col, a);
  return target.texture;
}

function crossGeometry() {
  const planes = [0, Math.PI / 2].map((a) => {
    const g = new THREE.PlaneGeometry(0.52, 1.02); g.translate(0, 0.5, 0); g.rotateY(a);
    const p = g.attributes.position, n = g.attributes.normal;
    for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3(p.getX(i) * 3, 0.75, p.getZ(i) * 3).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
    return g;
  });
  return mergeGeometries(planes);
}

export function buildForest(renderer, scene, trees) {
  const map = branchTexture(), trunk = new THREE.CylinderGeometry(0.0012, 0.0165, 0.93, 7, 1).translate(0, 0.45, 0);
  const barkMat = new THREE.MeshStandardMaterial({ color: 0x3a2c22, roughness: 0.95 });
  const near = [11, 29].map((seed) => {
    const geo = pineGeometry(seed);
    const crown = new THREE.InstancedMesh(geo, crownMaterial(map, false), MAX_NEAR), bark = new THREE.InstancedMesh(trunk, barkMat, MAX_NEAR);
    const far = new THREE.InstancedMesh(crossGeometry(), crownMaterial(bakeImpostor(renderer, geo, trunk, map), true), trees.length);
    for (const m of [crown, bark, far]) { m.frustumCulled = false; m.count = 0; scene.add(m); }
    crown.castShadow = bark.castShadow = true; crown.receiveShadow = bark.receiveShadow = true;
    return { crown, bark, far };
  });
  const cones = new THREE.InstancedMesh(new THREE.ConeGeometry(0.2, 0.92, 9).translate(0, 0.56, 0), new THREE.MeshStandardMaterial({ color: 0x3c9a4c, roughness: 0.7 }), trees.length);
  cones.castShadow = cones.receiveShadow = true; cones.frustumCulled = false; scene.add(cones);

  const o = new THREE.Object3D(), tint = new THREE.Color();
  const mats = trees.map((t, i) => {
    o.position.set(t.x, t.y, t.z); o.rotation.set(t.lean, t.rot, t.lean * 0.7);
    const w = t.h * (0.86 + (i % 7) * 0.05); o.scale.set(w, t.h, w); o.updateMatrix();
    cones.setMatrixAt(i, o.matrix);
    return o.matrix.clone();
  });
  // The usual crossed cards vanish directly overhead. Bake a true canopy
  // from the same pine for the high-altitude view.
  const canopy = new THREE.InstancedMesh(
    new THREE.PlaneGeometry(.57,.57).rotateX(-Math.PI/2).translate(0,.61,0),
    new THREE.MeshBasicMaterial({map:bakeImpostor(renderer,near[0].crown.geometry,trunk,map,true),color:0x85909f,alphaTest:.14}),
    trees.length
  );
  mats.forEach((m,i)=>canopy.setMatrixAt(i,m));
  scene.add(canopy);
  const colors = trees.map((_, i) => { const v = 0.72 + ((i * 37) % 23) / 60; return tint.clone().setRGB(v * 0.98, v, v * 1.02); });
  const farColors = colors.map((c) => c.clone().multiplyScalar(0.62));
  const last = new THREE.Vector3(1e9, 0, 0);
  return {
    update(p, flight=0) {
      const real = fx.noise.value > 0.5;
      cones.visible = !real;
      canopy.visible = real && flight>.57;
      for (const n of near) for (const m of [n.crown, n.bark, n.far]) m.visible = real;
      if (last.distanceToSquared(p) < 9 * 9) return;
      last.copy(p);
      const c = near.map(() => [0, 0]);
      trees.forEach((t, i) => {
        const v = i & 1, d = (t.x - p.x) ** 2 + (t.z - p.z) ** 2;
        if (d < NEAR * NEAR && c[v][0] < MAX_NEAR) {
          near[v].crown.setMatrixAt(c[v][0], mats[i]); near[v].crown.setColorAt(c[v][0], colors[i]);
          near[v].bark.setMatrixAt(c[v][0]++, mats[i]);
        } else { near[v].far.setMatrixAt(c[v][1], mats[i]); near[v].far.setColorAt(c[v][1]++, farColors[i]); }
      });
      near.forEach((n, v) => {
        n.crown.count = n.bark.count = c[v][0]; n.far.count = c[v][1];
        for (const m of [n.crown, n.bark, n.far]) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
      });
    },
  };
}

export function buildRockMeshes(scene, rocks) {
  const g = mergeVertices(new THREE.IcosahedronGeometry(1, 6).deleteAttribute('normal').deleteAttribute('uv')), p = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).normalize();
    const n = 1 + fbm2(v.x * 1.7 + v.y * 2.1, v.z * 1.9 - v.y * 1.3, 4) * 0.62;
    v.multiplyScalar(Math.round(n * 9) / 9 * 0.35 + n * 0.65); p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ color: 0x55525a, roughness: 0.92 });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uNoise = fx.noise;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRN; varying vec3 vRP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRN = mat3(instanceMatrix) * normal; vRP = (instanceMatrix * vec4(position, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vRN; varying vec3 vRP; uniform float uNoise;
      float h2(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h2(i), h2(i+vec2(1,0)), f.x), mix(h2(i+vec2(0,1)), h2(i+vec2(1,1)), f.x), f.y); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float rn = n2(vRP.xz * 3.0 + vRP.y) * 0.6 + n2(vRP.xy * 11.0) * 0.4;
        vec3 rock = diffuseColor.rgb * (0.5 + rn);
        float cap = smoothstep(0.42, 0.62, normalize(vRN).y + (rn - 0.5) * 0.5);
        diffuseColor.rgb = mix(diffuseColor.rgb * 1.8, mix(rock, vec3(0.86, 0.90, 0.96), cap), uNoise);`);
  };
  const m = new THREE.InstancedMesh(g, mat, rocks.length), o = new THREE.Object3D();
  rocks.forEach((r, i) => { o.position.set(r.x, r.y, r.z); o.rotation.set(0, r.rot, 0); o.scale.set(r.r * r.sx, r.r * r.sy, r.r); o.updateMatrix(); m.setMatrixAt(i, o.matrix); });
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
  scene.add(m);
}

// ---------- rally furniture

export function buildProps(scene) {
  const t = track, o = new THREE.Object3D();
  const place = (i, lat) => { const k = t.wrap(i); return [t.x[k] - t.tz[k] * lat, t.z[k] + t.tx[k] * lat, k]; };
  const yAt = (x, z) => heightFrom(x, z, nearest(x, z));

  // marker poles
  const spots = [];
  for (let i = 0; i < t.count; i += 14) for (const s of [-1, 1]) { const [x, z] = place(i, s * 5.7); spots.push([x, Math.max(0, yAt(x, z)), z, s]); }
  const pole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.028, 0.034, 1.7, 8).translate(0, 0.65, 0), new THREE.MeshStandardMaterial({ color: 0xc8321c, roughness: 0.6 }), spots.length);
  const band = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.038, 0.038, 0.16, 8).translate(0, 1.32, 0), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffd9a8, emissiveIntensity: 0.5, roughness: 0.3 }), spots.length);
  spots.forEach(([x, y, z, s], i) => { o.position.set(x, y, z); o.rotation.set(0.05 * s, i, 0.04 * Math.sin(i * 9)); o.scale.setScalar(1); o.updateMatrix(); pole.setMatrixAt(i, o.matrix); band.setMatrixAt(i, o.matrix); });
  for (const m of [pole, band]) { m.castShadow = true; m.frustumCulled = false; scene.add(m); }

  // turn boards
  const c = document.createElement('canvas'); c.width = 256; c.height = 128;
  const g = c.getContext('2d'); g.fillStyle = '#b3261a'; g.fillRect(0, 0, 256, 128); g.strokeStyle = '#fff'; g.lineWidth = 20; g.lineJoin = 'miter';
  for (const x of [50, 120, 190]) { g.beginPath(); g.moveTo(x, 20); g.lineTo(x + 34, 64); g.lineTo(x, 108); g.stroke(); }
  const arrow = new THREE.CanvasTexture(c); arrow.colorSpace = THREE.SRGBColorSpace; arrow.anisotropy = 8;
  const boardMat = new THREE.MeshStandardMaterial({ map: arrow, roughness: 0.55, side: THREE.DoubleSide }), postMat = new THREE.MeshStandardMaterial({ color: 0x4a3a2c, roughness: 0.9 });
  for (let i = 0, cool = 0; i < t.count; i++, cool--) {
    if (Math.abs(t.curv[i]) < 0.0125 || cool > 0 || t.lake[i] > 0.1) continue;
    cool = 34;
    const side = -Math.sign(t.curv[i]), [x, z, k] = place(i + 5, side * 8.6), y = yAt(x, z), b = new THREE.Group();
    const face = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.85), boardMat); face.position.y = 1.55;
    if (side > 0) face.scale.x = -1; // arrow points into the bend
    b.add(face);
    for (const s of [-0.6, 0.6]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.1, 0.08), postMat); p.position.set(s, 0.9, -0.06); b.add(p); }
    b.position.set(x, y, z); b.rotation.y = Math.atan2(-t.tx[t.wrap(k - 8)], -t.tz[t.wrap(k - 8)]);
    b.traverse((m) => { m.castShadow = true; }); scene.add(b);
  }

  // start gantry
  const bc = document.createElement('canvas'); bc.width = 2048; bc.height = 256;
  const b = bc.getContext('2d'); b.fillStyle = '#0a1226'; b.fillRect(0, 0, 2048, 256);
  b.fillStyle = '#f2632b'; b.fillRect(0, 214, 2048, 42);
  b.fillStyle = '#f4f6fa'; b.font = 'italic 800 190px "Barlow Condensed", sans-serif'; b.textAlign = 'center'; b.textBaseline = 'middle';
  b.fillText('SNOWCAR', 1024, 116); b.font = '600 92px "Barlow Condensed", sans-serif'; b.fillText('START', 300, 116); b.fillText('FİNİŞ', 1748, 116);
  const banner = new THREE.CanvasTexture(bc); banner.colorSpace = THREE.SRGBColorSpace; banner.anisotropy = 8;
  const arch = new THREE.Group(), dark = new THREE.MeshStandardMaterial({ color: 0x14181f, metalness: 0.4, roughness: 0.5 });
  const beam = new THREE.Mesh(new THREE.BoxGeometry(13, 1.5, 0.5), dark); beam.position.y = 5.7;
  arch.add(beam);
  for (const s of [-1, 1]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.5, 7.4, 0.5), dark); leg.position.set(s * 6.3, 2.9, 0); arch.add(leg);
    const f = new THREE.Mesh(new THREE.PlaneGeometry(12.4, 1.45), new THREE.MeshStandardMaterial({ map: banner, roughness: 0.6, emissive: 0xffffff, emissiveMap: banner, emissiveIntensity: 0.35 }));
    f.position.set(0, 5.7, s * 0.26); f.rotation.y = s > 0 ? 0 : Math.PI; arch.add(f);
  }
  const cap = new THREE.Mesh(new THREE.BoxGeometry(13.2, 0.22, 0.72), new THREE.MeshStandardMaterial({ color: 0xe8eef6, roughness: 0.95 })); cap.position.y = 6.54; arch.add(cap);
  arch.position.set(t.x[0], t.y[0], t.z[0]); arch.rotation.y = Math.atan2(t.tx[0], t.tz[0]);
  arch.traverse((m) => { m.castShadow = m.receiveShadow = true; }); scene.add(arch);

  // cabins with lit windows
  const wood = new THREE.MeshStandardMaterial({ color: 0x4b3323, roughness: 0.9 }), snow = new THREE.MeshStandardMaterial({ color: 0xe4ebf5, roughness: 0.95 });
  const glow = new THREE.MeshStandardMaterial({ color: 0x201008, emissive: 0xffa040, emissiveIntensity: 2.35 });
  for (const {x,z,angle} of cabinSpots()) {
    const h = new THREE.Group();
    const add = (geo, mat, px, py, pz, rx = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(px, py, pz); m.rotation.x = rx; m.castShadow = m.receiveShadow = true; h.add(m); };
    for (let q = 0; q < 9; q++) { add(new THREE.CylinderGeometry(0.17, 0.17, 7.4, 8).rotateZ(Math.PI / 2), wood, 0, 0.2 + q * 0.31, 2.5); add(new THREE.CylinderGeometry(0.17, 0.17, 7.4, 8).rotateZ(Math.PI / 2), wood, 0, 0.2 + q * 0.31, -2.5); }
    add(new THREE.BoxGeometry(6.8, 2.9, 4.9), wood, 0, 1.4, 0);
    const gable = new THREE.Shape([[-2.6, 0], [2.6, 0], [0, 2.1]].map((p) => new THREE.Vector2(...p)));
    add(new THREE.ExtrudeGeometry(gable, { depth: 6.8, bevelEnabled: false }).rotateY(Math.PI / 2).translate(-3.4, 0, 0), wood, 0, 2.8, 0);
    for (const s of [-1, 1]) add(new THREE.BoxGeometry(8, 0.42, 3.75), snow, 0, 3.95, s * 1.5, s * 0.68);
    for (const s of [-1, 1]) for (const wx of [-1.8, 1.8]) add(new THREE.BoxGeometry(1.05, 0.9, 0.08), glow, wx, 1.6, s * 2.7);
    add(new THREE.BoxGeometry(0.7, 1.8, 0.7), wood, 2, 4.9, -0.7);
    add(new THREE.BoxGeometry(.89,.16,.89),dark,2,5.83,-.7);
    for (const s of [-1,1]) {
      add(new THREE.BoxGeometry(8.08,.17,3.82),wood,0,3.70,s*1.48,s*.68);
      for(let j=-3;j<=3;j++) add(new THREE.BoxGeometry(.12,.17,.68),wood,j,2.53,2.62*s);
      add(new THREE.BoxGeometry(.12,2.5,1.12),dark,s*3.43,1.2,0);
      add(new THREE.BoxGeometry(.09,.55,.66),glow,s*3.49,1.83,0);
      for (const wx of [-1.8,1.8]) {
        add(new THREE.BoxGeometry(.065,.95,.09),wood,wx,1.6,s*2.75);
        add(new THREE.BoxGeometry(1.16,.065,.09),wood,wx,1.6,s*2.75);
        add(new THREE.BoxGeometry(1.28,.105,.24),snow,wx,1.12,s*2.73);
      }
    }
    add(new THREE.BoxGeometry(6.85,1,5.08),dark,0,-.36,0);
    h.position.set(x, yAt(x, z) - 0.2, z); h.rotation.y = angle;
    // Merge each cabin by material to keep draw calls low.
    for (const mat of [wood,snow,dark,glow]) {
      const pieces=h.children.filter(m=>m.material===mat).map(m=>{
        m.updateMatrix();
        const geo=m.geometry.index?m.geometry.toNonIndexed():m.geometry;
        return geo.applyMatrix4(m.matrix);
      });
      const part=new THREE.Mesh(mergeGeometries(pieces),mat);
      part.position.copy(h.position); part.rotation.copy(h.rotation);
      part.castShadow=part.receiveShadow=true;
      scene.add(part);
    }
  }
}

export const CABINS = [[60, 21], [505, -22], [905, 23], [1180, -21]];
/** Collision circles for the cabins, and clearings so no tree grows through them. */
export const cabinSpots = () => [
  ...CABINS.map(([i, lat]) => {
    const k = track.wrap(i);
    return { x: track.x[k] - track.tz[k] * lat, z: track.z[k] + track.tx[k] * lat, r: 3.6, angle: -Math.atan2(track.tz[k], track.tx[k]) };
  }),
  ...VILLAGE.map(([x,z,angle])=>({x,z,angle,r:3.65})),
];

// Keep narrow access tracks clear without flattening their underlying terrain.
export function villagePasses() {
  const points=TRAILS.flatMap(line=>new THREE.CatmullRomCurve3(line.map(([x,z])=>new THREE.Vector3(x,0,z))).getPoints(140));
  const cells = new Map();
  const key=(x,z)=>Math.floor(x/12)*4096+Math.floor(z/12);
  for(const p of points) {
    for(let i=-1;i<=1;i++) for(let j=-1;j<=1;j++) {
      const k=key(p.x+i*12,p.z+j*12);
      if(!cells.has(k)) cells.set(k,[]);
      cells.get(k).push(p);
    }
  }
  return o=>cells.get(key(o.x,o.z))?.every(p=>(p.x-o.x)**2+(p.z-o.z)**2 > (4.4+o.r)**2) ?? true;
}
