// Cabin surfaces: sunlight that really enters through the windows, reflections that only
// see the sky through glass, baked occlusion and fine leather, fabric or plastic grain.
import * as THREE from 'three';
import { fx } from './fx.js';
import { clamp, noise2 } from './noise.js';
import { REAR_WINDOW, SIDE_WINDOWS, WINDSHIELD } from './niva-shell.js';

const v2 = (p) => `vec2(${p[0].toFixed(4)}, ${p[1].toFixed(4)})`;
const quad = (q) => q.map(v2).join(', ');

export const cabinU = {
  uBodyM: { value: new THREE.Matrix4() }, uBodyInv: { value: new THREE.Matrix4() }, uSunB: { value: new THREE.Vector3(0, 1, 0) },
  uCabAO: fx.ao, uCabGrain: fx.normal, uCabRough: fx.rough, uCabSky: fx.sky, uCabNight: { value: 0 }, tGrain: { value: null },
};

export const GLSL_CABIN = /* glsl */ `
uniform mat4 uBodyM; uniform vec3 uSunB; uniform float uCabAO, uCabGrain, uCabRough, uCabSky, uCabNight;
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
#endif
float cab_quad(vec2 p, vec2 a, vec2 b, vec2 c, vec2 d){
  vec2 e = b - a; float r = (e.x*(p.y-a.y) - e.y*(p.x-a.x)) / length(e);
  e = c - b; r = min(r, (e.x*(p.y-b.y) - e.y*(p.x-b.x)) / length(e));
  e = d - c; r = min(r, (e.x*(p.y-c.y) - e.y*(p.x-c.x)) / length(e));
  e = a - d; return min(r, (e.x*(p.y-d.y) - e.y*(p.x-d.x)) / length(e));
}
// How much of the ray leaves through a window. q is where it leaves the cabin.
float cab_window(vec3 p, vec3 d, float blur, out vec3 q){
  float s = d.z < 0.0 ? -1.0 : 1.0;
  float side = (0.745 - (p.y - 1.2) * 0.33 - s * p.z) / max(s * d.z + 0.33 * d.y, 1e-4);
  float nf = 0.682 * d.x + 0.732 * d.y, front = nf > 1e-4 ? (1.288 - 0.682 * p.x - 0.732 * p.y) / nf : 1e4;
  float nr = -0.892 * d.x + 0.452 * d.y, rear = nr > 1e-4 ? (1.998 + 0.892 * p.x - 0.452 * p.y) / nr : 1e4;
  float roof = d.y > 1e-4 ? (1.63 - p.y) / d.y : 1e4;
  side = side < 0.0 ? 1e4 : side; front = max(front, 0.0); rear = max(rear, 0.0);
  float t = min(min(side, front), min(rear, roof)); q = p + d * t;
  if (t > 9.0 || t == roof) return 0.0;
  float e;
  if (t == side) e = max(cab_quad(q.xy, ${quad(SIDE_WINDOWS.door)}), cab_quad(q.xy, ${quad(SIDE_WINDOWS.quarter)}));
  else if (t == front) e = cab_quad(q.zy, ${quad(WINDSHIELD)});
  else e = cab_quad(q.zy, ${quad(REAR_WINDOW)});
  float w = blur * (0.25 + t);
  return smoothstep(-w, w, e - 0.012);
}
float cab_sun(vec3 p){
  vec3 q; float lit = cab_window(p, uSunB, 0.016, q);
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
  if (lit > 0.001) { // trees outside still shade the cabin
    vec4 sc = directionalShadowMatrix[0] * uBodyM * vec4(q + uSunB * 0.16, 1.0);
    lit *= getShadow(directionalShadowMap[0], directionalLightShadows[0].shadowMapSize, directionalLightShadows[0].shadowIntensity, directionalLightShadows[0].shadowBias, 2.5, sc);
  }
  #endif
  return lit;
}`;

const LIGHTS = THREE.ShaderChunk.lights_fragment_begin;
const DIR = 'directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ]';
if (!LIGHTS.includes(DIR) || !LIGHTS.includes('getPointLightInfo( pointLight, geometryPosition, directLight );')) throw new Error('three.js light chunk changed: update cabin-material.js');

/** Light loop for surfaces that are inside. `inside` is a GLSL float: 1 in the cabin, 0 outside. */
export const CABIN_LIGHT = (inside) => {
  let s = LIGHTS.replace('getPointLightInfo( pointLight, geometryPosition, directLight );', `getPointLightInfo( pointLight, geometryPosition, directLight ); directLight.color *= 1.0 - ${inside};`)
    .replace('getSpotLightInfo( spotLight, geometryPosition, directLight );', `getSpotLightInfo( spotLight, geometryPosition, directLight ); directLight.color *= 1.0 - ${inside};`);
  const at = s.indexOf(DIR), end = s.indexOf(';', at) + 1;
  return `${s.slice(0, at)}{ float scOut = ${s.slice(at, end).replace('directLight.color *=', '').replace(';', '')}; directLight.color *= mix(scOut, scCabin, ${inside}); }${s.slice(end)}`;
};

/** Only the sun reaches a surface that is always inside: lamp loops are removed, not multiplied by zero. */
const SUN_ONLY = (() => {
  let s = CABIN_LIGHT('1.0');
  for (const kind of ['POINT', 'SPOT']) {
    const head = `#if ( NUM_${kind}_LIGHTS > 0 ) && defined( RE_Direct )`;
    if (!s.includes(head)) throw new Error('three.js light chunk changed: update cabin-material.js');
    s = s.replace(head, '#if 0');
  }
  return s;
})();

