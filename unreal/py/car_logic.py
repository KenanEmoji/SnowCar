"""What BP_Niva does every frame: wheels, dials, levers, windows, wipers, lamps and the marks it leaves in the snow."""
from bp import *
DRIVER = f'{ROOT}/Blueprints/BP_Driver'; b = Bp('BP_Niva')
b.var('Boolean', 'Inside', 'HandOn', 'Braking', 'Flash', 'Hazard', 'WantLeft', 'WantRight', 'MarksReady')
b.var('Boolean', 'SideLamps', 'ManualGears', 'HeadShadow', 'MapOn', 'Rest', 'Warmed')
b.var('Float', 'WarmTail', 'WarmStop', 'WarmLeft', 'WarmRight', 'WarmBack', 'Armed', 'ManualTime')
b.var('Integer', 'WipeMode'); b.var('Boolean', 'HandKey', 'HandLatch', 'KeysJK'); b.var('Boolean', 'AutoLamps', 'AutoDark'); b.var('Float', 'LampScale', 'CarSnow', 'GoalL', 'GoalR', 'WipeDry', 'WinLeft', 'WinRight', 'Pull', 'WipePhase', 'BlinkTime', 'Storm')
b.var('Integer', 'Beam', 'Signal', 'CamIndex', 'TileX', 'TileY')
b.var('Array of Vector Structure', 'LastMark')
b.var('MaterialInstanceDynamic Object Reference', 'GlowHead', 'GlowTailL', 'GlowTailR', 'GlowAmberL', 'GlowAmberR', *[f'Halo{n}{s}Mid' for n in ('Rear', 'Stop', 'Front', 'Head') for s in 'LR'], 'BrushBerm', 'BrushSave', 'BrushRecall')
b.var('Array of MaterialInstanceDynamic Object Reference', 'Presses'); b.var('Array of Integer', 'PackKey', 'PackCount', 'WheelCell'); b.var('Array of Float', 'PackFall', 'WheelPack'); b.var('Float', 'Fallen'); b.var('Integer', 'NewX', 'NewY')
b.fn('MoveGears', 'PlaceWheel', 'MoveParts', 'MoveLamps', 'PressSnow', 'MarkWheel', 'Remember', 'CountPass', 'ApplyCamera', 'MakeGlow')
M = f'{ROOT}/Materials'; MPC = f'"{M}/MPC_SnowCar.MPC_SnowCar"'; RT = f'"{M}/RT_Tracks.RT_Tracks"'; MEMORY = f'"{M}/RT_Memory.RT_Memory"'; SLOTS = 200003 # places that remember how often a wheel passed
mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
rot = lambda r, p, y: f'(`KismetMathLibrary.MakeRotator` {r} {p} {y})'
sf0 = '(`KismetMathLibrary.SelectFloat` (`self.RollF`) (`self.RollR`) (< Index 2))'
b.write(f'''
(fn `PlaceWheel`
  (params (Index :type Integer) (Part :type "StaticMeshComponent Object Reference") (Side :type Float) (X :type Float))
  (bind _w (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) Index))
  (if (`KismetSystemLibrary.IsValid` _w)
    (`SceneComponent.K2_SetRelativeLocationAndRotation` Part
      (`KismetMathLibrary.MakeVector` X (* 73.0 Side) (+ 38.5 (`ChaosVehicleWheel.GetSuspensionOffset` _w)))
      {rot('0.0', '(* Side (+ (`self.SpinTurn`) ' + sf0 + '))', '(+ (/ (`ChaosVehicleWheel.GetSteerAngle` _w) (- 1.0 (* 0.92 (`self.LockF`)))) (- 90.0 (* 90.0 Side)))')} false false)))
''')
clampf = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'
b.write(f'''
(fn `MoveParts`
  (params (Dt :type Float))
  (`self.PlaceWheel` 0 (`self.WheelFL`) -1.0 110.0)
  (`self.PlaceWheel` 1 (`self.WheelFR`) 1.0 110.0)
  (`self.PlaceWheel` 2 (`self.WheelRL`) -1.0 -110.0)
  (`self.PlaceWheel` 3 (`self.WheelRR`) 1.0 -110.0)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Needle0`) {rot('(+ -130.6 (* 0.03266 ' + clampf(f'(`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv})', '0.0', '8000.0') + '))', '0.0', '0.0')} false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Needle1`) {rot('(+ -130.6 (* 1.4517 ' + clampf(f'(* 0.036 (`KismetMathLibrary.Abs` (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})))', '0.0', '180.0') + '))', '0.0', '0.0')} false false)
  (set `self.Pull` (`KismetMathLibrary.FInterpTo` (`self.Pull`) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (`self.HandOn`)) Dt 14.0))
  (`SceneComponent.K2_SetRelativeRotation` (`self.HandbrakeLever`) {rot('0.0', '(+ 5.7 (* 24.0 (`self.Pull`)))', '0.0')} false false)
  (set `self.WinLeft` (`KismetMathLibrary.FInterpTo_Constant` (`self.WinLeft`) (`self.GoalL`) Dt 0.55))
  (set `self.WinRight` (`KismetMathLibrary.FInterpTo_Constant` (`self.WinRight`) (`self.GoalR`) Dt 0.55))
  (`SceneComponent.K2_SetRelativeLocation` (`self.DoorGlassL`) (`KismetMathLibrary.MakeVector` 0.0 (* -9.0 (`self.WinLeft`)) (* -40.0 (`self.WinLeft`))) false false)
  (`SceneComponent.K2_SetRelativeLocation` (`self.DoorGlassR`) (`KismetMathLibrary.MakeVector` 0.0 (* 9.0 (`self.WinRight`)) (* -40.0 (`self.WinRight`))) false false)
  (`SceneComponent.SetVisibility` (`self.DoorGlassL`) (< (`self.WinLeft`) 0.97) false)
  (`SceneComponent.SetVisibility` (`self.DoorGlassR`) (< (`self.WinRight`) 0.97) false)
  (set `self.Storm` (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm"))
  ; wipers: 0 by themselves when it snows, 1 always, 2 never. A stroke that has begun is finished; without them the glass gets covered again within some seconds
  (bind _wiping (or (== (`self.WipeMode`) 1) (and (== (`self.WipeMode`) 0) (> (`self.Storm`) 0.08)))) (bind _next (+ (`self.WipePhase`) (* Dt 0.84)))
  (set `self.WipePhase` (`KismetMathLibrary.SelectFloat` (`KismetMathLibrary.Fraction` _next) (`KismetMathLibrary.SelectFloat` _next 0.0 (and (> (`self.WipePhase`) 0.0) (< _next 1.0))) _wiping))
  (set `self.WipeDry` (`KismetMathLibrary.SelectFloat` (`KismetMathLibrary.FMin` 1.0 (+ (`self.WipeDry`) (* Dt 0.12))) 0.0 (and (== (`self.WipeMode`) 2) (<= (`self.WipePhase`) 0.0))))
  (bind _wipe (- -5.7 (* 49.3 (- 1.0 (`KismetMathLibrary.Cos` (* 6.28318 (`self.WipePhase`)))))))
  (`SceneComponent.K2_SetRelativeRotation` (`self.Wiper0`) {rot('_wipe', '47.6', '0.0')} false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Wiper1`) {rot('_wipe', '47.6', '0.0')} false false)
  ; the driver, mirrors and loose things: driver.py and cabin_life.py
  (`self.MoveDriver` Dt))
''')
glow = lambda n, slot: f'(set `self.{n}` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.Body`) (`MeshComponent.GetMaterialIndex` (`self.Body`) "{slot}") null "None"))'
HALO = dict(Rear=((1, 0.27, 0.02), 34, -1), Stop=((1, 0.03, 0.012), 42, -1), Front=((1, 0.27, 0.02), 32, 1), Head=((1, 0.80, 0.52), 62, 1))
HALOS = ''.join(f'  (set `self.Halo{n}{s}Mid` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.Halo{n}{s}`) 0 null "None")) (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Halo{n}{s}Mid`) "Color" (struct :`R` {c[0]} :`G` {c[1]} :`B` {c[2]} :`A` 1)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Halo{n}{s}Mid`) "Size" {float(size)}) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Halo{n}{s}Mid`) "Side" {float(side)})\n' for n, (c, size, side) in HALO.items() for s in 'LR')
b.write(f'''
(fn `MakeGlow`
  {glow('GlowHead', 'car_bulb')} {glow('GlowTailL', 'ext_0')} {glow('GlowTailR', 'ext_1')} {glow('GlowAmberL', 'car_amber')} {glow('GlowAmberR', 'ext_4')}
{HALOS}
  (`MaterialInstanceDynamic.SetVectorParameterValue` (links (`self.GlowAmberL`) (`self.GlowAmberR`)) "Emissive" (struct :`R` 1 :`G` 0.24 :`B` 0.01 :`A` 1))
  ; every wheel has its own brush: a brush keeps only the last value it was given in a frame
  (for _i (range 4) (`KismetArrayLibrary.Array_Add` (`self.Presses`) (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushPress.M_BrushPress")))
  (set `self.BrushBerm` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushBerm.M_BrushBerm"))
  (set `self.BrushSave` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushSave.M_BrushSave"))
  (set `self.BrushRecall` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{M}/M_BrushRecall.M_BrushRecall"))
  (`KismetArrayLibrary.Array_Resize` (`self.PackKey`) {SLOTS}) (`KismetArrayLibrary.Array_Resize` (`self.PackCount`) {SLOTS}) (`KismetArrayLibrary.Array_Resize` (`self.PackFall`) {SLOTS})
  (`KismetArrayLibrary.Array_Resize` (`self.WheelCell`) 4) (`KismetArrayLibrary.Array_Resize` (`self.WheelPack`) 4)
  ; a big picture of the whole place, a quarter of it on the lowest quality
  (bind _dots (select `bool` (> (`GameUserSettings.GetVisualEffectQuality` (`GameUserSettings.GetGameUserSettings`)) 0) :`true` 8192 :`false` 4096)) (`KismetRenderingLibrary.ResizeRenderTarget2D` {MEMORY} _dots _dots)
  (`KismetRenderingLibrary.ClearRenderTarget2D` {MEMORY} (struct :`R` 0 :`G` 0 :`B` 0 :`A` 0))
  (`KismetRenderingLibrary.ClearRenderTarget2D` {RT} (struct :`R` 0 :`G` 0 :`B` 0 :`A` 0)))
''')
sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; par = '`MaterialInstanceDynamic.SetScalarParameterValue`'
# filaments light up faster than they cool down
warm = lambda name, on: f'(set `self.{name}` (`KismetMathLibrary.FInterpTo` (`self.{name}`) {on} Dt {sf("24.0", "11.0", f"(> {on} (`self.{name}`))")}))'
# every lamp is lit once while the picture is still black, so its first use does not stop the game (see weather_logic.py)
b.var('Float', 'WarmLeft'); WARM = '(> (`self.WarmLeft`) 0.0)'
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
  ; headlamps that follow the light outside. A press on the switch still counts until it changes again
  (bind _dark (or (> (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night") 0.35) (> (`self.Storm`) 0.45)))
  (if (and (`self.AutoLamps`) (!= _dark (`self.AutoDark`))) (set `self.AutoDark` _dark) (set `self.Beam` (select `bool` _dark :`true` 1 :`false` 0)))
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
  (`LightComponent.SetIntensity` (links (`self.HeadL`) (`self.HeadR`)) (* 1.4 (`self.LampScale`) _power (- 1.0 (* 0.6 (`self.CarSnow`)))))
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
        (`self.CountPass` Index _nowx _nowy)
        (bind _yaw (+ 90.0 (`KismetMathLibrary.DegAtan2` _dy _dx)))
        (bind _cx (* {PX:.4f} (- (* 0.5 (+ _nowx _oldx)) (* 96.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.FFloor` (/ (* 0.5 (+ _nowx _oldx)) 96.0)))))))
        (bind _cy (* {PX:.4f} (- (* 0.5 (+ _nowy _oldy)) (* 96.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.FFloor` (/ (* 0.5 (+ _nowy _oldy)) 96.0)))))))
        (bind _h (* {PX:.4f} (+ _len 0.08)))
        (`Canvas.K2_DrawMaterial` Canvas (`self.BrushBerm`) (`KismetMathLibrary.MakeVector2D` (- _cx {0.29 * PX:.3f}) (- _cy (* 0.5 _h))) (`KismetMathLibrary.MakeVector2D` {0.58 * PX:.3f} _h) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) _yaw (`KismetMathLibrary.MakeVector2D` 0.5 0.5))
        (bind _brush (`KismetArrayLibrary.Array_Get` (`self.Presses`) Index)) (`MaterialInstanceDynamic.SetScalarParameterValue` _brush "Often" (`KismetMathLibrary.FMin` 1.0 (* 0.075 (+ 1.0 (`KismetArrayLibrary.Array_Get` (`self.WheelPack`) Index)))))
        (`Canvas.K2_DrawMaterial` Canvas _brush (`KismetMathLibrary.MakeVector2D` (- _cx {0.15 * PX:.3f}) (- _cy (* 0.5 _h))) (`KismetMathLibrary.MakeVector2D` {0.30 * PX:.3f} _h) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) _yaw (`KismetMathLibrary.MakeVector2D` 0.5 0.5))))
    ; pure values are read again at every use, so the old point must stay until both strips are drawn
    (`KismetArrayLibrary.Array_Set` (`self.LastMark`) Index (`KismetMathLibrary.MakeVector` _nowx _nowy _nowz) true)))

