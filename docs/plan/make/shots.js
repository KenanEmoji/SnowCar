import * as THREE from 'three';
import { tuck, wear } from './glove.js';
import { hold as holdRim, style } from './hold.js';
const X = window.__game, { G, camera, renderer, scene } = X, D = globalThis.__driver;
let dressed = false, bright = 0;
const view = (n) => X.setView(n);
export async function setup() {
  window.requestAnimationFrame = () => 0; X.startDrive(); X.setAll?.(true); X.race.countdown = 0;
  document.querySelectorAll('.show').forEach((e) => e.classList.remove('show'));
  for (let i = 0; i < 90; i++) X.frame(1 / 30);
  X.setState('paused');
  return `${renderer.domElement.width}x${renderer.domElement.height}`;
}
const eye = (pos, to, fov) => { const m = G.niva.body.matrixWorld; camera.position.set(...pos).applyMatrix4(m); camera.up.set(0, 1, 0).transformDirection(m); camera.lookAt(new THREE.Vector3(...to).applyMatrix4(m)); camera.up.set(0, 1, 0); camera.near = 0.02; camera.fov = fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld(); };
const draw = (inside) => { G.post.first = true; G.post.render(scene, camera, X.rig.carMat, { time: 5, dt: 1 / 60, blur: 0, fade: 0, lens: 0, inside }); };
/** Cabin picture: wheel angle -1.5..1.5, hand state and a camera in the car's space. */
function cabin({ wheel = 0, fresh = true, grip = 1.2, hold = {}, both = null, reach = 0, pull = 0, cam, roll = 0, shift = 0 }) {
  if (fresh && !dressed) { wear(D); dressed = true; }
  if (!fresh && dressed) throw new Error('old glove pictures go first');
  const base = { ...style }; Object.assign(style, hold); let L = 0, R = 0;
  // a hand travels with the rim only as far as the arm allows, then the rim slides through it
  if (fresh) { globalThis.__at = (s, w) => { const a = both ? both[s < 0 ? 0 : 1] : Math.min(2.05, Math.max(-0.35, grip + s * w)); if (s < 0) L = a; else R = a; return a; }; }
  view(4); G.car.steer = wheel / 3.1; D.reach = reach; D.linger = reach ? 1 : 0; D.pull = pull; D.lean = 0;
  X.frame(1 / 60); X.frame(1 / 60); if (fresh) { window.__note = { L: holdRim(D, -1, L) }; if (!reach && !pull) window.__note.R = holdRim(D, 1, R); tuck(D); } Object.assign(style, base); if (cam) eye(...cam); if (shift) aside(shift); if (roll) { camera.rotateZ(roll); camera.updateMatrixWorld(); } G.lights.update(5, camera, X.lights, G.car, 0); draw(true); camera.clearViewOffset(); if (shift) camera.updateProjectionMatrix();
}
const HAND = [[-0.36, 1.41, -0.36], [0.10, 1.185, -0.45], 25], SEAT = [[-0.37, 1.42, -0.33], [0.35, 1.13, -0.27], 50];
export const shots = {
  grip_eye: () => { bright = 1.7; cabin({ cam: [[-0.35, 1.40, -0.33], [0.10, 1.115, -0.485], 21] }); },
  grip_front: () => { bright = 2.2; cabin({ cam: [[0.335, 1.21, -0.42], [0.11, 1.115, -0.49], 48] }); },
  glove_new: () => cabin({ cam: HAND }),
  glove_top: () => { bright = 1.12; cabin({ wheel: 1.35, cam: [[-0.17, 1.44, -0.37], [0.15, 1.232, -0.352], 30] }); },
  grip_93: () => cabin({ cam: SEAT }),
  grip_102: () => cabin({ grip: 0.92, cam: SEAT }),
  grip_one: () => cabin({ wheel: 0.05, both: [0.28, 1.4], reach: 1, cam: [[-0.38, 1.42, -0.33], [0.2, 1.1, -0.22], 58] }),
  seat: () => cabin({ cam: SEAT }),
  turn_small: () => cabin({ wheel: 0.45, cam: SEAT }),
  turn_big: () => cabin({ wheel: 1.35, cam: SEAT }),
  shift: () => cabin({ wheel: 0.25, reach: 1, cam: [[-0.38, 1.42, -0.33], [0.16, 1.05, -0.14], 58] }),
  look_left: () => cabin({ cam: [[-0.35, 1.40, -0.33], [0.02, 1.27, -0.78], 62] }),
  head_calm: () => cabin({ cam: [[-0.35, 1.402, -0.33], [0.6, 1.2, -0.30], 64] }),
  head_brake: () => cabin({ cam: [[-0.27, 1.372, -0.33], [0.6, 1.09, -0.30], 64] }),
  head_bump: () => cabin({ cam: [[-0.36, 1.43, -0.30], [0.6, 1.20, -0.34], 64], roll: 0.075 }),
  lamps_off: () => rear(() => {}), lamps_low: () => rear((l) => { l.beam = 1; }), lamps_hazard: () => rear((l) => { l.hazard = true; l.lit = true; }), lamps_left: () => rear((l) => { l.signal = -1; l.lit = true; }), lamps_stop: () => rear(() => { G.car.braking = true; }),
  hero: () => { X.lights.beam = 1; view(1); for (let i = 0; i < 30; i++) X.frame(1 / 60); eye([5.6, 1.15, -3.5], [0.1, 0.86, 0.1], 34); G.lights.update(5, camera, X.lights, G.car, 0); draw(false); },
  menu_car: () => car(true), menu_car_flat: () => car(false),
  menu_wheel: () => cabin({ cam: [[-0.30, 1.40, -0.33], [0.2, 1.10, -0.33], 46], shift: 0.21 }),
  hero_side: () => { X.lights.beam = 1; view(1); for (let i = 0; i < 30; i++) X.frame(1 / 60); eye([1.2, 1.35, -7.2], [0, 0.95, 0], 36); G.lights.update(5, camera, X.lights, G.car, 0); draw(false); },
  map_1: () => map(0.10), map_2: () => map(0.42), map_3: () => map(0.70), map_4: () => map(1),
};
/** Moves the picture to the right and leaves room for a panel on the left. */
function aside(k) { const w = renderer.domElement.width, h = renderer.domElement.height; camera.setViewOffset(w, h, -w * k, 0, w, h); camera.updateProjectionMatrix(); }
/** The car for the menu, with where its parts are on the picture (0..1). */
function car(shade) {
  X.lights.beam = 1; view(1); for (let i = 0; i < 30; i++) X.frame(1 / 60); eye([5.2, 1.35, -3.9], [0.0, 0.80, 0.0], 36); aside(0.2); G.lights.update(5, camera, X.lights, G.car, 0);
  const suns = []; scene.traverse((o) => { if (o.isDirectionalLight && o.castShadow) suns.push(o); }); if (!shade) suns.forEach((o) => (o.shadow.intensity = 0)); draw(false); suns.forEach((o) => (o.shadow.intensity = 1));
  const at = { lamp: [1.68, 0.823, 0.58], hood: [1.15, 1.02, 0], glass: [0.5, 1.32, 0.1], door: [0.05, 1.28, -0.68], wheel: [1.1, 0.385, -0.8], tail: [-1.7, 0.95, -0.7], roof: [-0.6, 1.66, 0] }, m = G.niva.body.matrixWorld;
  window.__note = Object.fromEntries(Object.entries(at).map(([k, p]) => { const v = new THREE.Vector3(...p).applyMatrix4(m).project(camera); return [k, [+(v.x / 2 + 0.5).toFixed(3), +(0.5 - v.y / 2).toFixed(3)]]; })); camera.clearViewOffset(); camera.updateProjectionMatrix();
}
/** The car's back at dusk; no beam keeps the back lamps dark. */
function rear(set) {
  const l = X.lights, c = G.car; l.beam = 0; l.hazard = false; l.signal = 0; l.lit = false; c.braking = false; view(1); set(l); const b = c.braking, w = l.lit;
  for (let i = 0; i < 40; i++) { c.braking = b; l.lit = w; X.frame(1 / 60); }
  eye([-6.2, 1.75, -1.7], [-1.2, 0.72, 0], 30); G.lights.update(5, camera, l, c, 0); draw(false); l.beam = 1; l.hazard = false; l.signal = 0; l.lit = false; c.braking = false;
}
let chart = null;
function map(t) { view(1); if (!G.nav.open) { for (let i = 0; i < 20; i++) X.frame(1 / 60); G.nav.toggle(); } for (let i = 0; i < 400 && G.nav.t < t; i++) X.frame(1 / 60); X.frame(1e-4); chart = t > 0.85 ? G.nav.map : null; }
export async function take(n) { shots[n](); if (chart || bright) { const c = document.createElement('canvas'), e = renderer.domElement; c.width = e.width; c.height = e.height; const g = c.getContext('2d'); if (bright) g.filter = `brightness(${bright})`; g.drawImage(e, 0, 0); if (chart) g.drawImage(chart, 0, 0, c.width, c.height); bright = 0; chart = null; return c.toDataURL('image/jpeg', 0.92); } return renderer.domElement.toDataURL('image/jpeg', 0.92); }
