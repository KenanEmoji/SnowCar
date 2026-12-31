// usage: node cost.mjs [setting ...]. How many milliseconds every step of a graphics setting costs, measured in the test build on this computer at the size of the player's screen. Writes costs.json, which the menu shows as FPS.
// Every step gets some seconds in the same drive; the same first step is measured at the beginning and at the end, so a computer that grows slow is noticed.
import { execFileSync } from 'node:child_process'; import fs from 'node:fs';
const O = JSON.parse(fs.readFileSync(new URL('./options.json', import.meta.url), 'utf8')), FILE = new URL('./costs.json', import.meta.url), want = process.argv.slice(2), all = O.settings.filter((s) => s.cost && (!want.length || want.includes(s.id)));
const out = fs.existsSync(FILE) ? JSON.parse(fs.readFileSync(FILE, 'utf8')) : {}, SEC = 150, WAIT = 60; // frames measured, frames thrown away after a change
const CSV = 'D:/SnowCarUE/Build/Test/Windows/SnowCar/Saved/Profiling/CSV';
for (const s of all) {
  const i = O.settings.indexOf(s), steps = s.names ? s.names.map((_, k) => k) : Array.from({ length: (s.hi - s.lo) / s.step + 1 }, (_, k) => s.lo + k * s.step), seat = s.id === 'Mirrors', list = [...steps, steps[0]], q = [];
  let f = 260; if (seat) q.push([200, 'set BP_Niva_C CamIndex 2'], [201, 'ke * ApplyCamera']); const at = []; for (const v of list) { q.push([f, `ke WBP_Menu_C SetTo ${i} ${v}`]); at.push(f + WAIT); f += WAIT + SEC; }
  fs.rmSync('D:/SnowCarUE/Build/Test/Windows/SnowCar/Saved/SaveGames/SnowCar.sav', { force: true }); execFileSync('bash', ['acts.sh', 'cost', 'r.VSync 0,t.MaxFPS 0', q.map(([a, b]) => `${a}:${b}`).join(','), '60'], { env: { ...process.env, ARGS: '', FRAMES: String(f + 10) } });
  const file = fs.readdirSync(CSV).filter((x) => x.endsWith('.csv')).map((x) => `${CSV}/${x}`).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0], L = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).map((l) => l.split(',')), c = L[0].indexOf('FrameTime'), T = L.slice(1).map((r) => +r[c]);
  const ms = at.map((a) => { const x = T.slice(a, a + SEC).filter((v) => v > 0).sort((p, q2) => p - q2); return x[x.length >> 1]; }), drift = ms.at(-1) - ms[0], base = Math.min(...ms.slice(0, -1)); out[s.id] = ms.slice(0, -1).map((v) => +Math.max(0, v - base).toFixed(2)); console.log(s.id.padEnd(9), ms.map((v) => v.toFixed(2)).join('  '), `| the first step again: ${drift >= 0 ? '+' : ''}${drift.toFixed(2)} ms`);
}
fs.writeFileSync(FILE, `{\n${Object.entries(out).map(([k, v]) => `${JSON.stringify(k)}: ${JSON.stringify(v)}`).join(',\n')}\n}\n`);
