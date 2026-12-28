// Small geometry and texture helpers shared by the body and the cabin.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export function canvas(w, h, draw, { srgb = false } = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export const box = (w, h, d, r = 0.008, seg = 2) => new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.01, h / 2.01, d / 2.01));
export const cyl = (r, h, n = 24, r2 = r) => new THREE.CylinderGeometry(r, r2, h, n);
export const tube = (pts, r, n = 40, radial = 8, closed = false) =>
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), closed, 'centripetal'), n, r, radial, closed);
export const lathe = (pts, n = 40) => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), n);

export function gridGeometry(nu, nv, f) {
  const pos = [], uv = [], idx = [];
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { pos.push(...f(i / nu, j / nv)); uv.push(i / nu, j / nv); }
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
    const a = i * (nv + 1) + j, b = a + nv + 1;
    idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
}

/** Every cabin material reads a baked occlusion value per vertex. */
export function withAO(g) {
  if (!g.attributes.ao) g.setAttribute('ao', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1));
  return g;
}

/** Collects static parts and merges them per material. */
export class Kit {
  constructor({ ao = false } = {}) { this.buckets = new Map(); this.ao = ao; }
  add(mat, geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
    const g = geo.index ? geo.toNonIndexed() : geo.clone();
    if (this.ao) withAO(g);
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv', this.ao && 'ao'].includes(k)) g.deleteAttribute(k);
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    g.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(1, 1, 1)));
    if (!this.buckets.has(mat)) this.buckets.set(mat, []);
    this.buckets.get(mat).push(g);
    return g;
  }
  /** Same part on both sides of the car. */
  pair(mat, geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
    this.add(mat, geo, x, y, z, rx, ry, rz);
    this.flip(mat, geo, x, y, z, rx, ry, rz);
  }
  /** The mirrored copy only (-z side). */
  flip(mat, geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
    const g = this.add(mat, geo, x, y, z, rx, ry, rz);
    g.scale(1, 1, -1);
    for (const a of Object.values(g.attributes)) { // restore winding
      const n = a.itemSize, v = a.array;
      for (let i = 0; i < a.count; i += 3) for (let k = 0; k < n; k++) {
        const p = (i + 1) * n + k, q = (i + 2) * n + k, t = v[p]; v[p] = v[q]; v[q] = t;
      }
    }
    return g;
  }
  build(group, shadows = true) {
    for (const [mat, list] of this.buckets) {
      const m = new THREE.Mesh(mergeGeometries(list), mat);
      m.castShadow = m.receiveShadow = shadows && !mat.transparent;
      if (mat.transparent) m.renderOrder = 5;
      group.add(m);
    }
    return group;
  }
}
