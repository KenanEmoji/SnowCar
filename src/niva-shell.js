// Niva body shell as a signed distance field, meshed with surface nets.
// All measurements come from the side photo: 666 px between wheel centres = 2.2 m.
// Car space: +x forward, +y up, +z right, origin on the ground between the axles.
import { clamp, lerp, smoothstep } from './noise.js';

export const AXLE = 1.1, ARCH_Y = 0.4, ARCH_R = 0.455;

function chaikin(pts, times) {
  for (let t = 0; t < times; t++) {
    const out = [];
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length];
      out.push([lerp(p[0], q[0], 0.25), lerp(p[1], q[1], 0.25)], [lerp(p[0], q[0], 0.75), lerp(p[1], q[1], 0.75)]);
    });
    pts = out;
  }
  return pts;
}

const SILHOUETTE = chaikin([
  [-1.7, 0.45], [-1.768, 0.52], [-1.772, 0.7], [-1.768, 0.98], [-1.715, 1.09], [-1.59, 1.33], [-1.46, 1.55],
  [-1.37, 1.632], [-1.24, 1.655], [-0.9, 1.67], [-0.4, 1.674], [-0.04, 1.662], [0.1, 1.645], [0.17, 1.602],
  [0.38, 1.405], [0.58, 1.222], [0.66, 1.192], [1.0, 1.142], [1.33, 1.088], [1.53, 1.05], [1.592, 1.02],
  [1.604, 0.9], [1.608, 0.7], [1.59, 0.52], [1.52, 0.45],
], 2);

export const SIDE_WINDOWS = {
  quarter: [[-1.355, 1.2], [-0.56, 1.2], [-0.56, 1.56], [-1.2, 1.56]],
  door: [[-0.455, 1.19], [0.262, 1.19], [0.03, 1.548], [-0.455, 1.56]],
};
export const WINDSHIELD = [[-0.665, 1.25], [0.665, 1.25], [0.55, 1.588], [-0.55, 1.588]]; // (z, y)
export const REAR_WINDOW = [[-0.575, 1.165], [0.575, 1.165], [0.505, 1.56], [-0.505, 1.56]];
const CORNER = 0.045;

function inset(pts, r) {
  // Shrink a convex polygon so the rounded version keeps the drawn size.
  const n = pts.length, lines = pts.map((p, i) => {
    const q = pts[(i + 1) % n], dx = q[0] - p[0], dy = q[1] - p[1], l = Math.hypot(dx, dy);
    return { x: p[0] - (dy / l) * r, y: p[1] + (dx / l) * r, dx, dy };
  });
  return lines.map((b, i) => {
    const a = lines[(i + n - 1) % n], det = a.dx * b.dy - a.dy * b.dx;
    const t = ((b.x - a.x) * b.dy - (b.y - a.y) * b.dx) / det;
    return [a.x + a.dx * t, a.y + a.dy * t];
  });
}
const Q = inset(SIDE_WINDOWS.quarter, CORNER), D = inset(SIDE_WINDOWS.door, CORNER);
const F = inset(WINDSHIELD, CORNER), R = inset(REAR_WINDOW, CORNER);

