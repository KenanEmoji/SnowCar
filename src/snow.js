// Ground: terrain, road ribbon, frozen lake. One snow shader drives effects 1-4 and 8.
import * as THREE from 'three';
import { fx } from './fx.js';
import { clamp, fbm2, GLSL_NOISE, noise2, smoothstep } from './noise.js';
import { DAY, SUN } from './sky.js';
import { coverU, GLSL_COVER, LAYER_VERTEX } from './snowcover.js';
import { baseHeight, heightFrom, LAKE, TRAILS, nearest, RIBBON_HALF, track, WORLD_SIZE } from './world.js';

function heightToNormal(size, height, strength) {
  const h = new Float32Array(size * size), data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) h[y * size + x] = height(x / size, y / size);
  const at = (x, y) => h[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const dx = (at(x + 1, y) - at(x - 1, y)) * strength, dy = (at(x, y + 1) - at(x, y - 1)) * strength;
    const l = 1 / Math.hypot(dx, dy, 1), o = (y * size + x) * 4;
    data[o] = (-dx * l * 0.5 + 0.5) * 255; data[o + 1] = (-dy * l * 0.5 + 0.5) * 255;
    data[o + 2] = (l * 0.5 + 0.5) * 255; data[o + 3] = clamp(at(x, y), 0, 1) * 255;
  }
  const t = new THREE.DataTexture(data, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true; t.anisotropy = 16; t.needsUpdate = true;
  return t;
}

/** Windblown snow, tileable. */
const snowNormal = () => heightToNormal(512, (u, v) => {
  const ripple = 0.5 + 0.5 * Math.sin((v * 12 + fbm2(u * 4, v * 4, 3, 4) * 2.2) * Math.PI * 2);
  return 0.5 + fbm2(u * 8, v * 8, 5, 8) * 0.55 + ripple * 0.09 + noise2(u * 128, v * 128, 128) * 0.035;
}, 9);

/** All-terrain tyre print: u across the rut, v along it. */
export const treadNormal = () => heightToNormal(256, (u, v) => {
  let h = 0.75;
  const edge = Math.min(u, 1 - u);
  if (edge < 0.08) return 0.75 + 0.3 * (edge / 0.08) * (1 - edge / 0.08) * 4;
  for (const [c, off, skew] of [[0.2, 0, 0.25], [0.38, 0.5, -0.3], [0.5, 0, 0.35], [0.62, 0.5, 0.3], [0.8, 0, -0.25]]) {
    const du = (u - c) / 0.075, t = (((v * 6 + off + (u - c) * skew * 8) % 1) + 1) % 1, dv = (t - 0.5) / 0.36;
    const d = Math.max(Math.abs(du), Math.abs(dv));
    h = Math.min(h, 0.75 - 0.6 * clamp((1.05 - d) * 5, 0, 1));
  }
  return h + noise2(u * 64, v * 64, 64) * 0.05;
}, 3.2);

