// Every cabin card in unreal/cars must give a driver who can hold everything in that car.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { cardData } from '../unreal/driver/card.js';
import { checkArms } from '../unreal/driver/steer.mjs';
import { wheel } from '../src/cabin-shapes.js';
for (const file of fs.readdirSync(new URL('../unreal/cars/', import.meta.url))) test(`driver fits ${file}: the arms never touch and every hold is worked out`, async (t) => {
  const card = (await import(`../unreal/cars/${file}`)).default, { data } = cardData(card), say = console.log;
  assert.equal(data.rim.table.length, 45); assert.equal(data.buttons.length, card.buttons.length); assert.equal(data.mirror, card.wheel.at[2] > 0); assert.ok(data.side < 0);
  assert.ok(JSON.stringify(data).indexOf('null') < 0, 'a number could not be worked out');
  let air; console.log = () => {}; try { air = checkArms(card, 60, file === 'niva.js' ? wheel : null); } finally { console.log = say; } assert.ok(air > 0.05, `only ${(air * 100).toFixed(1)} cm between the arms`);
  assert.ok(checkArms.share < 0.03, `fingers go through the wheel ${(checkArms.share * 100).toFixed(1)} % of the time, ${(-checkArms.deepest * 1000).toFixed(1)} mm deep`);
});
