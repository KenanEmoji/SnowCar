import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { make } from '../unreal/font.mjs';
const O = JSON.parse(fs.readFileSync(new URL('../unreal/options.json', import.meta.url), 'utf8')), both = (o, ...k) => k.forEach((n) => assert.ok(typeof o[n] === 'string' && o[n].length, `${JSON.stringify(o).slice(0, 80)} has no ${n}`));
test('every setting has words in both languages, a section and a first value in its range', () => {
  const ids = new Set(), secs = new Set(O.sections.map((s) => s.id));
  for (const s of O.settings) { both(s, 'az', 'en', 'taz', 'ten'); assert.ok(!ids.has(s.id), `${s.id} twice`); ids.add(s.id); assert.ok(secs.has(s.sec) || s.sec === 'start', s.sec); /* start: chosen on the start screen, not on a page */ if (s.names) { if (s.id !== 'Size') assert.ok(s.def >= 0 && s.def < s.names.length, s.id); s.names.forEach((n) => assert.equal(n.length, 2)); } else { assert.ok(s.lo <= s.def && s.def <= s.hi && s.step > 0, s.id); assert.equal((s.def - s.lo) % s.step, 0, `${s.id} can never come back to ${s.def}`); assert.equal((s.hi - s.lo) % s.step, 0, s.id); } }
  for (const s of secs) assert.ok(O.settings.some((o) => o.sec === s), `${s} is empty`);
});
test('no key does two things at the start, and every key is known', () => {
  const names = new Set(O.keys.map((k) => k.key)); assert.equal(names.size, O.keys.length);
  for (const f of ['key', 'pad']) { const used = new Map(); for (const a of O.actions) { both(a, 'az', 'en'); assert.ok(names.has(a[f]), `${a.id}: ${a[f]}`); if (!a[f]) continue; assert.ok(!used.has(a[f]), `${a.id} and ${used.get(a[f])} share ${a[f]}`); used.set(a[f], a.id); assert.equal(O.keys.find((k) => k.key === a[f]).pad, f === 'pad', a.id); } }
  assert.equal(O.keys[0].key, '', 'the first key is "none"');
});
test('the typeface has every letter of every word', () => {
  const have = make(600).map, text = JSON.stringify([O.sections, O.settings, O.actions.map((a) => [a.az, a.en]), O.keys.map((k) => [k.az, k.en]), Object.values(O.words)]); const miss = [...new Set(text)].filter((c) => c > ' ' && !have.has(c.codePointAt(0))); assert.deepEqual(miss, []);
});
