// Procedural evening sky (rendered to an HDR environment), sun and direction-tinted fog.
import * as THREE from 'three';
import { fx } from './fx.js';
import { GLSL_NOISE } from './noise.js';

export const SUN = new THREE.Vector3(0.62, 0.2, -0.76).normalize();
const v3 = (v) => `vec3(${v.x.toFixed(5)}, ${v.y.toFixed(5)}, ${v.z.toFixed(5)})`;
/** 1 by day, close to 0 at night. Shaders with baked-in light colours multiply by this. */
export const DAY = { value: 1 };
const NIGHT = { value: 0 }, NIGHT_FOG = new THREE.Color(0.026, 0.038, 0.070);
export const FLAT_SKY = new THREE.Color(0.7, 0.73, 0.76);

export const GLSL_SKY = /* glsl */ `
const vec3 SC_SUN = ${v3(SUN)};
vec3 sc_horizon(vec3 d){
  float side = dot(normalize(d.xz + 1e-5), normalize(SC_SUN.xz)) * 0.5 + 0.5;
  vec3 away = vec3(0.34, 0.37, 0.52), near = vec3(1.02, 0.56, 0.30);
  return mix(away, near, pow(clamp(side, 0.0, 1.0), 2.6));
}
vec3 sc_sky(vec3 d){
  float h = max(d.y, 0.0), mu = max(dot(d, SC_SUN), 0.0);
  vec3 col = mix(sc_horizon(d), vec3(0.30, 0.36, 0.56), smoothstep(0.0, 0.26, h));
  col = mix(col, vec3(0.075, 0.13, 0.31), smoothstep(0.12, 0.85, h));
  col += vec3(1.0, 0.46, 0.18) * (pow(mu, 7.0) * 0.42 + pow(mu, 60.0) * 1.3);
  if (d.y < 0.0) col = mix(col, vec3(0.34, 0.38, 0.50), smoothstep(0.0, -0.25, d.y));
  return col;
}`;

// Every material gets fog that matches the sky behind it.
// Fog.near carries the "HDRI sky" amount (0..1) and night on top of it (1..2), Fog.far the distance scale.
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vFogView;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogView = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG\nuniform vec3 fogColor; uniform float fogNear, fogFar; varying vec3 vFogView;\n${GLSL_SKY}\n#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
{
  vec3 fd = normalize((vec4(normalize(vFogView), 0.0) * viewMatrix).xyz);
  float f = 1.0 - exp(-pow(length(vFogView) / fogFar, 1.3));
  vec3 fc = mix(fogColor, sc_sky(normalize(vec3(fd.x, max(fd.y, 0.015), fd.z))) * 0.92, min(fogNear, 1.0));
  fc = mix(fc, fogColor, clamp(fogNear - 1.0, 0.0, 1.0));
  gl_FragColor.rgb = mix(gl_FragColor.rgb, fc, f);
}
#endif`;