/** Top-down helper map: R baked occlusion, G distance to road, B long tree shadows. */
function buildWorldMap(trees, rocks) {
  const S = 2048, k = S / WORLD_SIZE, to = (v) => (v + WORLD_SIZE / 2) * k;
  const layer = (draw) => {
    const c = document.createElement('canvas'); c.width = c.height = S;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.fillStyle = '#fff'; g.fillRect(0, 0, S, S); draw(g);
    return g.getImageData(0, 0, S, S).data;
  };
  const ao = layer((g) => {
    for (const o of [...trees, ...rocks]) {
      const r = (o.h ? 0.8 + o.h * 0.2 : o.r * 1.8) * k, x = to(o.x), y = to(o.z);
      const f = g.createRadialGradient(x, y, 0, x, y, r);
      f.addColorStop(0, 'rgba(0,0,0,.8)'); f.addColorStop(0.45, 'rgba(0,0,0,.38)'); f.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = f; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
  });
  const road = layer((g) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, S, S);
    g.lineJoin = 'round';
    for (let d = 12; d > 0; d -= 0.75) {
      const v = Math.round((1 - d / 12.75) * 255);
      g.strokeStyle = `rgb(${v},${v},${v})`; g.lineWidth = d * 2 * k;
      g.beginPath();
      for (let i = 0; i < track.count; i++) g.lineTo(to(track.x[i]), to(track.z[i]));
      g.closePath(); g.stroke();
    }
  });
  // The alpha channel stores packed snow under the village trails.
  const trails = layer(g => {
    g.fillStyle='#000'; g.fillRect(0,0,S,S);
    g.lineCap=g.lineJoin='round';
    for (const line of TRAILS) {
      const points = new THREE.CatmullRomCurve3(line.map(([x,z])=>new THREE.Vector3(x,0,z))).getPoints(400);
      for(const [offset,width,shade] of [[0,6.8,'#222'],[0,4.8,'#777'],[-0.8,0.56,'#fff'],[0.8,0.56,'#fff']]) {
        g.strokeStyle=shade; g.lineWidth=k*width;
        g.beginPath();
        points.forEach((p,i)=>{
          const a=points[Math.max(i-1,0)], b=points[Math.min(i+1,points.length-1)];
          const scale=offset/Math.hypot(b.x-a.x,b.z-a.z);
          g.lineTo(to(p.x-(b.z-a.z)*scale),to(p.z+(b.x-a.x)*scale));
        });
        g.stroke();
      }
    }
  });
  const shade = layer((g) => {
    const run = Math.hypot(SUN.x, SUN.z), sx = -SUN.x / run, sz = -SUN.z / run, tan = SUN.y / run;
    for (const o of trees) {
      const len = Math.min(48, (o.h * 0.9) / tan) * k, w = o.h * 0.15 * k, x = to(o.x), y = to(o.z);
      const f = g.createLinearGradient(x, y, x + sx * len, y + sz * len);
      f.addColorStop(0, 'rgba(0,0,0,.75)'); f.addColorStop(1, 'rgba(0,0,0,.1)');
      g.fillStyle = f; g.beginPath();
      g.moveTo(x - sz * w, y + sx * w); g.lineTo(x + sx * len, y + sz * len); g.lineTo(x + sz * w, y - sx * w); g.fill();
    }
    g.filter = 'blur(1.2px)'; g.drawImage(g.canvas, 0, 0); // one pass for all of them
  });
  const data = new Uint8Array(S * S * 4);
  for (let i = 0; i < S * S; i++) { data[i * 4] = ao[i * 4]; data[i * 4 + 1] = road[i * 4]; data[i * 4 + 2] = shade[i * 4]; data[i * 4 + 3] = trails[i * 4]; }
  const t = new THREE.DataTexture(data, S, S);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}