(fn `Remember`
  ; the eleven sure tiles of the window around the old place go into the picture of the whole place
  (bind (_mc _ms _mx) (`KismetRenderingLibrary.BeginDrawCanvasToRenderTarget` {MEMORY})) (bind (_mw _mh) (`KismetMathLibrary.BreakVector2D` _ms))
  (bind _left (* 8.0 (`KismetMathLibrary.Conv_IntToDouble` (- (`self.TileX`) 5)))) (bind _top (* 8.0 (`KismetMathLibrary.Conv_IntToDouble` (- (`self.TileY`) 5))))
  (`Canvas.K2_DrawMaterial` _mc (`self.BrushSave`) (`KismetMathLibrary.MakeVector2D` (* _mw (+ 0.5 (/ _left 1500.0))) (* _mh (+ 0.5 (/ _top 1500.0)))) (`KismetMathLibrary.MakeVector2D` (* _mw {88 / 1500:.7f}) (* _mh {88 / 1500:.7f})) (`KismetMathLibrary.MakeVector2D` (/ _left 96.0) (/ _top 96.0)) (`KismetMathLibrary.MakeVector2D` {88 / 96:.7f} {88 / 96:.7f}) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5))
  (`KismetRenderingLibrary.EndDrawCanvasToRenderTarget` _mx))

