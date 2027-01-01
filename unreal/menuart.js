// The picture behind the menu: fresh tyre tracks in a snowy clearing at dusk, lit from behind by the car's own headlamps. The car itself is not in it.
// Drawn once by a ray marcher in the browser (node export.mjs <folder> menu) and saved as tex/T_Menu.png; the game only shows the finished picture.
const W = 2560, H = 1440, AA = 2;
const FRAG = `#version 300 es
precision highp float; out vec4 O; uniform vec2 size;
float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a*noise(p); p = mat2(.8,-.6,.6,.8)*p*2.03 + 17.1; a *= .5; } return s; }
float way(float z){ return 1.55 + .10*z - .0105*z*z*smoothstep(0., 30., z) + .9*sin(z*.085 + .3); } // where the car drove
float slope(float z){ return (way(z + .05) - way(z - .05)) / .1; }
// one wheel: the pressed floor with the blocks of the tread, and the snow it pushed up on both sides
float rut(float a, float s, float k){ float w = .105, d = abs(a), in_ = 1. - smoothstep(w - .012, w + .030, d);
  float row = s / .062 + d * 7. * (a > 0. ? 1. : -1.) * k, block = smoothstep(.10, .24, abs(fract(row) - .5)) , rib = smoothstep(.008, .018, abs(d - .045)), lug = block * rib;
  float crumble = .5 + .9*noise(vec2(a*26., s*19.)), berm = exp(-pow((d - .175)/.060, 2.)) * .042 * crumble + exp(-pow((d - .26)/.11, 2.)) * .014;
  return -in_ * (.098 + .022*lug + .008*noise(vec2(a*60., s*55.))) + berm * (1. - in_); }
float ground(vec2 p, bool fine){ float h = .55*(fbm(p*.11 + 3.) - .5) + .16*(fbm(p*.42 + 9.) - .5); float drift = noise(vec2(p.x*.9 + p.y*.5, p.y*.16 - p.x*.10)); h += .05*drift*drift;
  h += .010*p.y * smoothstep(4., 40., p.y); if (fine) h += .012*(fbm(p*5.5) - .5) + .0035*(noise(p*31.) - .5) + .0016*(noise(p*83.) - .5);
  float c = (p.x - way(p.y)) / sqrt(1. + pow(slope(p.y), 2.)), s = p.y * 1.02, near = smoothstep(1.6, .9, abs(c));
  h += near * (rut(c - .715, s, 1.) + rut(c + .715, s, -1.)); return h; }
vec3 normal(vec2 p, float e){ return normalize(vec3(ground(p - vec2(e,0), true) - ground(p + vec2(e,0), true), 2.*e, ground(p - vec2(0,e), true) - ground(p + vec2(0,e), true))); }
const vec3 LA = vec3(1.05, 1.02, -2.6), LB = vec3(2.15, 1.02, -2.6);
vec3 beam(vec3 p, vec3 n, vec3 from, out float lit){ vec3 to = vec3(way(13.) + .3, -.35, 13.) - from, l = from - p; float d = length(l); l /= d; float a = acos(clamp(dot(normalize(to), -l), 0., 1.));
  float cone = exp(-pow(a/.30, 2.)) * .85 + exp(-pow(a/.11, 2.)) * 1.5; float sh = 1.; vec3 q = p + vec3(0, .006, 0); for (int i = 1; i <= 26; i++) { float t = .018 * float(i) * (1. + .07*float(i)); vec3 r = q + l*t; float g = r.y - ground(r.xz, t < .25); sh = min(sh, .5 + g/(t*.06 + .002)); } sh = smoothstep(0., 1., clamp(sh, 0., 1.));
  lit = cone * sh * 26. / (d*d + 9.); float wrap = max(0., (dot(n, l) + .10) / 1.10); return vec3(1., .50, .17) * lit * wrap; }
vec3 sky(vec3 d){ float y = max(d.y, 0.); vec3 c = mix(vec3(.100, .165, .285), vec3(.022, .046, .105), smoothstep(0., .34, y)); c = mix(c, vec3(.006, .014, .040), smoothstep(.2, .8, y)); c += vec3(.16, .085, .055) * exp(-y*13.) * exp(-pow((d.x - .33)*1.9, 2.));
  float cl = fbm(vec2(d.x*2.4/(y + .22), 2.2/(y + .22))); c = mix(c, c*.55 + vec3(.012, .018, .030), smoothstep(.45, .75, cl)*.55); vec2 g = d.xy/d.z*330.; vec2 i = floor(g); float st = hash(i + 7.); c += smoothstep(.9975, 1., st) * smoothstep(.45, .05, length(fract(g) - .5)) * vec3(.55, .65, .85) * smoothstep(.10, .35, y) * (1. - smoothstep(.45, .62, cl)); return c; }
// a fir seen from the side: p.y from the ground (0) to the tip (1). x: covered, y: snow on the boughs
vec2 fir(vec2 p, float seed){ if (p.y < 0. || p.y > 1.) return vec2(0.); float n = 11. + 6.*hash(vec2(seed, 3.)), y = p.y*n, tier = fract(y), side = p.x > 0. ? 1. : 2.; float w = (1. - p.y) * (.175 + .05*hash(vec2(seed, 5.))); float long_ = .62 + .38*hash(vec2(floor(y)*3.1 + side, seed));
  float edge = w * long_ * mix(1.12, .42, pow(tier, .7)) * (.86 + .28*noise(vec2(p.y*170., seed + side))) + .0035; float in_ = smoothstep(edge, edge*.90 - .001, abs(p.x)); float snow = smoothstep(.02, .30, tier) * smoothstep(.62, .25, tier) * smoothstep(.15, .9, abs(p.x)/edge + .25*noise(p*90. + seed)); return vec2(in_, snow); }
vec4 forest(vec3 ro, vec3 rd, float z, float gap, float tall, float k){ float t = (z - ro.z)/rd.z; vec3 p = ro + rd*t; vec4 c = vec4(0.); float base = ground(vec2(p.x, z), false) - .25; float cell = floor(p.x/gap); for (int i = -2; i <= 2; i++) { float id = cell + float(i); float s = id*1.37 + k*31.; if (hash(vec2(s, 1.)) < .16) continue; float cx = (id + .5 + .8*(hash(vec2(s, 2.)) - .5))*gap, hi = tall*(.34 + .80*hash(vec2(s, 4.))); vec2 f = fir(vec2((p.x - cx)/hi, (p.y - base)/hi), s); if (f.x > c.a) { float glow = exp(-pow((p.x - way(z*.8))/(z*.22), 2.)) * smoothstep(.55, 0., (p.y - base)/hi); vec3 col = mix(vec3(.0045, .0085, .016), vec3(.040, .065, .110), f.y*.75); col += vec3(1., .58, .26) * glow * (.014 + .075*f.y) * 900./(z*z); c = vec4(col, f.x); } } return c; }
vec3 shade(vec2 px){ vec2 u = (px - .5*size)/size.y; vec3 ro = vec3(0., 1.28 + ground(vec2(0.), false), 0.), f = normalize(vec3(.035, -.125, 1.)), r = normalize(cross(vec3(0,1,0), f)), up = cross(f, r), rd = normalize(f*1.02 + r*u.x + up*u.y);
  vec3 c = sky(rd), mist = vec3(.075, .125, .215); float tHit = -1., t = .6, last = .6; 
  if (rd.y < .06) for (int i = 0; i < 420; i++) { vec3 p = ro + rd*t; float g = p.y - ground(p.xz, t < 14.); if (g < .0006*t) { tHit = t; break; } last = t; t += max(.004*t, g*.42); if (t > 95.) break; }
  // the forest stands in rows, the far ones drown in the mist
  for (int i = 4; i >= 0; i--) { float z = 24. + 9.*float(i) + 2.5*float(i*i); if (tHit > 0. && (ro + rd*tHit).z < z) continue; float low = exp(-max(0., rd.y + .012)*55.); vec4 w = forest(ro, rd, z, 1.75 + .22*float(i), 7.0 + 1.3*float(i), float(i)); float m = max(1. - exp(-z*.0135), low*.72); c = mix(c, mix(w.rgb, mist*(.78 + .3*rd.x), m), w.a); }
  if (tHit > 0.) { vec3 p = ro + rd*tHit; float e = max(.0022, tHit*.0011); vec3 n = normal(p.xz, e); float c0 = abs(abs((p.x - way(p.z))/sqrt(1. + pow(slope(p.z), 2.))) - .715); float deep = 1. - smoothstep(.07, .14, c0);
    vec3 alb = mix(vec3(.80, .86, .95), vec3(.66, .74, .86), deep*.7); float up_ = .5 + .5*n.y; vec3 amb = mix(vec3(.020, .034, .066), vec3(.058, .098, .182), up_*up_) * (1. - .50*deep) * (1. + .30*dot(n, normalize(vec3(.5, .3, .8)))); amb += vec3(.045, .030, .026) * max(0., dot(n, normalize(vec3(.35, .12, 1.)))) ;
    float la, lb; vec3 L = beam(p, n, LA, la) + beam(p, n, LB, lb); vec3 col = alb*(amb*1.0 + L*1.75) + vec3(.9, .42, .18)*.030*(la + lb)*alb; // light that wanders inside the snow
    float sc = tHit*.0016 + .0045; vec2 g = p.xz/sc; float sp = hash(floor(g)); col += step(.9986, sp) * smoothstep(.5, .1, length(fract(g) - .5)) * (L*3.2 + amb*1.5) * smoothstep(15., 3., tHit);
    float m = 1. - exp(-max(0., tHit - 5.)*.0150); c = mix(col, mist*(.80 + .3*rd.x), m); }
  // light in the air between the eye and the trees
  c += vec3(1., .58, .27) * .020 * exp(-pow((u.x - .20)/.34, 2.)) * exp(-pow((u.y + .03)/.13, 2.));
  return c; }
void main(){ vec2 px = gl_FragCoord.xy; vec3 c = shade(px); vec2 v = (px/size - .5); c *= 1. - .55*dot(v, v)*1.6; c *= mix(.62, .95, smoothstep(.15, .75, px.x/size.x)); c = (c*(2.51*c + .03))/(c*(2.43*c + .59) + .14); c = mix(c*12.92, 1.055*pow(max(c, 0.), vec3(1./2.4)) - .055, step(.0031308, c)); c += (hash(px + .5) + hash(px + 71.3) - 1.)/255.; O = vec4(c, 1.); }`;
export async function menuart(save) {
  const big = document.createElement('canvas'); big.width = W * AA; big.height = H * AA; const g = big.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false }); if (!g) throw new Error('no WebGL2');
  const make = (kind, text) => { const s = g.createShader(kind); g.shaderSource(s, text); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(s)); return s; };
  const p = g.createProgram(); g.attachShader(p, make(g.VERTEX_SHADER, '#version 300 es\nvoid main(){ gl_Position = vec4(vec2(gl_VertexID == 1 ? 3 : -1, gl_VertexID == 2 ? 3 : -1), 0, 1); }')); g.attachShader(p, make(g.FRAGMENT_SHADER, FRAG)); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p));
  g.useProgram(p); g.uniform2f(g.getUniformLocation(p, 'size'), big.width, big.height); g.viewport(0, 0, big.width, big.height); g.enable(g.SCISSOR_TEST);
  const N = 160, one = new Uint8Array(4); for (let y = 0; y < big.height; y += N) for (let x = 0; x < big.width; x += N) { g.scissor(x, y, N, N); g.drawArrays(g.TRIANGLES, 0, 3); g.readPixels(x, y, 1, 1, g.RGBA, g.UNSIGNED_BYTE, one); } // small pieces: one long drawing would make Windows restart the graphics driver
  const c = document.createElement('canvas'); c.width = W; c.height = H; const k = c.getContext('2d'); k.imageSmoothingQuality = 'high'; k.drawImage(big, 0, 0, W, H);
  await save('tex/T_Menu.png', await new Promise((r) => c.toBlob(r, 'image/png')));
}
