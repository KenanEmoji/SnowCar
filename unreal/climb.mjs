// usage: node climb.mjs [climb|hold|all]. Drives the test build against every ramp of the test ground and prints how far the car came.
// climb: from a standstill and with a run-up, full throttle. hold: the car stands on the slope with the handbrake pulled. Every frame has the same length, so two runs give the same numbers.
import { num, play } from './play.mjs';
globalThis.document = { createElement: () => ({ getContext: () => new Proxy({}, { get: () => () => ({}), set: () => true }) }) };
const { LAYOUT: L } = await import('./testground.js'), mode = process.argv[2] ?? 'all', D = 180 / Math.PI;
const point = (r, share) => { const i = r.path.map((p, k) => [k, p]).filter(([, p]) => Math.abs(p[2] * D - r.angle) < 0.01).map(([k]) => k), a = r.path[i[0]], b = r.path[i.at(-1)]; return [a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share]; };
const T0 = 150;
if (mode !== 'hold') {
  const cases = L.ramps.flatMap((r) => (r.angle < 20 ? [0] : [0, 30, 60]).map((v) => ({ r, v }))), T = 360, half = Math.ceil(cases.length / 2);
  for (const part of [0, 1]) {
    const list = cases.slice(part * half, (part + 1) * half), steps = [], asks = [];
    list.forEach((c, i) => { const f = T0 + i * T; steps.push([f, 'ke * SetThrottleInput 0'], [f + 1, `ke * At ${c.r.x - 1.6} ${c.r.z} 0.12 ${c.v}`], [f + (c.v ? 2 : 20), 'ke * SetThrottleInput 1']); asks.push([f + T - 2, ['Top', 'TopX', 'Kmh']]); });
    const got = play(`climb${part}`, steps, asks, T0 + list.length * T + 20);
    list.forEach((c, i) => { const g = got[T0 + (i + 1) * T - 2] ?? {}, top = num(g.Top), done = top > c.r.top - 0.15; console.log(`${String(c.r.angle).padStart(2)}° ${c.r.snow ? 'snow ' : 'clean'} ${c.v ? `${c.v} km/h at the foot` : 'standing          '}  ${done ? 'UP  ' : 'down'}  ${top.toFixed(1)} of ${c.r.top.toFixed(1)} m, ${num(g.Kmh).toFixed(0)} km/h after 6 s`); });
  }
}
if (mode !== 'climb') {
  const T = 420, list = L.ramps, steps = [], asks = []; // 7 seconds each
  list.forEach((r, i) => { const f = T0 + i * T, [x, y] = point(r, 0.55); steps.push([f, 'set BP_Niva_C HandLatch False'], [f, 'ke * SetThrottleInput 0'], [f + 1, `ke * On ${x.toFixed(2)} ${r.z} ${(y + 0.06).toFixed(2)} ${r.angle}`], [f + 2, 'set BP_Niva_C HandLatch True'], [f + 2, 'set BP_Niva_C HandLatch True']); asks.push([f + 60, ['LastAt']], [f + T - 2, ['LastAt', 'Slope']]); });
  const got = play('hold', steps, asks, T0 + list.length * T + 20), at = (g) => (g?.LastAt ?? '').match(/-?[\d.]+/g)?.map((v) => v / 100) ?? [NaN, NaN, NaN];
  list.forEach((r, i) => { const f = T0 + i * T, a = at(got[f + 60]), b = at(got[f + T - 2]), way = Math.hypot(...a.map((v, k) => v - b[k])); console.log(`${String(r.angle).padStart(2)}° ${r.snow ? 'snow ' : 'clean'} handbrake  ${way < 0.03 ? 'stands' : 'slides'}  ${way.toFixed(2)} m in 6 s`); });
}
