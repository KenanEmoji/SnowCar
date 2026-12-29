// Fresh snow you can drive into: a fine mesh around the car, lifted by the fallen snow and pressed down by the tyres.
import * as THREE from 'three';
import { fx } from './fx.js';
import { GLSL_NOISE } from './noise.js';
import { BASE, FLOATS, MAX_DEPTH, TILE, TrackLog } from './tracks.js';

const TILES = 16, SIZE = TILE * TILES, HP = 1024, TP = 2048, BATCH = 2048;
const mod = (a, n) => ((a % n) + n) % n;

/** Uniforms and lookups shared by the ground, the lake and the fresh layer. */
export const coverU = {
  tTracks: { value: null }, tLand: { value: null }, uCoverAt: { value: new THREE.Vector4() }, // window centre xz, fresh depth, layer strength
  uGrid: { value: new THREE.Vector2() },
};
export const GLSL_COVER = /* glsl */ `
uniform sampler2D tTracks; uniform highp vec4 uCoverAt;
vec2 sc_tracks(vec2 p){ // x pressed, y thrown up beside the tyre
  vec2 q = abs(p - uCoverAt.xy); float w = 1.0 - smoothstep(40.0, 44.0, max(q.x, q.y));
  return w <= 0.0 ? vec2(0.0) : clamp(textureLod(tTracks, p / ${SIZE.toFixed(1)}, 0.0).rg, 0.0, 1.0) * w * uCoverAt.w;
}
float sc_cover(){ return smoothstep(0.004, 0.07, uCoverAt.z) * uCoverAt.w; }
// loose snow before any tyre touched it. world: baked map (G road, A trails), y: ground height
float sc_loose(vec2 p, vec4 world, float y){
  float dry = smoothstep(0.02, 0.2, y);
  float off = (1.0 - smoothstep(0.36, 0.47, world.g)) * (1.0 - smoothstep(0.1, 0.5, world.a)) * dry;
  float drift = 0.72 + 0.56 * sc_noise(p * 0.21) + 0.1 * (sc_noise(p * 1.7) - 0.5);
  return (${BASE.toFixed(3)} * off + uCoverAt.z * mix(0.62, 1.0, dry)) * drift * uCoverAt.w;
}
float sc_height(float loose, vec2 t){ return (loose + t.y * min(loose * 1.1, 0.17)) * (1.0 - t.x); }
float sc_near(vec2 p){ return 1.0 - smoothstep(20.0, 25.4, length(p - uCoverAt.xy)); }`;

/** Vertex side of the layer. Replaces begin_vertex in the snow material. */
export const LAYER_VERTEX = /* glsl */ `
  vec3 transformed = vec3(position.x + uGrid.x, 0.0, position.z + uGrid.y);
  {
    vec2 p = transformed.xz, g = p / ${SIZE.toFixed(1)} * ${HP.toFixed(1)} - 0.5, f = fract(g); ivec2 c = ivec2(floor(g));
    #define LAND(a, b) texelFetch(tLand, (c + ivec2(a, b)) & ${HP - 1}, 0).xyz
    vec3 land = mix(mix(LAND(0, 0), LAND(1, 0), f.x), mix(LAND(0, 1), LAND(1, 1), f.x), f.y);
    vec4 world = textureLod(tWorld, p / uWorldSize + 0.5, 0.0);
    float s = position.y * 0.35; // coarse outer cells average the mark
    vec2 t = 0.25 * (sc_tracks(p + vec2(s, s)) + sc_tracks(p + vec2(-s, s)) + sc_tracks(p + vec2(s, -s)) + sc_tracks(p - vec2(s, s)));
    float h = sc_height(sc_loose(p, world, land.x), t) * sc_near(p);
    transformed.y = land.x + h - 0.012;
    vLand = land.x; vW = transformed; vWN = vec3(land.y, sqrt(max(0.0, 1.0 - dot(land.yz, land.yz))), land.z);
  }`;

