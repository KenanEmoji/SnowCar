import * as THREE from 'three';
import { buildSettlement } from './settlement.js';
import { createMirrors } from './mirrors.js';
import { Navigation } from './navigation.js';
import { buildStorm } from './weather.js';
import { Sound } from './audio.js';
import { buildHeadlights, Flakes, Spray, Trails } from './effects.js';
import { buildForest, buildProps, buildRockMeshes, cabinSpots, villagePasses } from './forest.js';
import { countOn, EFFECTS, fx, on, setAll, setEffect, updateFx } from './fx.js';
import { EYE } from './cockpit.js';
import { BEAMS, Lights } from './lights.js';
import { buildNiva, loadCabin, loadShell, WHEEL_R } from './niva.js';
import { clamp, lerp, noise2, smoothstep } from './noise.js';
import { buildHouses, houseObstacles } from './houses.js';
import { autopilot, Car, TOP_SPEED } from './physics.js';
import { Post } from './post.js';
import { buildSky } from './sky.js';
import { buildGround, buildLake } from './snow.js';
import { SnowCover } from './snowcover.js';
import { buildRocks, buildTrees, ground, Obstacles, SPAWN, track } from './world.js';

const $ = (id) => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const START = -7; // samples before the line
// Showcase: lap fraction at which each effect switches on. Reflection waits for the lake.
const CUES = [0.035, 0.085, 0.14, 0.195, 0.25, 0.32, 0.455, 0.565, 0.64, 0.71, 0.78, 0.85];

const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: false, powerPreference: 'high-performance', stencil: false });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NoToneMapping;
renderer.autoClear = false;
renderer.info.autoReset = false;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 1, 0.15, 5000);
const sound = new Sound(), lights = new Lights();
const weatherLevel = $('intensity');
weatherLevel.value = localStorage.getItem('snowcar.intensity') || '100';
$('percent').value = weatherLevel.value+'%';
weatherLevel.oninput = () => {
  localStorage.setItem('snowcar.intensity',weatherLevel.value);
  $('percent').value = weatherLevel.value+'%';
};
let storm = localStorage.getItem('snowcar.storm') === '1', night = localStorage.getItem('snowcar.night') === '1', dusk = night ? 1 : 0;
let state = 'loading', scale = 1, G = null;

const setState = (s) => {
  state = s; document.body.dataset.state = s;
  if (s === 'menu') {
    $('lead').textContent = 'Niva Bronto  /  4×4';
    $('drive').textContent = 'Sərbəst sür';
    $('race').textContent = 'Ralli · 2,7 km';
  }
};
const nextFrame = () => new Promise((r) => setTimeout(r, 0));

async function load() {
  const T = performance.now(), lap = (n) => import.meta.env.DEV && console.info(`[load] ${n} ${(performance.now() - T).toFixed(0)} ms`);
  const shellJob = Promise.all([loadShell(), loadCabin()]); // body and cabin are meshed in workers while the world is built
  await Promise.all(['600 20px', '800 20px', 'italic 800 20px'].map((f) => document.fonts.load(`${f} "Barlow Condensed"`, 'SnowCar ƏİŞĞ 77')));
  $('loadtext').textContent = 'Qar yağır'; await nextFrame();
  const cabins = cabinSpots(), pass = villagePasses();
  const clear = o => pass(o) && cabins.every(c => (c.x-o.x)**2+(c.z-o.z)**2 > 8.5**2);
  const trees = buildTrees().filter(clear), rocks = buildRocks().filter(clear);
  lap('layout');
  const sky = buildSky(renderer, scene);
  const { shared, terrain, group: land, layerMaterial } = buildGround(scene, trees, rocks);
  lap('ground');
  const lake = buildLake(scene, shared);
  $('loadtext').textContent = 'Meşə böyüyür'; await nextFrame();
  const forest = buildForest(renderer, scene, trees);
  lap('forest');
  buildRockMeshes(scene, rocks); buildProps(scene); buildHouses(scene);
  const settlement = buildSettlement(scene);
  $('loadtext').textContent = 'Niva yığılır'; await nextFrame();
  lap('props');
  const niva = buildNiva(...await shellJob);
  lap('niva');
  scene.add(niva.group);
  const car = new Car(new Obstacles([...trees, ...rocks.map((r) => ({ x: r.x, z: r.z, r: r.r * 0.85 })), ...houseObstacles(), ...settlement.obstacles]));
  car.reset(START);
  G = {
    sky, lake, forest, niva, car, settlement, cover: new SnowCover(renderer, scene, land, lake.mesh, layerMaterial),
    mirrors: createMirrors(niva, EYE), nav: new Navigation(camera,terrain,trees),
    weather: buildStorm(scene), lights: buildHeadlights(niva),
    spray: new Spray(scene), flakes: new Flakes(scene), trails: new Trails(scene),
    post: new Post(renderer),
  };
  resize();
  placeCar(0); G.forest.update(car); updateFx(1);
  await warmUp(); lap('shaders');
}