function grainTexture() {
  const S = 512, N = 26, data = new Uint8Array(S * S * 4);
  const cell = (i, j, k) => { const a = ((i % N) + N) % N, b = ((j % N) + N) % N; return noise2(a * 7.13 + k * 31.7 + 0.5, b * 5.71 + k * 11.3 + 0.5) * 0.5 + 0.5; };
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const u = (x / S) * N, v = (y / S) * N, ci = Math.floor(u), cj = Math.floor(v);
    let a = 9, b = 9;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const dx = ci + i + cell(ci + i, cj + j, 1) - u, dy = cj + j + cell(ci + i, cj + j, 2) - v, d = dx * dx + dy * dy;
      if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    const crease = clamp((Math.sqrt(b) - Math.sqrt(a)) * 3.4, 0, 1), fine = noise2((x / S) * 128, (y / S) * 128, 128) * 0.5 + 0.5;
    const o = (y * S + x) * 4;
    data[o] = (0.82 * Math.sqrt(crease) + 0.18 * fine) * 255; // leather
    data[o + 1] = fine * 255; // moulded plastic
    data[o + 2] = (0.5 + 0.5 * Math.sin((x / S) * Math.PI * 2 * 64) * Math.sin((y / S) * Math.PI * 2 * 64)) * 255; // weave
    data[o + 3] = 255;
  }
  const t = new THREE.DataTexture(data, S, S);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}

/**
 * Standard material for anything inside the car.
 * grain: [channel, repeats per metre, depth in mm]. glsl: extra code that may edit diffuseColor, cRough and cBump.
 */
export function cabinMaterial({ grain = ['g', 9, 0.05], glsl = '', pars = '', attributes = '', varyings = '', key = '', ...o } = {}) {
  cabinU.tGrain.value ??= grainTexture();
  const mat = new (o.clearcoat ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)(o);
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, cabinU);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nattribute float ao; ${attributes} uniform mat4 uBodyInv; varying float vAo; varying vec3 vCab, vRest, vRestN;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvAo = ao; vRest = position; vRestN = normal; ${varyings}`)
      .replace('#include <project_vertex>', '#include <project_vertex>\nvCab = (uBodyInv * modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying float vAo; varying vec3 vCab, vRest, vRestN; uniform sampler2D tGrain; ${pars}\nfloat cRough = 0.0, cBump = 0.0, scCabin = 1.0;`)
      .replace('void main() {', `${GLSL_CABIN}
        vec2 cab_uv(vec3 p, vec3 n){ vec3 a = abs(n); return a.x > a.y && a.x > a.z ? p.zy : (a.y > a.z ? p.xz : p.xy); }
        void main() {`)
      .replace('#include <color_fragment>', `#include <color_fragment>\ncRough = roughness;\n${glsl}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(0.6, clamp(cRough, 0.03, 1.0), uCabRough);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          vec2 guv = cab_uv(vRest, vRestN) * ${grain[1].toFixed(2)};
          float h = texture2D(tGrain, guv).${grain[0]} * ${(grain[2] * 0.001).toFixed(7)} + cBump;
          vec2 dh = vec2(texture2D(tGrain, guv + dFdx(guv)).${grain[0]}, texture2D(tGrain, guv + dFdy(guv)).${grain[0]}) * ${(grain[2] * 0.001).toFixed(7)} + cBump + vec2(dFdx(cBump), dFdy(cBump)) - h;
          vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx);
          float det = dot(sx, r1) * faceDirection;
          normal = normalize(abs(det) * normal - sign(det) * (clamp(dh.x, -4e-4, 4e-4) * r1 + clamp(dh.y, -4e-4, 4e-4) * r2) * uCabGrain);
        }`)
      .replace('#include <lights_fragment_begin>', `scCabin = cab_sun(vCab);\n${SUN_ONLY}`)
      .replace('#include <aomap_fragment>', `
        {
          vec3 bn = normalize((vec4(normal, 0.0) * viewMatrix * uBodyM).xyz);
          vec3 bv = normalize((vec4(normalize(vViewPosition), 0.0) * viewMatrix * uBodyM).xyz);
          vec3 q; float ao = mix(1.0, vAo, uCabAO);
          // daylight falls off below the window line; walls facing the glass get the most
          float level = smoothstep(0.62, 1.32, vCab.y), open = 0.5 + 0.5 * bn.y;
          float day = mix(1.75, 2.35, level) * mix(0.72, 1.0, open); // snow outside throws a lot of light in
          reflectedLight.indirectDiffuse *= day * ao;
          float see = cab_window(vCab, reflect(-bv, bn), 0.03 + roughnessFactor * 0.9, q);
          reflectedLight.indirectSpecular *= mix(0.5, 1.15, see) * mix(0.75, 1.0, level) * ao;
          reflectedLight.directDiffuse *= mix(1.0, ao, 0.4);
          if (uCabNight > 0.01) { // instrument and radio lighting, plus headlight bounce off the snow
            vec3 a = vec3(0.24, 1.12, -0.33) - vCab, b = vec3(0.20, 0.89, 0.05) - vCab; float da = dot(a, a), db = dot(b, b);
            vec3 e = vec3(1.0, 0.74, 0.46) * 3.4 * max(0.12, dot(bn, a) / sqrt(da)) / (1.0 + da * 55.0) + vec3(0.40, 0.70, 1.0) * 0.85 * max(0.1, dot(bn, b) / sqrt(db)) / (1.0 + db * 90.0);
            e += vec3(0.66, 0.70, 0.78) * 0.60 * (0.35 + 0.65 * level) * (0.4 + 0.6 * max(bn.x, 0.0) + 0.3 * max(-bn.y, 0.0));
            reflectedLight.indirectDiffuse += diffuseColor.rgb * e * ao * uCabNight;
          }
        }`);
  };
  mat.customProgramCacheKey = () => `cabin${key}|${grain.join()}|${glsl.length}|${pars.length}`;
  return mat;
}
