// Plays the test build with commands at set frames and gives back what the variables were. Used by climb.mjs and snow.mjs.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
const LOG = (n) => `D:/SnowCarUE/Saved/a_${n}.log`;
/** Plays `steps`: [frame, command]; asks for `ask` at the given frames; returns { frame: { variable: value } }. */
export function play(name, steps, asks, last, { map = 'TestGround', small = true } = {}) {
  const q = [...steps, ...asks.flatMap(([f, v]) => v.map((x) => [f, `getall ${x.includes('.') ? `BP_${x.replace('.', '_C ')}` : `BP_TestGround_C ${x}`}`]))].sort((a, b) => a[0] - b[0]).map(([f, c]) => `${f}:${c}`).join(',');
  if (q.length > 15500) throw new Error(`${name}: the command line is too long (${q.length})`);
  execFileSync('bash', ['acts.sh', name, small ? 'scalability 0,r.VSync 0,t.MaxFPS 0' : 'ke * CloseMenu', q, String(Math.ceil(last / 40) + 12)], { env: { ...process.env, MAP: map, FRAMES: String(last), ARGS: '-UseFixedTimeStep -FPS=60', ...(small ? { WIDE: '640', TALL: '360' } : {}) } });
let frame = 0; const out = {}; // the log's own frame numbers start again at 1000, the line about every command has the whole number
  for (const l of fs.readFileSync(LOG(name), 'utf8').split('\n')) { const t = l.match(/CsvExecCommand : .*\[Frame (\d+)\]/); if (t) { frame = +t[1]; continue; } const m = l.match(/\]\d+\) .*\.([A-Za-z]+) = (.*?)\r?$/); if (m) (out[frame] ??= {})[m[1]] = m[2]; } return out;
}
export const num = (v) => (v === undefined ? NaN : +v);
