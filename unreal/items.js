// Things that live in the cabin, and the drawn faces that Unreal keeps changing: the display between the dials and the radio.
import * as T from 'three';
import { stackX, STACK_Z } from '../src/cabin-shapes.js';
import { box, canvas, cyl, Kit, lathe, withAO } from '../src/parts.js';
const PI = Math.PI, FONT = '"Barlow Condensed", sans-serif', plain = (o) => new T.MeshStandardMaterial(o);
export const M = {
  black: plain({ color: 0x0b0c0e, roughness: 0.55 }), steel: plain({ color: 0x9a9da2, roughness: 0.3, metalness: 1 }), screen: plain({ color: 0xffffff }), glass: plain({ color: 0x020203, roughness: 0.08 }), lid: plain({ color: 0xe8e4dc, roughness: 0.5 }), rubber: plain({ color: 0x101113, roughness: 0.85 }), pen: plain({ color: 0x1c3f9c, roughness: 0.35 }),
  cup: plain({ roughness: 0.75 }), sheet: plain({ roughness: 0.85, side: T.DoubleSide }), slip: plain({ roughness: 0.8, side: T.DoubleSide }),
};
const mesh = (g, geo, mat, x = 0, y = 0, z = 0, r = [0, 0, 0]) => { const m = new T.Mesh(withAO(geo), mat); m.position.set(x, y, z); m.rotation.set(...r); g.add(m); return m; };
function cupFace() {
  return canvas(1024, 512, (g, w, h) => {
    g.fillStyle = '#c69a68'; g.fillRect(0, 0, w, h); for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${i % 2 ? '70,42,20' : '255,232,200'},${0.03 + (i % 7) * 0.006})`; g.fillRect((i * 373) % w, (i * 197) % h, 3, 1 + (i % 3)); }
    g.fillStyle = '#27405c'; g.fillRect(0, h * 0.28, w, h * 0.46); g.fillStyle = '#f3efe6'; g.beginPath(); g.moveTo(0, h * 0.74); for (let x = 0; x <= w; x += 32) g.lineTo(x, h * (0.60 - 0.10 * Math.abs(Math.sin(x * 0.0123)) - 0.05 * Math.abs(Math.sin(x * 0.031 + 1)))); g.lineTo(w, h * 0.74); g.closePath(); g.fill();
    g.textAlign = 'center'; g.textBaseline = 'middle'; for (const x of [w * 0.25, w * 0.75]) { g.fillStyle = '#f3efe6'; g.font = `800 92px ${FONT}`; g.fillText('DAĞ QƏHVƏSİ', x, h * 0.40); }
  }, { srgb: true });
}
function sheetFace() { // a stage plan with our own valley's names
  return canvas(1024, 1448, (g, w, h) => {
    g.fillStyle = '#efece2'; g.fillRect(0, 0, w, h); g.fillStyle = '#1b1d22'; g.font = `800 84px ${FONT}`; g.fillText('QAR VADİSİ', 70, 130); g.font = `600 44px ${FONT}`; g.fillText('Ralli yolu, 2,7 km', 70, 190); g.strokeStyle = '#1b1d22'; g.lineWidth = 5; g.beginPath(); g.moveTo(70, 220); g.lineTo(w - 70, 220); g.stroke();
    const rows = [['0,0', 'Start, düz 120'], ['0,2', 'Sağ 4, buz'], ['0,5', 'Sol 3, təpə'], ['0,8', 'Göl, qaz az'], ['1,1', 'Sağ 2, uzun'], ['1,4', 'Dağ keçidi'], ['1,8', 'Sol 5, sonra sağ 4'], ['2,1', 'Şamlıq, dar'], ['2,4', 'Sol 2, qar'], ['2,7', 'Finiş']];
    rows.forEach(([a, b], i) => { const y = 310 + i * 88; g.fillStyle = i % 2 ? '#e4dfd0' : '#efece2'; g.fillRect(70, y - 58, w - 140, 84); g.fillStyle = '#8a2f1d'; g.font = `800 52px ${FONT}`; g.fillText(a, 92, y); g.fillStyle = '#23262c'; g.font = `600 52px ${FONT}`; g.fillText(b, 240, y); });
    g.strokeStyle = '#1c3f9c'; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.ellipse(430, 565, 250, 46, -0.03, 0, 6.2); g.stroke(); g.beginPath(); g.moveTo(700, 1290); g.bezierCurveTo(760, 1240, 800, 1340, 850, 1280); g.bezierCurveTo(880, 1250, 900, 1320, 950, 1275); g.stroke();
  }, { srgb: true });
}
function slipFace() { return canvas(512, 900, (g, w, h) => { g.fillStyle = '#f4f3ef'; g.fillRect(0, 0, w, h); g.fillStyle = '#33363b'; g.textAlign = 'center'; g.font = `800 58px ${FONT}`; g.fillText('YANACAQDOLDURMA', w / 2, 90); g.font = `600 40px ${FONT}`; g.fillText('AI-92   32,4 L', w / 2, 170); g.textAlign = 'left'; for (let i = 0; i < 9; i++) { g.fillRect(50, 230 + i * 52, 150 + ((i * 97) % 160), 14); g.fillRect(380, 230 + i * 52, 80, 14); } g.fillRect(50, 720, w - 100, 5); g.font = `800 60px ${FONT}`; g.fillText('CƏMİ', 50, 800); g.textAlign = 'right'; g.fillText('38,90', w - 50, 800); }, { srgb: true }); }
/** Each item stands at its own origin; `at` is where it goes in the car (position, then turns about z, y, x). */
export function items() {
  M.cup.map ??= cupFace(); M.sheet.map ??= sheetFace(); M.slip.map ??= slipFace();
  const phone = new T.Group(); { // origin: the ball joint of the clamp on the vent. The screen looks along -x
    const k = new Kit({ ao: true }); k.add(M.black, box(0.0088, 0.158, 0.0765, 0.0085, 4), -0.024, 0.004, 0); k.add(M.glass, box(0.0012, 0.150, 0.0700, 0.0006), -0.0282, 0.004, 0); k.add(M.steel, box(0.0094, 0.012, 0.0016, 0.0007), -0.024, 0.038, 0.0388);
    k.add(M.rubber, box(0.006, 0.052, 0.050, 0.003), -0.0165, 0, 0); k.add(M.rubber, cyl(0.0085, 0.022, 20).rotateZ(PI / 2), -0.004, 0, 0); for (const s of [-1, 1]) { k.add(M.rubber, box(0.022, 0.034, 0.005, 0.002), -0.021, 0, s * 0.0415); k.add(M.rubber, box(0.004, 0.034, 0.007, 0.0015), -0.0312, 0, s * 0.0395); } k.build(phone, false);
    mesh(phone, new T.PlaneGeometry(0.0672, 0.1465).rotateY(-PI / 2), M.screen, -0.0290, 0.004, 0); }
  const cup = new T.Group(); { // origin: the bottom of the cup
    const wall = new T.CylinderGeometry(0.0405, 0.0300, 0.108, 72, 1, true); mesh(cup, wall, M.cup, 0, 0.054, 0); mesh(cup, lathe([[0, 0], [0.0296, 0], [0.0302, 0.003]], 48), M.lid); mesh(cup, lathe([[0.0400, 0.1040], [0.0428, 0.1048], [0.0432, 0.1085], [0.0412, 0.1105], [0.0402, 0.1190], [0.0385, 0.1205], [0.0340, 0.1200], [0.0325, 0.1165], [0, 0.1160]], 72), M.lid); mesh(cup, box(0.010, 0.002, 0.004, 0.0009), M.black, -0.029, 0.1202, 0); }
  const papers = new T.Group(); { // origin: the middle of the sheet, lying flat, its top towards the windscreen
    const curl = (w, l, k, seed) => { const g = new T.PlaneGeometry(l, w, 40, 28).rotateX(-PI / 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / l, z = p.getZ(i) / w; p.setY(i, k * (0.35 * (z * z) * 4 + 0.65 * Math.max(0, x) ** 2 * 4 + 0.10 * Math.sin(x * 7 + seed) * Math.cos(z * 5 + seed)) + 0.0006); } g.computeVertexNormals(); return g; };
    const a = curl(0.150, 0.212, 0.0075, 1); { const u = a.attributes.uv; for (let i = 0; i < u.count; i++) { const x = u.getX(i), y = u.getY(i); u.setXY(i, 1 - y, x); } } mesh(papers, a, M.sheet, 0, 0.001, 0);
    const b = curl(0.062, 0.108, 0.0045, 4); { const u = b.attributes.uv; for (let i = 0; i < u.count; i++) { const x = u.getX(i), y = u.getY(i); u.setXY(i, 1 - y, x); } } mesh(papers, b, M.slip, -0.020, 0.0075, 0.070, [0, 0.5, 0]);
    mesh(papers, cyl(0.0040, 0.130, 14).rotateZ(PI / 2), M.pen, 0.010, 0.0085, -0.045, [0, 0.9, 0]); mesh(papers, cyl(0.0043, 0.030, 14).rotateZ(PI / 2), M.steel, 0.036, 0.0088, -0.0777, [0, 0.9, 0]); }
  return { Phone: { group: phone, at: [stackX(1.142) - 0.012, 1.150, STACK_Z - 0.0595], turn: [-0.10, 0.36, 0] }, Cup: { group: cup, at: [-0.13, 0.692, 0.082], turn: [0, 2.4, 0] }, Papers: { group: papers, at: [0.435, 1.2095, 0.34], turn: [0.092, 0.22, 0] } };
}
// ---- faces that change while driving. Unreal's material places the glyphs itself
export const GLYPHS = '0123456789:-.°kmRNFTS ';
export const glyphs = () => canvas(2048, 384, (g, w) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, 384); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `800 176px ${FONT}`; [...GLYPHS].forEach((c, i) => g.fillText(c, (i % 16) * 128 + 64, Math.floor(i / 16) * 192 + 100)); });
const icon = {
  arrow(g, x, y, s, dir) { g.beginPath(); g.moveTo(x + dir * s, y); g.lineTo(x, y - s * 0.86); g.lineTo(x, y - s * 0.36); g.lineTo(x - dir * s, y - s * 0.36); g.lineTo(x - dir * s, y + s * 0.36); g.lineTo(x, y + s * 0.36); g.lineTo(x, y + s * 0.86); g.closePath(); g.fill(); },
  beam(g, x, y, s, high) { g.lineWidth = s * 0.17; g.beginPath(); g.moveTo(x + s * 0.08, y - s * 0.72); g.bezierCurveTo(x + s * 1.1, y - s * 0.72, x + s * 1.1, y + s * 0.72, x + s * 0.08, y + s * 0.72); g.closePath(); g.stroke(); for (let i = 0; i < 4; i++) { const yy = y - s * 0.6 + i * s * 0.4; g.beginPath(); g.moveTo(x - s * 0.18, yy); g.lineTo(x - s * 1.02, yy + (high ? 0 : s * 0.3)); g.stroke(); } },
  brake(g, x, y, s) { g.lineWidth = s * 0.17; g.beginPath(); g.arc(x, y, s * 0.62, 0, 7); g.stroke(); g.beginPath(); g.arc(x, y, s, -0.62, 0.62); g.stroke(); g.beginPath(); g.arc(x, y, s, PI - 0.62, PI + 0.62); g.stroke(); g.font = `800 ${s}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('!', x, y + s * 0.04); },
  belt(g, x, y, s) { g.beginPath(); g.arc(x + s * 0.10, y - s * 0.66, s * 0.27, 0, 7); g.fill(); g.beginPath(); g.moveTo(x - s * 0.52, y + s * 0.95); g.bezierCurveTo(x - s * 0.52, y - s * 0.10, x - s * 0.35, y - s * 0.30, x + s * 0.10, y - s * 0.30); g.bezierCurveTo(x + s * 0.55, y - s * 0.30, x + s * 0.72, y - s * 0.10, x + s * 0.72, y + s * 0.95); g.closePath(); g.fill(); const c = g.strokeStyle; g.strokeStyle = '#000'; g.lineWidth = s * 0.17; g.beginPath(); g.moveTo(x - s * 0.40, y - s * 0.30); g.lineTo(x + s * 0.80, y + s * 0.95); g.stroke(); g.strokeStyle = c; },
};
/** All warning lamps lit, on black. The material shows each one only while it is on. */
export const lamps = () => canvas(420, 900, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); const on = (c) => { g.fillStyle = g.strokeStyle = c; }; on('#38ff6a'); icon.arrow(g, 78, 92, 52, -1); icon.arrow(g, w - 78, 92, 52, 1); icon.beam(g, 82, 744, 40, false); on('#4d9bff'); icon.beam(g, w / 2, 744, 40, true); on('#ff3b2c'); icon.brake(g, w - 82, 744, 40); on('#ffb020'); g.font = `800 64px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('4×4', w / 2 + 60, 850); on('#ff3b2c'); icon.belt(g, 82, 848, 38); }, { srgb: true });
/** The radio's three stations one under the other, 1024 x 300 each: the material shows the one that plays. */
export const STATIONS = [['104.5', 'QAR FM'], ['106.3', 'YOL FM'], ['88.2', 'DAĞ FM']];
export const radio = () => canvas(1024, 900, (g, w) => STATIONS.forEach(([mhz, name], n) => {
  const h = 300; g.save(); g.translate(0, n * h); const back = g.createLinearGradient(0, 0, w, h); back.addColorStop(0, '#04121c'); back.addColorStop(1, '#0a0f1f'); g.fillStyle = back; g.fillRect(0, 0, w, h); g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = '#7ecbff'; g.font = `600 44px ${FONT}`; g.fillText('FM1   ST', 34, 46); g.fillStyle = '#ffffff'; g.font = `800 136px ${FONT}`; g.fillText(mhz, 28, 144); g.fillStyle = '#ff8a4a'; g.font = `600 50px ${FONT}`; g.fillText(name, 318, 170);
  ['88.2', '94.0', '104.5', '105.7', '106.3', '107.7'].forEach((t, i) => { const on = t === mhz; g.fillStyle = on ? '#ff8a4a' : 'rgba(140,190,230,.18)'; g.beginPath(); g.roundRect(30 + i * 162, 236, 148, 48, 9); g.fill(); g.fillStyle = on ? '#101010' : '#cfe6f8'; g.font = `600 36px ${FONT}`; g.textAlign = 'center'; g.fillText(t, 104 + i * 162, 261); }); g.restore();
}), { srgb: true });
/** A knob that lies over a fixed one of the dash and turns: 1 cm across, scaled by the game. The mark stands at the top. */
export function knob() {
  const g = new T.Group(), k = new Kit({ ao: true }); k.add(M.rubber, cyl(0.0050, 0.0052, 48, 0.0052).rotateZ(PI / 2), 0, 0, 0); for (let q = 0; q < 30; q++) { const a = (q / 30) * 2 * PI; k.add(M.rubber, box(0.0046, 0.0005, 0.0005, 0.0002), 0.0002, Math.cos(a) * 0.00505, Math.sin(a) * 0.00505); }
  k.add(M.steel, new T.TorusGeometry(0.0048, 0.00026, 8, 48).rotateY(PI / 2), -0.0026, 0, 0); k.add(M.lid, box(0.0003, 0.0021, 0.00056, 0.0001), -0.00268, 0.0032, 0); k.build(g, false); return g;
}