(fn `CountPass`
  (params (Index :type Integer) (X :type Float) (Y :type Float))
  ; how often a wheel was here before. The ground is cut into squares of 60 cm; a square is forgotten when 4 cm of new snow lie on it
  (bind _key (+ (* 2600 (`KismetMathLibrary.FFloor` (+ 1300.0 (/ X 0.6)))) (`KismetMathLibrary.FFloor` (+ 1300.0 (/ Y 0.6))))) (bind _slot (mod _key {SLOTS}))
  (if (!= _key (`KismetArrayLibrary.Array_Get` (`self.WheelCell`) Index))
    (`KismetArrayLibrary.Array_Set` (`self.WheelCell`) Index _key true)
    (bind _known (and (== _key (`KismetArrayLibrary.Array_Get` (`self.PackKey`) _slot)) (< (- (`self.Fallen`) (`KismetArrayLibrary.Array_Get` (`self.PackFall`) _slot)) 0.04)))
    (if (not _known) (`KismetArrayLibrary.Array_Set` (`self.PackCount`) _slot 0 true) (`KismetArrayLibrary.Array_Set` (`self.PackKey`) _slot _key true))
    (`KismetArrayLibrary.Array_Set` (`self.WheelPack`) Index (`KismetMathLibrary.Conv_IntToDouble` (`KismetArrayLibrary.Array_Get` (`self.PackCount`) _slot)) true)
    (`KismetArrayLibrary.Array_Set` (`self.PackCount`) _slot (+ 1 (`KismetArrayLibrary.Array_Get` (`self.PackCount`) _slot)) true)
    (`KismetArrayLibrary.Array_Set` (`self.PackFall`) _slot (`self.Fallen`) true)))