/** Compile and upload everything now, behind the loading screen, so no camera or weather change stalls later. */
async function warmUp() {
  renderer.debug.checkShaderErrors = import.meta.env.DEV;
  G.niva.cockpit.drawFirst(); G.cover.warm(G.car);
  // programs depend on the render target, so compile for the one the game draws into
  renderer.setRenderTarget(G.post.main);
  const ready = renderer.compileAsync(scene, camera);
  renderer.setRenderTarget(null);
  await ready;
  const hidden = [], culled = [];
  scene.traverse((o) => { if (o.isLight) return; if (!o.visible) { hidden.push(o); o.visible = true; } if (o.frustumCulled) { culled.push(o); o.frustumCulled = false; } });
  G.post.render(scene, camera, rig.carMat, { time: 0, dt: 1 / 60, blur: 1, fade: 1, lens: 1, inside: true });
  for (const o of hidden) o.visible = false;
  for (const o of culled) o.frustumCulled = true;
  for (let i = 0; i < 6; i++) G.mirrors.update(renderer, scene, camera, true);
  G.post.first = true;
}

// ---------- input

const keys = new Set(), touch = new Set();
const KEYMAP = { KeyW: 'gas', ArrowUp: 'gas', KeyS: 'brake', ArrowDown: 'brake', KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', Space: 'hand' };
const FXKEYS = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9', 'Digit0', 'Minus', 'Equal'];
const input = { steer: 0, throttle: 0, brake: 0, handbrake: false }, padShift = { up: false, down: false };

function readInput(dt) {
  const has = (k) => keys.has(k) || touch.has(k);
  let steer = (has('right') ? 1 : 0) - (has('left') ? 1 : 0), gas = has('gas') ? 1 : 0, brake = has('brake') ? 1 : 0, hand = has('hand');
  const pad = navigator.getGamepads?.().find((p) => p?.connected && p.mapping === 'standard');
  if (pad) {
    if (Math.abs(pad.axes[0]) > 0.12) steer = pad.axes[0];
    gas = Math.max(gas, pad.buttons[7].value); brake = Math.max(brake, pad.buttons[6].value); hand ||= pad.buttons[0].pressed;
    const up = pad.buttons[5].pressed, down = pad.buttons[4].pressed;
    if (state === 'drive' && up && !padShift.up) shift(1); if (state === 'drive' && down && !padShift.down) shift(-1);
    padShift.up = up; padShift.down = down;
  }
  input.steer += clamp(steer - input.steer, -dt * 11, dt * 11);
  input.throttle = gas; input.brake = brake; input.handbrake = hand;
  return input;
}

// ---------- windows

const win = { want: [0, 0], open: [0, 0], arm: true };
function toggleWindow(side) { win.want[side] = win.want[side] ? 0 : 1; sound.click(1200, 0.3, 0.02); syncWindows(); }
function syncWindows() { for (const b of document.querySelectorAll('#lamps [data-win]')) b.setAttribute('aria-pressed', !!win.want[b.dataset.win]); }
for (const b of document.querySelectorAll('#lamps [data-win]')) b.addEventListener('click', () => { toggleWindow(Number(b.dataset.win)); b.blur(); });
function moveWindows(dt) {
  let moving = false;
  for (const k of [0, 1]) {
    const d = win.want[k] - win.open[k];
    if (!d) continue;
    moving = true; win.open[k] += Math.sign(d) * Math.min(Math.abs(d), dt / 1.5); G.niva.setWindow(k, win.open[k]);
  }
  if (moving !== win.moving) { win.moving = moving; sound.winding(moving); }
}

// ---------- lamps and gear lever

const LAMPS = { KeyZ: 'signal', KeyX: 'hazard', KeyL: 'beam', KeyQ: 'flash' };
function lamp(what) {
  if (what === 'signal') lights.cycleSignal();
  else if (what === 'left' || what === 'right') lights.toggleSignal(what === 'left' ? -1 : 1);
  else if (what === 'hazard') lights.toggleHazard();
  else if (what === 'beam') { lights.cycleBeam(); say(BEAMS[lights.beam], 900, true); }
  else lights.pull(true);
  sound.click(what === 'hazard' ? 900 : 1500, 0.4, 0.03);
}
function shift(d) { if (!G.car.shiftBy(d)) sound.click(260, 0.4, 0.05); }
for (const b of document.querySelectorAll('#lamps [data-lamp]')) {
  const what = b.dataset.lamp;
  if (what !== 'flash') { b.addEventListener('click', () => { lamp(what); b.blur(); }); continue; }
  b.addEventListener('pointerdown', (e) => { b.setPointerCapture(e.pointerId); lamp('flash'); });
  for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, () => lights.pull(false));
}
const lampButtons = Object.fromEntries([...document.querySelectorAll('#lamps [data-lamp]')].map((b) => [b.dataset.lamp, b]));
let lampKey = '';
function syncLamps() {
  const on = { left: lights.left, right: lights.right, hazard: lights.hazard && lights.lit, beam: lights.beam > 0, flash: lights.high };
  const key = Object.values(on).join() + lights.beam;
  if (key === lampKey) return;
  lampKey = key;
  for (const [k, v] of Object.entries(on)) lampButtons[k].classList.toggle('on', v);
  lampButtons.beam.dataset.beam = lights.beam; lampButtons.beam.setAttribute('aria-label', BEAMS[lights.beam]);
  lampButtons.hazard.setAttribute('aria-pressed', lights.hazard);
}
const gearCells = [...document.querySelectorAll('#gears i')];
let gearKey = '';
function syncGears(car) {
  const key = car.gearName + car.manual;
  if (key === gearKey) return;
  gearKey = key;
  for (const c of gearCells) { const now = c.textContent === car.gearName; c.className = now ? 'on' : ''; }
  $('gears').dataset.manual = car.manual;
}

addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || state === 'loading') return;
  const playing = state === 'drive' || state === 'show';
  if (e.target === weatherLevel && e.code.startsWith('Arrow')) return;
  if (playing && e.code === 'KeyM' && !e.repeat) { toggleMap(); return; }
  if (G?.nav.busy) {
    if (e.code === 'Escape' && !e.repeat && G.nav.open) toggleMap();
    return;
  }
  if ($('panel').classList.contains('open') && (e.code==='Tab' || (e.code==='Space' && e.target.closest('button')))) return;
  if (playing && (e.code === 'Tab' || KEYMAP[e.code])) e.preventDefault();
  if (KEYMAP[e.code]) { keys.add(KEYMAP[e.code]); if (state === 'show' && KEYMAP[e.code] !== 'hand') return startDrive(true); }
  if (e.repeat) return;
  const i = FXKEYS.indexOf(e.code);
  if (i >= 0) toggle(EFFECTS[i].id);
  else if (e.code === 'Tab' && playing) toggleAll();
  else if (e.code === 'KeyC' && playing) cycleView();
  else if (e.code === 'KeyV' && playing) cabinView();
  else if (e.code === 'KeyR' && state === 'drive') recover();
  else if (e.code === 'KeyE') panel();
  else if (e.code === 'KeyT') { toggleNight(); if (playing) say(night ? 'Gecə' : 'Axşam', 900, true); }
  else if (playing && (e.code === 'KeyJ' || e.code === 'KeyK')) toggleWindow(e.code === 'KeyJ' ? 0 : 1);
  else if (playing && e.code === 'KeyB') { win.arm = !win.arm; if (win.arm && !win.want[0]) toggleWindow(0); }
  else if (playing && LAMPS[e.code]) lamp(LAMPS[e.code]);
  else if (state === 'drive' && (e.code === 'ShiftLeft' || e.code === 'ShiftRight')) shift(1);
  else if (state === 'drive' && e.code === 'KeyF') shift(-1);
  else if (state === 'drive' && e.code === 'KeyG') { G.car.manual = !G.car.manual; say(G.car.manual ? 'Əl ilə ötürücü' : 'Avtomat ötürücü', 1300, true); }
  else if (e.code === 'KeyH' && state === 'drive') document.body.classList.toggle('clean');
  else if (e.code === 'KeyN') toggleSound();
  else if (e.code === 'Escape' || e.code === 'KeyP') { if ($('panel').classList.contains('open')) panel(false); else if (playing) pause(); else if (state === 'paused') resume(); }
});
addEventListener('keyup', (e) => { keys.delete(KEYMAP[e.code]); if (e.code === 'KeyQ') lights.pull(false); });
addEventListener('blur', () => { keys.clear(); touch.clear(); lights.pull(false); });
document.addEventListener('visibilitychange', () => { if (document.hidden && state === 'drive' && !G.nav.busy) pause(); });
for (const b of document.querySelectorAll('#touch button')) {
  const set = (v) => (e) => { e.preventDefault(); b.classList.toggle('down', v); touch[v ? 'add' : 'delete'](b.dataset.key); };
  b.addEventListener('pointerdown', set(true));
  for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, set(false));
}

// ---------- effects UI

