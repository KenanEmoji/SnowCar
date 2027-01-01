// Runs the game's own builders in a browser and saves every model, texture and layout for Unreal.
// Attributes travel in UV sets: uv0 as in the game, uv1/uv2 carry what the shaders need (see `pack`).
import { menuart } from './menuart.js';
import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/800.css';
import '@fontsource/barlow-condensed/800-italic.css';
import * as T from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildForest, buildProps, buildRockMeshes, cabinSpots, villagePasses } from '../src/forest.js';
import { buildHouses, HOUSES, chimneys } from '../src/houses.js';
import { buildNiva, loadCabin, WHEEL_R } from '../src/niva.js';
import { meshShell } from '../src/niva-shell.js';
import { surfaceNets } from '../src/sdf.js';
import { Car } from '../src/physics.js';
import { createMirrors } from '../src/mirrors.js';
import { buildSettlement } from '../src/settlement.js';
import { SUN } from '../src/sky.js';
import { buildGround } from '../src/snow.js';
import { EYE } from '../src/cockpit.js';
import { dash, LEVER, mirrorHousing, sideTrim, WHEEL } from '../src/cabin-shapes.js';
import { driver } from './driver/export.js';
import { glyphs, items, knob, lamps, M as IM, radio } from './items.js';
import { cap, heap, lump } from './snowparts.js';
import { build as buildTest, drawMap, field, forUnreal, isFree } from './testground.js';
import { buildRocks, buildTrees, ground, LAKE, Obstacles, SPAWN, track, TRAILS, WORLD_SIZE } from '../src/world.js';

const save = async (name, body) => { const r = await fetch(`/__save?name=${encodeURIComponent(name)}`, { method: 'POST', body }); if (!r.ok) throw new Error(`${name}: ${await r.text()}`); };
const out = { textures: {}, materials: {}, meshes: {}, nodes: {} };
const names = new Map(), pictures = new Map();
const V = (v) => [v.x, v.y, v.z];

async function picture(name, t, srgb) {
  if (pictures.has(t)) return pictures.get(t);
  pictures.set(t, name);
  const im = t.image; let c = im;
  if (im.data) { c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(im.data), im.width, im.height), 0, 0); }
  // canvas textures are flipped by three.js on upload; data textures are not
  const f = document.createElement('canvas'); f.width = c.width; f.height = c.height; const g = f.getContext('2d');
  g.translate(0, f.height); g.scale(1, -1); g.drawImage(c, 0, 0); // store v = 0 at the top row for Unreal: row 0 is v 0
  const src = t.flipY && !im.data ? f : c;
  await save(`tex/${name}.png`, await new Promise((r) => src.toBlob(r, 'image/png')));
  out.textures[name] = { srgb, w: c.width, h: c.height };
  return name;
}
async function material(m, hint) {
  if (names.has(m)) return names.get(m);
  const name = `${hint}_${[...names.values()].filter((n) => n.startsWith(`${hint}_`)).length}`; names.set(m, name);
  out.materials[name] = {
    type: m.type, color: m.color ? m.color.toArray() : [1, 1, 1], rough: m.roughness ?? 0.6, metal: m.metalness ?? 0, coat: m.clearcoat ?? 0,
    emissive: m.emissive ? m.emissive.clone().multiplyScalar(m.emissiveIntensity).toArray() : [0, 0, 0], opacity: m.transparent ? m.opacity : 1, transparent: !!m.transparent, alphaTest: m.alphaTest, twoSided: m.side === T.DoubleSide,
    map: m.map ? await picture(`T_${name}`, m.map, true) : null, emissiveMap: m.emissiveMap ? await picture(`T_${name}_E`, m.emissiveMap, true) : null,
  };
  return name;
}
const named = (group, prefix) => { for (const [k, m] of Object.entries(group)) if (m?.isMaterial) names.set(m, `${prefix}_${k}`); };
async function describe() { for (const [m, n] of [...names]) if (!out.materials[n]) { names.delete(m); const real = await material(m, n); out.materials[n] = out.materials[real]; delete out.materials[real]; names.set(m, n); } }

