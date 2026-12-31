// Draws the glove's leather on its unrolled pattern: colour, roughness and two sets of normals (open hand, closed fist).
// Everything is worked out from the place on the hand, so seams and pores run on across the edges of the pattern.
import * as T from 'three';
import { BONES, FINGERS, THUMB } from './hand.js';
const radius = (o) => (o.c < 4 ? FINGERS[o.c].r[o.k] : THUMB.r[o.k]);
const vec = (k) => ({ value: BONES.map((o) => new T.Vector3(...o[k])) });
export const HAND = { OA: vec('a'), OZ: vec('z'), OE: vec('e'), OS: vec('s'), OB: vec('b'), OL: { value: BONES.map((o) => o.l) }, OR: { value: BONES.map(radius) } };
export const NOISE = /* glsl */ `
uint uh(uvec3 q){ q = q * uvec3(1597334673u, 3812015801u, 2798796415u); return (q.x ^ q.y ^ q.z) * 1597334673u; }
float h1(ivec3 i){ uint n = uh(uvec3(i)); n = (n ^ (n >> 13)) * 1274126177u; return float((n ^ (n >> 16)) & 0xffffffu) / 16777216.0; }
vec3 h3(ivec3 i){ uint n = uh(uvec3(i)); uvec3 k = (uvec3(n, n * 16807u, n * 48271u) ^ (n >> 11)) * uvec3(1274126177u, 668265263u, 374761393u); return vec3((k ^ (k >> 15)) & 0xffffffu) / 16777216.0; }
float vn(vec3 p){ ivec3 i = ivec3(floor(p)); vec3 g = fract(p); g = g*g*(3.0-2.0*g); return mix(mix(mix(h1(i),h1(i+ivec3(1,0,0)),g.x),mix(h1(i+ivec3(0,1,0)),h1(i+ivec3(1,1,0)),g.x),g.y),mix(mix(h1(i+ivec3(0,0,1)),h1(i+ivec3(1,0,1)),g.x),mix(h1(i+ivec3(0,1,1)),h1(i+ivec3(1,1,1)),g.x),g.y),g.z); }
float fbm(vec3 p){ return 0.5*vn(p)+0.25*vn(p*2.03+3.1)+0.125*vn(p*4.1+7.7)+0.0625*vn(p*8.3+1.3); }
float ridge(vec3 p){ return 1.0 - abs(2.0*vn(p)-1.0); }
/** x: distance to the nearest cell wall, y: a random number of the cell */
vec2 cells(vec3 p){ ivec3 b = ivec3(floor(p)); vec3 g = fract(p); float d1 = 9.0, d2 = 9.0, id = 0.0; for (int x=-1;x<=1;x++) for (int y=-1;y<=1;y++) for (int z=-1;z<=1;z++) { ivec3 o = ivec3(x,y,z); vec3 r = vec3(o) + 0.12 + 0.76*h3(b+o) - g; float d = dot(r,r); if (d < d1) { d2 = d1; d1 = d; id = h1(b+o+7); } else if (d < d2) d2 = d; } return vec2(sqrt(d2)-sqrt(d1), id); }
/** A row of stitches along s at distance d from the thread's line: height and how much is thread. */
vec2 stitch(float d, float s, float len, float w){ float q = fract(s/len), m = smoothstep(0.06,0.15,q)*smoothstep(0.94,0.85,q), x = clamp(1.0-(d*d)/(w*w),0.0,1.0); float hole = exp(-pow(min(q,1.0-q)*len/0.00042,2.0)-pow(d/0.00055,2.0)); float dome = sin(3.14159*clamp((q-0.06)/0.88,0.0,1.0)); return vec2(0.00030*sqrt(x)*m*(0.45+0.55*dome) - 0.00026*hole, smoothstep(0.0,0.35,x)*m); }`;
const GLSL = /* glsl */ `
uniform vec3 OA[15], OZ[15], OE[15], OS[15], OB[15]; uniform float OL[15], OR[15];
struct Skin { float h; vec3 col; float rough; };
/** fist: 0 for the open hand, 1 with the fingers closed: the leather bunches on the inside and is pulled smooth over the joints. */
Skin leather(vec3 p, vec3 n, float fist, bool full) {
  int best = 0; float near = 9.0, along = 0.0; for (int i = 0; i < 15; i++) { vec3 q = p - OA[i]; float t = clamp(dot(q, OE[i]), 0.0, OL[i]), d = length(q - OE[i]*t) - OR[i]; if (d < near) { near = d; best = i; along = dot(q, OE[i]); } }
  int c = best / 3, k = best % 3; vec3 q = p - OA[best]; float r = OR[best], ds = dot(q, OS[best]), db, run = along + (k > 0 ? OL[c*3] : 0.0) + (k > 1 ? OL[c*3+1] : 0.0);
  { float sum = 0.0, sb = 0.0, sr = 0.0; for (int i = 0; i < 3; i++) { int o = c*3+i; vec3 g = p - OA[o]; float t = dot(g, OE[o]), over = max(max(-t, t-OL[o]), 0.0), wt = exp(-over*over/0.000020); if ((i == 0 && t < 0.0) || (i == 2 && t > OL[o])) wt = max(wt, 0.02); sum += wt; sb += wt*dot(g, OB[o]); sr += wt*(i < 2 ? mix(OR[o], OR[o+1], clamp(t/OL[o], 0.0, 1.0)) : OR[o]); } db = sb/sum; r = sr/sum; } // the seam runs smoothly across the joints
  bool thumb = c == 4; float finger = thumb ? (k == 0 ? smoothstep(0.018, 0.030, along) : 1.0) : (k == 0 ? smoothstep(0.004, 0.016, along) : 1.0), palm = 1.0 - finger;
  float back = smoothstep(-0.10, 0.35, -n.z), front = smoothstep(-0.05, 0.40, n.z), tip = k == 2 ? smoothstep(OL[best]*0.45, OL[best]+0.004, along) : 0.0;
  // ---- the hide: pebbles of about a millimetre, finer ones in between, soft and stretched in places
  vec3 w = p + 0.0009*vec3(vn(p*260.0), vn(p*260.0+31.0), vn(p*260.0+57.0)); float stretch = fbm(p*62.0), soft = mix(0.55, 1.15, stretch);
  vec2 a = cells(w*980.0), b = cells(w*2200.0+9.0); float peb = smoothstep(0.02, 0.42, a.x), fine = smoothstep(0.0, 0.40, b.x);
  float h = 0.000062*soft*peb + 0.000018*fine + 0.000030*(a.y-0.5)*peb;
  // ---- creases that wander over the whole glove, and the ones each joint makes
  float web = exp(-pow(length(p - vec3(0.030, 0.050, 0.006))/0.022, 2.0)), cr = pow(ridge(w*vec3(105.0, 48.0, 105.0)), 9.0)*(0.35+0.9*web) + 0.6*pow(ridge(w*vec3(52.0, 170.0, 70.0)+4.0), 11.0)*palm;
  h -= 0.00020*cr*(0.35+0.65*stretch);
  float fold = 0.0, joint = 0.0; for (int i = 0; i < 15; i++) { if (i % 3 == 0 && i < 12) { // over the knuckles
      vec3 g = p - OA[i]; float e = exp(-dot(g.xy,g.xy)/0.00016)*back; joint = max(joint, e*0.6); h += -0.00016*(1.0-fist)*e*pow(ridge(vec3(g.x*70.0, g.y*420.0, float(i))), 4.0); continue; }
    if (i / 3 != c) continue; vec3 g = p - OA[i]; float t = dot(g, i % 3 == 0 ? OE[i] : normalize(OE[i]+OE[i-1])), in_ = smoothstep(0.35, -0.55, dot(n, OB[i])), out_ = 1.0 - in_, wob = 0.0011*(vn(p*170.0+float(i)*5.0)-0.5) + 0.0006*(vn(p*480.0)-0.5), e = exp(-t*t/0.000052), e2 = exp(-t*t/0.000028); joint = max(joint, e2);
    float ins = sin((t+wob)*1650.0), outs = sin((t+wob*1.6)*2100.0);
    fold += e*in_*mix(0.00016, 0.00052, fist)*(ins*0.5+0.5)*(ins*0.5+0.5) + e2*out_*mix(0.00030, 0.00005, fist)*outs;
    fold -= 0.00034*in_*mix(0.55,1.0,fist)*exp(-pow((t+wob)/0.00125,2.0))*(i % 3 == 0 ? 0.4 : 1.0); }
  h += fold;
  h += 0.00042*(fbm(p*78.0+2.0)-0.47)*(0.6+0.4*palm); // the leather never lies quite flat
  // ---- seams. Fingers: the back is one piece, sewn to the inside along both edges
  float st = 0.0, dirt = 0.0, edge = 0.0; vec2 x;
  { float line = db - 0.40*r, dl = line/0.88, on = finger*(thumb ? 1.0 : smoothstep(0.006, 0.020, run)); h += on*(0.00055*exp(-pow(dl/0.00085,2.0)) - 0.00050*exp(-pow(dl/0.00022,2.0))); dirt = max(dirt, on*exp(-pow(dl/0.0009,2.0))*0.75);
    x = stitch(dl - 0.00165, run, 0.0031, 0.00036); float end = 1.0 - smoothstep(OL[best]-0.0015, OL[best]+0.0005, along)*(k == 2 ? 1.0 : 0.0); h += on*x.x*end; st = max(st, on*x.y*end); edge = max(edge, on*smoothstep(0.0, 0.0012, -dl)); }
  { // three raised points on the back of the hand
    for (int i = 0; i < 3; i++) { float x0 = i == 0 ? 0.0204 : (i == 1 ? 0.0 : -0.0199), xc = x0*mix(0.62, 1.0, clamp((p.y-0.004)/0.082, 0.0, 1.0)), d = p.x - xc, on = smoothstep(0.004, 0.012, p.y)*smoothstep(0.082, 0.073, p.y)*back*palm; h += on*0.00080*exp(-pow(d/0.00115,2.0)); dirt = max(dirt, on*0.55*exp(-pow((abs(d)-0.0016)/0.0007,2.0)));
      x = stitch(abs(d) - 0.00235, p.y + float(i)*0.0011, 0.0031, 0.00036); h += on*x.x; st = max(st, on*x.y); } }
  { // the thumb is set in with a round seam, and a patch covers the palm
    vec3 g = p - OA[12]; float d = dot(g, OE[12]) - 0.021, on = smoothstep(0.034, 0.026, length(g - OE[12]*0.021))*step(0.0, p.x)*smoothstep(0.006, 0.012, length(g - OE[12]*dot(g, OE[12]))); h += on*(0.00045*exp(-pow(d/0.0009,2.0)) - 0.00045*exp(-pow(d/0.00024,2.0))); dirt = max(dirt, on*0.7*exp(-pow(d/0.0009,2.0))); float ang = atan(dot(g, OS[12]), dot(g, OB[12])); x = stitch(abs(d) - 0.0017, ang*0.019, 0.0031, 0.00036); h += on*x.x; st = max(st, on*x.y);
    vec2 m = abs(vec2(p.x + 0.002, p.y - 0.046)) - vec2(0.027, 0.036) + 0.012; float dp = length(max(m, 0.0)) + min(max(m.x, m.y), 0.0) - 0.012, onp = front*palm; h += onp*0.00050*smoothstep(0.0004, -0.0004, dp); x = stitch(dp + 0.0018, (atan(p.x, p.y-0.046))*0.034, 0.0031, 0.00036); h += onp*x.x; st = max(st, onp*x.y); dirt = max(dirt, onp*0.6*exp(-pow(dp/0.0007,2.0))); }
  { // the outer edge of the hand
    float on = palm*smoothstep(-0.55, -0.80, n.x)*smoothstep(-0.012, -0.004, p.y); h += on*(0.00050*exp(-pow(p.z/0.0009,2.0)) - 0.00045*exp(-pow(p.z/0.00024,2.0))); dirt = max(dirt, on*0.7*exp(-pow(p.z/0.0009,2.0))); x = stitch(abs(p.z) - 0.0017, p.y, 0.0031, 0.00036); h += on*x.x; st = max(st, on*x.y); }
  float strap = smoothstep(0.0086, 0.0080, abs(p.y + 0.0265)), hem = smoothstep(-0.0490, -0.0500, p.y); { x = stitch(abs(p.y + 0.0265) - 0.0062, atan(p.x, p.z)*0.033, 0.0031, 0.00036); h += strap*(1.0-hem)*x.x; st = max(st, strap*x.y); dirt = max(dirt, 0.8*exp(-pow((abs(p.y+0.0265)-0.0088)/0.0008,2.0))); float ga = smoothstep(-0.020, -0.017, p.y)*smoothstep(0.006, 0.0, p.y); h -= 0.00028*ga*pow(ridge(vec3(atan(p.x,p.z)*9.0, p.y*24.0, 2.0)), 5.0); }
  Skin o; o.h = h; if (!full) return o;
  // ---- colour: oiled brown, darker in folds and along seams, rubbed light where it touches things
  float mott = fbm(p*41.0), blot = vn(p*19.0+3.0), rub = clamp(exp(-pow((p.y-0.093)/0.013,2.0))*back*palm*0.9 + tip*0.55*smoothstep(-0.2,0.5,-n.z) + joint*back*0.35, 0.0, 1.0)*smoothstep(0.30, 0.62, fbm(p*130.0+5.0));
  vec3 col = mix(vec3(0.072,0.0285,0.0125), vec3(0.128,0.0545,0.0245), smoothstep(0.28,0.66,mott)); col *= mix(0.84,1.12,blot); col = mix(col, vec3(0.205,0.105,0.052), rub*0.60);
  col *= mix(0.60, 1.06, peb)*mix(0.90, 1.03, fine)*(0.93+0.14*a.y); col *= 1.0 - 0.45*clamp(cr,0.0,1.0); col *= 1.0 - 0.55*dirt; col *= mix(1.0, 0.86, edge*finger); col *= 1.0 - 0.30*clamp(-fold*2600.0,0.0,1.0); col = mix(col, col*0.62, strap); col = mix(col, vec3(0.016,0.014,0.013), hem);
  vec3 thread = vec3(0.42,0.285,0.155)*mix(0.75,1.1,vn(p*2600.0)); col = mix(col, thread, st);
  o.col = col; o.rough = clamp(mix(0.50, 0.63, mott) + 0.16*(1.0-peb) - 0.16*rub + 0.10*dirt + (strap*-0.08), 0.2, 1.0); o.rough = mix(o.rough, 0.80, st); o.rough = mix(o.rough, 0.95, hem); return o; }`;
