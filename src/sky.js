// Procedural evening sky (rendered to an HDR environment), sun and direction-tinted fog.
import * as THREE from 'three';
import { fx } from './fx.js';
import { GLSL_NOISE } from './noise.js';

export const SUN = new THREE.Vector3(0.62, 0.2, -0.76).normalize();
const v3 = (v) => `vec3(${v.x.toFixed(5)}, ${v.y.toFixed(5)}, ${v.z.toFixed(5)})`;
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
// Fog.near carries the "HDRI sky" amount, Fog.far the distance scale.
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vFogView;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogView = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG\nuniform vec3 fogColor; uniform float fogNear, fogFar; varying vec3 vFogView;\n${GLSL_SKY}\n#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
{
  vec3 fd = normalize((vec4(normalize(vFogView), 0.0) * viewMatrix).xyz);
  float f = 1.0 - exp(-pow(length(vFogView) / fogFar, 1.3));
  vec3 fc = mix(fogColor, sc_sky(normalize(vec3(fd.x, max(fd.y, 0.015), fd.z))) * 0.92, fogNear);
  gl_FragColor.rgb = mix(gl_FragColor.rgb, fc, f);
}
#endif`;

const skyMaterial = (disc) => new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  uniforms: { uStorm: { value: 0 }, uSky: disc ? fx.sky : { value: 1 }, uFlat: { value: FLAT_SKY }, uTime: { value: 0 } },
  vertexShader: `varying vec3 vDir; void main(){ vDir = (modelMatrix * vec4(position, 0.0)).xyz;
    vec4 p = projectionMatrix * viewMatrix * vec4(cameraPosition + position, 1.0); gl_Position = p; }`,
  fragmentShader: `${GLSL_NOISE}${GLSL_SKY}
    varying vec3 vDir; uniform float uSky, uTime, uStorm; uniform vec3 uFlat;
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
      if (uStorm > .001) {
        vec3 clouds = mix(vec3(.45,.56,.7),vec3(.116,.16,.235),smoothstep(0.,.62,d.y));
        clouds += (sc_fbm(d.xz*5.+uTime*.09)-.5)*.16*smoothstep(0.,.27,d.y);
        c = mix(mix(uFlat, c, uSky),clouds,uStorm);
      } else c=mix(uFlat,c,uSky);
      gl_FragColor = vec4(c,1.0);
    }`,
});

export function buildSky(renderer, scene) {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(3800, 48, 32), skyMaterial(true));
  dome.frustumCulled = false; dome.renderOrder = -10;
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

  const warm = new THREE.Color(1.0, 0.63, 0.36), white = new THREE.Color(1, 1, 1);
  const snap = new THREE.Vector3(), right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), SUN).normalize();
  const up = new THREE.Vector3().crossVectors(SUN, right);
  return {
    dome, sun,
    update(focus, forward, time) {
      const k = fx.sky.value;
      dome.material.uniforms.uTime.value = time;
      scene.fog.near = k;
      scene.fog.far = 620 + 130 * (1 - k);
      scene.environmentIntensity = 0.92 * k;
      flat.intensity = 2.1 * (1 - k);
      sun.color.lerpColors(white, warm, k);
      sun.intensity = 1.5 + 6.9 * k;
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