/** kind: 'land', 'road' or 'layer' (the fresh snow on top of both). */
function snowMaterial(shared, kind) {
  const road = kind === 'road', layer = kind === 'layer';
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6 });
  mat.defines = road ? { SC_ROAD: 1 } : layer ? { SC_LAYER: 1 } : {};
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared);
    if (layer) s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec3 vWN; varying float vLand; uniform vec2 uGrid; uniform float uWorldSize; uniform highp sampler2D tLand; uniform sampler2D tWorld;\n${GLSL_NOISE}${GLSL_COVER}`)
      .replace('#include <begin_vertex>', LAYER_VERTEX);
    else s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec3 vWN;\n#ifdef SC_ROAD\nattribute vec4 road; varying vec4 vRoad;\n#endif')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = position; vWN = normal;\n#ifdef SC_ROAD\nvRoad = road;\n#endif');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vW; varying vec3 vWN;
        #ifdef SC_ROAD
        varying vec4 vRoad; // lateral, along, tangent.xz
        #endif
        uniform float uNoise, uNormal, uRough, uAO, uShadow, uSSS, uSky, uDay;
        uniform sampler2D tSnow, tTread, tWorld;
        float gRut = 0.0, gPack = 0.0, gFresh = 0.0, gRock = 0.0, gN1 = 0.5, gN2 = 0.5; vec3 gWorld = vec3(1.0);
        ${GLSL_NOISE}${GLSL_COVER}
        #ifdef SC_LAYER
        varying float vLand;
        #endif
        vec2 gT = vec2(0.0); float gLoose = 0.0;
        float sparkle(vec2 c){ vec3 q = fract(vec3(mod(c, 1021.0).xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        const vec3 SC_SUN_DIR = vec3(${SUN.toArray().map((v) => v.toFixed(5)).join(',')});`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec2 p = vW.xz; float dist = length(vViewPosition);
          vec4 terrainData = texture2D(tWorld, p / ${WORLD_SIZE.toFixed(1)} + 0.5);
          gWorld = terrainData.rgb;
          gT = sc_tracks(p); gFresh = sc_cover() * (1.0 - gT.x);
          #ifdef SC_LAYER
            gLoose = sc_loose(p, terrainData, vLand) * sc_near(p); gFresh = 1.0;
            if (sc_height(gLoose, gT) < max(0.018, gLoose * 0.12)) discard; // pressed flat: the ground shows
          #else
            gLoose = sc_loose(p, terrainData, vW.y);
          #endif
          gN1 = sc_fbm(p * 0.09); gN2 = sc_fbm(p * 0.85 + gN1 * 3.0);
          float grain = mix(0.5, sc_noise(p * 38.0), smoothstep(26.0, 6.0, dist));
          vec3 snow = mix(vec3(0.70, 0.78, 0.90), vec3(0.93, 0.95, 0.98), smoothstep(0.25, 0.7, gN2 * 0.7 + gN1 * 0.4));
          snow *= 0.91 + 0.14 * grain;
          float path = terrainData.a * (1.0-smoothstep(730.,745.,max(abs(p.x),abs(p.y))));
          path *= 1.0 - gFresh;
          snow *= 1.0 - path * (.73 + .22 * gN2);
          gPack = path;
          gRut = smoothstep(.46,.78,path);
          #ifdef SC_ROAD
            float a = abs(vRoad.x);
            float wander = (sc_noise(vec2(vRoad.y * 0.05, 3.0)) - 0.5) * 0.7;
            float r1 = abs(abs(vRoad.x + wander) - 0.76), r2 = abs(abs(vRoad.x - wander * 2.2 + 0.5) - 0.8);
            gRut = max(smoothstep(0.24, 0.12, r1), 0.72 * smoothstep(0.2, 0.1, r2));
            gPack = smoothstep(5.3, 3.6, a + (gN2 - 0.5) * 1.8) * (1.0 - gFresh); gRut *= 1.0 - gFresh;
            snow = mix(snow, vec3(0.56, 0.61, 0.69) * (0.84 + 0.28 * gN2), gPack * 0.86);
            float dirt = smoothstep(0.55, 0.8, sc_fbm(vec2(vRoad.x * 1.4, vRoad.y * 0.12) + 5.0) + gRut * 0.12);
            snow = mix(snow, vec3(0.31, 0.28, 0.26), dirt * gPack * 0.5);
            snow = mix(snow, vec3(0.33, 0.40, 0.49), gRut * gPack * 0.66);
          #endif
          // pressed snow turns dense and blue, clods beside the track stay bright
          float press = gT.x * smoothstep(0.02, 0.12, gLoose);
          snow = mix(snow, vec3(0.55, 0.63, 0.75) * (0.88 + 0.24 * gN2), press * 0.62);
          snow *= 1.0 + 0.05 * gT.y * (1.0 - gT.x);
          gPack = max(gPack, press * 0.75);
          float steep = 1.0 - normalize(vWN).y;
          float streak = sc_fbm(vec2(vW.x + vW.z, vW.y * 0.35) * 0.045) - 0.45 + (gN2 - 0.5) * 0.35 * smoothstep(260.0, 60.0, dist);
          gRock = smoothstep(0.20, 0.31, steep + streak * 0.42) * smoothstep(10.0, 34.0, vW.y);
          snow = mix(snow, vec3(0.13, 0.125, 0.14) * (0.6 + gN2), gRock * 0.9);
          diffuseColor.rgb = mix(vec3(0.86), snow, uNoise);
        }`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness;
        {
          float ice = gRut * gPack * smoothstep(0.3, 0.62, sc_noise(vW.xz * 0.35) * 0.6 + gN2 * 0.5);
          float r = mix(0.93, 0.6, gPack * 0.55);
          r = mix(r, 0.13 + 0.12 * gN2, ice);
          roughnessFactor = mix(0.62, r, uRough);
        }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          float dist = length(vViewPosition);
          vec3 wn = normalize(vWN); vec2 p = vW.xz;
          vec3 n1 = texture2D(tSnow, p / 7.3).xyz * 2.0 - 1.0, n2 = texture2D(tSnow, p.yx / 1.9 + 0.3).xyz * 2.0 - 1.0;
          vec2 d = n1.xy * 0.75 + n2.xy * 0.42 * smoothstep(60.0, 12.0, dist);
          d *= mix(1.0, 0.45, gPack);
          #ifdef SC_ROAD
            vec2 tan2 = normalize(vRoad.zw), lat2 = vec2(-tan2.y, tan2.x);
            float wander = (sc_noise(vec2(vRoad.y * 0.05, 3.0)) - 0.5) * 0.7;
            float l1 = vRoad.x + wander, l2 = vRoad.x - wander * 2.2 + 0.5;
            float e1 = abs(l1) - 0.76, e2 = abs(l2) - 0.8;
            vec2 uv1 = vec2(e1 / 0.44 + 0.5, vRoad.y / 1.1), uv2 = vec2(e2 / 0.38 + 0.5, vRoad.y / 1.1 + 0.37);
            vec2 t1 = texture2D(tTread, uv1).xy * 2.0 - 1.0, t2 = texture2D(tTread, uv2).xy * 2.0 - 1.0;
            float m1 = step(abs(e1), 0.22), m2 = step(abs(e2), 0.19) * (1.0 - m1);
            float keep = smoothstep(0.2, 0.55, sc_noise(vec2(vRoad.y * 0.13, 8.0))) * smoothstep(95.0, 25.0, dist) * (1.0 - gFresh);
            vec2 t = t1 * m1 + t2 * m2 * 0.7;
            d = mix(d, vec2(0.0), (m1 + m2) * 0.65) + (lat2 * t.x * sign(vRoad.x) + tan2 * t.y) * keep * 1.15;
          #endif
          wn = normalize(wn + vec3(d.x, 0.0, d.y) * 0.62 * uNormal);
          { // walls of the wheel marks
            float e = 0.047, k = smoothstep(46.0, 26.0, dist);
            if (k > 0.0) {
              vec2 g = vec2(sc_height(gLoose, sc_tracks(p + vec2(e, 0.0))) - sc_height(gLoose, sc_tracks(p - vec2(e, 0.0))), sc_height(gLoose, sc_tracks(p + vec2(0.0, e))) - sc_height(gLoose, sc_tracks(p - vec2(0.0, e)))) / (2.0 * e);
              wn = normalize(wn - vec3(g.x, 0.0, g.y) * k * min(1.0, 1.6 / (length(g) + 0.001)));
            }
          }
          normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz);
        }`)
      .replace('#include <aomap_fragment>', `
        {
          float far = smoothstep(62.0, 88.0, length(vViewPosition));
          reflectedLight.directDiffuse *= mix(1.0, gWorld.b, far * uShadow);
          float ao = mix(1.0, gWorld.r * (1.0 - 0.42 * gT.x * smoothstep(0.03, 0.3, gLoose)), uAO);
          reflectedLight.indirectDiffuse *= ao; reflectedLight.indirectSpecular *= ao;
          reflectedLight.directDiffuse *= mix(1.0, ao, 0.35);
          vec3 wn = normalize((vec4(normal, 0.0) * viewMatrix).xyz);
          vec3 view = normalize((vec4(-normalize(vViewPosition), 0.0) * viewMatrix).xyz);
          float ndl = dot(wn, SC_SUN_DIR), through = pow(max(dot(view, SC_SUN_DIR), 0.0), 3.0);
          float lit = clamp(dot(reflectedLight.directDiffuse, vec3(0.4)) * 2.2, 0.0, 1.0);
          float soft = (1.0 - gRock) * (1.0 - 0.6 * gPack) * uSSS * uNoise;
          // light bleeding past the terminator, and forward scatter through thin banks
          vec3 wrap = vec3(1.0, 0.50, 0.32) * smoothstep(-0.5, 0.12, ndl) * smoothstep(0.42, 0.0, ndl) * 0.20;
          vec3 glow = vec3(1.0, 0.56, 0.30) * through * (0.16 + 0.75 * lit) * smoothstep(0.55, 0.0, abs(wn.y - 0.55) );
          vec3 deep = vec3(0.10, 0.20, 0.42) * (1.0 - lit) * 0.24 * ao;
          reflectedLight.indirectDiffuse += (wrap + glow * 0.8 + deep) * soft * uSky * uDay;
          // sparkle
          vec2 cell = floor(vW.xz * 90.0);
          float h = sparkle(cell), tw = sparkle(cell + floor(view.xz * 40.0) + 7.0);
          float sp = step(0.9965, h) * step(0.55, tw) * smoothstep(22.0, 4.0, length(vViewPosition));
          totalEmissiveRadiance += vec3(1.0, 0.86, 0.7) * sp * lit * 5.0 * uNoise * uRough * (1.0 - gRock);
        }`);
  };
  mat.customProgramCacheKey = () => `snow-${kind}`;
  return mat;
}

