// The jacket's sleeve as one skinned tube: knitted cuff, turned hem, forearm, elbow, upper arm. Straight in the rest pose:
// the elbow is the origin, +y runs from the wrist to the shoulder and +z is the inside of the elbow. Metres.
import { clamp } from '../../src/sdf.js';
import { L1, L2 } from './grip.js';
import { tangents } from './hand.js';
const mix = (a, b, t) => a + (b - a) * t, step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
// distance from the wrist, radius, stretch of the sheet (0..1): the knit comes first, then the hem folds back over it
const PROFILE = [[-0.012, 0.0345, 0], [0.0, 0.0352, 0.02], [0.048, 0.0405, 0.095], [0.050, 0.0440, 0.10], [0.0355, 0.0452, 0.105], [0.0330, 0.0478, 0.112], [0.0365, 0.0500, 0.120], [0.060, 0.0500, 0.160], [0.13, 0.0525, 0.27], [0.22, 0.0580, 0.42], [L2, 0.0620, 0.51], [L2 + 0.06, 0.0635, 0.61], [L2 + 0.18, 0.0700, 0.80], [L2 + L1 - 0.02, 0.0800, 0.97], [L2 + L1 + 0.02, 0.0780, 1]];
export const KNIT = 0.100, HEM = 0.120; // on the sheet
export const LENGTH = (v) => { let i = 0; while (i < PROFILE.length - 2 && PROFILE[i + 1][2] < v) i++; const [a, b] = [PROFILE[i], PROFILE[i + 1]], t = clamp((v - a[2]) / (b[2] - a[2]), 0, 1); return [mix(a[0], b[0], t), mix(a[1], b[1], t)]; };
const wave = (x) => { const s = 0.5 + 0.5 * Math.sin(x); return s * s * (3 - 2 * s); };
function surface(a, v) {
  const [d, r0] = LENGTH(v), y = d - L2; let r = r0; const inside = Math.max(0, Math.cos(a)), out = Math.max(0, -Math.cos(a));
  if (v < KNIT) r += 0.0009 * Math.sin(a * 46) + 0.0006 * Math.sin(d * 260);
  else if (v > HEM) {
    const on = step(HEM, HEM + 0.05, v), warp = 1.1 * Math.sin(a + 0.7) + 0.7 * Math.sin(2 * a - y * 17) + 0.5 * Math.sin(3 * a + y * 31 + 2);
    const elbow = Math.exp(-((y / 0.075) ** 2)), cuff = Math.exp(-(((d - 0.075) / 0.045) ** 2)), long = 0.0022 * Math.sin(2 * a + y * 13 + 1) + 0.0016 * Math.sin(3 * a - y * 21 + 0.6) + 0.0010 * Math.sin(5 * a + y * 40);
    r += on * (long + elbow * (inside * 0.0095 * (wave(y * 150 + warp) - 0.55) + out * 0.0035 * Math.sin(y * 60 + warp) + 0.004 * out) + cuff * 0.0052 * (wave(y * 185 + 1.4 * warp + 2 * a) - 0.5) + 0.0028 * (wave(y * 74 + 2.4 * warp - 1.5 * a) - 0.5) * (1 - elbow * inside));
  }
  return [Math.sin(a) * r, y, Math.cos(a) * r * (y > -0.2 ? 0.94 : 0.97)];
}
/** Bones: 0 wrist, 1 forearm, 2 half way at the elbow, 3 upper arm. */
function weights(v) {
  const [d] = LENGTH(v), y = d - L2; if (v < KNIT) { const t = step(0.018, 0.048, d); return [0, 1, 1 - t, t]; }
  const a = step(-0.075, 0.0, y), b = step(0.0, 0.075, y); return y < 0 ? [1, 2, 1 - a, a] : [2, 3, 1 - b, b];
}
export function buildArm(U = 84, W = 200) {
  const pos = [], nor = [], uv = [], ao = [], index = [], bones = [], weight = [], n = (U + 1) * (W + 1), e = 1e-3;
  for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) {
    const v = j / W, a = (i / U) * 2 * Math.PI, p = surface(a, v), q = surface(a + e, v), q2 = surface(a - e, v), w = surface(a, Math.min(1, v + e)), w2 = surface(a, Math.max(0, v - e)), s = [0, 1, 2].map((k) => q[k] - q2[k]), t = [0, 1, 2].map((k) => w[k] - w2[k]);
    let m = [s[2] * t[1] - s[1] * t[2], s[0] * t[2] - s[2] * t[0], s[1] * t[0] - s[0] * t[1]]; const l = Math.hypot(...m) || 1; m = m.map((x) => x / l); // outwards also where the hem folds back
    pos.push(...p); nor.push(...m); uv.push(i / U, v); const [r] = [Math.hypot(p[0], p[2])]; ao.push(clamp(1 + (r - LENGTH(v)[1]) * 70, 0.45, 1)); const b = weights(v); bones.push(b[0], b[1], 0, 0); weight.push(b[2], b[3], 0, 0);
    if (i < U && j < W) { const k = j * (U + 1) + i; index.push(k, k + 1, k + U + 1, k + 1, k + U + 2, k + U + 1); }
  }
  const g = { position: new Float32Array(pos), normal: new Float32Array(nor), uv: new Float32Array(uv), ao: new Float32Array(ao), index: new Uint32Array(index), bones: new Uint16Array(bones), weights: new Float32Array(weight) };
  // make triangles face outwards
  { const I = g.index, P = g.position, N = g.normal, [a, b, c] = [I[U * 6 * (W >> 1)], I[U * 6 * (W >> 1) + 1], I[U * 6 * (W >> 1) + 2]], u = [0, 1, 2].map((k) => P[b * 3 + k] - P[a * 3 + k]), w = [0, 1, 2].map((k) => P[c * 3 + k] - P[a * 3 + k]), f = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; if (f[0] * N[a * 3] + f[1] * N[a * 3 + 1] + f[2] * N[a * 3 + 2] < 0) for (let i = 0; i < I.length; i += 3) [I[i + 1], I[i + 2]] = [I[i + 2], I[i + 1]]; }
  g.tangent = tangents(g); return g;
}
/** Dark blue winter cloth: weave, seams with double stitching, a grey reflecting band, a strap at the hem; black ribbed knit. p is the rest position, the length along the arm comes from the sheet. */
export const CLOTH = (() => { const rows = PROFILE.map((q) => `vec2(${q[2].toFixed(4)},${q[0].toFixed(4)})`); return /* glsl */ `
struct Skin { float h; vec3 col; float rough; };
float lineOf(float d, float w){ return exp(-pow(d/w, 2.0)); }
Skin cloth(vec3 p, vec3 n, float state, bool full) {
  float d = p.y + ${L2.toFixed(4)}, a = atan(p.x, p.z), r = length(p.xz), s = a*0.052; bool knit = r < mix(0.0428, 0.0455, clamp((d-0.02)/0.03, 0.0, 1.0)) && d < 0.051;
  Skin o; float mott = fbm(p*28.0), fine = vn(p*900.0);
  if (knit) { float rib = 0.5+0.5*sin(a*46.0), loop = abs(fract(d/0.0023 + 0.18*sin(a*92.0))-0.5)*2.0; o.h = 0.00034*pow(rib, 0.7) + 0.00016*rib*(1.0-loop*loop) + 0.00005*fine; o.col = vec3(0.0085,0.0092,0.0110)*mix(0.35, 1.25, rib)*mix(0.75, 1.15, fine); o.rough = 0.95; return o; }
  float x = s/0.00048, y = d/0.00048, wv = sin(x*3.14159)*sin(y*3.14159), slub = vn(vec3(x*0.06, y*0.9, 3.0))*0.5 + vn(vec3(x*0.9, y*0.06, 8.0))*0.5;
  o.h = 0.000034*wv + 0.00003*slub + 0.00050*(fbm(p*60.0)-0.47) - 0.00016*pow(ridge(vec3(p.x*90.0, p.y*36.0, p.z*90.0)), 8.0);
  float st = 0.0, dirt = 0.0; vec2 q;
  { float ds = (a - 2.55)*0.055; o.h += 0.00022*lineOf(ds-0.0052, 0.0050) - 0.00012*lineOf(ds, 0.0011); dirt = 0.45*lineOf(ds, 0.0010); for (int i = 0; i < 2; i++) { q = stitch(ds - (i == 0 ? 0.0022 : 0.0082), d, 0.0034, 0.00034); o.h += q.x; st = max(st, q.y); } }
  for (int i = 0; i < 2; i++) { q = stitch(d - (i == 0 ? 0.0455 : 0.0555), s, 0.0034, 0.00034); float on = step(0.036, d); o.h += on*q.x; st = max(st, on*q.y); }
  { float dk = abs(d - 0.300) - 0.075, on = smoothstep(-0.55, -0.75, cos(a)); o.h += on*0.0007*smoothstep(0.0006, -0.0006, dk); q = stitch(dk + 0.0028, s, 0.0034, 0.00034); o.h += on*q.x; st = max(st, on*q.y); dirt = max(dirt, on*lineOf(dk, 0.0010)); } // elbow patch
  float band = smoothstep(0.0255, 0.0248, abs(d - 0.128)), edge = lineOf(abs(d-0.128)-0.0252, 0.0007); vec2 hc = vec2(s, d)/0.0021; hc.x += 0.5*floor(hc.y); vec2 hq = abs(fract(hc)-0.5); float net = smoothstep(0.42, 0.48, max(hq.x, hq.y)); o.h += band*(0.00022 + 0.00005*net) - 0.00012*edge; q = stitch(abs(d-0.128)-0.0235, s, 0.0030, 0.00030); o.h += q.x; float tape = q.y;
  o.col = mix(vec3(0.0105,0.0150,0.0270), vec3(0.0195,0.0270,0.0450), smoothstep(0.3, 0.7, mott))*(0.86+0.14*wv)*mix(0.86,1.1,slub); o.rough = mix(0.80, 0.90, mott);
  o.col = mix(o.col, vec3(0.150,0.156,0.160)*mix(0.72,1.0,mott)*(1.0-0.22*net), band); o.rough = mix(o.rough, 0.42, band); o.col *= 1.0 - 0.5*max(dirt, edge*0.6);
  o.col = mix(o.col, vec3(0.055,0.070,0.100), st); o.col = mix(o.col, vec3(0.11), tape); float dust = smoothstep(0.55, 0.80, fbm(p*15.0+4.0)); o.col = mix(o.col, vec3(0.060,0.058,0.056), dust*0.22*(1.0-band)); return o; }`; })();
