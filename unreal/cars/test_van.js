// Not a car of the game: a made-up van that shows whether the driver really adapts. Wheel on the right, large and flat, one and a half turns; automatic; no handbrake lever; one button.
export default {
  name: 'TestVan',
  wheel: { at: [0.13, 1.03, 0.36], r: 0.205, tube: 0.0145, tilt: 36, turn: 270, ratio: 9.3 },
  seat: { shoulders: [-0.46, 1.17], eye: [-0.31, 1.44, 0.36], look: 16, view: 92 },
  pedals: { knees: [0.060, 0.900], right: [0.276, 0.742, 0.098], left: [0.266, 0.735, -0.145], brake: -15.5 },
  gearbox: { gears: 5, ready: 3950, lever: { at: [0.10, 0.80, 0.02], lean: 4, length: 0.16, knob: 0.024 }, gates: { R: [0, 14], N: [0, 6], forward: [[0, -6]] } },
  handbrake: null,
  buttons: [{ name: 'hazard lights', at: [0.225, 1.066, -0.042], fingers: [0.93, -0.22, -0.28], palm: [-0.20, -0.97, -0.05] }],
};
