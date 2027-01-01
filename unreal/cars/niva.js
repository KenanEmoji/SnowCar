// The cabin card of the Lada Niva Bronto: everything the driver has to know about a car, and nothing else.
// Metres in the car's own space: x forwards, y up, z to the right of the car's middle. Angles in degrees.
// Another car: copy this file, measure its cabin, run `node unreal/driver/card.mjs <file name>` and `node unreal/export.mjs D:\SnowCarUE\Import driver_<file name>` (the body in this seat), then `driver.py`. A wheel right of the middle (z above zero) is right-hand drive: the whole driver is mirrored.
import { DRIVER_Z, LEVER, STACK_Z, stackX, WHEEL } from '../../src/cabin-shapes.js';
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
  // what a finger can reach. at: the place; fingers: where they point; palm: where it looks; hand: right unless it says left. push: how far the finger goes (metres), or turn: how far two fingers turn a knob (degrees).
  // size: how close to it the eye has to look (metres). The first in the list goes first when several wait. The car's own script gives each number its meaning (cabin_life.py)
  buttons: [
    { name: 'hazard lights', at: [stackX(1.066) - 0.004, 1.066, 0.042], fingers: [0.93, -0.22, 0.28], palm: [-0.20, -0.97, 0.05], push: [0.004, 0, 0], size: 0.024 },
    { name: 'left window', at: [-0.215, 0.768, 0.072], fingers: [0.42, -0.90, 0.10], palm: [-0.90, -0.42, 0], push: [0, -0.003, 0], size: 0.017 },
    { name: 'right window', at: [-0.215, 0.768, 0.098], fingers: [0.42, -0.90, 0.10], palm: [-0.90, -0.42, 0], push: [0, -0.003, 0], size: 0.017 },
    { name: 'headlights', hand: 'left', at: [0.262, 1.045, -0.635], fingers: [0.96, -0.12, 0.10], palm: [-0.14, -0.94, 0.30], turn: 35, size: 0.030 },
    { name: 'indicator', hand: 'left', at: [0.158, 1.108, -0.492], fingers: [0.70, -0.10, 0.70], palm: [-0.05, -1, 0], push: [0, -0.014, 0], size: 0.034 },
    { name: 'wipers', at: [0.158, 1.108, -0.168], fingers: [0.70, -0.10, -0.70], palm: [-0.05, -1, 0], push: [0, -0.014, 0], size: 0.034 },
    { name: 'radio', at: [stackX(0.888) - 0.012, 0.889, STACK_Z - 0.069], fingers: [0.92, -0.36, 0.12], palm: [-0.34, -0.90, -0.25], turn: 40, size: 0.022 },
    { name: 'station', at: [stackX(0.8675) - 0.005, 0.8675, STACK_Z + 0.0165], fingers: [0.88, -0.46, 0.12], palm: [-0.44, -0.89, 0.05], push: [0.003, 0, 0], size: 0.045 },
    { name: 'heater', at: [stackX(0.988) - 0.014, 0.988, STACK_Z], fingers: [0.93, -0.32, 0.16], palm: [-0.30, -0.92, -0.25], turn: 39, size: 0.036 },
    { name: 'air', at: [stackX(0.988) - 0.014, 0.988, STACK_Z + 0.088], fingers: [0.90, -0.30, 0.30], palm: [-0.30, -0.92, -0.20], turn: 60, size: 0.036 },
    { name: 'cabin lamp', at: [-0.055, 1.589, -0.015], fingers: [0.30, 0.94, 0.16], palm: [0.93, -0.30, 0], push: [0, 0.003, 0], size: 0.070 },
    { name: 'telephone', at: [0.157, 1.158, -0.051], fingers: [0.86, -0.05, 0.50], palm: [0.04, -1, 0.04], push: [0.003, 0, 0], size: 0.055 },
  ],
  // other things to look at. area: a window, from its middle half as wide and half as high; do: a button by name, or belt, unbelt, handbrake
  spots: [
    { do: 'left window', area: [-0.07, 1.36, -0.690], half: [0.37, 0.19] }, { do: 'right window', area: [-0.07, 1.36, 0.690], half: [0.37, 0.19] },
    { do: 'belt', at: [-0.540, 1.130, -0.704], size: 0.09 }, { do: 'belt', at: [-0.536, 1.330, -0.672], size: 0.08 }, { do: 'unbelt', at: [-0.497, 0.868, -0.07], size: 0.07 }, { do: 'unbelt', at: [-0.400, 1.075, -0.225], size: 0.13 }, { do: 'handbrake', at: [-0.405, 0.727, 0.03], size: 0.065 },
  ],
};
