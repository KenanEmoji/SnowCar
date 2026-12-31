// The driver for Unreal: gloves and sleeves as skinned meshes, their painted sheets, and the body as it sits in the car of the card. What the hands do in that car comes from card.mjs.
import * as T from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildArm, CLOTH } from './arm.js';
import { buildBody, knee } from './body.js';
import { buildBelt } from './belt.js';
import { bakeSheets } from './glove-bake.js';
import { L1, L2, sitIn } from './grip.js';
import { BONES, buildGlove, joints, REST } from './hand.js';
/** One mesh with a slot per part, the same attributes as every other mesh: uv, ao in uv1.x. */
function geometry(g) {
  const n = g.position.length / 3, o = new T.BufferGeometry(), a = new Float32Array(n * 2); for (let i = 0; i < n; i++) a[i * 2] = g.ao ? g.ao[i] : 1;
  o.setAttribute('position', new T.BufferAttribute(g.position, 3)); o.setAttribute('normal', new T.BufferAttribute(g.normal, 3)); o.setAttribute('uv', new T.BufferAttribute(g.uv, 2)); o.setAttribute('uv1', new T.BufferAttribute(a, 2)); o.setAttribute('uv2', new T.BufferAttribute(new Float32Array(n * 2), 2)); if (g.bones) { o.setAttribute('skinIndex', new T.BufferAttribute(g.bones, 4)); o.setAttribute('skinWeight', new T.BufferAttribute(g.weights, 4)); } o.setIndex([...g.index]); return o;
}
async function glb(save, out, name, parts, bones) {
  const list = parts.map((p) => geometry(p[1])), g = list.length > 1 ? mergeGeometries(list, true) : list[0], mats = parts.map(([s]) => new T.MeshStandardMaterial({ name: s })), mat = mats.length > 1 ? mats : mats[0], group = new T.Group(); group.name = `${name}_root`; let mesh;
  if (bones) { const B = bones.map(([n, p]) => { const b = new T.Bone(); b.name = n; b.position.set(...p); return b; }); B.slice(1).forEach((b) => B[0].add(b)); mesh = new T.SkinnedMesh(g, mat); mesh.name = name; group.add(B[0], mesh); group.updateMatrixWorld(true); mesh.bind(new T.Skeleton(B)); } else { mesh = new T.Mesh(g, mat); mesh.name = name; group.add(mesh); }
  await save(`mesh/${name}.glb`, await new GLTFExporter().parseAsync(group, { binary: true })); out.meshes[name] = { slots: parts.map((p) => p[0]), tris: g.index.count / 3, bones: bones?.map((b) => b[0]) }; console.log(name, g.index.count / 3);
}
function buckle() { // a metal frame with a pin on the back of the wrist strap
  const s = new T.Shape(), hole = new T.Path(), rr = (o, w, t, r) => { o.moveTo(-w + r, -t); o.lineTo(w - r, -t); o.quadraticCurveTo(w, -t, w, -t + r); o.lineTo(w, t - r); o.quadraticCurveTo(w, t, w - r, t); o.lineTo(-w + r, t); o.quadraticCurveTo(-w, t, -w, t - r); o.lineTo(-w, -t + r); o.quadraticCurveTo(-w, -t, -w + r, -t); };
  rr(s, 0.0088, 0.0108, 0.003); rr(hole, 0.0064, 0.0084, 0.0018); s.holes.push(hole);
  const b = new T.ExtrudeGeometry(s, { depth: 0.0010, bevelSize: 0.0006, bevelThickness: 0.0006, bevelSegments: 3, curveSegments: 8 }).translate(0, 0, -0.0296).toNonIndexed(), pin = new T.CylinderGeometry(0.0009, 0.0009, 0.0165, 12).rotateZ(Math.PI / 2).translate(0, 0.0004, -0.0300).toNonIndexed(), g = mergeGeometries([b, pin]).translate(0.004, -0.0265, 0), n = g.attributes.position.count, w = new Float32Array(n * 4); for (let i = 0; i < n; i++) w[i * 4] = 1;
  return { position: g.attributes.position.array, normal: g.attributes.normal.array, uv: g.attributes.uv.array, index: Array.from({ length: n }, (_, i) => i), bones: new Uint16Array(n * 4), weights: w };
}
/** The body in the seat of the car that sitIn() was given. The right lower leg turns around the knee, so it is a part of its own. */
async function sitting(save, out, tail) {
  const body = buildBody(); await glb(save, out, `SM_Driver_Body${tail}`, [['drv_jacket', body.torso], ['drv_jeans', body.thighs], ['drv_jeans2', body.shinL], ['drv_boot', body.bootL]]);
  for (const k of ['shinR', 'bootR']) for (let i = 0; i < body[k].position.length; i += 3) knee().forEach((v, q) => { body[k].position[i + q] -= v; });
  await glb(save, out, `SM_Driver_Leg${tail}`, [['drv_jeans', body.shinR], ['drv_boot', body.bootR]]);
}
async function belt(save, out, tail) {
  const b = buildBelt(); await glb(save, out, `SM_Driver_Belt${tail}`, [['drv_belt', b.strap], ['drv_buckle', b.metal], ['drv_plastic', b.black]]); if (tail) return;
  await glb(save, out, 'SM_Belt_Tongue', [['drv_buckle', b.tongue.metal], ['drv_plastic', b.tongue.black]]); await glb(save, out, 'SM_Belt_Strap', [['drv_belt', b.piece]]);
}
/** Without a name: gloves, sleeves and the Niva's body. With the name of a card (part driver_<car>): only the body in that car. */
export async function driver(save, out, other = '', size = 4096) {
  if (other) { const card = (await import(`../cars/${other}.js`)).default; sitIn(card); await sitting(save, out, `_${card.name}`); return card.belt && belt(save, out, `_${card.name}`); }
  const renderer = new T.WebGLRenderer(), glove = buildGlove(0.00165), arm = buildArm();
  await document.fonts.ready;
  const sheet = async (name, data, srgb) => { const c = document.createElement('canvas'), s = Math.sqrt(data.length / 4); c.width = c.height = s; c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(data.buffer), s, s), 0, 0); await save(`tex/${name}.png`, await new Promise((r) => c.toBlob(r, 'image/png'))); out.textures[name] = { srgb, w: s, h: s }; };
  { const [c, r, n0, n1] = bakeSheets(renderer, glove, size); await sheet('T_Glove_C', c, true); await sheet('T_Glove_R', r, false); await sheet('T_Glove_N0', n0, false); await sheet('T_Glove_N1', n1, false); }
  { const [c, r, n] = bakeSheets(renderer, arm, size / 2, { code: CLOTH, call: 'cloth', states: [0], blank: 0x121722, uniforms: {} }); await sheet('T_Arm_C', c, true); await sheet('T_Arm_R', r, false); await sheet('T_Arm_N', n, false); }
  const rest = joints(REST);
  await glb(save, out, 'SK_Glove', [['drv_glove', glove], ['drv_buckle', buckle()]], [['Palm', [0, 0, 0]], ...BONES.map((o) => [`F${o.c}${o.k}`, rest[o.c][o.k]])]);
  await glb(save, out, 'SK_Sleeve', [['drv_sleeve', { ...arm, bones: arm.bones.map((b, i) => (i % 4 < 2 ? b + 1 : 0)) }]], [['Base', [0, 0, 0]], ['Wrist', [0, -L2, 0]], ['Fore', [0, 0, 0]], ['Half', [0, 0, 0]], ['Upper', [0, L1, 0]]]);
  await sitting(save, out, ''); await belt(save, out, '');
  renderer.dispose();
}
