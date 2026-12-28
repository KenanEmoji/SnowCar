// Signed distance helpers and a surface-nets mesher for soft, moulded shapes.
import { clamp, smoothstep } from './noise.js';

export const smax = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.max(a, b) + h * h * k * 0.25; };
export const smin = (a, b, k) => -smax(-a, -b, k);
export const rbox = (x, y, z, hx, hy, hz, r) => {
  const a = Math.abs(x) - hx + r, b = Math.abs(y) - hy + r, c = Math.abs(z) - hz + r;
  return Math.hypot(Math.max(a, 0), Math.max(b, 0), Math.max(c, 0)) + Math.min(Math.max(a, b, c), 0) - r;
};
export const rrect = (x, y, hx, hy, r) => {
  const a = Math.abs(x) - hx + r, b = Math.abs(y) - hy + r;
  return Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0) - r;
};
/** Capsule from a to b, radius ra at a and rb at b. */
export const capsule = (x, y, z, a, b, ra, rb = ra) => {
  const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2];
  const t = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz), 0, 1);
  return Math.hypot(px - bx * t, py - by * t, pz - bz * t) - (ra + (rb - ra) * t);
};
export const poly = (v, px, py) => {
  let d = Infinity, s = 1;
  for (let i = 0, j = v.length - 1; i < v.length; j = i++) {
    const ex = v[j][0] - v[i][0], ey = v[j][1] - v[i][1], wx = px - v[i][0], wy = py - v[i][1];
    const t = clamp((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1), bx = wx - ex * t, by = wy - ey * t;
    d = Math.min(d, bx * bx + by * by);
    const a = py >= v[i][1], b = py < v[j][1], c = ex * wy > ey * wx;
    if ((a && b && c) || (!a && !b && !c)) s = -s;
  }
  return s * Math.sqrt(d);
};
/** Cut a channel of the given depth where the 2D shape g is negative. */
export const groove = (d, g, depth) => Math.max(d, -Math.max(g, -d - depth));

/**
 * Mesh f = 0 inside a box. Returns position, normal, ao and index arrays.
 * `extra(x, y, z)` may return per-vertex numbers, packed as attribute "extra" (size = its length).
 */
export function surfaceNets(f, min, max, h, extra = null) {
  const n = [0, 1, 2].map((k) => Math.ceil((max[k] - min[k]) / h)), [nx, ny, nz] = n;
  const sy = ny + 1, sz = nz + 1, grid = new Float32Array((nx + 1) * sy * sz), id = (i, j, k) => (i * sy + j) * sz + k;
  const B = 6, reach = B * h * 1.15;
  for (let bi = 0; bi <= nx; bi += B) for (let bj = 0; bj <= ny; bj += B) for (let bk = 0; bk <= nz; bk += B) {
    const far = f(min[0] + (bi + B / 2) * h, min[1] + (bj + B / 2) * h, min[2] + (bk + B / 2) * h), skip = Math.abs(far) > reach;
    for (let i = bi; i < Math.min(nx + 1, bi + B); i++) for (let j = bj; j < Math.min(ny + 1, bj + B); j++) for (let k = bk; k < Math.min(nz + 1, bk + B); k++) {
      grid[id(i, j, k)] = skip ? far : f(min[0] + i * h, min[1] + j * h, min[2] + k * h);
    }
  }
  const vert = new Int32Array(nx * ny * nz).fill(-1), vid = (i, j, k) => (i * ny + j) * nz + k;
  const pos = [], index = [], c = new Float32Array(8);
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++) {
    let mask = 0;
    for (let q = 0; q < 8; q++) if ((c[q] = grid[id(i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2))]) < 0) mask |= 1 << q;
    if (mask === 0 || mask === 255) continue;
    let ax = 0, ay = 0, az = 0, m = 0;
    for (let q = 0; q < 8; q++) for (const bit of [1, 2, 4]) {
      if (q & bit) continue;
      const a = c[q], b = c[q | bit];
      if (a < 0 === b < 0) continue;
      const t = a / (a - b);
      ax += (q & 1) + (bit === 1 ? t : 0); ay += ((q >> 1) & 1) + (bit === 2 ? t : 0); az += (q >> 2) + (bit === 4 ? t : 0); m++;
    }
    vert[vid(i, j, k)] = pos.length / 3;
    pos.push(min[0] + (i + ax / m) * h, min[1] + (j + ay / m) * h, min[2] + (k + az / m) * h);
  }
  const quad = (a, b, d, e, flip) => (flip ? index.push(a, d, b, a, e, d) : index.push(a, b, d, a, d, e));
  for (let i = 1; i < nx; i++) for (let j = 1; j < ny; j++) for (let k = 1; k < nz; k++) {
    const o = grid[id(i, j, k)] < 0;
    if (o !== grid[id(i + 1, j, k)] < 0) quad(vert[vid(i, j - 1, k - 1)], vert[vid(i, j, k - 1)], vert[vid(i, j, k)], vert[vid(i, j - 1, k)], !o);
    if (o !== grid[id(i, j + 1, k)] < 0) quad(vert[vid(i - 1, j, k - 1)], vert[vid(i - 1, j, k)], vert[vid(i, j, k)], vert[vid(i, j, k - 1)], !o);
    if (o !== grid[id(i, j, k + 1)] < 0) quad(vert[vid(i - 1, j - 1, k)], vert[vid(i, j - 1, k)], vert[vid(i, j, k)], vert[vid(i - 1, j, k)], !o);
  }
  const count = pos.length / 3, normal = new Float32Array(pos.length), ao = new Float32Array(count), e = h * 0.35;
  const width = extra ? extra(0, 0, 0).length : 0, ex = extra ? new Float32Array(count * width) : null;
  for (let v = 0; v < count; v++) {
    let x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2], g = [0, 1, 0];
    for (let pass = 0; pass < 2; pass++) {
      const gx = f(x + e, y, z) - f(x - e, y, z), gy = f(x, y + e, z) - f(x, y - e, z), gz = f(x, y, z + e) - f(x, y, z - e), l = Math.hypot(gx, gy, gz) || 1;
      g = [gx / l, gy / l, gz / l];
      if (pass === 0) { const d = clamp(f(x, y, z), -h, h) * 0.9; x -= g[0] * d; y -= g[1] * d; z -= g[2] * d; }
    }
    let occ = 0;
    for (let s = 1; s <= 4; s++) { const t = s * h * 2.2; occ += Math.max(0, t - f(x + g[0] * t, y + g[1] * t, z + g[2] * t)) / t / s; }
    pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = z;
    normal.set(g, v * 3); ao[v] = clamp(1 - occ * 0.62, 0.12, 1);
    if (extra) ex.set(extra(x, y, z), v * width);
  }
  return { position: new Float32Array(pos), normal, ao, extra: ex, width, index: new Uint32Array(index) };
}

export { clamp, smoothstep };
