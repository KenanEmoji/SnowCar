"""What BP_Niva does every frame: wheels, dials, levers, windows, wipers, lamps and the marks it leaves in the snow."""
from bp import *
b = Bp('BP_Niva')
b.var('Boolean', 'Inside', 'HandOn', 'Braking', 'Flash', 'Hazard', 'WantLeft', 'WantRight', 'MarksReady')
b.var('Boolean', 'SideLamps', 'ManualGears', 'HeadShadow', 'MapOn', 'Rest')
b.var('Float', 'WarmTail', 'WarmStop', 'WarmLeft', 'WarmRight', 'WarmBack', 'Armed', 'ManualTime')
b.var('Float', 'SteerNow', 'WinLeft', 'WinRight', 'Pull', 'LeverRoll', 'LeverPitch', 'WipePhase', 'BlinkTime', 'Storm')
b.var('Integer', 'Beam', 'Signal', 'CamIndex', 'TileX', 'TileY')
b.var('Array of Vector Structure', 'LastMark')
b.var('MaterialInstanceDynamic Object Reference', 'GlowHead', 'GlowTailL', 'GlowTailR', 'GlowAmberL', 'GlowAmberR', *[f'Halo{n}{s}Mid' for n in ('Rear', 'Stop', 'Front', 'Head') for s in 'LR'], 'BrushPress', 'BrushBerm', 'BrushClear')
b.fn('MoveGears', 'PlaceWheel', 'MoveParts', 'MoveDriver', 'MoveLamps', 'PressSnow', 'MarkWheel', 'ApplyCamera', 'MakeGlow')
M = f'{ROOT}/Materials'; MPC = f'"{M}/MPC_SnowCar.MPC_SnowCar"'; RT = f'"{M}/RT_Tracks.RT_Tracks"'
mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
rot = lambda r, p, y: f'(`KismetMathLibrary.MakeRotator` {r} {p} {y})'
b.write(f'''
(fn `PlaceWheel`
  (params (Index :type Integer) (Part :type "StaticMeshComponent Object Reference") (Side :type Float) (X :type Float))
  (bind _w (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) Index))
  (if (`KismetSystemLibrary.IsValid` _w)
    (`SceneComponent.K2_SetRelativeLocationAndRotation` Part
      (`KismetMathLibrary.MakeVector` X (* 73.0 Side) (+ 38.5 (`ChaosVehicleWheel.GetSuspensionOffset` _w)))
      {rot('0.0', '(* Side (`ChaosVehicleWheel.GetRotationAngle` _w))', '(+ (`ChaosVehicleWheel.GetSteerAngle` _w) (- 90.0 (* 90.0 Side)))')} false false)))
''')
clampf = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'
b.write(f'''
(fn `MoveParts`
  (params (Dt :type Float))
  (`self.PlaceWheel` 0 (`self.WheelFL`) -1.0 110.0)
  (`self.PlaceWheel` 1 (`self.WheelFR`) 1.0 110.0)
  (`self.PlaceWheel` 2 (`self.WheelRL`) -1.0 -110.0)
  (`self.PlaceWheel` 3 (`self.WheelRR`) 1.0 -110.0)
  (bind _front (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 0))
  (if (`KismetSystemLibrary.IsValid` _front)
    (set `self.SteerNow` (`KismetMathLibrary.FInterpTo` (`self.SteerNow`) {clampf('(* (`ChaosVehicleWheel.GetSteerAngle` _front) 0.0541)', '-1.5', '1.5')} Dt 12.0)))
  (`SceneComponent.K2_SetRelativeRotation` (`self.SteeringWheel`) {rot('(* (`self.SteerNow`) 57.2958)', '0.0', '0.0')} false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Needle0`) {rot('(+ -130.6 (* 0.03266 ' + clampf(f'(`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv})', '0.0', '8000.0') + '))', '0.0', '0.0')} false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Needle1`) {rot('(+ -130.6 (* 1.4517 ' + clampf(f'(* 0.036 (`KismetMathLibrary.Abs` (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})))', '0.0', '180.0') + '))', '0.0', '0.0')} false false)
  (bind _gear (+ 1 (`KismetMathLibrary.Clamp` (`ChaosVehicleMovementComponent.GetCurrentGear` {mv}) -1 5)))
  (set `self.LeverRoll` (`KismetMathLibrary.FInterpTo` (`self.LeverRoll`) (select `int` _gear :`0` 11.5 :`1` 0.0 :`2` -11.5 :`3` -11.5 :`4` 0.0 :`5` 0.0 :`6` 11.5) Dt 11.0))
  (set `self.LeverPitch` (`KismetMathLibrary.FInterpTo` (`self.LeverPitch`) (select `int` _gear :`0` 17.2 :`1` 7.4 :`2` -2.3 :`3` 17.2 :`4` -2.3 :`5` 17.2 :`6` -2.3) Dt 11.0))
  (`SceneComponent.K2_SetRelativeRotation` (`self.Lever`) {rot('(`self.LeverRoll`)', '(`self.LeverPitch`)', '0.0')} false false)
  (set `self.Pull` (`KismetMathLibrary.FInterpTo` (`self.Pull`) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (`self.HandOn`)) Dt 14.0))
  (`SceneComponent.K2_SetRelativeRotation` (`self.HandbrakeLever`) {rot('0.0', '(+ 5.7 (* 24.0 (`self.Pull`)))', '0.0')} false false)
  (set `self.WinLeft` (`KismetMathLibrary.FInterpTo_Constant` (`self.WinLeft`) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (`self.WantLeft`)) Dt 0.55))
  (set `self.WinRight` (`KismetMathLibrary.FInterpTo_Constant` (`self.WinRight`) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (`self.WantRight`)) Dt 0.55))
  (`SceneComponent.K2_SetRelativeLocation` (`self.DoorGlassL`) (`KismetMathLibrary.MakeVector` 0.0 (* -9.0 (`self.WinLeft`)) (* -40.0 (`self.WinLeft`))) false false)
  (`SceneComponent.K2_SetRelativeLocation` (`self.DoorGlassR`) (`KismetMathLibrary.MakeVector` 0.0 (* 9.0 (`self.WinRight`)) (* -40.0 (`self.WinRight`))) false false)
  (`SceneComponent.SetVisibility` (`self.DoorGlassL`) (< (`self.WinLeft`) 0.97) false)
  (`SceneComponent.SetVisibility` (`self.DoorGlassR`) (< (`self.WinRight`) 0.97) false)
  (set `self.Storm` (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm"))
  (set `self.WipePhase` (`KismetMathLibrary.SelectFloat` (`KismetMathLibrary.Fraction` (+ (`self.WipePhase`) (* Dt 0.84))) 0.0 (> (`self.Storm`) 0.08)))
  (bind _wipe (- -5.7 (* 49.3 (- 1.0 (`KismetMathLibrary.Cos` (* 6.28318 (`self.WipePhase`)))))))
  (`SceneComponent.K2_SetRelativeRotation` (`self.Wiper0`) {rot('_wipe', '47.6', '0.0')} false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Wiper1`) {rot('_wipe', '47.6', '0.0')} false false)
  ; the arms stay while the camera flies out through the windscreen
  (`SceneComponent.SetVisibility` (`self.Driver`) (or (`self.Inside`) (and (`self.MapOn`) (== (`self.CamIndex`) 2))) false)
  (if (`self.Inside`) (`self.MoveDriver`)))
''')
# the arms: neighbouring steering poses are blended
A, N = [-1.5, -1.1, -0.7, -0.35, 0.35, 0.7, 1.1, 1.5], [0, 1, 2, 3, 5, 6, 7, 8]; L, G = [9, .4, .4, .35, .35, .35, .4, .4], [.4, .4, .35, .35, .35, .4, .4, 9]
rows = ''.join(f'\n  (`SkeletalMeshComponent.SetMorphTarget` (`self.Driver`) "Steer{n}" (`KismetMathLibrary.FClamp` (- 1.0 (`KismetMathLibrary.FMax` (/ (- {a} _s) {l}) (/ (- _s {a}) {g}))) 0.0 1.0) false)' for a, n, l, g in zip(A, N, L, G))
b.write(f'(fn `MoveDriver`\n  (bind _s (`self.SteerNow`)){rows})')
glow = lambda n, slot: f'(set `self.{n}` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.Body`) (`MeshComponent.GetMaterialIndex` (`self.Body`) "{slot}") null "None"))'
HALO = dict(Rear=((1, 0.27, 0.02), 34, -1), Stop=((1, 0.03, 0.012), 42, -1), Front=((1, 0.27, 0.02), 32, 1), Head=((1, 0.80, 0.52), 62, 1))
HALOS = ''.join(f'  (set `self.Halo{n}{s}Mid` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.Halo{n}{s}`) 0 null "None")) (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Halo{n}{s}Mid`) "Color" (struct :`R` {c[0]} :`G` {c[1]} :`B` {c[2]} :`A` 1)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Halo{n}{s}Mid`) "Size" {float(size)}) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Halo{n}{s}Mid`) "Side" {float(side)})\n' for n, (c, size, side) in HALO.items() for s in 'LR')
b.write(f'''
(fn `MakeGlow`
  {glow('GlowHead', 'car_bulb')} {glow('GlowTailL', 'ext_0')} {glow('GlowTailR', 'ext_1')} {glow('GlowAmberL', 'car_amber')} {glow('GlowAmberR', 'ext_4')}
{HALOS}
  (`MaterialInstanceDynamic.SetVectorParameterValue` (links (`self.GlowAmberL`) (`self.GlowAmberR`)) "Emissive" (struct :`R` 1 :`G` 0.24 :`B` 0.01 :`A` 1))
  (set `self.BrushPress` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushPress.M_BrushPress"))
  (set `self.BrushBerm` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushBerm.M_BrushBerm"))
  (set `self.BrushClear` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushClear.M_BrushClear"))
  (`KismetRenderingLibrary.ClearRenderTarget2D` {RT} (struct :`R` 0 :`G` 0 :`B` 0 :`A` 0)))
''')
sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; par = '`MaterialInstanceDynamic.SetScalarParameterValue`'
# filaments light up faster than they cool down
warm = lambda name, on: f'(set `self.{name}` (`KismetMathLibrary.FInterpTo` (`self.{name}`) {on} Dt {sf("24.0", "11.0", f"(> {on} (`self.{name}`))")}))'
# every lamp is lit once while the picture is still black, so its first use does not stop the game (see weather_logic.py)
WARM = '(< (`GameplayStatics.GetTimeSeconds`) 0.6)'
glowing = lambda halo, v: f'(`SceneComponent.SetVisibility` (`self.{halo}`) (or {WARM} (> {v} 0.01)) false) ({par} (`self.{halo}Mid`) "Glow" (`KismetMathLibrary.FMax` {v} {sf("0.02", "0.0", WARM)}))'
RED, WHITE, AMBER = (0.026, 0.010), (0.888, 0.716), (0.20, 0.006)
def rear(s, blink):
    """One light per side carries every rear lamp. All lamp colours have full red, so the sum of the parts is the red channel."""
    P = [('(* 2.6 (`self.WarmStop`))', RED), ('(* 0.30 (`self.WarmTail`))', RED), ('(* 3.4 (`self.WarmBack`))', WHITE), (f'(* 2.6 {blink})', AMBER)]; add = lambda i: '(+ ' + ' '.join(v if i < 0 else f'(* {c[i]} {v})' for v, c in P) + ')'
    return f'''(bind _sum{s} {add(-1)})
  (`SceneComponent.SetVisibility` (`self.Rear{s}`) (or {WARM} (> _sum{s} 0.02)) false)
  (`LightComponent.SetLightColor` (`self.Rear{s}`) (`KismetMathLibrary.MakeColor` 1.0 (/ {add(0)} (`KismetMathLibrary.FMax` _sum{s} 0.02)) (/ {add(1)} (`KismetMathLibrary.FMax` _sum{s} 0.02)) 1.0) true)
  (`LightComponent.SetIntensity` (`self.Rear{s}`) (* {REAR} _sum{s} (- 1.0 (* 0.4 (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night")))))'''
