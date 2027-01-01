// usage: node snow.mjs. Measures in the test build what the ground does to the car: 0-60 and stopping on every surface, how a track turns to ice, and getting stuck and out again.
import { num, play } from './play.mjs';
const T0 = 150, f1 = (v) => (Number.isFinite(v) ? v.toFixed(1) : '?');
{ // 0-60 from a standstill, then full brakes
  const list = [['concrete', -190, 0], ['snow 5 cm', -196, -124], ['snow 10 cm', -196, -134], ['snow 24 cm', -196, -144]], T = 900, steps = [], asks = [];
  list.forEach(([, x, z], i) => { const f = T0 + i * T; steps.push([f, 'ke * SetBrakeInput 0'], [f, 'ke * SetThrottleInput 0'], [f + 1, `ke * At ${x} ${z} 0.12 0`], [f + 30, 'ke * SetThrottleInput 1'], [f + 560, 'ke * SetThrottleInput 0'], [f + 561, `ke * At ${x + 10} ${z} 0.12 62`], [f + 580, 'ke * SetBrakeInput 1']); asks.push([f + 555, ['Sprint', 'Kmh']], [f + 880, ['BrakeFrom', 'BrakeWay', 'BrakeTo']]); });
  const got = play('sn_run', steps, asks, T0 + list.length * T + 20);
  list.forEach(([name], i) => { const f = T0 + i * T, a = got[f + 555] ?? {}, b = got[f + 880] ?? {}; console.log(`${name.padEnd(11)} 0-60 in ${f1(num(a.Sprint))} s, ${num(a.Kmh).toFixed(0)} km/h after 9 s | ${num(b.BrakeFrom).toFixed(0)} -> ${num(b.BrakeTo).toFixed(0)} in ${f1(num(b.BrakeWay))} m`); });
}
{ // the same track again and again, then stuck in a hole
  const steps = [], asks = [], T = 150, N = 9; for (let i = 0; i < N; i++) { const f = T0 + i * T; steps.push([f, 'ke * At -190 -134 0.12 40'], [f + 1, 'ke * SetThrottleInput 0.5']); asks.push([f + 120, ['Niva.Glazed', 'Niva.Packed']]); }
  const b = T0 + N * T; steps.push([b, 'ke * SetThrottleInput 0'], [b + 1, 'ke * At -190 -134 0.12 50'], [b + 15, 'ke * SetBrakeInput 1'], [b + 500, 'ke * SetBrakeInput 0']); asks.push([b + 495, ['BrakeFrom', 'BrakeWay']]);
  // 24 cm of snow: the handbrake holds the car while the wheels spin, then only gas, then back and forth
  const c = b + 520; steps.push([c, 'ke * At -150 -144 0.12 0'], [c + 5, 'set BP_Niva_C HandLatch True'], [c + 5, 'set BP_Niva_C HandLatch True'], [c + 10, 'ke * SetThrottleInput 1'], [c + 370, 'set BP_Niva_C HandLatch False'], [c + 370, 'set BP_Niva_C HandLatch False']); asks.push([c + 365, ['Niva.Dig', 'Niva.Spin', 'LastAt']], [c + 660, ['Niva.Dig', 'Niva.StuckTime', 'LastAt']]);
  let g = c + 665, way = 1; const SW = 5; for (let i = 0; i < SW; i++) { way = -way; steps.push([g, `ke * SetThrottleInput ${way > 0 ? 1 : 0}`], [g, `ke * SetBrakeInput ${way > 0 ? 0 : 1}`]); g += 90; asks.push([g - 2, ['Niva.Dig', 'LastAt']]); }
  steps.push([g, 'ke * SetThrottleInput 1'], [g, 'ke * SetBrakeInput 0']); g += 240; asks.push([g - 2, ['Niva.Dig', 'LastAt']]);
  const got = play('sn_ice', steps, asks, g + 20), at = (q) => (got[q]?.LastAt ?? '').match(/-?[\d.]+/g)?.map((v) => v / 100)[0];
  console.log('one track: ' + Array.from({ length: N }, (_, i) => `pass ${i + 1} packed ${num(got[T0 + i * T + 120]?.Packed).toFixed(1)} ice ${num(got[T0 + i * T + 120]?.Glazed).toFixed(1)}`).join(', ')); console.log(`on that ice: ${num(got[b + 495]?.BrakeFrom).toFixed(0)} -> 0 in ${f1(num(got[b + 495]?.BrakeWay))} m`);
  console.log(`6 s of spinning: hole ${num(got[c + 365]?.Dig).toFixed(2)}; 5 s of gas alone: moved ${(at(c + 660) - at(c + 365)).toFixed(2)} m, stuck for ${f1(num(got[c + 660]?.StuckTime))} s`); console.log('back and forth (hole, metres from it): ' + Array.from({ length: 6 }, (_, i) => { const q = c + 665 + (i + 1) * 90 - 2 + (i === 5 ? 150 : 0); /* the last one is four seconds of gas */ return `${num(got[q]?.Dig).toFixed(2)} at ${(at(q) - at(c + 365)).toFixed(2)}`; }).join(', '));
}
