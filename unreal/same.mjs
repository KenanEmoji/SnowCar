// usage: node unreal/same.mjs folder1 folder2 [largest difference = 0.5]. Compares two recordings of drive.sh number by number: hands in millimetres and degrees, the rest as it is.
import fs from 'node:fs';
const read = (d) => { const m = new Map(), n = {}; for (const l of fs.readFileSync(`${d}/hands.txt`, 'utf8').trim().split('\n')) { const [run, , name, ...v] = l.split(' '), k = `${run} ${name}`; n[k] = (n[k] ?? 0) + 1; m.set(`${k} ${n[k]}`, v.join(' ')); } return m; }; // the n-th answer of a run: the frame counter may be one off
const [A, B] = [read(process.argv[2]), read(process.argv[3])], limit = +(process.argv[4] ?? 0.5), worst = {}; let bad = 0;
const nums = (s) => (s.match(/-?\d+\.?\d*(e-?\d+)?/gi) ?? []).map(Number);
for (const [k, a] of A) {
  const b = B.get(k), name = k.split(' ').slice(0, 2).join(' '), w = (worst[name] ??= { n: 0, d: 0, turn: 0, at: '' }); if (b === undefined) { w.missing = (w.missing ?? 0) + 1; bad++; continue; } w.n++; let d, turn = 0;
  if (a.includes('Translation')) { const [p, q] = [nums(a.replace(/[XYZW]=/g, ' ')), nums(b.replace(/[XYZW]=/g, ' '))]; d = Math.hypot(p[4] - q[4], p[5] - q[5], p[6] - q[6]) * 10; const dot = Math.min(1, Math.abs(p[0] * q[0] + p[1] * q[1] + p[2] * q[2] + p[3] * q[3])); turn = 2 * Math.acos(dot) * 180 / Math.PI; }
  else d = /^(True|False)$/.test(a) ? +(a !== b) : Math.abs(+a - +b);
  if (d > w.d) { w.d = d; w.at = k.split(' ')[2]; } w.turn = Math.max(w.turn, turn);
}
for (const [k, w] of Object.entries(worst)) { const hand = /Now/.test(k), ok = !w.missing && w.d <= (hand ? limit : limit / 10); if (!ok) bad++; console.log(`${ok ? 'same     ' : 'DIFFERENT'} ${k.padEnd(18)} ${w.n} values, at most ${w.d.toFixed(hand ? 2 : 4)}${hand ? ` mm, ${w.turn.toFixed(2)} degrees` : ''}${w.d ? ` (answer ${w.at})` : ''}${w.missing ? `, ${w.missing} missing` : ''}`); }
process.exitCode = bad ? 1 : 0;
