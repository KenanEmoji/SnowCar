// usage: node unreal/driver/check.mjs [car = niva]. Holds the rim at many angles and reports bends and how deep the leather is pressed into the rim.
import { buildGlove } from './hand.js'; import { bend, car, holdRim, sitIn, toRim, V } from './grip.js';
sitIn((await import(`../cars/${process.argv[2] ?? 'niva'}.js`)).default);
const g = buildGlove(0.0022); for (const zc of [car.z, -car.z]) for (let a = -0.6; a <= 2.7; a += 0.3) {
  const h = holdRim(a, zc), b = bend(g, h.pose), p = V(); let deep = 0, touch = 0, n = 0; for (let i = 0; i < b.position.length; i += 3) { p.fromArray(b.position, i).applyQuaternion(h.quat).add(h.pos); const d = toRim(p, zc) - car.wheel.tube; deep = Math.min(deep, d); if (Math.abs(d) < 0.0012) touch++; if (d < -0.0015) n++; }
  console.log(zc > 0 ? 'left ' : 'right', a.toFixed(1), 'diagonal', h.turn.toFixed(0), 'wrist', h.bend.toFixed(0), 'fingers', h.degrees.map((d) => d.join('/')).join(' '), 'deepest', (deep * 1000).toFixed(1), 'mm', n, 'points; touching', touch); }
