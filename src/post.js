// HDR frame -> occlusion, bloom, sun shafts -> motion blur, tone mapping, grade.
import * as THREE from 'three';
import { fx } from './fx.js';
import { SUN } from './sky.js';

const VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const half = (w = 4, h = 4) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false });
const pass = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader, depthTest: false, depthWrite: false, toneMapped: false });
const u = (value) => ({ value });

const RECONSTRUCT = `uniform mat4 uInvProj; uniform sampler2D tDepth;
vec3 viewPos(vec2 uv){ vec4 p = uInvProj * vec4(uv * 2.0 - 1.0, textureLod(tDepth, uv, 0.0).r * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }`;

export class Post {
  constructor(renderer) {
    this.r = renderer;
    this.scene = new THREE.Scene();
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.scene.add(this.quad);
    this.main = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    this.main.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    this.aoA = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); this.aoB = this.aoA.clone();
    this.rays = half(); this.mips = Array.from({ length: 5 }, () => half()); this.ups = Array.from({ length: 4 }, () => half());
    const invProj = u(new THREE.Matrix4()), depth = u(this.main.depthTexture), color = u(this.main.texture), texel = u(new THREE.Vector2());

    this.mAO = pass({ tDepth: depth, uInvProj: invProj, uProj: u(new THREE.Matrix4()), uTexel: texel, uRadius: u(0.85) }, `varying vec2 vUv; uniform float uRadius; uniform mat4 uProj; uniform vec2 uTexel; ${RECONSTRUCT}
      void main(){
        vec3 p = viewPos(vUv); if (-p.z > 160.0) { gl_FragColor = vec4(1.0); return; }
        vec2 t = uTexel;
        vec3 r = viewPos(vUv + vec2(t.x, 0.0)) - p, l = p - viewPos(vUv - vec2(t.x, 0.0)), a = viewPos(vUv + vec2(0.0, t.y)) - p, b = p - viewPos(vUv - vec2(0.0, t.y));
        vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(a.z) < abs(b.z) ? a : b));
        float rad = mix(uRadius, 0.85, smoothstep(1.4, 3.0, -p.z)), rot = ign(gl_FragCoord.xy) * 6.2832, occ = 0.0;
        for (int i = 0; i < 14; i++) {
          float k = (float(i) + 0.5) / 14.0, an = rot + float(i) * 2.399963;
          vec3 d = vec3(cos(an) * sqrt(k), sin(an) * sqrt(k), 0.0); d.z = sqrt(max(0.0, 1.0 - k)) * 0.8; // spiral on a hemisphere
          vec3 up = abs(n.y) < 0.9 ? vec3(0,1,0) : vec3(1,0,0), tx = normalize(cross(up, n)), ty = cross(n, tx);
          vec3 s = p + n * 0.024 * rad + (tx * d.x + ty * d.y + n * d.z) * rad * mix(0.15, 1.0, k * k);
          vec4 c = uProj * vec4(s, 1.0); vec2 q = c.xy / c.w * 0.5 + 0.5;
          float z = viewPos(q).z, diff = z - s.z;
          occ += step(0.018 * rad, diff) * smoothstep(rad * 2.2, rad * 0.4, diff);
        }
        gl_FragColor = vec4(vec3(1.0 - occ / 14.0 * smoothstep(160.0, 60.0, -p.z)), 1.0);
      }`);
    this.mBlur = pass({ tAO: u(null), tDepth: depth, uInvProj: invProj, uDir: u(new THREE.Vector2()) }, `varying vec2 vUv; uniform sampler2D tAO; uniform vec2 uDir; ${RECONSTRUCT}
      void main(){ float z = viewPos(vUv).z, s = 0.0, w = 0.0;
        for (int i = -3; i <= 3; i++) { vec2 q = vUv + uDir * float(i); float k = exp(-abs(viewPos(q).z - z) * 6.0 / (0.02 - z * 0.12)); s += texture2D(tAO, q).r * k; w += k; }
        gl_FragColor = vec4(vec3(s / w), 1.0); }`);
    this.mDown = pass({ t: u(null), uT: u(new THREE.Vector2()), uFirst: u(0) }, `varying vec2 vUv; uniform sampler2D t; uniform vec2 uT; uniform float uFirst;
      vec3 s(vec2 o){ vec3 c = clamp(texture2D(t, vUv + o * uT).rgb, vec3(0.0), vec3(24.0)); if (uFirst > 0.5) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(1.05, 2.4, l); } return c; }
      void main(){ gl_FragColor = vec4(s(vec2(0)) * 0.25 + (s(vec2(1,1)) + s(vec2(-1,1)) + s(vec2(1,-1)) + s(vec2(-1,-1))) * 0.125 + (s(vec2(2,0)) + s(vec2(-2,0)) + s(vec2(0,2)) + s(vec2(0,-2))) * 0.0625, 1.0); }`);
    this.mUp = pass({ t: u(null), tAdd: u(null), uT: u(new THREE.Vector2()) }, `varying vec2 vUv; uniform sampler2D t, tAdd; uniform vec2 uT;
      void main(){ vec3 c = texture2D(t, vUv).rgb * 0.25;
        for (int i = 0; i < 4; i++) { vec2 o = vec2(i < 2 ? 1.0 : -1.0, (i == 0 || i == 2) ? 1.0 : -1.0); c += texture2D(t, vUv + o * uT).rgb * 0.125; c += texture2D(t, vUv + vec2(o.x == o.y ? o.x : 0.0, o.x == o.y ? 0.0 : o.y) * uT).rgb * 0.0625; }
        gl_FragColor = vec4(c + texture2D(tAdd, vUv).rgb, 1.0); }`);
    this.mRays = pass({ tDepth: depth, tColor: color, uSun: u(new THREE.Vector2()), uAmt: u(0), uAspect: u(1) }, `varying vec2 vUv; uniform sampler2D tDepth, tColor; uniform vec2 uSun; uniform float uAmt, uAspect;
      float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
      void main(){ vec2 d = (uSun - vUv) / 56.0 * 0.92, p = vUv + d * ign(gl_FragCoord.xy); vec3 s = vec3(0.0); float w = 1.0;
        for (int i = 0; i < 56; i++) { vec2 q = clamp(p, 0.001, 0.999); float sky = step(0.99999, texture2D(tDepth, q).r); vec2 r = (q - uSun) * vec2(uAspect, 1.0);
          s += min(texture2D(tColor, q).rgb, vec3(3.0)) * sky * w * exp(-dot(r, r) * 9.0); w *= 0.975; p += d; }
        gl_FragColor = vec4(s / 56.0 * uAmt, 1.0); }`);
    this.mFinal = pass({
      tColor: color, tDepth: depth, tAO: u(this.aoA.texture), tBloom: u(this.ups[0].texture), tRays: u(this.rays.texture), uInvProj: invProj, uInvView: u(new THREE.Matrix4()), uPrev: u(new THREE.Matrix4()), uCar: u(new THREE.Matrix4()),
      uLens: u(0), uBlur: u(0), uAO: fx.ao, uGrade: fx.grade, uBeams: fx.beams, uTime: u(0), uFade: u(0), uAspect: u(1),
    }, `varying vec2 vUv; uniform sampler2D tColor, tAO, tBloom, tRays; uniform mat4 uInvView, uPrev, uCar; uniform float uLens, uBlur, uAO, uGrade, uBeams, uTime, uFade, uAspect; ${RECONSTRUCT}
      vec3 worldAt(vec2 uv){ return (uInvView * vec4(viewPos(uv), 1.0)).xyz; }
      bool onCar(vec3 w){ vec3 l = (uCar * vec4(w, 1.0)).xyz; return abs(l.x + 0.08) < 2.05 && l.y > 0.02 && l.y < 2.0 && abs(l.z) < 1.06; }
      // Motion-blur taps take divergent branches. These render targets only have level zero.
      vec3 base(vec2 uv){ return textureLod(tColor, uv, 0.0).rgb * mix(1.0, mix(0.22, 1.0, textureLod(tAO, uv, 0.0).r), uAO); }
      vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
      vec3 toSRGB(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-5)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
      void main(){
        vec3 c = base(vUv);
        if (uBlur > 0.001) {
          vec3 w = worldAt(vUv);
          if (!onCar(w)) {
            vec4 q = uPrev * vec4(w, 1.0); vec2 v = (vUv - (q.xy / q.w * 0.5 + 0.5)) * uBlur;
            float l = length(v); v *= min(1.0, 0.045 / max(l, 1e-5));
            if (q.w > 0.0 && l > 0.0004) {
              float j = ign(gl_FragCoord.xy + fract(uTime) * 61.0), n = 1.0; vec3 s = c;
              for (int i = 0; i < 12; i++) { vec2 p = vUv + v * ((float(i) + j) / 12.0 - 0.5); if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0) continue; if (onCar(worldAt(p))) continue; s += min(base(p), vec3(12.0)); n += 1.0; }
              c = s / n;
            }
          }
        }
        vec2 rt = 1.5 / vec2(textureSize(tRays, 0)); vec3 rays = texture2D(tRays, vUv).rgb * 0.2; // smooth out the sampling noise
        for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854; rays += texture2D(tRays, vUv + vec2(cos(a), sin(a)) * rt * (i % 2 == 0 ? 1.0 : 1.9)).rgb * 0.1; }
        c += rays * uBeams;
        vec3 flatC = clamp(c * 0.92, 0.0, 1.0);
        vec3 f = c + texture2D(tBloom, vUv).rgb * 0.16;
        f = aces(f * 0.86);
        float l = dot(f, vec3(0.2126, 0.7152, 0.0722));
        f = mix(vec3(l), f, 1.10);
        f *= mix(vec3(0.80, 0.93, 1.20), vec3(1.0), smoothstep(0.0, 0.42, l));      // cold shadows
        f *= mix(vec3(1.0), vec3(1.07, 1.0, 0.86), smoothstep(0.38, 0.95, l));       // golden highlights
        f = mix(f, f * f * (3.0 - 2.0 * f), 0.30);
        vec2 o = (vUv - 0.5) * vec2(mix(1.0, uAspect, 0.35), 1.0); f *= 1.0 - smoothstep(0.32, 0.95, length(o)) * 0.42;
        c = mix(toSRGB(flatC), toSRGB(clamp(f, 0.0, 1.0)), uGrade);
        if(uLens>0.01){
          // Snow strikes the external lens, melts, then drips down.
          vec2 p=vUv*vec2(uAspect,1.)*13.;
          float seed=ign(floor(p));
          float age=fract(uTime*(1.+seed*.6)+seed*42.);
          vec2 q=fract(p)-.28-.44*vec2(seed,fract(seed*9.));
          q.y+=.17*age*age;
          float r=length(q)*(1.+ign(floor(q*37.))*.42);
          float wet=(1.-smoothstep(.055,.19,r))*(1.-age)*step(.82,seed);
          c=mix(c,vec3(.92,.97,1.),wet*uLens*.82);
        }
        c += (ign(gl_FragCoord.xy + fract(uTime * 7.0) * 113.0) - 0.5) * mix(0.004, 0.022, uGrade);
        gl_FragColor = vec4(mix(c, vec3(0.03, 0.05, 0.10), uFade), 1.0);
      }`);
    this.prev = new THREE.Matrix4(); this.vp = new THREE.Matrix4(); this.carInv = new THREE.Matrix4(); this.sun = new THREE.Vector3(); this.first = true;
  }

  resize(w, h) {
    this.w = w; this.h = h;
    this.main.setSize(w, h);
    const s = (t, k) => t.setSize(Math.max(2, Math.round(w / k)), Math.max(2, Math.round(h / k)));
    s(this.aoA, 2); s(this.aoB, 2); s(this.rays, 3);
    this.mips.forEach((t, i) => s(t, 2 ** (i + 1))); this.ups.forEach((t, i) => s(t, 2 ** (i + 1)));
    this.mAO.uniforms.uTexel.value.set(1 / w, 1 / h);
    this.first = true;
  }

  run(mat, target) { this.quad.material = mat; this.r.setRenderTarget(target); this.r.render(this.scene, this.cam); }

  render(scene, camera, carMatrix, { time, dt, blur, fade, lens = 0, inside = false }) {
    const { r } = this, F = this.mFinal.uniforms, on = (e) => fx[e].value > 0.01;
    r.setRenderTarget(this.main); r.clear(); r.render(scene, camera);
    r.shadowMap.autoUpdate = false;
    F.uInvProj.value.copy(camera.projectionMatrixInverse); F.uInvView.value.copy(camera.matrixWorld);
    this.vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (on('ao')) {
      this.mAO.uniforms.uProj.value.copy(camera.projectionMatrix); this.mAO.uniforms.uRadius.value = inside ? 0.085 : 0.85;
      this.run(this.mAO, this.aoA);
      const b = this.mBlur.uniforms;
      b.tAO.value = this.aoA.texture; b.uDir.value.set(1 / this.aoA.width, 0); this.run(this.mBlur, this.aoB);
      b.tAO.value = this.aoB.texture; b.uDir.value.set(0, 1 / this.aoA.height); this.run(this.mBlur, this.aoA);
    }
    if (on('grade')) {
      const d = this.mDown.uniforms;
      this.mips.forEach((m, i) => { const src = i ? this.mips[i - 1] : this.main; d.t.value = src.texture; d.uFirst.value = i ? 0 : 1; d.uT.value.set(1 / src.width, 1 / src.height); this.run(this.mDown, m); });
      const p = this.mUp.uniforms;
      for (let i = 3; i >= 0; i--) { const src = i === 3 ? this.mips[4] : this.ups[i + 1]; p.t.value = src.texture; p.tAdd.value = this.mips[i].texture; p.uT.value.set(1 / src.width, 1 / src.height); this.run(this.mUp, this.ups[i]); }
    }
    this.sun.copy(camera.position).addScaledVector(SUN, 1000).applyMatrix4(this.vp);
    const facing = camera.getWorldDirection(new THREE.Vector3()).dot(SUN), R = this.mRays.uniforms;
    R.uSun.value.set(this.sun.x * 0.5 + 0.5, this.sun.y * 0.5 + 0.5); R.uAspect.value = this.w / this.h;
    R.uAmt.value = facing > 0.25 && on('sky') ? Math.min(1, (facing - 0.25) * 2) * 1.05 * fx.sky.value : 0;
    if (on('beams')) this.run(this.mRays, this.rays);
    F.uPrev.value.copy(this.first ? this.vp : this.prev); this.first = false;
    F.uCar.value.copy(carMatrix).invert();
    F.uBlur.value = fx.blur.value * blur * Math.min(3, (1 / 60) / Math.max(dt, 1 / 400));
    F.uLens.value = lens;
    F.uTime.value = time % 100; F.uFade.value = fade; F.uAspect.value = this.w / this.h;
    this.run(this.mFinal, null);
    this.prev.copy(this.vp);
    r.shadowMap.autoUpdate = true;
  }
}
