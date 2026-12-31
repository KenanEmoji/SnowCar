// usage: node font.mjs [folder]. Barlow Condensed (SIL Open Font License, in node_modules) as TTF files for Unreal, which cannot read woff2.
// The package keeps the plain Latin letters and the others (ə ğ ş ı İ ...) in two files; here they become one font again. Kerning of the plain letters stays.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
const DIR = path.resolve(import.meta.dirname, '../node_modules/@fontsource/barlow-condensed/files');
const TAGS = 'cmap head hhea hmtx maxp name OS/2 post cvt  fpgm glyf loca prep CFF  VORG EBDT EBLC gasp hdmx kern LTSH PCLT VDMX vhea vmtx BASE GDEF GPOS GSUB EBSC JSTF MATH CBDT CBLC COLR CPAL SVG  sbix acnt avar bdat bloc bsln cvar fdsc feat fmtx fvar gvar hsty just lcar mort morx opbd prop trak Zapf Silf Glat Gloc Feat Sill'.match(/.{4}(?: |$)/g).map((s) => s.slice(0, 4));

/** woff2 -> { table name: bytes }, with glyphs as [{ xMin, bytes }] in `glyphs`. */
export function open(file) {
  const b = fs.readFileSync(file); let p = 48; if (b.toString('latin1', 0, 4) !== 'wOF2') throw new Error('not woff2');
  const base128 = () => { let v = 0; for (let i = 0; i < 5; i++) { const c = b[p++]; v = v * 128 + (c & 127); if (!(c & 128)) return v; } throw new Error('bad number'); };
  const dir = []; for (let i = 0; i < b.readUInt16BE(12); i++) { const f = b[p++], tag = (f & 63) === 63 ? b.toString('latin1', p, (p += 4)) : TAGS[f & 63], ver = f >> 6, len = base128(), special = tag === 'glyf' || tag === 'loca'; const packed = special ? ver === 0 : ver !== 0; dir.push({ tag, packed, len: packed ? base128() : len }); }
  const all = zlib.brotliDecompressSync(b.subarray(p, p + b.readUInt32BE(20))), t = {}; let o = 0; for (const d of dir) { t[d.tag] = Buffer.from(all.subarray(o, o + d.len)); t[d.tag].packed = d.packed; o += d.len; }
  const glyphs = t.glyf.packed ? unpack(t.glyf) : split(t.glyf, t.loca, t.head.readInt16BE(50)), n = glyphs.length, metrics = t.hhea.readUInt16BE(34);
  // widths, one pair for every glyph. The packed form leaves out left sides that equal the glyph's own edge
  const h = t.hmtx, adv = [], lsb = []; if (h.packed) { const f = h[0]; let q = 1; for (let i = 0; i < metrics; i++, q += 2) adv.push(h.readUInt16BE(q)); for (let i = 0; i < metrics; i++) if (f & 1) lsb.push(glyphs[i].xMin); else { lsb.push(h.readInt16BE(q)); q += 2; } for (let i = metrics; i < n; i++) if (f & 2) lsb.push(glyphs[i].xMin); else { lsb.push(h.readInt16BE(q)); q += 2; } }
  else { for (let i = 0; i < n; i++) if (i < metrics) { adv.push(h.readUInt16BE(i * 4)); lsb.push(h.readInt16BE(i * 4 + 2)); } else lsb.push(h.readInt16BE(metrics * 4 + (i - metrics) * 2)); }
  while (adv.length < n) adv.push(adv[metrics - 1]); return { t, glyphs, adv, lsb, map: chars(t.cmap) };
}
const split = (g, l, long) => { const at = (i) => (long ? l.readUInt32BE(i * 4) : l.readUInt16BE(i * 2) * 2), n = l.length / (long ? 4 : 2) - 1; return Array.from({ length: n }, (_, i) => { const bytes = Buffer.from(g.subarray(at(i), at(i + 1))); return { bytes, xMin: bytes.length ? bytes.readInt16BE(2) : 0 }; }); };
function unpack(g) {
  const flagsAll = g.readUInt16BE(2), n = g.readUInt16BE(4), size = Array.from({ length: 7 }, (_, i) => g.readUInt32BE(8 + i * 4)); let o = 36; const s = size.map((l) => { const v = g.subarray(o, o + l); o += l; return v; });
  const [contours, points, flags, coords, parts, boxes, code] = s, at = [0, 0, 0, 0, 0, 4 * Math.floor((n + 31) / 32), 0], overlap = flagsAll & 1 ? g.subarray(o) : null;
  const short255 = (b, k) => { const c = b[at[k]++]; if (c === 253) { at[k] += 2; return b.readUInt16BE(at[k] - 2); } if (c === 255) return b[at[k]++] + 253; if (c === 254) return b[at[k]++] + 506; return c; };
  const out = []; for (let i = 0; i < n; i++) {
    const c = contours.readInt16BE(at[0]); at[0] += 2; const own = boxes[i >> 3] & (128 >> (i & 7)); let box = null; if (own) { box = [0, 2, 4, 6].map((q) => boxes.readInt16BE(at[5] + q)); at[5] += 8; }
    if (c === 0) { out.push({ bytes: Buffer.alloc(0), xMin: 0 }); continue; }
    const head = Buffer.alloc(10); head.writeInt16BE(c, 0);
    if (c < 0) { const from = at[4]; let more = true, hint = false; while (more) { const f = parts.readUInt16BE(at[4]); at[4] += 4 + (f & 1 ? 4 : 2) + (f & 8 ? 2 : f & 64 ? 4 : f & 128 ? 8 : 0); more = !!(f & 32); hint ||= !!(f & 256); } const body = parts.subarray(from, at[4]); let tail = Buffer.alloc(0); if (hint) { const l = short255(coords, 3), q = Buffer.alloc(2); q.writeUInt16BE(l); tail = Buffer.concat([q, code.subarray(at[6], at[6] + l)]); at[6] += l; } box.forEach((v, q) => head.writeInt16BE(v, 2 + q * 2)); out.push({ bytes: Buffer.concat([head, body, tail]), xMin: box[0] }); continue; }
    const ends = []; let total = 0; for (let k = 0; k < c; k++) { total += short255(points, 1); ends.push(total - 1); }
    const P = []; let x = 0, y = 0; for (let k = 0; k < total; k++) {
      const f = flags[at[2]++], on = !(f & 128), v = f & 127, B = coords, a = at[3], sg = (bit) => (bit ? 1 : -1); let dx, dy, used;
      if (v < 10) { dx = 0; dy = sg(v & 1) * (((v & 14) << 7) + B[a]); used = 1; } else if (v < 20) { dx = sg(v & 1) * ((((v - 10) & 14) << 7) + B[a]); dy = 0; used = 1; }
      else if (v < 84) { const q = v - 20; dx = sg(v & 1) * (1 + (q & 48) + (B[a] >> 4)); dy = sg(v & 2) * (1 + ((q & 12) << 2) + (B[a] & 15)); used = 1; }
      else if (v < 120) { const q = v - 84; dx = sg(v & 1) * (1 + (Math.floor(q / 12) << 8) + B[a]); dy = sg(v & 2) * (1 + (((q % 12) >> 2) << 8) + B[a + 1]); used = 2; }
      else if (v < 124) { dx = sg(v & 1) * ((B[a] << 4) + (B[a + 1] >> 4)); dy = sg(v & 2) * (((B[a + 1] & 15) << 8) + B[a + 2]); used = 3; } else { dx = sg(v & 1) * ((B[a] << 8) + B[a + 1]); dy = sg(v & 2) * ((B[a + 2] << 8) + B[a + 3]); used = 4; }
      at[3] += used; x += dx; y += dy; P.push([x, y, on]);
    }
    const l = short255(coords, 3), hints = code.subarray(at[6], at[6] + l); at[6] += l;
    const X = P.map((q) => q[0]), Y = P.map((q) => q[1]); box ??= [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)]; box.forEach((v, q) => head.writeInt16BE(v, 2 + q * 2));
    const e = Buffer.alloc(c * 2 + 2); ends.forEach((v, k) => e.writeUInt16BE(v, k * 2)); e.writeUInt16BE(l, c * 2); const F = [], XB = [], YB = []; let px = 0, py = 0; const put = (d, B, small, same) => { if (d === 0) return same; if (Math.abs(d) < 256) { B.push(Math.abs(d)); return small | (d > 0 ? same : 0); } B.push((d >> 8) & 255, d & 255); return 0; };
    P.forEach(([a, q, on], k) => { F.push((on ? 1 : 0) | put(a - px, XB, 2, 16) | put(q - py, YB, 4, 32) | (k === 0 && overlap && overlap[i >> 3] & (128 >> (i & 7)) ? 64 : 0)); px = a; py = q; });
    out.push({ bytes: Buffer.concat([head, e, hints, Buffer.from(F), Buffer.from(XB), Buffer.from(YB)]), xMin: box[0] });
  }
  return out;
}
function chars(c) {
  const M = new Map(); for (let i = 0; i < c.readUInt16BE(2); i++) { const o = c.readUInt32BE(8 + i * 8), f = c.readUInt16BE(o);
    if (f === 4) { const s = c.readUInt16BE(o + 6) / 2; for (let k = 0; k < s; k++) { const e = c.readUInt16BE(o + 14 + k * 2), a = c.readUInt16BE(o + 16 + s * 2 + k * 2), d = c.readUInt16BE(o + 16 + s * 4 + k * 2), rp = o + 16 + s * 6 + k * 2, r = c.readUInt16BE(rp); for (let u = a; u <= e && u < 0xffff; u++) { let g = r ? c.readUInt16BE(rp + r + (u - a) * 2) : u; if (g) g = (g + d) & 0xffff; if (g) M.set(u, g); } } }
    if (f === 12) for (let k = 0; k < c.readUInt32BE(o + 12); k++) for (let u = c.readUInt32BE(o + 16 + k * 12), z = c.readUInt32BE(o + 20 + k * 12), g = c.readUInt32BE(o + 24 + k * 12); u <= z; u++, g++) if (u < 0xffff) M.set(u, g); }
  return M;
}
/** Two parts of one typeface as a TTF. The glyphs of the second part are put behind those of the first. */
export function join(a, b) {
  const glyphs = [...a.glyphs], adv = [...a.adv], lsb = [...a.lsb], map = new Map(a.map), add = a.glyphs.length - 1;
  b.glyphs.slice(1).forEach((g, i) => { const c = Buffer.from(g.bytes); if (c.length && c.readInt16BE(0) < 0) { let q = 10, more = true; while (more) { const f = c.readUInt16BE(q); c.writeUInt16BE(c.readUInt16BE(q + 2) + add, q + 2); q += 4 + (f & 1 ? 4 : 2) + (f & 8 ? 2 : f & 64 ? 4 : f & 128 ? 8 : 0); more = !!(f & 32); } } glyphs.push({ bytes: c }); adv.push(b.adv[i + 1]); lsb.push(b.lsb[i + 1]); });
  for (const [u, g] of b.map) if (!map.has(u)) map.set(u, g + add);
  const n = glyphs.length, loca = Buffer.alloc((n + 1) * 4), body = []; let o = 0; glyphs.forEach((g, i) => { loca.writeUInt32BE(o, i * 4); const pad = Buffer.alloc((4 - (g.bytes.length % 4)) % 4); body.push(g.bytes, pad); o += g.bytes.length + pad.length; }); loca.writeUInt32BE(o, n * 4);
  const hmtx = Buffer.alloc(n * 4); adv.forEach((v, i) => { hmtx.writeUInt16BE(v, i * 4); hmtx.writeInt16BE(lsb[i], i * 4 + 2); });
  const head = Buffer.from(a.t.head), hhea = Buffer.from(a.t.hhea), maxp = Buffer.from(a.t.maxp), post = Buffer.alloc(32), os2 = Buffer.from(a.t['OS/2']); head.writeInt16BE(1, 50); head.writeUInt32BE(0, 8); hhea.writeUInt16BE(n, 34); hhea.writeUInt16BE(Math.max(...adv), 10); maxp.writeUInt16BE(n, 4); for (let q = 6; q < maxp.length; q += 2) maxp.writeUInt16BE(Math.max(a.t.maxp.readUInt16BE(q), b.t.maxp.readUInt16BE(q)), q); a.t.post.copy(post, 0, 0, 32); post.writeUInt32BE(0x00030000, 0);
  // letters in runs of neighbours
  const U = [...map.keys()].sort((x, y) => x - y), S = []; for (const u of U) { const g = map.get(u), l = S.at(-1); if (l && l.e === u - 1 && l.g + (u - l.a) === g) l.e = u; else S.push({ a: u, e: u, g }); } S.push({ a: 0xffff, e: 0xffff, g: 0 });
  const k = S.length, c = Buffer.alloc(12 + 16 + k * 8), lg = Math.floor(Math.log2(k)); c.writeUInt16BE(1, 2); c.writeUInt16BE(3, 4); c.writeUInt16BE(1, 6); c.writeUInt32BE(12, 8); c.writeUInt16BE(4, 12); c.writeUInt16BE(16 + k * 8, 14); c.writeUInt16BE(k * 2, 18); c.writeUInt16BE(2 ** lg * 2, 20); c.writeUInt16BE(lg, 22); c.writeUInt16BE(k * 2 - 2 ** lg * 2, 24); S.forEach((s, i) => { c.writeUInt16BE(s.e, 26 + i * 2); c.writeUInt16BE(s.a, 28 + k * 2 + i * 2); c.writeUInt16BE(s.a === 0xffff ? 1 : (s.g - s.a) & 0xffff, 28 + k * 4 + i * 2); });
  os2.writeUInt16BE(U[0], 64); os2.writeUInt16BE(Math.min(0xffff, U.at(-1)), 66);
  const T = { 'OS/2': os2, cmap: c, glyf: Buffer.concat(body), head, hhea, hmtx, loca, maxp, name: a.t.name, post }; for (const q of ['cvt ', 'fpgm', 'prep', 'gasp', 'GPOS', 'GSUB', 'GDEF']) if (a.t[q]) T[q] = a.t[q];
  const tags = Object.keys(T).sort(), m = tags.length, e = Math.floor(Math.log2(m)), top = Buffer.alloc(12 + m * 16); top.writeUInt32BE(0x00010000, 0); top.writeUInt16BE(m, 4); top.writeUInt16BE(2 ** e * 16, 6); top.writeUInt16BE(e, 8); top.writeUInt16BE(m * 16 - 2 ** e * 16, 10);
  const sum = (x) => { let s = 0; for (let i = 0; i < x.length; i += 4) s = (s + ((x[i] << 24) >>> 0) + ((x[i + 1] ?? 0) << 16) + ((x[i + 2] ?? 0) << 8) + (x[i + 3] ?? 0)) >>> 0; return s; }; let at = top.length; const data = []; let headAt = 0;
  tags.forEach((q, i) => { const d = T[q], r = 12 + i * 16; top.write(q, r, 'latin1'); top.writeUInt32BE(sum(d), r + 4); top.writeUInt32BE(at, r + 8); top.writeUInt32BE(d.length, r + 12); if (q === 'head') headAt = at; const pad = Buffer.alloc((4 - (d.length % 4)) % 4); data.push(d, pad); at += d.length + pad.length; });
  const file = Buffer.concat([top, ...data]); file.writeUInt32BE((0xb1b0afba - sum(file)) >>> 0, headAt + 8); return { file, map, glyphs: n };
}
export const make = (weight) => join(open(`${DIR}/barlow-condensed-latin-${weight}-normal.woff2`), open(`${DIR}/barlow-condensed-latin-ext-${weight}-normal.woff2`));
if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(import.meta.filename)) {
  const dest = path.resolve(process.argv[2] ?? 'D:/SnowCarUE/Import/font'); fs.mkdirSync(dest, { recursive: true }); const need = 'AaƏəĞğŞşİıÖöÜüÇçXxQq0123456789%°·…—–−‹›←→×+/:;.,!?()«»“”';
  for (const w of [500, 600, 800]) { const f = make(w); fs.writeFileSync(`${dest}/BarlowCondensed-${w}.ttf`, f.file); console.log(w, f.glyphs, 'glyphs', f.map.size, 'letters', f.file.length, 'bytes; missing:', [...need].filter((c) => !f.map.has(c.codePointAt(0))).join(' ') || 'none'); }
}
