import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
// the signs are painted on a canvas, which node does not have: the shapes do not need it
const pen = new Proxy({}, { get: () => () => pen, set: () => true });
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };
const { build, bump, field, LAYOUT: L, PADS } = await import('../unreal/testground.js');
const { meshes, names } = build(), D = 180 / Math.PI;

test('every ramp has its angle, no sharp bend, and lands on the ground', () => {
  for (const r of L.ramps) {
    const slopes = r.path.slice(1).map((p, i) => Math.atan2(p[1] - r.path[i][1], p[0] - r.path[i][0]) * D);
    assert.ok(Math.abs(Math.max(...slopes) - r.angle) < 0.1, `${r.angle}: ${Math.max(...slopes)}`);
    for (let i = 1; i < slopes.length; i++) assert.ok(Math.abs(slopes[i] - slopes[i - 1]) < 4, `${r.angle} bends ${slopes[i] - slopes[i - 1]} degrees at once`);
    assert.ok(Math.abs(r.path.at(-3)[1]) < 0.02, `${r.angle} ends ${r.path.at(-3)[1]} m above the ground`);
    assert.ok(r.path.some((p, i) => i && Math.abs(p[1] - r.top) < 1e-6 && Math.abs(r.path[i - 1][1] - r.top) < 1e-6), 'a flat platform on top');
  }
  assert.deepEqual([...new Set(L.ramps.map((r) => r.angle))], [5, 15, 25, 35, 45, 65]);
});
test('every surface faces the way its light does', () => {
  const v = [0, 1, 2].map(() => new T.Vector3()), n = new T.Vector3();
  // among the cliffs of the field only the side counts, not the angle
  for (const [name, g] of meshes) g.traverse((o) => {
    if (!o.isMesh || o.material === names.wall) return; const p = o.geometry.attributes.position, q = o.geometry.attributes.normal, ix = o.geometry.index; let bad = 0; const count = ix ? ix.count : p.count;
    for (let i = 0; i < count; i += 3) { const k = [0, 1, 2].map((c) => (ix ? ix.getX(i + c) : i + c)); k.forEach((a, c) => v[c].fromBufferAttribute(p, a)); const f = v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0])); if (f.length() < 1e-9) continue; const steep = name.includes('Field'); if (steep ? f.y <= 0 : f.normalize().dot(n.fromBufferAttribute(q, k[0])) < 0.2) bad++; }
    assert.equal(bad, 0, `${name}: ${bad} triangles look the wrong way`);
  });
});
test('there is ground everywhere a car can go', () => {
  // seen from above: the area of the snow field and the pads together is the whole square, without a hole and without a double layer
  const area = (g) => { let s = 0; g.traverse((o) => { if (!o.isMesh) return; const p = o.geometry.attributes.position, i = o.geometry.index; for (let k = 0; k < i.count; k += 3) { const [a, b, c] = [0, 1, 2].map((q) => i.getX(k + q)); s += Math.abs((p.getX(b) - p.getX(a)) * (p.getZ(c) - p.getZ(a)) - (p.getX(c) - p.getX(a)) * (p.getZ(b) - p.getZ(a))) / 2; } }); return s; };
  const fields = meshes.filter(([n]) => n.includes('Field')).reduce((s, [, g]) => s + area(g), 0), pads = PADS.reduce((s, p) => s + (p.x1 - p.x0) * (p.z1 - p.z0), 0);
  assert.ok(Math.abs(fields + pads - 1500 ** 2) < 1, `${fields} + ${pads}`);
  for (const [i, a] of PADS.entries()) for (const b of PADS.slice(i + 1)) assert.ok(Math.min(a.x1, b.x1) <= Math.max(a.x0, b.x0) || Math.min(a.z1, b.z1) <= Math.max(a.z0, b.z0), 'pads overlap');
  for (let x = -220; x < 140; x += 7) for (let z = -170; z < 170; z += 7) assert.equal(field(x, z), 0);
});
test('ramps, lanes and yard do not run into each other', () => {
  const R = [...L.ramps.map((r) => [r.x, r.end, r.z - r.half, r.z + r.half]), ...L.lanes.map((l) => [l.x0, l.x1, l.z - l.half, l.z + l.half]), [L.bumps.x0, L.bumps.x1, L.bumps.z - 4, L.bumps.z + 4], [L.hall.x0, L.hall.x1, L.hall.z - 8, L.hall.z + 8], [L.yard.x - 20, L.yard.x + 20, L.yard.z - 12, L.yard.z + 9]];
  R.forEach((a, i) => R.slice(i + 1).forEach((b) => assert.ok(Math.min(a[1], b[1]) <= Math.max(a[0], b[0]) || Math.min(a[3], b[3]) <= Math.max(a[2], b[2]), `${a} and ${b}`)));
  for (const r of R.slice(0, 12)) assert.ok(PADS.some((p) => r[0] >= p.x0 && r[1] <= p.x1 && r[2] >= p.z0 && r[3] <= p.z1), 'a ramp stands on concrete');
});
test('the bumpy road has all four parts and is flat at its edges', () => {
  const b = L.bumps, len = (b.x1 - b.x0) / 4, range = (k) => { let lo = 9, hi = -9; for (let u = 0; u < len; u += 0.05) for (let z = -3.4; z <= 3.4; z += 0.2) { const h = bump(b.x0 + k * len + u, z); lo = Math.min(lo, h); hi = Math.max(hi, h); } return [lo, hi]; };
  const [comb, wave, hole, hump] = [0, 1, 2, 3].map(range); assert.ok(comb[1] > 0.03 && comb[1] < 0.05); assert.ok(wave[1] > 0.14); assert.ok(hole[0] < -0.09 && hole[1] <= 0); assert.ok(hump[1] > 0.28);
  for (let x = b.x0; x <= b.x1; x += 0.5) for (const z of [-4, 4]) assert.ok(Math.abs(bump(x, z)) < 1e-9);
});