const TO_SRGB = 'vec3 srgb(vec3 c){ c = clamp(c, 0.0, 1.0); return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4))-0.055, step(0.0031308, c)); }';
/** Renders the sheets of a pattern: colour, roughness (r) with height (g), then one set of normals per state in `states`. The surface is only evaluated by one program, normals come from its height a hair to each side. */
export function bakeSheets(renderer, g, size, { code = GLSL, call = 'leather', states = [0, 1], blank = 0x1c0f08, uniforms = HAND } = {}) {
  const geo = new T.BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['tangent', 4]]) geo.setAttribute(k, new T.BufferAttribute(g[k], n)); geo.setIndex(new T.BufferAttribute(g.index, 1));
  const vertexShader = 'uniform vec2 shift; in vec4 tangent; out vec3 vP, vN; out vec4 vT; void main(){ vP = position; vN = normal; vT = tangent; gl_Position = vec4(uv*2.0-1.0+shift, 0.0, 1.0); }', flat = { glslVersion: T.GLSL3, side: T.DoubleSide, depthTest: false, depthWrite: false };
  const surface = new T.ShaderMaterial({ ...flat, uniforms: { shift: { value: new T.Vector2() }, step_: { value: new T.Vector2() }, state: { value: 0.5 }, full: { value: 1 }, ...uniforms }, vertexShader, fragmentShader: `precision highp float; precision highp int; uniform vec2 step_; uniform float state; uniform int full; in vec3 vP, vN; in vec4 vT; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; ${NOISE} ${TO_SRGB}\n${code}
    void main(){ vec3 n = normalize(vN), t = normalize(vT.xyz - n*dot(vT.xyz, n)), b = cross(n, t)*vT.w; Skin s = ${call}(vP + t*step_.x + b*step_.y, n, state, full == 1); o0 = full == 1 ? vec4(srgb(s.col), 1.0) : vec4(s.h*1000.0, 0.0, 0.0, 1.0); o1 = vec4(s.rough, clamp(s.h*400.0+0.5, 0.0, 1.0), 0.0, 1.0); }` });
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2), null), mesh = new T.Mesh(geo, surface), scene = new T.Scene(), cam = new T.Camera(); mesh.frustumCulled = quad.frustumCulled = false; scene.add(mesh, quad); quad.visible = false;
  const target = (type, count) => new T.WebGLRenderTarget(size, size, { type, count, format: T.RGBAFormat, depthBuffer: false, generateMipmaps: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
  const old = renderer.getRenderTarget(), auto = renderer.autoClear; renderer.autoClear = false; renderer.setClearAlpha(1);
  // every picture is first laid down around itself, so that nothing bleeds in at the edges when it is made smaller
  const paint = (rt, clear) => { renderer.setRenderTarget(rt); renderer.setClearColor(clear, 1); renderer.clear(); const u = surface.uniforms.shift.value; for (const d of [12, 6, 3, 1]) for (let i = 0; i < 8; i++) { const a = (i / 8) * 2 * Math.PI; u.set((Math.cos(a) * d * 2) / size, (Math.sin(a) * d * 2) / size); renderer.render(scene, cam); } u.set(0, 0); renderer.render(scene, cam); };
  const read = (rt, k = 0) => { const data = new Uint8Array(size * size * 4); renderer.readRenderTargetPixels(rt, 0, 0, size, size, data, undefined, k); return data; }, out = [], E = 0.00009;
  { const rt = target(T.UnsignedByteType, 2); paint(rt, blank); out.push(read(rt, 0), read(rt, 1)); rt.dispose(); }
  surface.uniforms.full.value = 0; const H = [0, 1, 2, 3].map(() => target(T.HalfFloatType, 1)), done = target(T.UnsignedByteType, 1);
  const join = new T.ShaderMaterial({ ...flat, uniforms: Object.fromEntries(H.map((h, i) => [`h${i}`, { value: h.texture }])), vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: `precision highp float; uniform sampler2D h0, h1, h2, h3; out vec4 o; void main(){ ivec2 p = ivec2(gl_FragCoord.xy); float k = 0.001/${(2 * E).toFixed(7)}; vec3 m = normalize(vec3((texelFetch(h0,p,0).r-texelFetch(h1,p,0).r)*k, (texelFetch(h2,p,0).r-texelFetch(h3,p,0).r)*k, 1.0)); o = vec4(m*0.5+0.5, 1.0); }` }); quad.material = join;
  for (const state of states) { surface.uniforms.state.value = state; [[-E, 0], [E, 0], [0, -E], [0, E]].forEach((d, i) => { surface.uniforms.step_.value.set(...d); paint(H[i], 0x000000); }); mesh.visible = false; quad.visible = true; renderer.setRenderTarget(done); renderer.render(scene, cam); mesh.visible = true; quad.visible = false; out.push(read(done)); }
  renderer.setRenderTarget(old); renderer.autoClear = auto; for (const x of [...H, done, surface, join, geo, quad.geometry]) x.dispose(); return out;
}
export function sheetTexture(data, size, srgb) { const t = new T.DataTexture(data, size, size); t.flipY = false; if (srgb) t.colorSpace = T.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 16; t.needsUpdate = true; return t; }
