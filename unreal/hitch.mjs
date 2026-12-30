// usage: node unreal/hitch.mjs [limit ms] [skip seconds]. Lists the slow frames of the newest CSV profile and what was slow in them compared with a normal frame.
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const dirs = [path.join(os.homedir(), 'AppData/Local/UnrealEngine/5.9/Saved/Profiling/CSV'), 'D:/SnowCarUE/Saved/Profiling/CSV', 'D:/SnowCarUE/Build/Test/Windows/SnowCar/Saved/Profiling/CSV', path.join(os.homedir(), 'AppData/Local/SnowCar/Saved/Profiling/CSV')];
const file = dirs.filter(fs.existsSync).flatMap((d) => fs.readdirSync(d).filter((f) => f.endsWith('.csv')).map((f) => path.join(d, f))).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
const limit = +(process.argv[2] ?? 20), skip = +(process.argv[3] ?? 5), L = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).map((l) => l.split(',')), h = L[0], i = h.indexOf('FrameTime');
let t = 0; const all = L.slice(1).filter((r) => +r[i] > 0).map((r) => { t += +r[i] / 1000; return { t, r }; }), v = all.filter((x) => x.t > skip), med = h.map((_, k) => { const a = v.map((x) => +x.r[k] || 0).sort((p, q) => p - q); return a[a.length >> 1]; });
console.log(`${path.basename(file)}: ${v.length} frames over ${(t - skip).toFixed(1)} s, normal frame ${med[i].toFixed(1)} ms`);
// per second: average and worst, so that a change in time is visible
const per = {}; for (const x of v) { const s = Math.floor(x.t); (per[s] ??= []).push(+x.r[i]); } console.log(Object.entries(per).map(([s, a]) => `${s}s ${(1000 / (a.reduce((p, q) => p + q) / a.length)).toFixed(0)}/${Math.max(...a).toFixed(0)}`).join('  ') + '   (fps / worst ms)');
const slow = v.filter((x) => +x.r[i] > limit); console.log(`${slow.length} frames over ${limit} ms`);
for (const x of slow.sort((a, b) => +b.r[i] - +a.r[i]).slice(0, 7)) console.log(`${x.t.toFixed(2)} s: ${(+x.r[i]).toFixed(0)} ms  ` + h.map((n, k) => [n, (+x.r[k] || 0) - med[k]]).filter(([n, d]) => d > 1.5 && /Time$|^GPU|^Exclusive/.test(n) && n !== 'FrameTime').sort((a, b) => b[1] - a[1]).slice(0, 9).map(([n, d]) => `${n.replace('Exclusive/', '')} +${d.toFixed(1)}`).join(', '));