const skyMaterial = (disc) => new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  uniforms: { uNight: disc ? NIGHT : { value: 0 }, uStorm: { value: 0 }, uSky: disc ? fx.sky : { value: 1 }, uFlat: { value: FLAT_SKY }, uTime: { value: 0 } },
  vertexShader: `varying vec3 vDir; void main(){ vDir = (modelMatrix * vec4(position, 0.0)).xyz;
    vec4 p = projectionMatrix * viewMatrix * vec4(cameraPosition + position, 1.0); gl_Position = p; }`,
  fragmentShader: `${GLSL_NOISE}${GLSL_SKY}
    varying vec3 vDir; uniform float uSky, uTime, uStorm, uNight; uniform vec3 uFlat;
    // stars on a grid of directions, a few bright ones, slow twinkle
    vec3 stars(vec3 d){
      vec3 s = vec3(0.0); vec2 p = vec2(atan(d.z, d.x) * 60.0, asin(clamp(d.y, -1.0, 1.0)) * 70.0);
      for (int k = 0; k < 2; k++) { vec2 c = floor(p), f = fract(p) - 0.5; float h = sc_hash(c + float(k) * 71.0), a = sc_hash(c.yx + 13.0);
        vec2 o = (vec2(a, sc_hash(c + 5.0)) - 0.5) * 0.7; float r = length((f - o) * vec2(cos(asin(clamp(d.y, 0.0, 1.0))), 1.0));
        s += mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.86, 0.7), a) * step(0.72, h) * smoothstep(0.085, 0.0, r) * pow(h, 9.0) * (0.75 + 0.25 * sin(uTime * (1.5 + a * 3.0) + h * 60.0)); p = p * 1.7 + 9.0; }
      return s;
    }
    void main(){
      vec3 d = normalize(vDir); vec3 c = sc_sky(d);
      if (d.y > 0.0) {
        vec2 p = d.xz / (d.y + 0.16);
        float n = sc_fbm(p * vec2(0.9, 1.9) + uTime * 0.004 + sc_fbm(p * 1.3) * 0.9);
        float wisps = sc_fbm(p * vec2(2.2, 7.0) + 9.0);
        float m = smoothstep(0.42, 0.78, n * 0.8 + wisps * 0.28) * smoothstep(0.02, 0.16, d.y) * 0.85;
        float mu = max(dot(d, SC_SUN), 0.0);
        vec3 lit = mix(vec3(0.46, 0.38, 0.50), vec3(1.55, 0.72, 0.36), pow(mu, 3.0));
        c = mix(c, lit, m * (1.0 - 0.45 * smoothstep(0.3, 0.9, d.y)));
      }
      ${disc ? 'float mu2 = dot(d, SC_SUN); c += vec3(1.0, 0.62, 0.32) * (smoothstep(0.99955, 0.9998, mu2) * 42.0 + pow(max(mu2, 0.0), 900.0) * 3.0);' : ''}
      if (uNight > 0.001) {
        float mu3 = max(dot(d, SC_SUN), 0.0), h3 = max(d.y, 0.0);
        vec3 n = mix(vec3(0.026, 0.038, 0.070), vec3(0.0055, 0.0095, 0.026), smoothstep(0.0, 0.55, h3));
        float haze = d.y > 0.0 ? smoothstep(0.42, 0.8, sc_fbm(d.xz / (h3 + 0.16) * vec2(0.9, 1.9) + uTime * 0.004)) * smoothstep(0.02, 0.2, d.y) : 0.0;
        n += stars(d) * smoothstep(0.02, 0.22, d.y) * (1.0 - haze) * 1.6 + haze * vec3(0.018, 0.024, 0.040);
        n += vec3(0.55, 0.68, 1.0) * (pow(mu3, 24.0) * 0.045 + pow(mu3, 420.0) * 0.30);
        vec2 mp = vec2(dot(d, normalize(vec3(-SC_SUN.z, 0.0, SC_SUN.x))), d.y - SC_SUN.y) * 42.0;
        n += vec3(1.0, 0.97, 0.90) * smoothstep(0.99972, 0.99982, mu3) * (0.72 + 0.5 * sc_fbm(mp * 2.2 + 3.0)) * 3.0;
        c = mix(c, n, uNight);
      }
      if (uStorm > .001) {
        vec3 clouds = mix(vec3(.45,.56,.7),vec3(.116,.16,.235),smoothstep(0.,.62,d.y));
        clouds += (sc_fbm(d.xz*5.+uTime*.09)-.5)*.16*smoothstep(0.,.27,d.y);
        c = mix(mix(uFlat, c, uSky), clouds * (1.0 - 0.955 * uNight), uStorm);
      } else c=mix(uFlat,c,uSky);
      gl_FragColor = vec4(c,1.0);
    }`,
});

export function buildSky(renderer, scene) {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(3800, 48, 32), skyMaterial(true));
  dome.frustumCulled = false; dome.renderOrder = 50; // last of the opaque: only shades the pixels nothing covers
  scene.add(dome);

  // Prefilter the same sky as an image-based light.
  const envScene = new THREE.Scene();
  envScene.add(new THREE.Mesh(new THREE.SphereGeometry(50, 48, 32), skyMaterial(false)));
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(envScene, 0, 0.1, 100).texture;
  pmrem.dispose();

  scene.fog = new THREE.Fog(FLAT_SKY.clone(), 1, 620);
  const flat = new THREE.HemisphereLight(0xffffff, 0xd8dde2, 0);
  const sun = new THREE.DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -78, right: 78, top: 60, bottom: -60, near: 10, far: 620 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.11;
  sun.shadow.radius = 1.7;
  scene.add(flat, sun, sun.target);

  const moon = new THREE.Color(0.52, 0.68, 1.0), warm = new THREE.Color(1.0, 0.63, 0.36), white = new THREE.Color(1, 1, 1);
  const snap = new THREE.Vector3(), right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), SUN).normalize();
  const up = new THREE.Vector3().crossVectors(SUN, right);
  return {
    dome, sun, night: 0,
    update(focus, forward, time, night = 0) {
      const k = fx.sky.value, n = night * k;
      this.night = n; NIGHT.value = n; DAY.value = 1 - 0.965 * n;
      dome.material.uniforms.uTime.value = time;
      scene.fog.near = k + n; scene.fog.color.copy(FLAT_SKY).lerp(NIGHT_FOG, n);
      scene.fog.far = 620 + 130 * (1 - k);
      scene.environmentIntensity = 0.92 * k * (1 - 0.925 * n);
      flat.intensity = 2.1 * (1 - k);
      sun.color.lerpColors(white, warm, k).lerp(moon, n);
      sun.intensity = (1.5 + 6.9 * k) * (1 - n) + 1.15 * n;
      sun.shadow.intensity = fx.shadow.value;
      // Slide the shadow box with the car, snapped to texels so edges do not crawl.
      snap.copy(focus).addScaledVector(forward, 36);
      const texel = 156 / 4096, a = Math.round(snap.dot(right) / texel) * texel, b = Math.round(snap.dot(up) / texel) * texel;
      snap.copy(SUN).multiplyScalar(snap.dot(SUN)).addScaledVector(right, a).addScaledVector(up, b);
      sun.target.position.copy(snap);
      sun.position.copy(snap).addScaledVector(SUN, 300);
    },
  };
}
