// usage: node fps.mjs [ultra]. The cases of the plan's table in one drive of the test build at the size of the player's screen.
// Look first that no other game is running: it takes the graphics card and every number comes out too small. Prints frames per second, the slowest hundredth, and the limit.
import { execFileSync } from 'node:child_process'; import fs from 'node:fs';
const O = JSON.parse(fs.readFileSync(new URL('./options.json', import.meta.url), 'utf8')), Q = O.settings.findIndex((s) => s.id === 'Preset'), SAVE = 'D:/SnowCarUE/Build/Test/Windows/SnowCar/Saved/SaveGames/SnowCar.sav', CSV = 'D:/SnowCarUE/Build/Test/Windows/SnowCar/Saved/Profiling/CSV';
if (Q < 0) throw new Error('no setting called Preset');
const cam = (n) => [`set BP_Niva_C CamIndex ${n}`, 'ke * ApplyCamera'], key = (k) => [`Input.+key ${k}`, `Input.-key ${k}`];
const set = (v) => `ke WBP_Menu_C SetTo ${Q} ${v}`;
// the limits belong to these conditions: low quality with the car standing, the rest while it drives and leaves tracks
const parts = process.argv[2] === 'ultra' ? [['ultra, outside', [set(3), 'Input.+key W'], 80], ['ultra, cabin', cam(2), 80], ['ultra, storm', [...cam(0), ...key('E')], 80], ['ultra, storm in the cabin', cam(2), 80]] : [['low, standing', [set(0)], 170], ['low, driving', ['Input.+key W'], 150], ['high, outside', [set(2)], 100], ['high, cabin', cam(2), 90], ['high, storm', [...cam(0), ...key('E')], 95]], WAIT = 180, LONG = 400, q = [], at = []; let f = 240;
for (const [, does] of parts) { does.forEach((c, i) => q.push([f + i, c])); at.push(f + WAIT); f += WAIT + LONG; }
fs.rmSync(SAVE, { force: true }); console.log(execFileSync('bash', ['acts.sh', 'fps', 'r.VSync 0,t.MaxFPS 0', q.map(([a, b]) => `${a}:${b}`).join(','), '50'], { env: { ...process.env, ARGS: '', FRAMES: String(f + 10) } }).toString().trim().split('\n').at(-1)); fs.rmSync(SAVE, { force: true });
const file = fs.readdirSync(CSV).filter((x) => x.endsWith('.csv')).map((x) => `${CSV}/${x}`).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0], L = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).map((l) => l.split(',')), c = L[0].indexOf('FrameTime'), T = L.slice(1).map((r) => +r[c]);
parts.forEach(([name, , limit], i) => { const x = T.slice(at[i], at[i] + LONG).filter((v) => v > 0).sort((a, b) => a - b), fps = 1000 / (x.reduce((a, b) => a + b, 0) / x.length); console.log(`${fps >= limit ? 'ok   ' : 'SLOW '} ${name.padEnd(14)} ${fps.toFixed(0)} fps, slowest hundredth ${(1000 / x[Math.floor(x.length * 0.99)]).toFixed(0)}, should be at least ${limit} (${x.length} frames)`); });