function gridMesh(nx, nz, at, mat, normalAt) {
  const pos = new Float32Array((nx + 1) * (nz + 1) * 3), idx = [];
  for (let i = 0, o = 0; i <= nx; i++) for (let j = 0; j <= nz; j++, o += 3) pos.set(at(i, j), o);
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
    const a = i * (nz + 1) + j, b = a + nz + 1;
    idx.push(a, a + 1, b, b, a + 1, b + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  if (normalAt) {
    const nor = new Float32Array(pos.length);
    for (let i = 0, o = 0; i <= nx; i++) for (let j = 0; j <= nz; j++, o += 3) nor.set(normalAt(i, j), o);
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  } else g.computeVertexNormals();
  const m = new THREE.Mesh(g, mat);
  m.receiveShadow = true;
  return m;
}

export function buildGround(scene, trees, rocks) {
  const tWorld = buildWorldMap(trees, rocks), tSnow = snowNormal(), tTread = treadNormal();
  const shared = {
    uNoise: fx.noise, uNormal: fx.normal, uRough: fx.rough, uAO: fx.ao, uShadow: fx.shadow, uSSS: fx.sss, uSky: fx.sky, uDay: DAY,
    ...coverU, uWorldSize: { value: WORLD_SIZE }, tWorld: { value: tWorld }, tSnow: { value: tSnow }, tTread: { value: tTread },
  };
  const group = new THREE.Group();
  scene.add(group);

  // terrain
  const N = 480, cell = WORLD_SIZE / N, half = WORLD_SIZE / 2, H = new Float32Array((N + 1) ** 2);
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    const x = i * cell - half, z = j * cell - half, q = nearest(x, z);
    H[i * (N + 1) + j] = heightFrom(x, z, q) - (q.dist < 9.8 ? 1.3 : 0);
  }
  const h = (i, j) => H[clamp(i, 0, N) * (N + 1) + clamp(j, 0, N)];
  const terrain = snowMaterial(shared, 'land'), C = 8, per = N / C;
  for (let a = 0; a < C; a++) for (let b = 0; b < C; b++) {
    group.add(gridMesh(per, per, (i, j) => {
      const I = a * per + i, J = b * per + j;
      return [I * cell - half, h(I, J), J * cell - half];
    }, terrain, (i, j) => {
      const I = a * per + i, J = b * per + j;
      const nx = h(I - 1, J) - h(I + 1, J), nz = h(I, J - 1) - h(I, J + 1), l = Math.hypot(nx, nz, 2 * cell);
      return [nx / l, (2 * cell) / l, nz / l];
    }));
  }
  // far mountains
  const RINGS = 118, SEG = 580;
  group.add(gridMesh(SEG, RINGS, (i, j) => {
    const a = -(i % SEG) / SEG * Math.PI * 2, t = j / RINGS;
    // Start around the square boundary so distant ridges never cover the drivable corners.
    const edge = (half - 12) / Math.max(Math.abs(Math.cos(a)), Math.abs(Math.sin(a)));
    const r = edge + (3000-edge)*t**1.4;
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
    const ridge = Math.max(0, 1 - Math.abs(fbm2(x / 900 + 4, z / 900, 5)) * 1.55);
    const toSun = Math.max(0, (x * SUN.x + z * SUN.z) / (r * Math.hypot(SUN.x, SUN.z))); // keep the sunset open
    const peaks = (40 + ridge ** 2.3 * 590 + fbm2(x / 190, z / 190, 4) * 60) * smoothstep(0.02, 0.7, t) * (1 - 0.44 * toSun ** 5);
    return [x, baseHeight(x, z) * (1 - t * 0.5) + peaks - 8*(1-smoothstep(0,0.06,t)), z];
  }, terrain));

  // road ribbon with real cross-section
  const LAT = [0, 0.4, 0.58, 0.7, 0.82, 1.0, 1.2, 2.2, 3.4, 4.6, 5.2, 5.6, 6.0, 6.4, 6.8, 7.2, 7.7, 8.3, 9.2, 10.4, 12, RIBBON_HALF];
  const lats = [...LAT.slice(1).reverse().map((v) => -v), ...LAT], L = lats.length - 1;
  const roadMat = snowMaterial(shared, 'road'), t = track, parts = 14;
  for (let p = 0; p < parts; p++) {
    const i0 = Math.floor((p * t.count) / parts), i1 = Math.floor(((p + 1) * t.count) / parts);
    const point = (i, j) => {
      const k = t.wrap(i), l = lats[j];
      const x = t.x[k] - t.tz[k] * l, z = t.z[k] + t.tx[k] * l;
      const y = heightFrom(x, z, { y: t.y[k], dist: Math.abs(l), lat: l, s: k * t.step, lake: t.lake[k] });
      return [x, y - (j === 0 || j === L ? 0.7 : 0), z];
    };
    const m = gridMesh(i1 - i0, L, (i, j) => point(i0 + i, j), roadMat, (i, j) => {
      const a = point(i0 + i + 1, j), b = point(i0 + i - 1, j), c = point(i0 + i, Math.min(L - 1, j + 1)), d = point(i0 + i, Math.max(1, j - 1));
      const u = [a[0] - b[0], a[1] - b[1], a[2] - b[2]], v = [c[0] - d[0], c[1] - d[1], c[2] - d[2]];
      const n = [v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]], l = Math.hypot(...n) || 1;
      return n.map((q) => q / l);
    });
    const road = new Float32Array((i1 - i0 + 1) * (L + 1) * 4);
    for (let i = 0, o = 0; i <= i1 - i0; i++) for (let j = 0; j <= L; j++, o += 4) {
      const k = t.wrap(i0 + i);
      road.set([lats[j], (i0 + i) * t.step, t.tx[k], t.tz[k]], o);
    }
    m.geometry.setAttribute('road', new THREE.BufferAttribute(road, 4));
    group.add(m);
  }
  return { group, shared, terrain: H, layerMaterial: snowMaterial(shared, 'layer') };
}

