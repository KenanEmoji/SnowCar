// The cabin card of the Lada Niva Bronto: everything the driver has to know about a car, and nothing else.
// Metres in the car's own space: x forwards, y up, z to the right of the car's middle. Angles in degrees.
// Another car: copy this file, measure its cabin, run `node unreal/driver/card.mjs <file name>` and `node unreal/export.mjs D:\SnowCarUE\Import driver_<file name>` (the body in this seat), then `driver.py`. A wheel right of the middle (z above zero) is right-hand drive: the whole driver is mirrored.
import { DRIVER_Z, LEVER, stackX, WHEEL } from '../../src/cabin-shapes.js';
const DEG = 180 / Math.PI;
export default {
  name: 'Niva',
  // middle, radius and thickness of the rim, how far it leans; how far it turns to each side, and how much it turns for one degree of the front wheels
  wheel: { at: [WHEEL.x, WHEEL.y, WHEEL.z], r: WHEEL.r, tube: WHEEL.tube, tilt: WHEEL.tilt * DEG, turn: 3.4 * DEG, ratio: 0.117 * DEG },
  // where spokes or a plate meet the rim: arcs clockwise from the top when the wheel is straight, and how far their back lies behind the middle of the rim. Fingers go behind them
  spokes: { arcs: [[78, 282]], back: 0.0225 },
  // the point between the shoulders (x, y), the eyes, how far they look down, how much they see across
  seat: { shoulders: [-0.5, 1.15], eye: [-0.35, 1.402, DRIVER_Z], look: 13.5, view: 92 },
  // knees (x, y), feet at rest (x, y, sideways from the driver's middle), how far the right leg turns from the throttle to the brake
  pedals: { knees: [0.030, 0.905], right: [0.246, 0.742, 0.098], left: [0.236, 0.735, -0.145], brake: -15.5 },
  // the lever's foot, lean in neutral, length and size of the knob. A gate is [sideways, forwards or back]. An automatic has one forward gate: the hand is only needed when the gate changes. ready: engine speed at which the hand already goes to the lever before the gearbox shifts by itself
  gearbox: {
    gears: 5, ready: 3950, lever: { at: [LEVER.x, LEVER.y, LEVER.z], lean: 0.13 * DEG, length: LEVER.length, knob: 0.0268 },
    gates: { R: [11.5, 17.2], N: [0, 7.4], forward: [[-11.5, -2.3], [-11.5, 17.2], [0, -2.3], [0, 17.2], [11.5, -2.3]] },
  },
  // the belt on the driver's side: the ring on the pillar, where the tongue hangs, the buckle beside the seat, the lower end on the floor. null: no belt
  belt: { ring: [-0.536, 1.452, -0.655], hang: [-0.540, 1.130, -0.704], buckle: [-0.497, 0.868, -0.07], floor: [-0.52, 0.735, -0.615] },
  // foot and lean of the handbrake, the ends of its grip along the lever, where the palm lies, thickness. null: the car has no lever for it
  handbrake: { at: [-0.6, 0.695, 0.03], lean: 0.1 * DEG, grip: [[0.12, 0.010], [0.26, 0.012]], hold: [0.2, 0.012], thick: 0.0157 },
  // what the free hand presses: the place, where the fingers point, where the palm looks. The first one in the list goes first. The car's keys use the same numbers
  buttons: [
    { name: 'hazard lights', at: [stackX(1.066) - 0.004, 1.066, 0.042], fingers: [0.93, -0.22, 0.28], palm: [-0.20, -0.97, 0.05] },
    { name: 'left window', at: [-0.215, 0.768, 0.072], fingers: [0.42, -0.90, 0.10], palm: [-0.90, -0.42, 0] },
    { name: 'right window', at: [-0.215, 0.768, 0.098], fingers: [0.42, -0.90, 0.10], palm: [-0.90, -0.42, 0] },
  ],
};