const ticks = EFFECTS.map(() => $('ticks').appendChild(document.createElement('i')));
const rows = EFFECTS.map((e, i) => {
  const li = document.createElement('li'), b = document.createElement('button'), k = document.createElement('kbd'), s = document.createElement('span'), small = document.createElement('small');
  b.type = 'button'; k.textContent = '1234567890-='[i]; small.textContent = e.line; s.append(e.term, small); b.append(k, s); li.append(b); $('list').append(li);
  b.addEventListener('click', () => toggle(e.id));
  return b;
});
function toggleMap() {
  if (state !== 'drive' && state !== 'show') return;
  panel(false);
  keys.clear(); touch.clear(); pointers.clear();
  document.querySelectorAll('#touch .down').forEach(b=>b.classList.remove('down'));
  G.nav.toggle();
  G.post.first=true;
}
function toggleSound() {
  sound.toggle();
  $('audio').setAttribute('aria-pressed',!sound.muted);
}
$('audio').setAttribute('aria-pressed',!sound.muted);
$('weather').setAttribute('aria-pressed',storm);
$('force').hidden=!storm;
$('weather').onclick=()=>{
  $('force').hidden=storm;
  storm=!storm;
  localStorage.setItem('snowcar.storm',storm?'1':'0');
  $('weather').setAttribute('aria-pressed',storm);
};
function toggleNight() {
  night = !night; localStorage.setItem('snowcar.night', night ? '1' : '0'); $('night').setAttribute('aria-pressed', night);
}
$('night').setAttribute('aria-pressed', night);
$('night').onclick = toggleNight;
$('audio').onclick=toggleSound;
$('map').onclick=toggleMap;
$('return').onclick=toggleMap;
$('radar').onclick=toggleMap;
$('camera').onclick=cycleView;
$('inside').onclick=cabinView;
$('settings').onclick=()=>panel();
$('close').onclick=()=>panel(false);
function syncFx() {
  EFFECTS.forEach((e, i) => { ticks[i].classList.toggle('on', on[e.id]); rows[i].setAttribute('aria-pressed', on[e.id]); });
  $('count').textContent = `${countOn()}/12`;
  $('all').textContent = countOn() === EFFECTS.length ? 'Hamısını bağla' : 'Hamısını aç';
}
let captionTimer = 0;
function caption(term, line, off) {
  const c = $('caption'); c.children[0].textContent = term; c.children[1].textContent = line;
  c.className = off ? 'on off' : 'on'; clearTimeout(captionTimer); captionTimer = setTimeout(() => { c.className = off ? 'off' : ''; }, 2600);
}
function toggle(id) { const e = EFFECTS.find((x) => x.id === id); setEffect(id, !on[id]); syncFx(); caption(e.term, on[id] ? e.line : 'bağlandı', !on[id]); }
function toggleAll() { const v = countOn() < 12; setAll(v); syncFx(); caption(v ? '12/12' : '0/12', v ? 'hamısı açıqdır' : 'ağ kağız və yaşıl konuslar'); }
function panel(open = !$('panel').classList.contains('open')) {
  $('panel').classList.toggle('open',open);
  document.body.classList.toggle('settings-open',open);
  if(open) {
    touch.clear();
    document.querySelectorAll('#touch .down').forEach(b=>b.classList.remove('down'));
    $('panel').scrollTop=0;
    $('close').focus();
  }
  else document.activeElement?.blur();
}
let sayTimer = 0;
function say(text, ms = 1500, small = false) { const t = $('toast'); t.textContent = text; t.className = small ? 'on small' : 'on'; clearTimeout(sayTimer); sayTimer = setTimeout(() => t.classList.remove('on'), ms); }

// ---------- race

const fmt = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
const readBest = () => { const v = Number(localStorage.getItem('snowcar.best')); return Number.isFinite(v) && v > 20 ? v : 0; };
const race = { time: 0, done: START, last: 0, running: false, countdown: 0, count: 0, best: readBest(), wrong: 0, clean: true, cue: 0, flash: 0 };
const showBest = () => { $('best').textContent = race.best ? `rekord ${fmt(race.best)}` : ''; $('record').textContent = race.best ? `Rekordun: ${fmt(race.best)}` : ''; };

function resetRace() {
  G.car.reset(START); lights.reset();
  Object.assign(race, { time: 0, done: START, last: G.car.q.i, running: false, countdown: 0, wrong: 0, clean: true, cue: 0, flash: 0 });
  G.post.first = true; rig.init = false;
}
let free = false;
function setMode(roam) {
  if(G.nav.open) G.nav.toggle();
  G.nav.t=0;
  G.nav.clear();
  free = roam;
  document.body.dataset.free = String(free);
  $('best').hidden = free;
  $('race').textContent = 'Ralli · 2,7 km';
  $('drive').textContent = 'Sərbəst sür';
  document.body.classList.remove('clean');
  view = free ? 0 : 1;
  resetCamera();
}
function spawn() {
  G.car.place(SPAWN.x, SPAWN.z, SPAWN.heading);
  G.post.first = true;
  rig.init = false;
}
function startDrive(takeover = false, roam = true) {
  setMode(roam);
  sound.start(); panel(false); document.activeElement?.blur();
  if (takeover) { race.running = false; race.done = progressIndex(); race.clean = false; }
  else if (free) { resetRace(); spawn(); }
  else { resetRace(); race.countdown = 3; race.count = 4; }
  if (state === 'show' || resumeTo === 'show' && state === 'paused') { setAll(true); syncFx(); }
  setState('drive'); $('keys').classList.remove('off'); setTimeout(() => $('keys').classList.add('off'), 9000);
}
function startShow() {
  setMode(false);
  sound.start(); panel(false); document.activeElement?.blur(); resetRace(); setAll(false); syncFx();
  setState('show'); $('keys').classList.add('off'); caption('0/12', 'ağ kağız və yaşıl konuslar');
}
let resumeTo = 'drive';
function pause() { if(G.nav.open) toggleMap(); panel(false); resumeTo = state; setState('paused'); $('race').textContent = free ? 'Ralli · 2,7 km' : 'Sərbəst sür'; $('drive').textContent = 'Davam et'; $('lead').textContent = 'Fasilə'; }
function resume() { panel(false); setState(resumeTo); $('drive').textContent = 'Sərbəst sür'; document.activeElement?.blur(); }
function recover() { if (free) { resetCamera(); spawn(); return; } const i = G.car.q.i; G.car.reset(i); race.last = G.car.q.i; G.post.first = true; rig.init = false; }
const progressIndex = () => (G.car.q.i > track.count / 2 && race.done < 0 ? G.car.q.i - track.count : G.car.q.i);