// ---------- frozen lake with a planar reflection

export function buildLake(scene, shared) {
  const target = new THREE.WebGLRenderTarget(1024, 576, { type: THREE.HalfFloatType, samples: 2 });
  const matrix = new THREE.Matrix4();
  const mat = new THREE.MeshStandardMaterial({ color: 0x9fb4c4, roughness: 0.25 });
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared, { tMirror: { value: target.texture }, uMirror: { value: matrix }, uReflect: fx.reflect });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW; varying vec4 vM; uniform mat4 uMirror;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec4 wp = modelMatrix * vec4(position, 1.0); vW = wp.xyz; vM = uMirror * wp;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vW; varying vec4 vM;
        uniform float uNoise, uNormal, uRough, uAO, uReflect, uShadow; uniform sampler2D tMirror, tSnow, tWorld;
        float gDrift = 0.0, gCrack = 0.0; vec3 gWorld = vec3(1.0);
        ${GLSL_NOISE}${GLSL_COVER}
        vec2 cracks(vec2 p){ // distance to the borders of jittered cells
          vec2 n = floor(p), f = fract(p); float a = 8.0, b = 8.0;
          for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j)), o = vec2(sc_hash(n + g), sc_hash(n + g + 31.7));
            float d = length(g + o - f); if (d < a) { b = a; a = d; } else if (d < b) b = d;
          }
          return vec2(b - a, a);
        }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec2 p = vW.xz; gWorld = texture2D(tWorld, p / ${WORLD_SIZE.toFixed(1)} + 0.5).rgb;
          float lane = smoothstep(0.45, 0.72, gWorld.g), berm = smoothstep(0.36, 0.44, gWorld.g) * smoothstep(0.56, 0.46, gWorld.g);
          float n = sc_fbm(p * vec2(0.05, 0.09) + 3.0), m = sc_fbm(p * 0.7);
          gDrift = smoothstep(0.50, 0.66, n + (m - 0.5) * 0.35 - lane * 0.22 + berm * 0.10);
          { float c = sc_cover(), t = sc_tracks(p).x; gDrift = mix(gDrift, 0.93 + 0.07 * m, c) * (1.0 - 0.8 * t * c); }
          vec2 q = p + (vec2(sc_noise(p * 0.8), sc_noise(p * 0.8 + 9.0)) - 0.5) * 1.5;
          float px = length(vViewPosition) * 0.0011;
          float k1 = cracks(q * 0.13).x / 0.13, k2 = cracks(q * 0.42 + 4.0).x / 0.42, breaks = smoothstep(0.35, 0.6, sc_noise(p * 0.31));
          float c1 = smoothstep(0.045 + px, 0.0, k1) + 0.22 * smoothstep(0.5, 0.0, k1), c2 = smoothstep(0.03 + px, 0.0, k2) * breaks;
          gCrack = min(1.0, max(c1, c2 * 0.7)) * smoothstep(120.0, 30.0, length(vViewPosition));
          vec3 ice = mix(vec3(0.035, 0.085, 0.125), vec3(0.10, 0.19, 0.25), sc_fbm(p * 0.22));
          ice = mix(ice, vec3(0.55, 0.68, 0.76), gCrack * 0.55);
          ice += smoothstep(0.72, 0.9, sc_noise(p * 9.0)) * 0.05;
          vec3 c = mix(ice, vec3(0.80, 0.86, 0.94) * (0.86 + 0.2 * m), gDrift);
          diffuseColor.rgb = mix(vec3(0.62, 0.70, 0.76), c, uNoise);
        }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.55, mix(0.07 + gCrack * 0.3, 0.92, gDrift), uRough);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        vec2 bump = (texture2D(tSnow, vW.xz / 5.0).xy * 2.0 - 1.0) * mix(0.012, 0.4, gDrift) + (texture2D(tSnow, vW.zx / 0.9).xy * 2.0 - 1.0) * 0.012;
        normal = normalize((viewMatrix * vec4(normalize(vec3(bump.x * uNormal, 1.0, bump.y * uNormal)), 0.0)).xyz);`)
      .replace('#include <aomap_fragment>', `
        reflectedLight.indirectDiffuse *= mix(1.0, gWorld.r, uAO);
        reflectedLight.directDiffuse *= mix(1.0, gWorld.b, smoothstep(62.0, 88.0, length(vViewPosition)) * uShadow);`)
      .replace('#include <opaque_fragment>', `
        {
          vec2 uv = vM.xy / vM.w + bump * uNormal * 0.35;
          float fres = 0.20 + 0.80 * pow(1.0 - clamp(dot(normalize(vViewPosition), normal), 0.0, 1.0), 3.0);
          float blur = 0.0016 + 0.004 * (1.0 - uRough);
          vec3 r = texture2D(tMirror, uv).rgb * 0.4;
          r += texture2D(tMirror, uv + vec2(0.0, blur)).rgb * 0.2 + texture2D(tMirror, uv - vec2(0.0, blur)).rgb * 0.2;
          r += texture2D(tMirror, uv + vec2(blur * 0.5, blur * 2.2)).rgb * 0.1 + texture2D(tMirror, uv - vec2(blur * 0.5, blur * 2.2)).rgb * 0.1;
          float k = (1.0-smoothstep(350.,520.,cameraPosition.y)) * fres * (1.0 - gDrift) * (1.0 - gCrack * 0.5) * uReflect;
          outgoingLight = mix(outgoingLight, r, k);
        }
        #include <opaque_fragment>`);
  };
  const lake = new THREE.Mesh(new THREE.PlaneGeometry(520, 570, 1, 1).rotateX(-Math.PI / 2), mat);
  lake.position.set(LAKE.x, LAKE.y, -57);
  lake.receiveShadow = true;
  scene.add(lake);

  const cam = new THREE.PerspectiveCamera(), pos = new THREE.Vector3(), look = new THREE.Vector3(), view = new THREE.Vector3();
  const plane = new THREE.Plane(), clip = new THREE.Vector4(), q = new THREE.Vector4(), rot = new THREE.Matrix4();
  const sphere = new THREE.Sphere(lake.position.clone(), 360), frustum = new THREE.Frustum(), pv = new THREE.Matrix4();
  return {
    mesh: lake, target,
    render(renderer, camera) {
      if (fx.reflect.value < 0.01) return false;
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
      pos.setFromMatrixPosition(camera.matrixWorld);
      if (!frustum.intersectsSphere(sphere) || pos.distanceTo(lake.position) > 545 || pos.y < 0.05) return false;
      rot.extractRotation(camera.matrixWorld);
      look.set(0, 0, -1).applyMatrix4(rot).add(pos);
      cam.up.set(0, 1, 0).applyMatrix4(rot); cam.up.y *= -1;
      cam.position.set(pos.x, -pos.y, pos.z);
      cam.lookAt(look.x, -look.y, look.z);
      cam.near = camera.near; cam.far = camera.far;
      cam.updateMatrixWorld();
      cam.projectionMatrix.copy(camera.projectionMatrix);
      matrix.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
      matrix.multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
      // oblique near plane keeps anything under the ice out of the mirror
      plane.set(view.set(0, 1, 0), 0.02).applyMatrix4(cam.matrixWorldInverse);
      clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
      const m = cam.projectionMatrix, e = m.elements;
      q.set((Math.sign(clip.x) + e[8]) / e[0], (Math.sign(clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
      clip.multiplyScalar(2 / clip.dot(q));
      e[2] = clip.x; e[6] = clip.y; e[10] = clip.z + 1; e[14] = clip.w;
      lake.visible = false;
      const old = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate;
      renderer.shadowMap.autoUpdate = false;
      renderer.setRenderTarget(target); renderer.clear();
      renderer.render(scene, cam);
      renderer.setRenderTarget(old);
      renderer.shadowMap.autoUpdate = auto;
      lake.visible = true;
      return true;
    },
  };
}