function gridGeometry() {
  const axis = [0];
  for (let i = 0, d = 0.07; axis.at(-1) < 25.6; i++) { if (i >= 105) d *= 1.034; axis.push(axis.at(-1) + d); }
  const line = [...axis.slice(1).reverse().map((v) => -v), ...axis], n = line.length, pos = new Float32Array(n * n * 3), nor = new Float32Array(n * n * 3), idx = [];
  const gap = line.map((v, i) => (i ? v - line[i - 1] : line[1] - line[0]));
  for (let i = 0, o = 0; i < n; i++) for (let j = 0; j < n; j++, o += 3) { pos.set([line[i], Math.max(gap[i], gap[j]), line[j]], o); nor[o + 1] = 1; }
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < n - 1; j++) {
    const m = Math.hypot((line[i] + line[i + 1]) / 2, (line[j] + line[j + 1]) / 2); if (m > 25.8) continue; // round patch
    const a = i * n + j, b = a + n; idx.push(a, a + 1, b, b, a + 1, b + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(idx);
  return g;
}

export class SnowCover {
  /** ground: group of terrain and road meshes. layerMaterial: snow material built with the LAYER_VERTEX path. */
  constructor(renderer, scene, ground, lake, layerMaterial) {
    this.log = new TrackLog(); this.r = renderer; this.enabled = renderer.extensions.has('EXT_color_buffer_float');
    this.cam = new THREE.Camera(); this.owner = new Array(TILES * TILES).fill(null); this.queue = [];
    const target = (px, format, type, filter, depthBuffer) => new THREE.WebGLRenderTarget(px, px, { format, type, minFilter: filter, magFilter: filter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer, generateMipmaps: false });
    this.land = target(HP, THREE.RGBAFormat, THREE.FloatType, THREE.NearestFilter, true);
    this.tracks = target(TP, THREE.RGFormat, THREE.HalfFloatType, THREE.LinearFilter, false);
    coverU.tLand.value = this.land.texture; coverU.tTracks.value = this.tracks.texture;

    // top-down height and normal of everything you can drive on
    this.tileU = { value: new THREE.Vector2() };
    const top = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uTile: this.tileU },
      vertexShader: `uniform vec2 uTile; varying float vY; varying vec3 vN;
        void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vY = w.y; vN = normal; gl_Position = vec4((w.xz - uTile) * ${(2 / TILE).toFixed(6)} - 1.0, -w.y / 400.0, 1.0); }`,
      fragmentShader: 'varying float vY; varying vec3 vN; void main(){ vec3 n = normalize(vN); gl_FragColor = vec4(vY, n.x, n.z, 1.0); }',
    });
    this.landScene = new THREE.Scene(); this.pieces = [];
    ground.updateMatrixWorld(true); lake.updateMatrixWorld(true);
    for (const m of [...ground.children, lake]) {
      m.geometry.computeBoundingBox();
      const b = m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld);
      if (b.max.x - b.min.x > 1600) continue; // far mountains
      const copy = new THREE.Mesh(m.geometry, top); copy.matrixAutoUpdate = false; copy.matrixWorldAutoUpdate = false; copy.matrixWorld.copy(m.matrixWorld); copy.frustumCulled = false;
      this.landScene.add(copy); this.pieces.push({ copy, b });
    }

    // wheel marks as instanced quads. Screen blending: each pass presses a little more
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 0, 1, 0, 1, 1, 0], 3)); g.setIndex([0, 1, 2, 2, 1, 3]);
    this.inst = new THREE.InstancedInterleavedBuffer(new Float32Array(BATCH * FLOATS), FLOATS).setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('seg', new THREE.InterleavedBufferAttribute(this.inst, 4, 0)); g.setAttribute('kind', new THREE.InterleavedBufferAttribute(this.inst, 4, 4));
    const screen = { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, depthTest: false, depthWrite: false, side: THREE.DoubleSide, transparent: true };
    this.marks = new THREE.Mesh(g, new THREE.ShaderMaterial({
      ...screen, blendSrc: THREE.OneMinusDstColorFactor, blendDst: THREE.OneFactor, uniforms: { uTile: this.tileU },
      vertexShader: `attribute vec4 seg, kind; uniform vec2 uTile; varying vec2 vP; varying vec4 vK; varying float vS;
        void main(){ vec2 d = normalize(seg.zw - seg.xy), n = vec2(-d.y, d.x); float w = kind.x + 0.26; vS = position.y * w; vK = kind;
          vP = mix(seg.xy - d * 0.05, seg.zw + d * 0.05, position.x) + n * vS; gl_Position = vec4((vP - uTile) * ${(2 / TILE).toFixed(6)} - 1.0, 0.0, 1.0); }`,
      fragmentShader: `${GLSL_NOISE} varying vec2 vP; varying vec4 vK; varying float vS;
        void main(){ float n = sc_noise(vP * 9.0), m = sc_noise(vP * 27.0), l = abs(vS) + (m - 0.5) * 0.03;
          float press = (1.0 - smoothstep(vK.x - 0.035, vK.x + 0.05, l)) * vK.y;
          float side = 1.0 + 0.85 * vK.w * sign(vS), b = (l - vK.x - 0.075) / 0.062;
          gl_FragColor = vec4(press, exp(-b * b) * vK.z * side * (0.45 + 0.6 * n + 0.45 * m), 0.0, 1.0); }`,
    }));
    this.marks.frustumCulled = false; this.markScene = new THREE.Scene(); this.markScene.add(this.marks);
    this.fade = { value: 1 }; this.applied = 1;
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      ...screen, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, uniforms: { uK: this.fade },
      vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: 'uniform float uK; void main(){ gl_FragColor = vec4(uK); }',
    }));
    quad.frustumCulled = false; this.fadeScene = new THREE.Scene(); this.fadeScene.add(quad);

    this.mesh = new THREE.Mesh(gridGeometry(), layerMaterial);
    this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.renderOrder = -1; this.mesh.visible = this.enabled;
    scene.add(this.mesh);
  }

  get depth() { return this.log.depth; }

  into(target, a, b, draw) {
    const px = target.width / TILES;
    for (const v of [target.viewport, target.scissor]) v.set(mod(a, TILES) * px, mod(b, TILES) * px, px, px);
    target.scissorTest = true; this.tileU.value.set(a * TILE, b * TILE);
    this.r.setRenderTarget(target); draw();
  }

  stamp(list) {
    const { data } = this.log;
    for (let from = 0; from < list.length; from += BATCH) {
      const n = Math.min(BATCH, list.length - from), out = this.inst.array;
      for (let k = 0; k < n; k++) {
        const i = list[from + k], o = k * FLOATS, left = this.log.left(i);
        out.set(data.subarray(i * FLOATS, i * FLOATS + FLOATS), o); out[o + 5] *= left; out[o + 6] *= left;
      }
      this.inst.clearUpdateRanges(); this.inst.addUpdateRange(0, n * FLOATS); this.inst.needsUpdate = true; this.marks.geometry.instanceCount = n;
      this.r.render(this.markScene, this.cam);
    }
  }

  buildTile(a, b) {
    const x = a * TILE, z = b * TILE;
    for (const { copy, b: box } of this.pieces) copy.visible = box.min.x < x + TILE && box.max.x > x && box.min.z < z + TILE && box.max.z > z;
    this.into(this.land, a, b, () => { this.r.clear(); this.r.render(this.landScene, this.cam); });
    this.into(this.tracks, a, b, () => { this.r.clear(); const list = this.log.inTile(a, b); if (list.length) this.stamp(list); });
    this.owner[mod(a, TILES) * TILES + mod(b, TILES)] = `${a},${b}`;
  }

  /** Compile the helper programs while the loading screen is up. */
  warm(car) {
    if (!this.enabled) return;
    const a = Math.floor(car.x / TILE), b = Math.floor(car.z / TILE);
    this.buildTile(a, b);
    this.marks.geometry.instanceCount = 0; this.into(this.tracks, a, b, () => { this.r.render(this.markScene, this.cam); this.r.render(this.fadeScene, this.cam); });
    this.r.setRenderTarget(null);
  }

  /** dt: game time. strength: snowfall 0..1. */
  update(dt, strength, car, camera, rolling) {
    const { log, r } = this, U = coverU.uCoverAt.value;
    log.weather(dt, strength);
    const added = rolling ? log.roll(car) : [];
    if (!this.enabled) return;
    // keep both the car and the ground in front of the camera inside the patch
    let dx = camera.position.x - car.x, dz = camera.position.z - car.z; const far = Math.hypot(dx, dz), k = far > 0.01 ? Math.min(0.45, 7 / far) : 0;
    const x = car.x + dx * k, z = car.z + dz * k, a0 = Math.floor(x / TILE), b0 = Math.floor(z / TILE);
    U.set(x, z, log.depth, fx.normal.value * fx.noise.value);
    coverU.uGrid.value.set(Math.round(x / 0.07) * 0.07, Math.round(z / 0.07) * 0.07);
    this.mesh.visible = U.w > 0.02 && far < 60;

    const old = r.getRenderTarget(), colour = r.getClearColor(new THREE.Color()), alpha = r.getClearAlpha();
    r.setClearColor(0x000000, 0);
    if (this.at !== `${a0},${b0}`) {
      this.at = `${a0},${b0}`; this.queue = [];
      for (let i = -TILES / 2; i < TILES / 2; i++) for (let j = -TILES / 2; j < TILES / 2; j++) {
        const a = a0 + i, b = b0 + j;
        if (this.owner[mod(a, TILES) * TILES + mod(b, TILES)] !== `${a},${b}`) this.queue.push([a, b, Math.hypot(i + 0.5, j + 0.5)]);
      }
      this.queue.sort((p, q) => p[2] - q[2]);
    }
    if (this.applied / log.fill > 1.012) { // new snow falls into every mark at once
      this.fade.value = log.fill / this.applied; this.applied = log.fill;
      const t = this.tracks; t.viewport.set(0, 0, TP, TP); t.scissorTest = false; r.setRenderTarget(t); r.render(this.fadeScene, this.cam);
    }
    // nearby tiles at once, the rest spread over the next frames
    for (let n = 0; this.queue.length && (n < 3 || this.queue[0][2] < 5); n++) { const [a, b] = this.queue.shift(); this.buildTile(a, b); }
    const touched = new Map(); for (const i of added) for (const t of log.tilesOf(i)) touched.set(t.join(), t);
    for (const [name, [a, b]] of touched) if (this.owner[mod(a, TILES) * TILES + mod(b, TILES)] === name) this.into(this.tracks, a, b, () => this.stamp(added));
    r.setRenderTarget(old); r.setClearColor(colour, alpha);
  }
}
export { MAX_DEPTH };
