// usage: node brake.mjs. How the car stops in the test build: foot brake and handbrake from 60 km/h on concrete, snow and ice, whether the wheels stand still, whether it can be steered, and that gas does not pull the car with the handbrake on.
import { num, play } from './play.mjs';
const T0 = 150, T = 250, brake = (v) => `ke * SetBrakeInput ${v}`, hand = (v) => [`Input.${v ? '+' : '-'}key SpaceBar`];
let steps = [], asks = [], list = [];
const add = (name, at, does, abs = 'False', speed = 60) => { const f = T0 + list.length * T; list.push([name, f]); steps.push([f, `set BP_Niva_C Abs ${abs}`], [f, 'ke * SetThrottleInput 0'], [f, brake(0)], ...hand(0).map((c) => [f, c]), [f, 'ke * SetSteeringInput 0'], [f + 1, `ke * At ${at} 0.12 ${speed}`], ...does.map((c) => [f + 20, c])); asks.push([f + 19, ['LastAt', 'Kmh']], [f + 45, ['Niva.LockF', 'Niva.LockR', 'Niva.RollF', 'Niva.RollR', 'Kmh']], [f + 55, ['Niva.RollF', 'Niva.RollR']], [f + 110, ['LastAt', 'Kmh']], [f + 240, ['LastAt', 'Kmh', 'BrakeWay']]); };
const tell = () => {
  const got = play('brake', steps, asks, T0 + list.length * T + 20), at = (q) => (got[q]?.LastAt ?? '').match(/-?[\d.]+/g)?.map((v) => v / 100) ?? [NaN, NaN];
  for (const [name, f] of list) { const a = at(f + 19), b = at(f + 240), g = got[f + 45] ?? {}, h = got[f + 55] ?? {}, turn = (k) => Math.abs(num(h[k]) - num(g[k])) % 360; console.log(name.padEnd(30), `goes ${Math.hypot(b[0] - a[0], b[1] - a[1]).toFixed(1)} m, ${Math.abs(b[1] - a[1]).toFixed(1)} sideways, ends at ${num(got[f + 240]?.Kmh).toFixed(0)} km/h | locked front ${num(g.LockF).toFixed(1)} rear ${num(g.LockR).toFixed(1)}, turned in 10 frames: front ${turn('RollF').toFixed(0)}°, rear ${turn('RollR').toFixed(0)}°`); }
  steps = []; asks = []; list = [];
};
for (const [n, at] of [['concrete', '-190 0'], ['snow 10 cm', '-196 -134']]) { add(`${n}, foot`, at, [brake(1)]); add(`${n}, half pressed`, at, [brake(0.5)]); add(`${n}, foot, ABS`, at, [brake(1)], 'True'); add(`${n}, handbrake`, at, hand(1)); add(`${n}, foot and steering`, at, [brake(1), 'ke * SetSteeringInput 1']); add(`${n}, steering with ABS`, at, [brake(1), 'ke * SetSteeringInput 1'], 'True'); tell(); }
add('handbrake, rolling back', '-190 0', hand(1), 'False', -35); add('handbrake and full gas', '-190 0', [...hand(1), 'ke * SetThrottleInput 1'], 'False', 0);
tell();
