// usage: node unreal/passes.mjs log [least ms = 0.4] [part of a name]. The tree of graphics passes that ProfileGPU wrote to a log: least and middle time over all profiled frames, triangles.
// The least time is the honest one while another program uses the graphics card too. Get a log with passes.sh.
import fs from 'node:fs';
const [file, least = 0.4, part = ''] = process.argv.slice(2), frames = []; let rows = null, stack = [];
for (const l of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
  const c = l.split('┃'); if (c.length < 4) continue; const ms = c[2]?.match(/([\d.]+) ms/); if (!ms) continue;
  const depth = c[3].match(/^\s*/)[0].length, name = c[3].trim().replace(/Frame \d+.*/, 'Frame').replace(/_C_\d+/g, '').replace(/ [\d.]+[MK]? texels|: \d+ card captures.*|#\d+/g, '');
  if (name === '<root>') { rows = new Map(); frames.push(rows); stack = []; }
  while (stack.length && stack.at(-1)[0] >= depth) stack.pop(); stack.push([depth, name]); const key = stack.map((s) => s[1]).join('>'), was = rows.get(key);
  rows.set(key, { own: +(c[1].match(/([\d.]+) ms/)?.[1] ?? 0) + (was?.own ?? 0), ms: +ms[1] + (was?.ms ?? 0), tri: (+c[2].split('│')[2].trim() || 0) + (was?.tri ?? 0), d: stack.length - 1, name });
}
const main = frames.filter((f) => [...f.keys()].some((k) => k.includes('PostProcessing') && k.includes('ViewFamilies')) && [...f.keys()].some((k) => /Nanite::VisBuffer/.test(k))), all = new Map();
for (const f of main) for (const [k, r] of f) { if (!all.has(k)) all.set(k, { ...r, t: [], o: [] }); all.get(k).t.push(r.ms); all.get(k).o.push(r.own); all.get(k).tri = Math.max(all.get(k).tri, r.tri); }
// what each pass takes when nothing gets in its way, added up
const clean = (re) => [...all].filter(([k, r]) => re.test(k)).reduce((a, [, r]) => a + Math.min(...r.o) * r.o.length / main.length, 0);
console.log(`undisturbed: frame ${clean(/./).toFixed(1)} ms, mirror ${clean(/>BP_Niva/).toFixed(1)}, snow tracks ${clean(/WorldTick/).toFixed(1)}, main view ${clean(/SceneRender - ViewFamilies/).toFixed(1)} (shadows ${clean(/ViewFamilies.*>ShadowDepths/).toFixed(1)}, triangles ${clean(/ViewFamilies.*>Nanite::VisBuffer/).toFixed(1)}, surfaces ${clean(/ViewFamilies.*>BasePass/).toFixed(1)}, light ${clean(/ViewFamilies.*(DeferredLighting|DiffuseIndirect|Lumen)/).toFixed(1)}, picture ${clean(/ViewFamilies.*>PostProcessing/).toFixed(1)})`);
console.log(`${main.length} frames\n  least  middle  in      triangles`);
for (const [k, r] of all) { const t = r.t.sort((a, b) => a - b), mid = t[t.length >> 1]; if (mid >= +least && r.name.toLowerCase().includes(part.toLowerCase())) console.log(t[0].toFixed(2).padStart(7), mid.toFixed(2).padStart(7), `${t.length}`.padStart(3), String(r.tri).padStart(9), ' '.repeat(r.d) + r.name.slice(0, 110)); }