const f32 = (g, k, i, c) => (g.attributes[k] ? g.attributes[k].array[i * g.attributes[k].itemSize + c] : 0);
/** Same attribute layout for every mesh. uv1, uv2: house (r g)(b kind), car (ao inside)(0 0), road (tangent)(0 0). */
function pack(g, matrix) {
  const n = g.attributes.position.count, o = new T.BufferGeometry(), a = new Float32Array(n * 2), b = new Float32Array(n * 2), uv = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) {
    uv[i * 2] = f32(g, 'uv', i, 0); uv[i * 2 + 1] = f32(g, 'uv', i, 1);
    if (g.attributes.tint) { a[i * 2] = f32(g, 'tint', i, 0); a[i * 2 + 1] = f32(g, 'tint', i, 1); b[i * 2] = f32(g, 'tint', i, 2); b[i * 2 + 1] = f32(g, 'tint', i, 3); }
    else if (g.attributes.road) { uv[i * 2] = f32(g, 'road', i, 0); uv[i * 2 + 1] = f32(g, 'road', i, 1); a[i * 2] = f32(g, 'road', i, 2); a[i * 2 + 1] = f32(g, 'road', i, 3); }
    else if (g.attributes.extra) { a[i * 2] = f32(g, 'ao', i, 0); a[i * 2 + 1] = f32(g, 'extra', i, 0); b[i * 2] = f32(g, 'extra', i, 1); b[i * 2 + 1] = f32(g, 'extra', i, 2); } // seats: which panel, and the place on it
    else { a[i * 2] = g.attributes.ao ? f32(g, 'ao', i, 0) : 1; a[i * 2 + 1] = f32(g, 'inside', i, 0); }
  }
  o.setAttribute('position', new T.BufferAttribute(new Float32Array(g.attributes.position.array), 3)); o.setAttribute('normal', new T.BufferAttribute(new Float32Array(g.attributes.normal.array), 3));
  o.setAttribute('uv', new T.BufferAttribute(uv, 2)); o.setAttribute('uv1', new T.BufferAttribute(a, 2)); o.setAttribute('uv2', new T.BufferAttribute(b, 2));
  o.setIndex(g.index ? [...g.index.array] : Array.from({ length: n }, (_, i) => i));
  if (matrix) { o.applyMatrix4(matrix); if (matrix.determinant() < 0) { const x = o.index.array; for (let i = 0; i < x.length; i += 3) [x[i + 1], x[i + 2]] = [x[i + 2], x[i + 1]]; } }
  return o;
}
/** Bakes all visible meshes below `root` into one mesh with a slot per material, relative to `origin`. */
async function bake(name, root, { origin = new T.Matrix4(), skip = () => false, hint = 'mat', weld = true, only = null } = {}) {
  root.updateWorldMatrix(true, true);
  const inv = origin.clone().invert(), buckets = new Map(), jobs = [];
  (function walk(o) {
    if (!o.visible || skip(o)) return;
    if (o.isMesh && !o.isInstancedMesh && (!only || only(o))) jobs.push(o);
    o.children.forEach(walk);
  })(root);
  for (const o of jobs) {
    if (o.material.isShaderMaterial) continue;
    const slot = await material(o.material, hint), g = pack(o.geometry, inv.clone().multiply(o.matrixWorld));
    if (!buckets.has(slot)) buckets.set(slot, []); buckets.get(slot).push(g);
  }
  if (!buckets.size) throw new Error(`${name} is empty`);
  const parts = [...buckets].map(([slot, l]) => { const g = l.length > 1 ? mergeGeometries(l) : l[0]; return [slot, weld ? mergeVertices(g, 1e-5) : g]; });
  const group = new T.Group(); // one primitive per slot; Unreal joins them
  if (!name) return parts;
  const mesh = parts.length > 1 ? new T.Mesh(mergeGeometries(parts.map((p) => p[1]), true), parts.map(([s]) => new T.MeshStandardMaterial({ name: s }))) : new T.Mesh(parts[0][1], new T.MeshStandardMaterial({ name: parts[0][0] }));
  mesh.name = name; group.add(mesh); group.name = `${name}_root`;
  await save(`mesh/${name}.glb`, await new GLTFExporter().parseAsync(group, { binary: true }));
  const box = new T.Box3().setFromObject(mesh); out.meshes[name] = { slots: parts.map((p) => p[0]), tris: parts.reduce((s, p) => s + p[1].index.count / 3, 0), min: V(box.min), max: V(box.max) };
  console.log(name, JSON.stringify(out.meshes[name].tris), parts.length, 'slots');
}
/** Skinned mesh for Unreal. bones: [name, parent, position]. boneOf: vertex index -> bone. morphs: [name, parts] with the same vertices. */
async function rigged(name, parts, bones, boneOf, morphs = []) {
  const join = (p) => (p.length > 1 ? mergeGeometries(p.map((q) => q[1].clone()), true) : p[0][1].clone()), g = join(parts), n = g.attributes.position.count;
  const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4); for (let i = 0; i < n; i++) { si[i * 4] = boneOf ? boneOf(i) : 0; sw[i * 4] = 1; }
  g.setAttribute('skinIndex', new T.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new T.BufferAttribute(sw, 4));
  if (morphs.length) {
    g.morphTargetsRelative = true; g.morphAttributes.position = []; g.morphAttributes.normal = [];
    for (const [label, p] of morphs) { const m = join(p); if (m.attributes.position.count !== n) throw new Error(`${label}: vertex count differs`); for (const k of ['position', 'normal']) { const d = Float32Array.from(m.attributes[k].array, (v, i) => v - g.attributes[k].array[i]), a = new T.BufferAttribute(d, 3); a.name = label; g.morphAttributes[k].push(a); } }
  }
  const list = bones.map(([b, , p]) => { const o = new T.Bone(); o.name = b; o.position.set(...p); return o; });
  bones.forEach(([, parent], i) => { if (parent !== null) { const j = bones.findIndex((b) => b[0] === parent); list[j].add(list[i]); list[i].position.sub(new T.Vector3(...bones[j][2])); } });
  const mats = parts.map(([s]) => new T.MeshStandardMaterial({ name: s })), mesh = new T.SkinnedMesh(g, mats.length > 1 ? mats : mats[0]); mesh.name = name;
  if (morphs.length) { mesh.morphTargetDictionary = Object.fromEntries(morphs.map((m, i) => [m[0], i])); mesh.morphTargetInfluences = morphs.map(() => 0); }
  const group = new T.Group(); group.name = `${name}_root`; group.add(list[0], mesh); group.updateMatrixWorld(true); mesh.bind(new T.Skeleton(list));
  await save(`mesh/${name}.glb`, await new GLTFExporter().parseAsync(group, { binary: true }));
  out.meshes[name] = { slots: parts.map((p) => p[0]), tris: g.index.count / 3, bones: bones.map((b) => b[0]), morphs: morphs.map((m) => m[0]) }; console.log(name, out.meshes[name].tris, morphs.length, 'morphs');
}
/** Hidden frame that carries the physics: one box-like hull and a bone per wheel. */
async function chassis(niva) {
  const hull = mergeGeometries([new T.BoxGeometry(3.46, 0.56, 1.56).translate(-0.02, 0.8, 0), new T.BoxGeometry(1.7, 0.55, 1.16).translate(-0.5, 1.36, 0)]), tiny = niva.wheels.map((w) => new T.BoxGeometry(0.02, 0.02, 0.02).translate(w.x, WHEEL_R, w.z));
  const g = pack(mergeGeometries([hull, ...tiny])), base = hull.attributes.position.count;
  await rigged('SK_Niva', [['car_trim', g]], [['Root', null, [0, 0, 0]], ...['FL', 'FR', 'RL', 'RR'].map((k, i) => [`Wheel_${k}`, 'Root', [niva.wheels[i].x, WHEEL_R, niva.wheels[i].z]])], (i) => (i < base ? 0 : 1 + Math.floor((i - base) / 24)));
}
const pose = (o, parent) => { o.updateWorldMatrix(true, false); const m = parent.matrixWorld.clone().invert().multiply(o.matrixWorld), p = new T.Vector3(), q = new T.Quaternion(), s = new T.Vector3(); m.decompose(p, q, s); return { p: V(p), q: [q.x, q.y, q.z, q.w], s: V(s) }; };