(fn `PressSnow`
  (bind (_roll _pitch _yaw) (`KismetMathLibrary.BreakRotator` (`self.K2_GetActorRotation`)))
  (bind (_atx _aty _atz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.Multiply_VectorFloat` (`self.K2_GetActorLocation`) 0.01)))
  (bind (_vx _vy _vz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.Multiply_VectorFloat` (`self.GetVelocity`) 0.01)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Car" (`KismetMathLibrary.MakeColor` _atx _aty _atz (* 0.0174533 _yaw)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Velocity" (`KismetMathLibrary.MakeColor` _vx _vy _vz 1.0))
  (set `self.NewX` (`KismetMathLibrary.FFloor` (/ _atx 8.0))) (set `self.NewY` (`KismetMathLibrary.FFloor` (/ _aty 8.0)))
  (bind _dx (- (`self.NewX`) (`self.TileX`))) (bind _dy (- (`self.NewY`) (`self.TileY`)))
  (if (or (!= _dx 0) (!= _dy 0))
    (`self.Remember`)
    (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.BrushRecall`) "Middle" (`KismetMathLibrary.MakeColor` (+ 4.0 (* 8.0 (`KismetMathLibrary.Conv_IntToDouble` (`self.NewX`))) (* 4.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.Clamp` _dx -1 1)))) (+ 4.0 (* 8.0 (`KismetMathLibrary.Conv_IntToDouble` (`self.NewY`))) (* 4.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.Clamp` _dy -1 1)))) 0.0 0.0)))
  (bind (_canvas _size _context) (`KismetRenderingLibrary.BeginDrawCanvasToRenderTarget` {RT}))
  (if (or (!= _dx 0) (!= _dy 0))
    ; one step: the strip that comes into the window is read from the memory. A jump (the R key): the whole window
    (if (or (> (`KismetMathLibrary.Abs_Int` _dx) 1) (> (`KismetMathLibrary.Abs_Int` _dy) 1))
      (`Canvas.K2_DrawMaterial` _canvas (`self.BrushRecall`) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 2048.0 2048.0) (`KismetMathLibrary.MakeVector2D` 0.0 0.0) (`KismetMathLibrary.MakeVector2D` 1.0 1.0) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5))
      (else
        (if (!= _dx 0) (bind _sx (/ (`KismetMathLibrary.Conv_IntToDouble` (mod (+ (`self.NewX`) 1206) 12)) 12.0)) (`Canvas.K2_DrawMaterial` _canvas (`self.BrushRecall`) (`KismetMathLibrary.MakeVector2D` (* 2048.0 _sx) 0.0) (`KismetMathLibrary.MakeVector2D` {8 * PX:.4f} 2048.0) (`KismetMathLibrary.MakeVector2D` _sx 0.0) (`KismetMathLibrary.MakeVector2D` {1 / 12:.7f} 1.0) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5)))
        (if (!= _dy 0) (bind _sy (/ (`KismetMathLibrary.Conv_IntToDouble` (mod (+ (`self.NewY`) 1206) 12)) 12.0)) (`Canvas.K2_DrawMaterial` _canvas (`self.BrushRecall`) (`KismetMathLibrary.MakeVector2D` 0.0 (* 2048.0 _sy)) (`KismetMathLibrary.MakeVector2D` 2048.0 {8 * PX:.4f}) (`KismetMathLibrary.MakeVector2D` 0.0 _sy) (`KismetMathLibrary.MakeVector2D` 1.0 {1 / 12:.7f}) 0.0 (`KismetMathLibrary.MakeVector2D` 0.5 0.5)))))
    (set `self.TileX` (`self.NewX`)) (set `self.TileY` (`self.NewY`)))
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
import optlist
OLD = ''.join(f'(event `Key|{k}` :consume false (:`Pressed` _))\n' for k in 'C V L Q X N B Z J K SpaceBar LeftMouseButton G LeftShift F'.split()) # the keys of the first versions: they must do nothing now
GAIN = {k: v['gain'] for k, v in json.load(open(f'{IMPORT}/snd/sounds.json')).items()}
click = lambda n: f' (`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/{n}.{n}" (* (`self.Level`) {1 / GAIN[n]:.5f}))'
flip = lambda n: f'(set `self.{n}` (not (`self.{n}`)))'
b.write(f'''
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  (`self.MakeGlow`) (`self.MakePuffs`) (`self.MakeSnow`)
  ; the template keeps its own place for the bonnet camera, which is inside this car: over the bonnet instead
  (`SceneComponent.K2_SetRelativeLocation` (`self.FrontSpringArm`) (70.0 0.0 139.0) false false) (set `SpringArmComponent.CameraRotationLagSpeed` (`self.BackSpringArm`) 5.0) (`self.StartDriver`)
  (set `self.LastMark` (`|MakeArray` (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0)))
  (set `self.MarksReady` true)
  ; the picture starts black. Behind it the cabin is shown once, so that its first sight later does not stop the game
  (set `self.CamIndex` 2) (`self.ApplyCamera`))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`parent.ReceiveTick` DeltaSeconds)
  (if (> (`self.WarmLeft`) 0.0) (set `self.WarmLeft` (- (`self.WarmLeft`) (`KismetMathLibrary.FMin` 0.05 DeltaSeconds))))
  (if (and (not (`self.Warmed`)) (> (`GameplayStatics.GetTimeSeconds`) 0.45)) (set `self.Warmed` true) (set `self.CamIndex` 0) (`self.ApplyCamera`))
  (if (`self.MarksReady`) (`self.FeelGround`) (`self.Handling` DeltaSeconds) (`self.MoveParts` DeltaSeconds) (`self.MoveLamps` DeltaSeconds) (`self.MoveGears` DeltaSeconds) (`self.MoveSound` DeltaSeconds) (if (or (> (`KismetMathLibrary.VSize` (`self.GetVelocity`)) 5.0) (< (`GameplayStatics.GetTimeSeconds`) 2.0)) (`self.PressSnow`)) (`self.Spray` DeltaSeconds) (`self.MoveSnow` DeltaSeconds)))
(event `BenchLamps`
  ; for measuring the first use of the lamps: only the console command 'ke * BenchLamps' of test builds reaches it
  (`KismetSystemLibrary.Delay` 6.0) (set `self.Hazard` true) (`KismetSystemLibrary.Delay` 3.0) (set `self.HandKey` true) (`KismetSystemLibrary.Delay` 2.0) (set `self.Beam` 2))
''' + OLD)
shift = lambda d: f'(set `self.ManualTime` 0.0) (`ChaosVehicleMovementComponent.SetUseAutomaticGears` {mv} false) (`{DRIVER}.AskGear` (`self.Driver`) {d})'
DOES = dict(Hand=('(set `self.HandKey` true)', '(set `self.HandKey` false) (set `self.HandLatch` false)'), Up=(shift(1), ''), Down=(shift(-1), ''), Auto=(flip('ManualGears') + '(set `self.ManualTime` 99.0)', ''), Camera=('(set `self.CamIndex` (mod (+ 1 (`self.CamIndex`)) 3)) (`self.ApplyCamera`)', ''),
  Cabin=('(set `self.CamIndex` (select `bool` (`self.Inside`) :`false` 2 :`true` 0)) (`self.ApplyCamera`)', ''), Press=(f'(`{DRIVER}.Click` (`self.Driver`))', f'(`{DRIVER}.Unclick` (`self.Driver`))'), Lamps=('(`self.AskPress` 3)', ''), Flash=('(set `self.Flash` true)', '(set `self.Flash` false)'),
  Blink=('(set `self.BlinkTime` 0.0) (set `self.Armed` 0.0) (set `self.Signal` (select `int` (+ 1 (`self.Signal`)) :`0` 1 :`1` -1 :`2` 0))' + click('S_Lever').replace('`self.Level`', '`self.LevelS`'), ''), Hazard=('(`self.AskPress` 0)', ''), WinL=('(`self.AskPress` 1)', ''), WinR=('(`self.AskPress` 2)', ''), Belt=(f'(`{DRIVER}.AskBelt` (`self.Driver`))', ''), Mute=(flip('Muted'), ''))
b.fn('Act', 'ToneLamps')
b.write('(fn `Act`\n  (params (Which :type Integer) (On :type Boolean))\n  ; what a key or a gamepad button does to the car, by the numbers of options.json. On: pressed, otherwise let go\n  (switch `int` Which ' + ' '.join(f'(:`{i}` (if On {DOES[a["id"]][0]} (else {DOES[a["id"]][1] or "_"})))' if a['id'] in DOES else f'(:`{i}` _)' for i, a in enumerate(optlist.A)) + ' (:`Default` _)))')
b.write('''(fn `ToneLamps`
  (params (White :type Boolean))
  ; an ordinary bulb or a white LED
  (`LightComponent.SetLightColor` (links (`self.HeadL`) (`self.HeadR`)) (`KismetMathLibrary.SelectColor` (struct :`R` 0.82 :`G` 0.92 :`B` 1.0 :`A` 1.0) (struct :`R` 1.0 :`G` 0.759 :`B` 0.479 :`A` 1.0) White) false)
  (`MaterialInstanceDynamic.SetVectorParameterValue` (links (`self.HaloHeadLMid`) (`self.HaloHeadRMid`)) "Color" (`KismetMathLibrary.SelectColor` (struct :`R` 0.80 :`G` 0.92 :`B` 1.0 :`A` 1.0) (struct :`R` 1.0 :`G` 0.80 :`B` 0.52 :`A` 1.0) White)))''')
b.finish(Beam=1, LampScale=1.0, WarmLeft=0.6)

