// The driver for Unreal: gloves and sleeves as skinned meshes, their painted sheets, the body, and a table of how the hand holds the rim at every angle.
import * as T from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { DRIVER_Z } from '../../src/cabin-shapes.js';
import { buildArm, CLOTH } from './arm.js';
import { buildBody, KNEE } from './body.js';
import { bakeSheets } from './glove-bake.js';
import { deltas, holdRim, L1, L2, SHOULDER, solveArm, V, wristOf } from './grip.js';
import { BONES, buildGlove, joints, REST } from './hand.js';
import { BRAKE_REST, brake, FREE, lever, LEVER_REST, touch } from './poses.js';
import { stackX } from '../../src/cabin-shapes.js';
const V3 = (v) => [v.x, v.y, v.z], Q4 = (q) => [q.x, q.y, q.z, q.w], round = (a) => a.map((v) => +v.toFixed(6));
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
/** The 15 finger bones of a pose: place and turn relative to the rest pose, in the hand's space. */
const fingers = (pose) => { const J = joints(pose), D = deltas(pose), q = new T.Quaternion(), p = V(), s = V(); return D.map((m, i) => { m.decompose(p, q, s); return round([...J[Math.floor(i / 3)][i % 3], ...Q4(q)]); }); };
const hand = (h) => round([...V3(h.pos), ...Q4(h.quat)]);
export async function driver(save, out, size = 4096) {
  const renderer = new T.WebGLRenderer(), glove = buildGlove(0.00165), arm = buildArm(), body = buildBody();
  await document.fonts.ready;
  const sheet = async (name, data, srgb) => { const c = document.createElement('canvas'), s = Math.sqrt(data.length / 4); c.width = c.height = s; c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(data.buffer), s, s), 0, 0); await save(`tex/${name}.png`, await new Promise((r) => c.toBlob(r, 'image/png'))); out.textures[name] = { srgb, w: s, h: s }; };
  { const [c, r, n0, n1] = bakeSheets(renderer, glove, size); await sheet('T_Glove_C', c, true); await sheet('T_Glove_R', r, false); await sheet('T_Glove_N0', n0, false); await sheet('T_Glove_N1', n1, false); }
  { const [c, r, n] = bakeSheets(renderer, arm, size / 2, { code: CLOTH, call: 'cloth', states: [0], blank: 0x121722, uniforms: {} }); await sheet('T_Arm_C', c, true); await sheet('T_Arm_R', r, false); await sheet('T_Arm_N', n, false); }
  const rest = joints(REST);
  await glb(save, out, 'SK_Glove', [['drv_glove', glove], ['drv_buckle', buckle()]], [['Palm', [0, 0, 0]], ...BONES.map((o) => [`F${o.c}${o.k}`, rest[o.c][o.k]])]);
  await glb(save, out, 'SK_Sleeve', [['drv_sleeve', { ...arm, bones: arm.bones.map((b, i) => (i % 4 < 2 ? b + 1 : 0)) }]], [['Base', [0, 0, 0]], ['Wrist', [0, -L2, 0]], ['Fore', [0, 0, 0]], ['Half', [0, 0, 0]], ['Upper', [0, L1, 0]]]);
  await glb(save, out, 'SM_Driver_Body', [['drv_jacket', body.torso], ['drv_jeans', body.thighs], ['drv_jeans2', body.shinL], ['drv_boot', body.bootL]]);
  for (const k of ['shinR', 'bootR']) for (let i = 0; i < body[k].position.length; i += 3) KNEE.forEach((v, q) => { body[k].position[i + q] -= v; });
  await glb(save, out, 'SM_Driver_Leg', [['drv_jeans', body.shinR], ['drv_boot', body.bootR]]);
  // the rim, seen by a right hand whose wheel stands in the middle of the car (side offset 0). Angles from twelve o'clock, outwards positive
  const rim = [], from = -1.4, step = 0.1, notes = []; for (let i = 0; i <= 44; i++) { const a = from + i * step, h = holdRim(a, 0); rim.push({ hand: hand(h), fingers: fingers(h.pose) }); if (i % 6 === 0) notes.push(`${a.toFixed(1)}: ${h.degrees.map((d) => d.join('/')).join(' ')} wrist ${h.bend.toFixed(0)}`); }
  console.log(notes.join('\n')); const L = lever(), B = brake(), local = (m, h) => { const q = m.clone().invert().multiply(new T.Matrix4().compose(h.pos, h.quat, V(1, 1, 1))), p = V(), r = new T.Quaternion(); q.decompose(p, r, V()); return round([...V3(p), ...Q4(r)]); };
  const tip = joints(FREE.point)[0][3].map((v, i) => v + joints(FREE.point)[0].slice(2).reduce((a, p, k) => a + (k ? 1 : -1) * p[i], 0) * 0.36); // the leather reaches a little past the last joint
  out.driver = { side: DRIVER_Z, shoulder: V3(SHOULDER(0, 1)), elbow: [-0.1, -0.84, 0.60], L1, L2, wrist: [0.002, -0.05, 0], knee: KNEE, rim: { from, step, table: rim }, lever: { hand: local(LEVER_REST, L), fingers: fingers(L.pose) }, brake: { hand: local(BRAKE_REST, B), fingers: fingers(B.pose) }, open: { fingers: fingers({ ...FREE.open }) }, point: { fingers: fingers({ ...FREE.point }), tip }, press: { left: hand(touch(V(-0.215, 0.768, 0.072), V(0.42, -0.90, 0.10), V(-0.90, -0.42, 0), tip)), right: hand(touch(V(-0.215, 0.768, 0.098), V(0.42, -0.90, 0.10), V(-0.90, -0.42, 0), tip)), hazard: hand(touch(V(stackX(1.066) - 0.004, 1.066, 0.042), V(0.93, -0.22, 0.28), V(-0.20, -0.97, 0.05), tip)) }, bones: BONES.map((o) => `F${o.c}${o.k}`) };
  renderer.dispose();
}
