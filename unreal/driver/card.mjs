// usage: node unreal/driver/card.mjs [car = niva] [folder = D:/SnowCarUE/Import]. Reads unreal/cars/<car>.js, works out how the driver holds everything in it, writes card_<car>.json and checks that the arms never touch.
import fs from 'node:fs';
import { cardData } from './card.js';
import { checkArms } from './steer.mjs';
const car = process.argv[2] ?? 'niva', out = process.argv[3] ?? 'D:/SnowCarUE/Import', card = (await import(`../cars/${car}.js`)).default, { data, notes } = cardData(card);
console.log(`${card.name}: ${data.mirror ? 'right' : 'left'}-hand drive, ${data.gates.length} gates, ${data.buttons.length} buttons\nangle: how far the fingers bend (first/middle joint)\n${notes.join('\n')}`);
fs.writeFileSync(`${out}/card_${car}.json`, JSON.stringify(data)); const solid = car === 'niva' ? (await import('../../src/cabin-shapes.js')).wheel : null, air = checkArms(card, 90, solid); process.exitCode = air > 0 ? 0 : 1;