$('drive').addEventListener('click', () => (state === 'paused' ? resume() : startDrive()));
$('race').addEventListener('click', () => startDrive(false, state === 'paused' && !free));
$('show').addEventListener('click', startShow);
$('again').addEventListener('click', () => { $('drive').textContent = 'Sərbəst sür'; startDrive(false, free); });
$('pause').addEventListener('click', pause);
$('bars').addEventListener('click', () => panel());
$('all').addEventListener('click', toggleAll);

function updateRace(dt) {
  if (free) {
    const nearEdge = Math.max(Math.abs(G.car.x), Math.abs(G.car.z)) > 688;
    if (nearEdge && !race.edge) say('Vadinin sərhədi · geri dön', 2300, true);
    race.edge = nearEdge;
    return;
  }
  const { car } = G, n = track.count;
  if (state === 'drive' && race.countdown > 0) {
    race.countdown -= dt;
    const c = Math.ceil(race.countdown);
    if (c !== race.count) { race.count = c; if (c > 0) { say(String(c), 800); sound.beep(440); } else { say('Get!', 900); sound.beep(880, 0.4); } }
    return;
  }
  let d = car.q.i - race.last;
  if (d > n / 2) d -= n; else if (d < -n / 2) d += n;
  race.last = car.q.i;
  if (Math.abs(d) > 60) race.clean = false; // cut through the forest
  const before = race.done; race.done += d;
  if (state === 'show') return updateShow();
  if (before < 0 && race.done >= 0) { race.running = true; race.time = 0; race.clean = true; }
  if (race.running) race.time += dt;
  if (race.done >= n) {
    race.done -= n;
    if (race.running && race.clean) {
      const t = race.time, record = !race.best || t < race.best;
      if (record) { race.best = t; localStorage.setItem('snowcar.best', t.toFixed(2)); showBest(); }
      say(record ? `${fmt(t)} yeni rekord` : `${fmt(t)} (+${(t - race.best).toFixed(1)})`, 3200, true); sound.beep(660, 0.5);
    }
    race.running = true; race.clean = true; race.time = 0;
  }
  const along = car.vx * track.tx[car.q.i] + car.vz * track.tz[car.q.i];
  race.wrong = along < -4 && car.q.dist < 12 ? race.wrong + dt : 0;
  if (race.wrong > 1.2) { say('Əks istiqamət', 700, true); }
  if (car.q.dist > 55) { say('R: yola qayıt', 700, true); }
}

function updateShow() {
  const f = race.done / track.count;
  while (race.cue < 12 && f >= CUES[race.cue]) { const e = EFFECTS[race.cue++]; setEffect(e.id, true); syncFx(); caption(e.term, e.line); sound.beep(300 + race.cue * 45, 0.12); }
  if (race.flash === 0 && f > 0.925) { race.flash = 1; setAll(false); syncFx(); caption('0/12', 'eyni yol'); }
  if (race.flash === 1 && f > 0.945) { race.flash = 2; setAll(true); syncFx(); caption('12/12', 'eyni yol'); }
  if (f > 1.02) setState('menu');
}

// ---------- car and camera

const V = () => new THREE.Vector3();
const VIEWS = ['wide', 'chase', 'near', 'hood', 'cockpit'];
let view = 0;
const rig = { init: false, pos: V(), look: V(), dir: 0, shake: 0, fov: 60, forward: V(), carMat: new THREE.Matrix4() };
const e1 = new THREE.Euler(0, 0, 0, 'YZX'), tmp = V(), tmp2 = V();

const orbit = { yaw: 0, pitch: 0, zoom: 1 }, seat = { x: 0, z: 0, look: 0, turn: 0 };
const pointers = new Map();
function resetCamera() {
  pointers.clear();
  Object.assign(orbit, { yaw: 0, pitch: 0, zoom: 1 });
  rig.init = false;
  if (G) G.post.first = true;
}
let exteriorView = 0;
const inCar = () => VIEWS[view] === 'cockpit';
function cabinView() {
  if (!inCar()) exteriorView = view;
  view = inCar() ? exteriorView : VIEWS.indexOf('cockpit');
  resetCamera();
}
function cycleView() {
  if (!inCar()) exteriorView = view;
  view = (view + 1) % VIEWS.length;
  resetCamera();
}
const canvas = $('view');
canvas.onpointerdown = e => {
  if (!G || G.nav.busy || state !== 'drive' && state !== 'show') return;
  canvas.setPointerCapture(e.pointerId);
  pointers.set(e.pointerId, e);
};
canvas.onlostpointercapture = e => pointers.delete(e.pointerId);
canvas.onpointermove = e => {
  const prev = pointers.get(e.pointerId);
  if (!prev) return;
  if (VIEWS[view] === 'hood') view = 0;
  if (inCar() && pointers.size === 1) {
    orbit.yaw = clamp(orbit.yaw - (e.clientX-prev.clientX)*0.0045, -2.6, 2.6);
    orbit.pitch = clamp(orbit.pitch + (e.clientY-prev.clientY)*0.0035, -0.85, 0.5);
    pointers.set(e.pointerId,e);
    return;
  }
  const other = [...pointers.values()].find(p => p !== prev);
  if (other) {
    const span = p => Math.max(1, Math.hypot(p.clientX-other.clientX, p.clientY-other.clientY));
    orbit.zoom = clamp(orbit.zoom * span(prev) / span(e), 0.5, 2.4);
  } else {
    orbit.yaw -= (e.clientX - prev.clientX) * 0.008;
    orbit.pitch = clamp(orbit.pitch + (e.clientY - prev.clientY) * 0.006, -0.35, 1.12);
  }
  pointers.set(e.pointerId, e);
};
canvas.onwheel = e => {
  if (!G || G.nav.busy || state !== 'drive' && state !== 'show') return;
  e.preventDefault();
  if (VIEWS[view] === 'hood') view = 0;
  orbit.zoom = clamp(orbit.zoom * Math.exp(e.deltaY * 0.001), 0.5, 2.4);
};
canvas.ondblclick = resetCamera;