/** The game's shapes in smaller steps: from the seat and in shadows the coarse ones show teeth along the window edges. */
async function fine() {
  const cabin = await loadCabin(); cabin.dash = surfaceNets(dash, [0.17, 0.75, -0.76], [0.64, 1.25, 0.76], 0.005); cabin.trim = surfaceNets(sideTrim, [-1.39, 0.59, 0.55], [0.49, 1.21, 0.81], 0.006); cabin.mirror = surfaceNets(mirrorHousing, [0.27, 1.13, 0.7], [0.39, 1.35, 1.03], 0.003);
  return [meshShell(0.0105, 2), cabin];
}
async function car() {
  const niva = buildNiva(...await fine()), body = niva.body, C = niva.cockpit;
  const early = new Set(C.root.children), panes = []; createMirrors(niva, EYE); body.traverse((o) => { if (o.isMesh && o.material.map?.isRenderTargetTexture) { o.material = niva.materials.mirror; panes.push(o); } }); // inside, left, right: Unreal draws what they show
  const stalk = new Set(C.root.children.filter((o) => !early.has(o) && !panes.includes(o)));
  body.traverse((o) => { const i = o.material?.map?.image; if (i?.width === 420 && i.height === 900) names.set(o.material, 'cab_lcd'); if (i?.width === 1024 && i.height === 300) names.set(o.material, 'cab_radio'); });
  named(niva.materials, 'car'); named(C.materials, 'cab');
  const sim = new Car(new Obstacles([])); sim.reset(0);
  const L = { left: false, right: false, beam: 1, high: false, hazard: false, lit: false, signal: 0, flashing: false }, st = { snow: 0, time: 0, inside: true, lights: L, handbrake: false };
  const show = (steer, rpm = 900, speed = 0) => { sim.steer = steer / 3.1; sim.rpm = rpm; sim.vx = speed; sim.vz = 0; C.update(sim, 0, st); niva.group.updateWorldMatrix(true, true); };
  niva.setLamps(L, sim, 1); show(0);
  await document.fonts.ready;
  // moving groups, found by where the cabin puts them
  const at = (x, y, z) => { const g = C.root.children.find((o) => o.isGroup && Math.hypot(o.position.x - x, o.position.y - y, o.position.z - z) < 1e-6); if (!g) throw new Error(`no part at ${x} ${y} ${z}`); return g; };
  const column = at(WHEEL.x, WHEEL.y, WHEEL.z), rim = column.children[0], lever = at(LEVER.x, LEVER.y, LEVER.z), brake = at(-0.6, 0.695, 0.03);
  // moving parts are the nodes whose matrix changes between two states
  const all = []; C.root.traverse((o) => all.push(o)); const before = all.map((o) => o.matrix.clone());
  show(0, 6000, 40); const needles = all.filter((o, i) => !o.matrix.equals(before[i]) && ![rim, lever, brake, C.charm, column].includes(o) && o !== C.root); show(0);
  console.log('moving besides wheel and levers:', needles.length);
  const driver = body.children.find((g) => g.isGroup && g.children.some((c) => c.children.some((d) => d.children.some((e) => e.isSkinnedMesh))));
  const moving = [rim, lever, brake, C.charm, ...needles];
  const glass = new Set([niva.materials.glass, niva.materials.doorGlass, niva.materials.glassEdge]);
  const inCabin = new Set(); C.root.traverse((o) => inCabin.add(o)); const doors = body.children.filter((o) => o.material === niva.materials.doorGlass);
  const wipers = body.children.filter((o) => o.isGroup && Math.abs(o.rotation.z - 0.831) < 1e-6);
  const special = new Set([...panes, ...stalk, niva.housings, ...moving, driver, ...wipers, ...body.children.filter((o) => o.material?.isShaderMaterial)]);
  await bake('SM_Niva_Body', body, { skip: (o) => special.has(o) || inCabin.has(o) || glass.has(o.material) || o.material === niva.materials.lens, hint: 'ext' });
  await bake('SM_Niva_Axles', niva.axles, { hint: 'ext' });
  await bake('SM_Niva_Glass', body, { skip: (o) => special.has(o) || inCabin.has(o), only: (o) => (glass.has(o.material) || o.material === niva.materials.lens) && !doors.includes(o), hint: 'ext' });
  for (const [i, d] of doors.entries()) await bake(`SM_Niva_DoorGlass_${i ? 'R' : 'L'}`, d, { hint: 'ext' });
  await bake('SM_Niva_Cabin', C.root, { skip: (o) => special.has(o), hint: 'cabx' });
  for (const [n, o] of [['Wheel', rim], ['Lever', lever], ['Handbrake', brake], ['Charm', C.charm], ...needles.map((o, i) => [`Needle${i}`, o]), ...wipers.map((o, i) => [`Wiper${i}`, o.children[0]])]) {
    await bake(`SM_Niva_${n}`, o, { origin: o.matrixWorld.clone(), hint: 'cabx', skip: (q) => q !== o && special.has(q) }); out.nodes[n] = pose(o, body);
  }
  for (const [i, o] of panes.entries()) { await bake(`SM_Niva_Mirror${i}`, o, { origin: o.matrixWorld.clone(), hint: 'cabx' }); out.nodes[`Mirror${i}`] = pose(o, body); }
  await bake('SM_Niva_MirrorStalk', C.root, { skip: (o) => o.parent === C.root && !stalk.has(o), hint: 'cabx' }); await bake('SM_Niva_MirrorPods', niva.housings, { hint: 'cabx' });
  { const film = body.children.find((o) => o.material?.isShaderMaterial), old = film.material; film.material = new T.MeshStandardMaterial(); names.set(film.material, 'cab_film'); const was = film.visible; film.visible = true; await bake('SM_Niva_Film', film, { hint: 'cabx' }); film.material = old; film.visible = was; }
  { const I = items(); named(IM, 'item'); await bake('SM_Niva_Knob', knob(), { hint: 'item' }); for (const [n, { group, at, turn }] of Object.entries(I)) { await bake(`SM_Item_${n}`, group, { hint: 'item' }); group.position.set(...at); group.rotation.set(turn[2], turn[1], turn[0], 'YZX'); group.updateMatrixWorld(true); out.nodes[`Item${n}`] = pose(group, group); const p = new T.Vector3(), q = new T.Quaternion(), s = new T.Vector3(); group.matrixWorld.decompose(p, q, s); out.nodes[`Item${n}`] = { p: V(p), q: [q.x, q.y, q.z, q.w], s: V(s) }; } }
  await picture('T_Glyphs', glyphs(), false); await picture('T_Lamps', lamps(), true); await picture('T_Radio', radio(), true);
  for (const [n, o] of [['Lever', lever], ['Handbrake', brake], ['Wheel', rim]]) out.nodes[n].euler = [o.rotation.x, o.rotation.y, o.rotation.z];
  await chassis(niva);
  show(0);
  // wheel: right-hand side; the left one is turned around
  const spin = niva.wheels[1].spin; await bake('SM_Niva_WheelTire', spin, { origin: spin.matrixWorld.clone(), hint: 'ext' });
  out.car = { wheels: niva.wheels.map((w) => [w.x, WHEEL_R, w.z]), radius: WHEEL_R, eye: V(EYE), headlights: niva.headlights.map(V) };
  // hand-drawn body details and grain
  const s = { uniforms: {}, vertexShader: '', fragmentShader: '' }; niva.materials.body.onBeforeCompile(s);
  for (const k of ['tSide', 'tTextR', 'tTextL', 'tTop', 'tRear', 'tFront']) await picture(`T_Body_${k.slice(1)}`, s.uniforms[k].value, false);
  const c = { uniforms: {}, vertexShader: '', fragmentShader: '' }; C.materials.dash.onBeforeCompile(c); await picture('T_CabinGrain', c.uniforms.tGrain.value, false);
}