REAR, SIDE = 150.0, 220.0
lens = lambda s, blink: f'(`MaterialInstanceDynamic.SetVectorParameterValue` (`self.GlowTail{s}`) "Lamp" (`KismetMathLibrary.MakeColor` (`self.WarmTail`) (`self.WarmStop`) {blink} 1.0)) ({par} (`self.GlowTail{s}`) "Back" (`self.WarmBack`))'
gear, brake, gas = (f'(`ChaosVehicleMovementComponent.{n}` {mv})' for n in ('GetCurrentGear', 'GetBrakeInput', 'GetThrottleInput'))
b.write(f'''
(fn `MoveLamps`
  (params (Dt :type Float))
  ; rolling backwards the gas pedal brakes, and S from a standstill means reverse, not brakes
  (bind _back (< (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv}) -40.0))
  (set `self.Braking` (or (`self.HandOn`) (and (`self.Rest`) (> (`KismetMathLibrary.Abs` (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})) 60.0)) (> {sf(gas, sf(brake, '0.0', f'(>= {gear} 0)'), '_back')} 0.05)))
  ; the indicator switches itself off when the wheel comes back after a turn
  (bind _turn (* (`ChaosVehicleMovementComponent.GetSteeringInput` {mv}) (`KismetMathLibrary.Conv_IntToDouble` (`self.Signal`))))
  (if (> _turn 0.45) (set `self.Armed` (+ (`self.Armed`) Dt))
    (else (if (and (> (`self.Armed`) 0.3) (< (`KismetMathLibrary.Abs` _turn) 0.12)) (set `self.Signal` 0) (set `self.Armed` 0.0))))
  (bind _any (or (`self.Hazard`) (!= (`self.Signal`) 0)))
  (set `self.BlinkTime` {sf('(+ (`self.BlinkTime`) Dt)', '0.0', '_any')})
  (set `self.Lit` (and _any (< (`KismetMathLibrary.Fraction` (/ (`self.BlinkTime`) 0.7)) 0.5)))
  (bind _high (or (`self.Flash`) (== (`self.Beam`) 2)))
  (bind _power {sf('90000.0', sf('26000.0', '0.0', '(== (`self.Beam`) 1)'), '_high')})
  ; the headlights do not touch the rear lamps. The dim red side lights are a choice in the settings
  {warm('WarmTail', sf('1.0', '0.0', '(and (`self.SideLamps`) (!= (`self.Beam`) 0))'))}
  {warm('WarmStop', sf('1.0', '0.0', '(`self.Braking`)'))}
  {warm('WarmBack', sf('1.0', '0.0', f'(< {gear} 0)'))}
  {warm('WarmLeft', sf('1.0', '0.0', '(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) -1)))'))}
  {warm('WarmRight', sf('1.0', '0.0', '(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) 1)))'))}
  ; a light with no power still costs its shadow map, so it is switched off
  (`SceneComponent.SetVisibility` (links (`self.HeadL`) (`self.HeadR`)) (> _power 0.0) false)
  (`LightComponent.SetIntensity` (links (`self.HeadL`) (`self.HeadR`)) (* 1.4 _power))
  ; headlight shadows move with the car and are drawn anew every frame. Nobody sees them in daylight, and the lowest quality goes without
  (bind _shade (or {WARM} (and (> _power 0.0) (> (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night") 0.3) (> (`GameUserSettings.GetShadowQuality` (`GameUserSettings.GetGameUserSettings`)) 0))))
  (if (!= _shade (`self.HeadShadow`)) (set `self.HeadShadow` _shade) (`LightComponent.SetCastShadows` (`self.HeadL`) _shade))
  (`SceneComponent.K2_SetRelativeRotation` (links (`self.HeadL`) (`self.HeadR`)) {rot('0.0', sf('-1.0', '-4.5', '_high'), '0.0')} false false)
  ({par} (`self.GlowHead`) "Glow" {sf('6.0', sf('2.0', '0.01', '(== (`self.Beam`) 1)'), '_high')})
  {lens('L', '(`self.WarmLeft`)')} {lens('R', '(`self.WarmRight`)')}
  {rear('L', '(`self.WarmLeft`)')}
  {rear('R', '(`self.WarmRight`)')}
  ({par} (`self.GlowAmberL`) "Glow" (+ 0.05 (* 30.0 (`self.WarmLeft`)))) ({par} (`self.GlowAmberR`) "Glow" (+ 0.05 (* 30.0 (`self.WarmRight`))))
  (`SceneComponent.SetVisibility` (`self.SideL`) (or {WARM} (> (`self.WarmLeft`) 0.02)) false) (`LightComponent.SetIntensity` (`self.SideL`) (* {SIDE} (`self.WarmLeft`)))
  (`SceneComponent.SetVisibility` (`self.SideR`) (or {WARM} (> (`self.WarmRight`) 0.02)) false) (`LightComponent.SetIntensity` (`self.SideR`) (* {SIDE} (`self.WarmRight`)))
  {glowing('HaloRearL', '(`self.WarmLeft`)')} {glowing('HaloFrontL', '(`self.WarmLeft`)')}
  {glowing('HaloRearR', '(`self.WarmRight`)')} {glowing('HaloFrontR', '(`self.WarmRight`)')}
  (bind _red (+ (`self.WarmStop`) (* 0.12 (`self.WarmTail`)))) {glowing('HaloStopL', '_red')} {glowing('HaloStopR', '_red')}
  (bind _white {sf('1.6', sf('0.8', '0.0', '(== (`self.Beam`) 1)'), '_high')}) {glowing('HaloHeadL', '_white')} {glowing('HaloHeadR', '_white')}
  (`LightComponent.SetIntensity` (`self.DashGlow`) (* {sf('3.0', '0.0', '(!= (`self.Beam`) 0)')} (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night"))))

(fn `ApplyCamera`
  (set `self.Inside` (== (`self.CamIndex`) 2))
  ; the map has its own camera in the car. Changing the view to another actor would count as a cut and flicker
  (`ActorComponent.SetActive` (`self.MapCamera`) (`self.MapOn`) false)
  (`ActorComponent.SetActive` (`self.BackCamera`) (and (== (`self.CamIndex`) 0) (not (`self.MapOn`))) false)
  (`ActorComponent.SetActive` (`self.FrontCamera`) (and (== (`self.CamIndex`) 1) (not (`self.MapOn`))) false)
  (`ActorComponent.SetActive` (`self.CabinCamera`) (and (`self.Inside`) (not (`self.MapOn`))) false)
  (`KismetMaterialLibrary.SetScalarParameterValue` {MPC} "Inside" {sf('1.0', '0.0', '(`self.Inside`)')}))
''')
# track map: 96 m that repeats, 2048 px. Each wheel draws the strip it rolled over; the far row and column are wiped as the car moves on
PX = 2048 / 96
b.write(f'''
(fn `MarkWheel`
  (params (Index :type Integer) (Part :type "StaticMeshComponent Object Reference") (Canvas :type "Canvas Object Reference"))
  (bind (_nowx _nowy _nowz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.Multiply_VectorFloat` (`SceneComponent.K2_GetComponentLocation` Part) 0.01)))
  (bind (_oldx _oldy _oldz) (`KismetMathLibrary.BreakVector` (`KismetArrayLibrary.Array_Get` (`self.LastMark`) Index)))
  (bind _dx (- _nowx _oldx)) (bind _dy (- _nowy _oldy))
  (bind _len (`KismetMathLibrary.Sqrt` (+ (* _dx _dx) (* _dy _dy))))
  (if (> _len 0.24)
    (if (< _len 4.0)
      (bind _w (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) Index))
      (if (not (`ChaosVehicleWheel.IsInAir` _w))
        (bind _yaw (+ 90.0 (`KismetMathLibrary.DegAtan2` _dy _dx)))
        (bind _cx (* {PX:.4f} (- (* 0.5 (+ _nowx _oldx)) (* 96.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.FFloor` (/ (* 0.5 (+ _nowx _oldx)) 96.0)))))))
        (bind _cy (* {PX:.4f} (- (* 0.5 (+ _nowy _oldy)) (* 96.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.FFloor` (/ (* 0.5 (+ _nowy _oldy)) 96.0)))))))
        (bind _h (* {PX:.4f} (+ _len 0.08)))
        (`Canvas.K2_DrawMaterial` Canvas (`self.BrushBerm`) (`KismetMathLibrary.MakeVector2D` (- _cx {0.29 * PX:.3f}) (- _cy (* 0.5 _h))) (`KismetMathLibrary.MakeVector2D` {0.58 * PX:.3f} _h) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) _yaw (`KismetMathLibrary.MakeVector2D` 0.5 0.5))
        (`Canvas.K2_DrawMaterial` Canvas (`self.BrushPress`) (`KismetMathLibrary.MakeVector2D` (- _cx {0.15 * PX:.3f}) (- _cy (* 0.5 _h))) (`KismetMathLibrary.MakeVector2D` {0.30 * PX:.3f} _h) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) _yaw (`KismetMathLibrary.MakeVector2D` 0.5 0.5))))
    ; pure values are read again at every use, so the old point must stay until both strips are drawn
    (`KismetArrayLibrary.Array_Set` (`self.LastMark`) Index (`KismetMathLibrary.MakeVector` _nowx _nowy _nowz) true)))

(fn `PressSnow`
  (bind (_roll _pitch _yaw) (`KismetMathLibrary.BreakRotator` (`self.K2_GetActorRotation`)))
  (bind (_atx _aty _atz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.Multiply_VectorFloat` (`self.K2_GetActorLocation`) 0.01)))
  (bind (_vx _vy _vz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.Multiply_VectorFloat` (`self.GetVelocity`) 0.01)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Car" (`KismetMathLibrary.MakeColor` _atx _aty _atz (* 0.0174533 _yaw)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Velocity" (`KismetMathLibrary.MakeColor` _vx _vy _vz 1.0))
  (bind (_canvas _size _context) (`KismetRenderingLibrary.BeginDrawCanvasToRenderTarget` {RT}))
  (bind _ix (`KismetMathLibrary.FFloor` (/ _atx 8.0))) (bind _iy (`KismetMathLibrary.FFloor` (/ _aty 8.0)))
  (if (or (!= _ix (`self.TileX`)) (!= _iy (`self.TileY`)))
    (set `self.TileX` _ix) (set `self.TileY` _iy)
    (`Canvas.K2_DrawMaterial` _canvas (`self.BrushClear`) (`KismetMathLibrary.MakeVector2D` (* {8 * PX:.4f} (`KismetMathLibrary.Conv_IntToDouble` (mod (+ _ix 1206) 12))) 0.0) (`KismetMathLibrary.MakeVector2D` {8 * PX:.4f} 2048.0) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5))
    (`Canvas.K2_DrawMaterial` _canvas (`self.BrushClear`) (`KismetMathLibrary.MakeVector2D` 0.0 (* {8 * PX:.4f} (`KismetMathLibrary.Conv_IntToDouble` (mod (+ _iy 1206) 12)))) (`KismetMathLibrary.MakeVector2D` 2048.0 {8 * PX:.4f}) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5)))
  (`self.MarkWheel` 0 (`self.WheelFL`) _canvas) (`self.MarkWheel` 1 (`self.WheelFR`) _canvas) (`self.MarkWheel` 2 (`self.WheelRL`) _canvas) (`self.MarkWheel` 3 (`self.WheelRR`) _canvas)
  (`KismetRenderingLibrary.EndDrawCanvasToRenderTarget` _context))
''')
# automatic by default. Shift and F change up and down by hand for a while; G keeps the box manual until it is pressed again
b.write(f'''
(fn `MoveGears`
  (params (Dt :type Float))
  (if (`self.ManualGears`)
    (if (`ChaosVehicleMovementComponent.GetUseAutoGears` {mv}) (`ChaosVehicleMovementComponent.SetUseAutomaticGears` {mv} false))
    (else (if (not (`ChaosVehicleMovementComponent.GetUseAutoGears` {mv}))
      (set `self.ManualTime` (+ (`self.ManualTime`) Dt))
      (if (> (`self.ManualTime`) 6.0) (`ChaosVehicleMovementComponent.SetUseAutomaticGears` {mv} true))))))
''')
key = lambda k, on, off='': f'(event `Key|{k}` :consume false (:`Pressed` {on}) {f"(:`Released` {off})" if off else ""})\n'
GAIN = {k: v['gain'] for k, v in json.load(open(f'{IMPORT}/snd/sounds.json')).items()}
click = lambda n: f' (`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/{n}.{n}" (* (`self.Level`) {1 / GAIN[n]:.5f}))'
flip = lambda n: f'(set `self.{n}` (not (`self.{n}`)))'
b.write(f'''
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  (`self.MakeGlow`) (`self.MakePuffs`)
  (set `self.LastMark` (`|MakeArray` (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0)))
  (set `self.MarksReady` true)
  (`self.ApplyCamera`))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`parent.ReceiveTick` DeltaSeconds)
  (if (`self.MarksReady`) (`self.FeelGround`) (`self.Handling` DeltaSeconds) (`self.MoveParts` DeltaSeconds) (`self.MoveLamps` DeltaSeconds) (`self.MoveGears` DeltaSeconds) (`self.MoveSound` DeltaSeconds) (if (or (> (`KismetMathLibrary.VSize` (`self.GetVelocity`)) 5.0) (< (`GameplayStatics.GetTimeSeconds`) 2.0)) (`self.PressSnow`)) (`self.Spray` DeltaSeconds)))
(event `BenchLamps`
  ; for measuring the first use of the lamps: only the console command 'ke * BenchLamps' of test builds reaches it
  (`KismetSystemLibrary.Delay` 6.0) (set `self.Hazard` true) (`KismetSystemLibrary.Delay` 3.0) (set `self.HandOn` true) (`KismetSystemLibrary.Delay` 2.0) (set `self.Beam` 2))
''' + key('C', '(set `self.CamIndex` (mod (+ 1 (`self.CamIndex`)) 3)) (`self.ApplyCamera`)') + key('V', '(set `self.CamIndex` (select `bool` (`self.Inside`) :`false` 2 :`true` 0)) (`self.ApplyCamera`)')
 + key('L', '(set `self.Beam` (select `int` (`self.Beam`) :`0` 1 :`1` 2 :`2` 0))' + click('S_Switch')) + key('Q', '(set `self.Flash` true)', '(set `self.Flash` false)') + key('X', flip('Hazard') + click('S_Hazard')) + key('N', flip('Muted'))
 + key('Z', '(set `self.BlinkTime` 0.0) (set `self.Armed` 0.0) (set `self.Signal` (select `int` (+ 1 (`self.Signal`)) :`0` 1 :`1` -1 :`2` 0))' + click('S_Switch')) + key('J', flip('WantLeft') + click('S_WindowKey')) + key('K', flip('WantRight') + click('S_WindowKey'))
 + key('SpaceBar', '(set `self.HandOn` true)', '(set `self.HandOn` false)')
 + key('G', flip('ManualGears') + '(set `self.ManualTime` 99.0)')
 + key('LeftShift', f'(if (>= (`ChaosVehicleMovementComponent.GetTargetGear` {mv}) 5) {click("S_NoShift")}) (set `self.ManualTime` 0.0) (`ChaosVehicleMovementComponent.SetUseAutomaticGears` {mv} false) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} (`KismetMathLibrary.Clamp` (+ 1 (`ChaosVehicleMovementComponent.GetTargetGear` {mv})) 0 5) false)')
 + key('F', f'(set `self.ManualTime` 0.0) (`ChaosVehicleMovementComponent.SetUseAutomaticGears` {mv} false) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} (`KismetMathLibrary.Clamp` (- (`ChaosVehicleMovementComponent.GetTargetGear` {mv}) 1) -1 5) false)'))
b.finish(Beam=1)
rt = EAL.load_asset(f'{M}/RT_Tracks'); rt.set_editor_property('render_target_format', unreal.TextureRenderTargetFormat.RTF_RGBA16F); EAL.save_loaded_asset(rt, False); print('rt', rt.size_x)