function placeCar(time) {
  const { car, niva } = G, g = niva.group;
  g.position.set(car.x, car.y, car.z);
  g.quaternion.setFromEuler(e1.set(-car.roll, -car.heading, car.pitch));
  const rough = car.airborne ? 0 : clamp(car.speed / 30, 0, 1) * (car.surface === 'deep' ? 2.4 : car.surface === 'ice' ? 0.25 : 1);
  const s = car.q.s;
  niva.body.rotation.set(-car.bodyRoll + noise2(s * 0.55, 3) * 0.008 * rough, 0, car.bodyPitch + noise2(s * 0.6, 9) * 0.007 * rough);
  niva.body.position.y = noise2(s * 0.7, 5) * 0.018 * rough + (state === 'drive' || state === 'show' ? Math.sin(time * 90) * 0.0008 : 0);
  niva.wheels.forEach((w, k) => {
    const plane = car.y + Math.tan(car.pitch) * w.x + Math.tan(car.roll) * w.z;
    w.steer.position.y = WHEEL_R + (car.airborne ? -0.1 : clamp(car.wheels[k].y - plane, -0.12, 0.14));
    if (k < 2) w.steer.rotation.y = -car.steer;
    w.spin.rotation.z = -car.spin;
  });
  g.updateMatrixWorld();
  rig.carMat.copy(g.matrixWorld);
  rig.forward.set(Math.cos(car.heading), 0, Math.sin(car.heading));
}