async function world(renderer) {
  const scene = new T.Scene(), spots = cabinSpots(), pass = villagePasses(), clear = (o) => pass(o) && spots.every((c) => (c.x - o.x) ** 2 + (c.z - o.z) ** 2 > 8.5 ** 2);
  const trees = buildTrees().filter(clear), rocks = buildRocks().filter(clear);
  const { group, shared } = buildGround(scene, trees, rocks);
  await picture('T_World', { image: { data: opaque(shared.tWorld.value.image.data), width: 2048, height: 2048 }, flipY: false }, false);
  await picture('T_WorldTrails', { image: { data: alpha(shared.tWorld.value.image.data), width: 2048, height: 2048 }, flipY: false }, false);
  await picture('T_SnowNormal', { image: { ...shared.tSnow.value.image, data: opaque(shared.tSnow.value.image.data) }, flipY: false }, false);
  await picture('T_TreadNormal', { image: { ...shared.tTread.value.image, data: opaque(shared.tTread.value.image.data) }, flipY: false }, false);
  let land = 0, road = 0;
  for (const m of group.children) {
    const isRoad = !!m.geometry.attributes.road, far = !isRoad && land === 64, name = isRoad ? `SM_Road_${road++}` : far ? 'SM_FarHills' : `SM_Land_${land++}`;
    names.set(m.material, isRoad ? 'world_road' : 'world_land'); const g = new T.Group(); g.add(m.clone()); await bake(name, g, { weld: false });
  }
  const forest = new T.Scene(); buildForest(renderer, forest, trees);
  const near = forest.children.filter((o) => o.isInstancedMesh && o.instanceMatrix.count === 900), bark = near.filter((o) => !o.material.map), crown = near.filter((o) => o.material.map);
  names.set(crown[0].material, 'world_pine'); names.set(crown[1].material, 'world_pine'); names.set(bark[0].material, 'world_bark'); names.set(bark[1].material, 'world_bark');
  await describe();
  for (const i of [0, 1]) { const g = new T.Group(); g.add(new T.Mesh(crown[i].geometry, crown[i].material), new T.Mesh(bark[i].geometry, bark[i].material)); await bake(`SM_Pine_${i}`, g, { weld: false }); }
  const rockScene = new T.Scene(); buildRockMeshes(rockScene, rocks); names.set(rockScene.children[0].material, 'world_rock');
  { const g = new T.Group(); g.add(new T.Mesh(rockScene.children[0].geometry, rockScene.children[0].material)); await bake('SM_Rock', g); }
  const props = new T.Scene(); buildProps(props);
  const poles = props.children.filter((o) => o.isInstancedMesh); { const g = new T.Group(); for (const p of poles) g.add(new T.Mesh(p.geometry, p.material)); await bake('SM_Pole', g, { hint: 'prop' }); }
  await bake('SM_RallyProps', props, { hint: 'prop' });
  const settle = new T.Scene(); buildSettlement(settle); await bake('SM_Settlement', settle, { hint: 'prop' });
  const houses = new T.Scene(), hg = buildHouses(houses); names.set(hg.children[0].material, 'world_house');
  for (const [i, m] of hg.children.entries()) { await bake(`SM_House_${i}`, m, { origin: m.matrixWorld.clone().identity().compose(m.position, m.quaternion, m.scale) }); }
  const mats = (im) => Array.from({ length: im.count }, (_, i) => { const m = new T.Matrix4(), p = new T.Vector3(), q = new T.Quaternion(), s = new T.Vector3(); im.getMatrixAt(i, m); m.decompose(p, q, s); return [...V(p), q.x, q.y, q.z, q.w, ...V(s)].map((v) => +v.toFixed(4)); });
  const o = new T.Object3D();
  out.world = {
    size: WORLD_SIZE, lake: LAKE, spawn: { ...SPAWN, y: ground(SPAWN.x, SPAWN.z).y }, sun: V(SUN), chimneys: chimneys(),
    houses: HOUSES.map((h) => ({ p: [h.x, h.y, h.z], angle: h.angle, type: h.type })),
    trees: trees.map((t, i) => { o.position.set(t.x, t.y, t.z); o.rotation.set(t.lean, t.rot, t.lean * 0.7); const w = t.h * (0.86 + (i % 7) * 0.05); return [t.x, t.y, t.z, ...o.quaternion.toArray(), w, t.h, w].map((v) => +v.toFixed(4)); }),
    rocks: mats(rockScene.children[0]), poles: mats(poles[0]),
    track: Array.from({ length: Math.floor(track.count / 8) }, (_, i) => [track.x[i * 8], track.y[i * 8], track.z[i * 8]].map((v) => +v.toFixed(2))),
  };
}
/** Clouds of camera-facing quads: snowfall around the camera and chimney smoke. The material moves them. uv0 corner, uv1 uv2 seed. */
async function clouds() {
  const cloud = (n, seedOf, at) => { const g = new T.BufferGeometry(), P = [], N = [], U = [], S = [], I = []; for (let i = 0; i < n; i++) { const s = seedOf(i), c = at(i); [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([x, y]) => { P.push(c[0] + x * 0.01, c[1] + y * 0.01, c[2]); N.push(0, 1, 0); U.push(x * 0.5 + 0.5, y * 0.5 + 0.5); S.push(...s); }); const b = i * 4; I.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); }
    g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('tint', new T.Float32BufferAttribute(S, 4)); g.setIndex(I); return g; };
  let k = 7; const rand = () => { k = (k * 16807) % 2147483647; return k / 2147483647; }, tops = chimneys(), mat = new T.MeshBasicMaterial(); names.set(mat, 'fx_cloud');
  for (const [name, g] of [['SM_Flakes', cloud(14000, () => [rand(), rand(), rand(), rand()], () => [0, 0, 0])], ['SM_Smoke', cloud(tops.length * 22, (i) => [(i % 22) / 22, rand(), 0, 0], (i) => tops[Math.floor(i / 22)])]]) { const o = new T.Group(); o.add(new T.Mesh(g, mat)); await bake(name, o, { weld: false }); }
}
/** Top view of the valley for the minimap, and the distances to its roads for the lines of the big map. */
async function map() {
  const S = 2048, k = S / WORLD_SIZE, to = (v) => (v + WORLD_SIZE / 2) * k, H = new Float32Array(512 * 512), c = document.createElement('canvas'); c.width = c.height = S; const g = c.getContext('2d');
  for (let j = 0; j < 512; j++) for (let i = 0; i < 512; i++) H[j * 512 + i] = ground((i + 0.5) * WORLD_SIZE / 512 - WORLD_SIZE / 2, (j + 0.5) * WORLD_SIZE / 512 - WORLD_SIZE / 2).y;
  const small = document.createElement('canvas'); small.width = small.height = 512; const q = small.getContext('2d'), im = q.createImageData(512, 512), at = (i, j) => H[Math.min(511, Math.max(0, j)) * 512 + Math.min(511, Math.max(0, i))];
  for (let j = 0; j < 512; j++) for (let i = 0; i < 512; i++) { // light from the top left, colder and darker with height
    const y = at(i, j), light = Math.min(1.35, Math.max(0.35, 0.92 + ((at(i + 1, j) - at(i - 1, j)) + (at(i, j + 1) - at(i, j - 1))) * 0.075)), t = Math.min(1, Math.max(0, y / 130)), snow = [214 - 74 * t, 226 - 66 * t, 238 - 52 * t], ice = y <= 0.02;
    im.data.set(ice ? [92, 158, 190, 255] : [snow[0] * light, snow[1] * light, snow[2] * light, 255], (j * 512 + i) * 4);
  }
  q.putImageData(im, 0, 0); g.imageSmoothingQuality = 'high'; g.drawImage(small, 0, 0, S, S);
  const spots = cabinSpots(), pass = villagePasses(); g.fillStyle = 'rgba(38,66,62,.62)';
  for (const t of buildTrees().filter((o) => pass(o) && spots.every((p) => (p.x - o.x) ** 2 + (p.z - o.z) ** 2 > 72))) { g.beginPath(); g.arc(to(t.x), to(t.z), 1.5 + t.h * 0.13, 0, 7); g.fill(); }
  g.lineJoin = g.lineCap = 'round'; const stroke = (w, style, pts, close) => { g.lineWidth = w; g.strokeStyle = style; g.beginPath(); pts.forEach(([x, z]) => g.lineTo(to(x), to(z))); if (close) g.closePath(); g.stroke(); };
  const paths = TRAILS.map((l) => new T.CatmullRomCurve3(l.map(([x, z]) => new T.Vector3(x, 0, z))).getPoints(160).map((p) => [p.x, p.z])), road = Array.from({ length: track.count }, (_, i) => [track.x[i], track.z[i]]);
  for (const p of paths) { stroke(7, 'rgba(60,72,88,.75)', p); stroke(4, '#cdd6de', p); } stroke(17, '#2b3442', road, true); stroke(11, '#f6b74e', road, true);
  for (const h of HOUSES) { g.save(); g.translate(to(h.x), to(h.z)); g.rotate(-h.angle); g.fillStyle = '#1d2530'; g.fillRect(-h.L * k * 0.5 - 3, -h.D * k * 0.5 - 3, h.L * k + 6, h.D * k + 6); g.fillStyle = '#e2573a'; g.fillRect(-h.L * k * 0.5, -h.D * k * 0.5, h.L * k, h.D * k); g.restore(); }
  await save('tex/T_Map.png', await new Promise((r) => c.toBlob(r, 'image/png')));
  // how far every point is from the rally road (red) and the trails (green), as a square root so that the first metres are exact: the big map draws its lines from this
  const Q = 1024, m = WORLD_SIZE / Q, far = 64, R = new Float32Array(Q * Q).fill(far), G = new Float32Array(Q * Q).fill(far), spread = (D, [ax, az], [bx, bz]) => {
    const len = (bx - ax) ** 2 + (bz - az) ** 2 || 1, cell = (v) => Math.floor((v + WORLD_SIZE / 2) / m), lim = (v) => Math.min(Q - 1, Math.max(0, v));
    for (let j = lim(cell(Math.min(az, bz) - far)); j <= lim(cell(Math.max(az, bz) + far)); j++) for (let i = lim(cell(Math.min(ax, bx) - far)); i <= lim(cell(Math.max(ax, bx) + far)); i++) {
      const x = (i + 0.5) * m - WORLD_SIZE / 2, z = (j + 0.5) * m - WORLD_SIZE / 2, t = Math.min(1, Math.max(0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / len)), d = Math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)); if (d < D[j * Q + i]) D[j * Q + i] = d; } };
  for (const p of paths) for (let i = 1; i < p.length; i++) spread(G, p[i - 1], p[i]); for (let i = 0; i < road.length; i += 2) spread(R, road[i], road[(i + 2) % road.length]);
  const sheet = document.createElement('canvas'); sheet.width = sheet.height = Q; const L = sheet.getContext('2d'), data = L.createImageData(Q, Q); for (let i = 0; i < Q * Q; i++) data.data.set([255 * Math.sqrt(R[i] / far), 255 * Math.sqrt(G[i] / far), 0, 255], i * 4); L.putImageData(data, 0, 0);
  await save('tex/T_Lines.png', await new Promise((r) => sheet.toBlob(r, 'image/png')));
}
/** Snow that the car moves and carries. */
async function snow() {
  const m = new T.MeshStandardMaterial(); names.set(m, 'fx_snow');
  for (const [n, g] of [['SM_Snow_Cap', cap()], ['SM_Snow_Heap', heap()], ['SM_Snow_Lump', lump(3)]]) { const o = new T.Group(); o.add(new T.Mesh(g, m)); await bake(n, o, { weld: n === 'SM_Snow_Lump' }); }
}
/** The test ground: its models, where the trees stand, and its own map picture. */
async function test() {
  const { names: M, meshes } = buildTest(); named(M, 'test'); await describe(); for (const [n, g] of meshes) await bake(n, g, { weld: false });
  const o = new T.Object3D(), trees = buildTrees().filter((t) => isFree(t.x, t.z)), house = HOUSES[0];
  out.test = { ...forUnreal(), house: { index: 0, y: house.y - ground(house.x, house.z).y },
    trees: trees.map((t, i) => { o.rotation.set(t.lean, t.rot, t.lean * 0.7); const w = t.h * (0.86 + (i % 7) * 0.05); return [t.x, field(t.x, t.z) - 0.05, t.z, ...o.quaternion.toArray(), w, t.h, w].map((v) => +v.toFixed(4)); }) };
  const S = 2048, k = S / WORLD_SIZE, to = (v) => (v + WORLD_SIZE / 2) * k, c = document.createElement('canvas'), small = document.createElement('canvas'); c.width = c.height = S; small.width = small.height = 512; const g = c.getContext('2d'), q = small.getContext('2d'), im = q.createImageData(512, 512), H = new Float32Array(512 * 512), m = WORLD_SIZE / 512, at = (i, j) => H[Math.min(511, Math.max(0, j)) * 512 + Math.min(511, Math.max(0, i))];
  for (let j = 0; j < 512; j++) for (let i = 0; i < 512; i++) H[j * 512 + i] = field((i + 0.5) * m - WORLD_SIZE / 2, (j + 0.5) * m - WORLD_SIZE / 2);
  for (let j = 0; j < 512; j++) for (let i = 0; i < 512; i++) { const light = Math.min(1.35, Math.max(0.35, 0.92 + ((at(i + 1, j) - at(i - 1, j)) + (at(i, j + 1) - at(i, j - 1))) * 0.075)), t = Math.min(1, Math.max(0, at(i, j) / 130)); im.data.set([(214 - 74 * t) * light, (226 - 66 * t) * light, (238 - 52 * t) * light, 255], (j * 512 + i) * 4); }
  q.putImageData(im, 0, 0); g.imageSmoothingQuality = 'high'; g.drawImage(small, 0, 0, S, S); g.fillStyle = 'rgba(38,66,62,.62)'; for (const t of trees) { g.beginPath(); g.arc(to(t.x), to(t.z), 1.5 + t.h * 0.13, 0, 7); g.fill(); }
  drawMap(g, to, k); await save('tex/T_MapTest.png', await new Promise((r) => c.toBlob(r, 'image/png'))); out.textures.T_MapTest = { srgb: true, w: S, h: S };
}
const opaque = (d) => { const o = new Uint8ClampedArray(d); for (let i = 3; i < o.length; i += 4) o[i] = 255; return o; };
const alpha = (d) => { const o = new Uint8ClampedArray(d.length); for (let i = 0; i < o.length; i += 4) { o[i] = o[i + 1] = o[i + 2] = d[i + 3]; o[i + 3] = 255; } return o; };

try {
  await Promise.all(['600 20px', '800 20px', 'italic 800 20px'].map((f) => document.fonts.load(`${f} "Barlow Condensed"`, 'SnowCar ƏİŞĞ 77')));
  const part = new URLSearchParams(location.search).get('part'), renderer = part === 'menu' ? null : new T.WebGLRenderer();
  if (part === 'car') await car(); else if (part.startsWith('driver')) await driver(save, out, part.slice(7)); else if (part === 'world') await world(renderer); else if (part === 'map') await map(); else if (part === 'test') await test(); else if (part === 'snow') await snow(); else if (part === 'menu') await menuart(save); else await clouds();
  if (part !== 'menu') { await describe(); await save(`layout_${part ?? 'all'}.json`, JSON.stringify(out)); } window.done = 'ok';
} catch (e) { console.error(e.stack); window.done = `failed: ${e.message}`; }