function sdPoly(v, px, py) {
  let d = Infinity, s = 1;
  for (let i = 0, j = v.length - 1; i < v.length; j = i++) {
    const ex = v[j][0] - v[i][0], ey = v[j][1] - v[i][1], wx = px - v[i][0], wy = py - v[i][1];
    const t = clamp((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1);
    const bx = wx - ex * t, by = wy - ey * t;
    d = Math.min(d, bx * bx + by * by);
    const a = py >= v[i][1], b = py < v[j][1], c = ex * wy > ey * wx;
    if ((a && b && c) || (!a && !b && !c)) s = -s;
  }
  return s * Math.sqrt(d);
}

const smax = (a, b, k) => {
  const h = Math.max(k - Math.abs(a - b), 0) / k;
  return Math.max(a, b) + h * h * k * 0.25;
};

const SECTION = [[0.44, 0.735], [0.56, 0.772], [0.78, 0.792], [0.965, 0.797], [1.0, 0.785], [1.18, 0.757], [1.3, 0.722], [1.6, 0.618], [1.7, 0.58]];
export function halfWidth(x, y) {
  let w = SECTION[0][1];
  for (let i = 0; i < SECTION.length - 1; i++) {
    const a = SECTION[i], b = SECTION[i + 1];
    if (y >= a[0]) w = lerp(a[1], b[1], clamp((y - a[0]) / (b[0] - a[0]), 0, 1));
  }
  const nose = Math.max(0, x - 0.7), tail = Math.max(0, -x - 0.9);
  return w - nose * nose * 0.05 - tail * tail * 0.045;
}

function column(x, y, o) {
  o.side = sdPoly(SILHOUETTE, x, y);
  o.w = halfWidth(x, y);
  o.well = Math.min(Math.hypot(x - AXLE, y - ARCH_Y), Math.hypot(x + AXLE, y - ARCH_Y)) - ARCH_R;
  o.win = y > 1.1 && y < 1.65 ? Math.min(sdPoly(Q, x, y), sdPoly(D, x, y)) - CORNER : 1;
  return o;
}

function outer(c, x, y, z) {
  const az = Math.abs(z);
  let top = c.side;
  if (x > 0.6 && y > 0.98) top -= 0.013 * smoothstep(0.47, 0.41, az) * smoothstep(0.68, 0.8, x) * smoothstep(1.52, 1.35, x); // hood stamping
  if (y > 1.6) top += 0.007 * smoothstep(0.02, 0.0, Math.abs(az - 0.3)) * smoothstep(-1.2, -1.1, x) * smoothstep(0, -0.1, x); // roof ribs
  return smax(top, (az - c.w) * 0.97, 0.085);
}

function shell(c, x, y, z) {
  const az = Math.abs(z), o = outer(c, x, y, z);
  let cabin = Math.max(o + 0.034, 0.6 - y, x - 0.62);
  if (az > 0.3) cabin = Math.max(cabin, 0.035 - c.well);
  let d = Math.max(o, -cabin);
  d = smax(d, -Math.max(c.well, 0.36 - az), 0.014);
  d = smax(d, -Math.max(c.win, 0.35 - az), 0.012);
  if (x > 0.05 && y > 1.15) d = smax(d, -Math.max(sdPoly(F, z, y) - CORNER, 0.1 - x), 0.012);
  if (x < -1.2 && y > 1.05) d = smax(d, -Math.max(sdPoly(R, z, y) - CORNER, x + 1.25), 0.012);
  return d;
}

const tmp = {};
export const outerAt = (x, y, z) => outer(column(x, y, tmp), x, y, z);
const shellAt = (x, y, z) => shell(column(x, y, tmp), x, y, z);

/** Walk along an axis until the uncut body surface is hit. */
export function project(axis, x, y, z, from, dir) {
  const p = [x, y, z];
  p[axis] = from;
  for (let i = 0; i < 90; i++) {
    const d = outerAt(p[0], p[1], p[2]);
    if (d < 0.0004) break;
    p[axis] += dir * Math.max(0.0008, d * 0.8);
  }
  return p;
}

/** Surface nets. Returns flat arrays ready for a BufferGeometry. */
export function meshShell(h = 0.0125, splits = 0) {
  const min = [-1.82, 0.4, -0.86], n = [Math.ceil(3.48 / h), Math.ceil(1.32 / h), Math.ceil(1.72 / h)];
  const [nx, ny, nz] = n, sx = nx + 1, sy = ny + 1, sz = nz + 1;
  const grid = new Float32Array(sx * sy * sz);
  const id = (i, j, k) => (i * sy + j) * sz + k;
  const B = 8, c = {}, blockR = B * h * 1.35;
  const cols = [];
  for (let i = 0; i < sx; i++) for (let j = 0; j < sy; j++) cols.push(null);
  for (let bi = 0; bi < sx; bi += B) for (let bj = 0; bj < sy; bj += B) for (let bk = 0; bk < sz; bk += B) {
    const cx = min[0] + (bi + B / 2) * h, cy = min[1] + (bj + B / 2) * h, cz = min[2] + (bk + B / 2) * h;
    const far = shell(column(cx, cy, c), cx, cy, cz);
    const skip = Math.abs(far) > blockR;
    for (let i = bi; i < Math.min(sx, bi + B); i++) for (let j = bj; j < Math.min(sy, bj + B); j++) {
      const x = min[0] + i * h, y = min[1] + j * h;
      const col = skip ? null : (cols[i * sy + j] ??= column(x, y, {}));
      for (let k = bk; k < Math.min(sz, bk + B); k++) grid[id(i, j, k)] = skip ? far : shell(col, x, y, min[2] + k * h);
    }
  }
  const vert = new Int32Array(nx * ny * nz).fill(-1);
  const vid = (i, j, k) => (i * ny + j) * nz + k;
  const pos = []; let index = [];
  const cv = new Float32Array(8);
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++) {
    let mask = 0;
    for (let q = 0; q < 8; q++) {
      const v = grid[id(i + (q & 1), j + ((q >> 1) & 1), k + (q >> 2))];
      cv[q] = v;
      if (v < 0) mask |= 1 << q;
    }
    if (mask === 0 || mask === 255) continue;
    let ax = 0, ay = 0, az = 0, m = 0;
    for (let q = 0; q < 8; q++) for (const bit of [1, 2, 4]) {
      if (q & bit) continue;
      const r = q | bit, a = cv[q], b = cv[r];
      if (a < 0 === b < 0) continue;
      const t = a / (a - b);
      ax += (q & 1) + (bit === 1 ? t : 0); ay += ((q >> 1) & 1) + (bit === 2 ? t : 0); az += (q >> 2) + (bit === 4 ? t : 0);
      m++;
    }
    vert[vid(i, j, k)] = pos.length / 3;
    pos.push(min[0] + (i + ax / m) * h, min[1] + (j + ay / m) * h, min[2] + (k + az / m) * h);
  }
  const quad = (a, b, c2, d, flip) => (flip ? index.push(a, c2, b, a, d, c2) : index.push(a, b, c2, a, c2, d));
  for (let i = 1; i < nx; i++) for (let j = 1; j < ny; j++) for (let k = 1; k < nz; k++) {
    const o = grid[id(i, j, k)] < 0;
    if (o !== grid[id(i + 1, j, k)] < 0) quad(vert[vid(i, j - 1, k - 1)], vert[vid(i, j, k - 1)], vert[vid(i, j, k)], vert[vid(i, j - 1, k)], !o);
    if (o !== grid[id(i, j + 1, k)] < 0) quad(vert[vid(i - 1, j, k - 1)], vert[vid(i - 1, j, k)], vert[vid(i, j, k)], vert[vid(i, j, k - 1)], !o);
    if (o !== grid[id(i, j, k + 1)] < 0) quad(vert[vid(i - 1, j - 1, k)], vert[vid(i, j - 1, k)], vert[vid(i, j, k)], vert[vid(i - 1, j, k)], !o);
  }
  // Pull vertices onto the exact surface and take normals from the field.
  const count = pos.length / 3, normal = new Float32Array(pos.length), inside = new Float32Array(count);
  const e = 0.003, grad = (x, y, z) => {
    const gx = shellAt(x + e, y, z) - shellAt(x - e, y, z), gy = shellAt(x, y + e, z) - shellAt(x, y - e, z);
    const gz = shellAt(x, y, z + e) - shellAt(x, y, z - e), l = Math.hypot(gx, gy, gz) || 1;
    return [gx / l, gy / l, gz / l];
  };
  for (let v = 0; v < count; v++) {
    let x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2], g = grad(x, y, z);
    const d = clamp(shellAt(x, y, z), -h, h) * 0.9;
    x -= g[0] * d; y -= g[1] * d; z -= g[2] * d;
    g = grad(x, y, z);
    pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = z;
    normal.set(g, v * 3);
    inside[v] = smoothstep(-0.012, -0.024, outerAt(x, y, z));
  }
  if (!splits) return { position: new Float32Array(pos), normal, inside, index: new Uint32Array(index) };
  // Halve every triangle side that bends round an edge and put the new point on the exact surface: low sun turns a step of one millimetre into a long tooth of shadow.
  const N = Array.from(normal), I = Array.from(inside);
  for (let s = 0; s < splits; s++) {
    const made = new Map(), next = [];
    const middle = (a, b) => {
      if (N[a * 3] * N[b * 3] + N[a * 3 + 1] * N[b * 3 + 1] + N[a * 3 + 2] * N[b * 3 + 2] > 0.985) return -1;
      const key = Math.min(a, b) * 67108864 + Math.max(a, b), old = made.get(key); if (old !== undefined) return old;
      const p = [0, 1, 2].map((q) => (pos[a * 3 + q] + pos[b * 3 + q]) / 2); let g = [0, 0, 0];
      for (let r = 0; r < 3; r++) { g = grad(...p); const d = clamp(shellAt(...p), -h, h); for (let q = 0; q < 3; q++) p[q] -= g[q] * d; }
      g = grad(...p); const v = pos.length / 3; pos.push(...p); N.push(...g); I.push(smoothstep(-0.012, -0.024, outerAt(...p))); made.set(key, v); return v;
    };
    for (let t = 0; t < index.length; t += 3) {
      const c = [index[t], index[t + 1], index[t + 2]], m = [middle(c[0], c[1]), middle(c[1], c[2]), middle(c[2], c[0])], n = m.filter((v) => v >= 0).length;
      if (n === 0) next.push(...c);
      else if (n === 3) next.push(c[0], m[0], m[2], m[0], c[1], m[1], m[2], m[1], c[2], m[0], m[1], m[2]);
      else if (n === 1) { const k = m.findIndex((v) => v >= 0), a = c[k], b = c[(k + 1) % 3], e2 = c[(k + 2) % 3]; next.push(a, m[k], e2, m[k], b, e2); }
      else { const k = m.findIndex((v) => v < 0), a = c[k], b = c[(k + 1) % 3], e2 = c[(k + 2) % 3], x = m[(k + 1) % 3], y = m[(k + 2) % 3]; next.push(x, e2, y, a, b, x, a, x, y); }
    }
    index = next;
  }
  return { position: new Float32Array(pos), normal: new Float32Array(N), inside: new Float32Array(I), index: new Uint32Array(index) };
}