function moveCamera(dt, time) {
  const { car } = G, v = car.speed, fast = clamp(v / TOP_SPEED, 0, 1);
  if (state === 'menu' || (state === 'paused' && resumeTo === 'menu')) {
    const a = car.heading + 0.62 + (calm ? 0 : Math.sin(time * 0.11) * 0.42), portrait = innerWidth < innerHeight;
    const r = portrait ? 11.5 : 6.4;
    camera.near = 0.15;
    camera.position.set(car.x + Math.cos(a) * r, car.y + 1.25, car.z + Math.sin(a) * r);
    camera.position.y = Math.max(camera.position.y, ground(camera.position.x, camera.position.z, car.q.i).y + 0.5);
    tmp.set(-Math.sin(a), 0, Math.cos(a)); // frame the car on the right of the menu
    camera.lookAt(car.x + tmp.x * (portrait ? 0 : 1.5), car.y + (portrait ? 0.1 : 0.85), car.z + tmp.z * (portrait ? 0 : 1.5));
    camera.fov = 42; camera.updateProjectionMatrix(); rig.init = false; return;
  }
  const mode = VIEWS[view];
  camera.near = inCar() ? 0.035 : 0.15;
  if (inCar()) {
    const body = G.niva.body.matrixWorld, h = seat;
    // the head lags behind the car and glances at the lever during a shift
    const lean = G.niva.cockpit.lean, glance = car.shift > 0 && car.gear > 0 && !orbit.yaw ? 1 : 0;
    h.x += (clamp(-lean * 0.0022, -0.024, 0.024) - h.x) * Math.min(1, dt * 6); h.z += (clamp(-car.yawRate * v * 0.0021, -0.03, 0.03) - h.z) * Math.min(1, dt * 5);
    h.look += (glance - h.look) * Math.min(1, dt * 5); h.turn += (clamp(car.yawRate * 0.16, -0.16, 0.16) - h.turn) * Math.min(1, dt * 5);
    const bump = calm ? 0 : fast * (car.surface === 'deep' ? 0.0045 : car.surface === 'ice' ? 0.0006 : 0.0018) + clamp(car.hit * 0.004, 0, 0.03);
    camera.position.set(EYE.x + h.x, EYE.y + noise2(time * 13, 4) * bump, EYE.z + h.z + noise2(time * 11, 8) * bump).applyMatrix4(body);
    const az = orbit.yaw + h.turn + h.look * 0.05;
    tmp.set(Math.cos(az), Math.tan(orbit.pitch - 0.185 - h.look * 0.045), Math.sin(az)).transformDirection(body);
    camera.up.set(0, 1, 0).transformDirection(body);
    camera.lookAt(tmp.add(camera.position));
    camera.up.set(0, 1, 0);
    camera.fov = clamp((camera.aspect < 1 ? 88 : camera.aspect < 1.5 ? 74 : 67) * orbit.zoom, 26, 96);
    camera.updateProjectionMatrix();
    return;
  }
  // look a little towards where the car is really sliding
  const slide = v > 4 ? Math.atan2(Math.sin(Math.atan2(car.vz, car.vx) - car.heading), Math.cos(Math.atan2(car.vz, car.vx) - car.heading)) : 0;
  const goal = car.heading + (car.forwardSpeed > 2 ? clamp(slide, -0.7, 0.7) * 0.55 : 0);
  if (!rig.init) rig.dir = goal;
  rig.dir += Math.atan2(Math.sin(goal - rig.dir), Math.cos(goal - rig.dir)) * Math.min(1, dt * 5.5);
  const c = Math.cos(rig.dir + orbit.yaw), s = Math.sin(rig.dir + orbit.yaw);
  if (mode === 'hood') {
    tmp.set(0.74, 1.44, 0).applyMatrix4(rig.carMat); tmp2.set(14, 0.8, 0).applyMatrix4(rig.carMat);
    rig.pos.copy(tmp); rig.look.copy(tmp2); rig.init = true;
  } else {
    const wide = mode === 'wide';
    const radius = Math.max(3.7, ((wide ? 8.3 : mode === 'near' ? 4.7 : 6.3) + fast * 0.5) * orbit.zoom);
    const angle = clamp((wide ? 0.34 : 0.18) + orbit.pitch, -0.15, 1.42);
    const far = radius * Math.cos(angle);
    tmp.set(car.x - c * far, car.y + 0.88 + radius * Math.sin(angle), car.z - s * far);
    tmp.y = Math.max(tmp.y, ground(tmp.x, tmp.z, car.q.i).y + 0.45);
    const lead = Math.max(0, 1 - Math.abs(Math.sin(orbit.yaw / 2))*3 - Math.abs(orbit.pitch)*3) * Math.min(1, orbit.zoom);
    tmp2.set(car.x + c * 4 * lead, car.y + 0.88 + Math.sin(car.pitch) * 3 * lead, car.z + s * 4 * lead);
    if (!rig.init) { rig.pos.copy(tmp); rig.look.copy(tmp2); rig.init = true; }
    const ky = 1 - Math.exp(-dt * 9);
    rig.pos.set(tmp.x, Math.max(tmp.y - 0.35, lerp(rig.pos.y, tmp.y, ky)), tmp.z); rig.look.set(tmp2.x, lerp(rig.look.y, tmp2.y, ky), tmp2.z);
  }
  rig.shake = Math.max(rig.shake * Math.exp(-dt * 6), clamp(car.hit * 0.03, 0, 0.35), car.surface === 'deep' ? fast * 0.09 : 0);
  const k = calm ? 0 : rig.shake + fast * fast * 0.014;
  camera.position.copy(rig.pos); camera.position.x += noise2(time * 17, 1) * k; camera.position.y += noise2(time * 19, 2) * k;
  camera.lookAt(rig.look);
  if (!calm) camera.rotateZ(clamp(car.yawRate * v * -0.0011, -0.035, 0.035));
  rig.fov += ((mode === 'wide' ? 70 : mode === 'hood' ? 66 : 54) + fast * (mode === 'wide' ? 10 : 22) - rig.fov) * Math.min(1, dt * 4);
  camera.fov = innerWidth < innerHeight ? Math.min(88, rig.fov * 1.25) : rig.fov;
  camera.updateProjectionMatrix();
}

// ---------- frame

function resize() {
  const dpr = Math.min(devicePixelRatio || 1, 1.5) * scale;
  renderer.setPixelRatio(dpr); renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  const s = renderer.getDrawingBufferSize(new THREE.Vector2());
  G?.post.resize(s.x, s.y);
}
addEventListener('resize', resize);

/** Lower the resolution when frames are slow, raise it again when there is room. */
const pace = { list: [], sum: 0, hold: 0 };
function adapt(raw) {
  if (document.hidden) return;
  pace.sum += raw; pace.list.push(raw);
  if (pace.list.length < 60 && (pace.list.length < 8 || pace.sum < 1.2)) return;
  const avg = pace.list.sort((a, b) => a - b)[pace.list.length >> 1]; pace.sum = 0; pace.list = [];
  // one jump to the size that fits; every resize costs a hitch of its own
  if (avg > 1 / 48 && scale > 0.5) { scale = Math.max(0.5, Math.min(scale - 0.1, scale * Math.sqrt(1 / 58 / avg))); pace.hold = 10; resize(); }
  else if (avg < 1 / 58 && scale < 1 && --pace.hold < 0) { scale = Math.min(1, scale + 0.12); pace.hold = 6; resize(); }
}

