// The twelve effects. Each has a uniform that eases between 0 and 1 when toggled.
export const EFFECTS = [
  { id: 'noise', layer: 1, term: 'Procedural noise', line: 'ağ kağız qara çevrilir' },
  { id: 'normal', layer: 1, term: 'Normal maps', line: 'təkər izləri qara batır' },
  { id: 'rough', layer: 1, term: 'Roughness map', line: 'buz parlayır, rezin yox' },
  { id: 'ao', layer: 1, term: 'Ambient occlusion', line: 'ağacların dibinə kölgə düşür' },
  { id: 'sky', layer: 2, term: 'HDRI sky', line: 'axşam gəlir' },
  { id: 'shadow', layer: 2, term: 'Soft shadows', line: 'meşə yolun üstünə uzanır' },
  { id: 'reflect', layer: 2, term: 'Planar reflection', line: 'göl güzgüyə dönür' },
  { id: 'sss', layer: 2, term: 'Subsurface scattering', line: 'qar içəridən işıqlanır' },
  { id: 'particles', layer: 3, term: 'Particles', line: 'hər təkərdən qar qalxır' },
  { id: 'beams', layer: 3, term: 'Volumetric light', line: 'faralar şüa verir' },
  { id: 'blur', layer: 3, term: 'Motion blur', line: 'indi sürət hiss olunur' },
  { id: 'grade', layer: 3, term: 'Color grade', line: 'oyun filmə çevrilir' },
];

export const fx = Object.fromEntries(EFFECTS.map((e) => [e.id, { value: 1 }]));
export const on = Object.fromEntries(EFFECTS.map((e) => [e.id, true]));

export function setEffect(id, state) { on[id] = state; }
export function setAll(state) { for (const e of EFFECTS) on[e.id] = state; }
export const countOn = () => EFFECTS.reduce((n, e) => n + (on[e.id] ? 1 : 0), 0);

export function updateFx(dt) {
  for (const e of EFFECTS) {
    const u = fx[e.id], goal = on[e.id] ? 1 : 0;
    const d = goal - u.value;
    u.value = Math.abs(d) < 0.004 ? goal : u.value + d * Math.min(1, dt * 7);
  }
}