const idle = { steer: 0, throttle: 0, brake: 0, handbrake: true, clutch: true };
let handbrake = false, clock = 0, shownSpeed = -1, fade = 1;
function frame(dt, realDt = dt) {
  const { car, niva, nav } = G;
  const moving = !nav.busy && (state === 'drive' || state === 'show');
  if (moving) {
    clock += dt;
    const held = state === 'drive' && race.countdown > 0;
    idle.throttle = keys.has('gas') || touch.has('gas') ? 0.8 : 0;
    const cmd = state === 'show' ? autopilot(car, 0.96) : held ? idle : readInput(dt);
    const n = Math.max(1, Math.ceil(dt * 120));
    let hit = 0;
    for (let i = 0; i < n; i++) { car.step(dt / n, cmd); hit = Math.max(hit, car.hit); }
    car.hit = hit;
    if (lights.update(dt, cmd.steer) ) sound.click(lights.lit ? 2300 : 1750, inCar() ? 0.34 : 0.12, 0.012);
    handbrake = !held && cmd.handbrake;
    updateRace(dt);
    car.loose = G.cover.log.looseUnder(car);
    G.spray.update(dt, car, renderer.domElement.height); G.trails.update(car);
  } else if (state === 'menu') clock += dt;
  updateFx(dt);
  placeCar(clock);
  moveCamera(moving ? dt : 0, clock);
  const flight = nav.fly(realDt,car,calm);
  const inside = inCar() && state !== 'menu' && nav.t<0.11;
  dusk += clamp((night ? 1 : 0) - dusk, -realDt * 0.7, realDt * 0.7);
  const dark = smoothstep(0, 1, dusk) * (1 - flight);
  G.sky.update(niva.group.position, rig.forward, clock, dark);
  const snow = G.weather(dt,clock,storm ? weatherLevel.valueAsNumber/100 : 0,G.sky,car,inside,flight,Math.max(...win.open));
  G.cover.update(moving || state === 'menu' ? dt : 0, snow, car, camera, moving);
  G.settlement.update(clock,snow,renderer.domElement.height);
  sound.update(car,moving,snow,inside,Math.max(...win.open));
  moveWindows(moving ? dt : 0);
  niva.cockpit.update(car, moving ? dt : 0, { snow, time: clock, inside, lights, handbrake, look: orbit.yaw, night: dark, windows: win.open, armOut: win.arm });
  niva.setLamps(lights, car, dt);
  G.forest.update(camera.position,flight);
  G.flakes.update(clock, renderer.domElement.height);
  if (flight>0.1) G.flakes.points.visible=false;
  G.lights.update(clock, camera, lights, car, dt);

  fade += ((state === 'paused' ? 0.45 : 0) - fade) * Math.min(1, dt * 5);
  renderer.info.reset();
  if (nav.t < 0.11) G.mirrors.update(renderer, scene, camera, inside);
  const layer = G.cover.mesh.visible;
  G.cover.mesh.visible = false; G.lake.render(renderer, camera); G.cover.mesh.visible = layer;
  G.post.render(scene, camera, rig.carMat, { time: clock, dt: Math.max(dt, 1e-3), blur: moving && !calm ? 1.15 : 0, fade, lens: inside ? 0 : snow, inside });
  const kmh = Math.round(car.speed * 3.6);
  if (kmh !== shownSpeed) { shownSpeed = kmh; $('speed').textContent = kmh; }
  if (moving) nav.update(car);
  syncGears(car); syncLamps();
  $('revs').style.transform = `scaleX(${clamp(car.rpm / 5400, 0, 1).toFixed(3)})`;
  if (document.body.dataset.inside !== String(inCar())) {
    document.body.dataset.inside=String(inCar());
    $('inside').setAttribute('aria-pressed',inCar());
  }
  const label = storm ? 'ÇOVĞUN' : night ? 'GECƏ' : 'AXŞAM';
  if ($('conditions').textContent !== label) $('conditions').textContent = label;
  const status = free ? (car.surface === 'ice' ? 'Buz' : car.surface === 'road' ? 'Yol' : 'Qar') : fmt(race.running ? race.time : 0);
  if ($('time').textContent !== status) $('time').textContent = status;
  $('progress').firstElementChild.style.transform = `scaleX(${clamp(race.done / track.count, 0, 1)})`;
}

let lastT = 0;
function loop(t) {
  requestAnimationFrame(loop);
  // menus do not need every refresh: leave the graphics card to the rest of the computer
  const rest = state === 'paused' ? 90 : state === 'menu' ? 24 : 0;
  if (t - lastT < rest) return;
  const raw = (t - lastT) / 1000; lastT = t;
  if (raw <= 0) return;
  if (!rest) adapt(raw);
  frame(Math.min(raw, 0.05), Math.min(raw,0.15));
}

load().then(() => {
  syncFx(); showBest(); setState('menu');
  if (import.meta.env.DEV) window.__game = { G, win, lights, lamp, orbit, keys, race, fx, renderer, camera, scene, frame, setAll, setEffect, syncFx, startDrive, startShow, resetRace, rig, setState, get scale() { return scale; }, setView(v) { view = v; }, autopilot, track };
  requestAnimationFrame((t) => { lastT = t; loop(t); });
}).catch((err) => {
  console.error(err);
  $('loading').classList.add('error');
  $('loadtext').textContent = 'Oyun açılmadı. Brauzerdə WebGL 2 (aparat sürətləndirməsi) açıq olmalıdır. Səhifəni yenilə və ya başqa brauzer yoxla.';
});
