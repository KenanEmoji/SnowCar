"""The Niva's own side of the cabin: it seats the driver (BP_Driver) with the Niva's card, tells it what it sees and does what its buttons mean; mirrors, screens, frost and the loose things.
Run after driver.py and before car_logic.py, which calls StartDriver once and MoveDriver every frame."""
from bp import *
BPS = f'{ROOT}/Blueprints'; DRIVER, CARD = f'{BPS}/BP_Driver', f'{BPS}/BP_CabinCard'; C = layout('car'); MPC = f'"{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar"'; mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
# ---- mirrors, frost on the glass, loose things
P = Parts(EAL.load_asset(f'{BPS}/BP_Niva'), 'Mesh'); M_ = lambda n: EAL.load_asset(f'{ROOT}/Meshes/{n}')
for n, mesh in (('MirrorPods', 'SM_Niva_MirrorPods'), ('MirrorStalk', 'SM_Niva_MirrorStalk'), ('Film', 'SM_Niva_Film')): (P.add(n, unreal.StaticMeshComponent, static_mesh=M_(mesh), cast_shadow=n == 'MirrorPods'))
P.all['Film'][1].set_editor_property('translucency_sort_priority', 5)
cams = json.load(open(f'{IMPORT}/mirrors.json')); FLAGS = {n: False for n in ('VolumetricFog', 'LumenGlobalIllumination', 'LumenReflections', 'AmbientOcclusion', 'DistanceFieldAO', 'ScreenSpaceReflections', 'SSRTracing', 'Bloom', 'MotionBlur', 'EyeAdaptation', 'ContactShadows', 'DepthOfField', 'LensFlares', 'Vignette', 'LocalExposure', 'TemporalAA', 'ScreenSpaceAO', 'Decals', 'SkinCaching')}
for i in range(3):
    d = C['nodes'][f'Mirror{i}']; (P.add(f'Mirror{i}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Niva_Mirror{i}'), relative_location=pos(d['p']), relative_rotation=rot(d['q']).rotator(), cast_shadow=False)); q = cams[str(i)]
    o = P.add(f'MirrorCam{i}', unreal.SceneCaptureComponent2D, relative_location=pos(q['p']), relative_rotation=unreal.MathLibrary.make_rot_from_xz(pos(q['f']), pos(q['u'])), fov_angle=q['fov'], texture_target=EAL.load_asset(f'{ROOT}/Materials/RT_Mirror{i}'), capture_source=unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, capture_every_frame=False, capture_on_movement=False, always_persist_rendering_state=True, max_view_distance_override=-1.0)
    o.set_editor_property('override_custom_near_clipping_plane', True); o.set_editor_property('custom_near_clipping_plane', q['near'] * 100)
    L = []
    for n, v in FLAGS.items(): x = unreal.EngineShowFlagsSetting(); x.set_editor_property('show_flag_name', n); x.set_editor_property('enabled', v); L.append(x)
    o.set_editor_property('show_flag_settings', L)
for n in ('Phone', 'Cup', 'Papers'): d = C['nodes'][f'Item{n}']; (P.add(f'Item{n}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Item_{n}'), relative_location=pos(d['p']), relative_rotation=rot(d['q']).rotator(), cast_shadow=n != 'Papers'))
P.save()
# ---- what they do
b = Bp('BP_Niva'); b.var(f'{DRIVER} Object Reference', 'Driver'); b.var(f'{CARD} Object Reference', 'Card')
b.var('Boolean', 'MapOn', 'Inside', 'HandOn', 'WantLeft', 'WantRight', 'Hazard', 'SeatWas'); b.var('Integer', 'MirrorMode', 'CamIndex', 'MirrorTurn', 'Signal', 'Beam'); b.var('Vector Structure', 'SpeedWas', 'Accel')
b.var('Float', 'Km', 'Volume', 'Level', 'SwingX', 'SwingY', 'SwingVX', 'SwingVY', 'SlideX', 'SlideY', 'SlideVX', 'SlideVY', 'WipePhase', 'WinLeft', 'FrostNow', 'CarSnow', 'ChimeAge', 'ChimeWait')
b.fn('StartDriver', 'AskPress', 'Pressed', 'MoveItems', 'MoveFaces', 'MoveMirrors', 'MoveDriver')
D_ = '(`self.Driver`)'; tell = lambda n, v: f'(set `{DRIVER}.{n}` {D_} {v})'
hidden = lambda i: [f'(`self.{n}`)' for n in ('Glass', 'Film', 'MirrorPods', 'MirrorStalk', 'Mirror0', 'Mirror1', 'Mirror2', 'ItemPhone', 'Charm', 'Wiper0', 'Wiper1') + (('DoorGlassL', 'DoorGlassR') if i else ())] + [f'(`{DRIVER}.{n}` {D_})' for n in ('HandL', 'HandR', 'ArmL', 'ArmR', 'DriverBody', 'DriverLeg', 'Belt', 'Tongue', 'Strap', 'Strap2')]
chain = ' '.join(f'(`SceneCaptureComponent.HideComponent` (`self.MirrorCam{i}`) {n})' for i in range(3) for n in hidden(i))
d = C['nodes']['ItemPapers']; sheet = pos(d['p']).to_tuple(); sheetr = rot(d['q']).rotator(); ph = C['nodes']['ItemPhone']; phr = rot(ph['q']).rotator()
b.write(f'''
(fn `StartDriver`
  (set `self.Km` 24680.4)
  (set `self.Driver` (`|SpawnActorFromClass` :`Class` "{DRIVER}.BP_Driver_C" :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (0.0 0.0 0.0) (struct :`Yaw` 0) (1.0 1.0 1.0))))
  (`Actor.K2_AttachToComponent` {D_} (`self.Mesh`) "None" "SnapToTarget" "SnapToTarget" "KeepRelative" false)
  {tell('Card', '(`self.Card`)')} {tell('Car', 'self')} {tell('Motor', mv)} {tell('Frame', '(`self.Mesh`)')} {tell('Rim', '(`self.SteeringWheel`)')} {tell('LeverPart', '(`self.Lever`)')} {tell('BrakePart', '(`self.HandbrakeLever`)')} {tell('Eye', '(`self.CabinCamera`)')} (`{DRIVER}.Sit` {D_})
  ; a mirror does not show itself, the glass it looks through, or the driver who has no head
  {chain})
(fn `Pressed`
  (params (Which :type Integer))
  ; what the buttons of the Niva's card do: 0 hazard lights, 1 left window, 2 right window
  (switch `int` Which (:`0` (set `self.Hazard` (not (`self.Hazard`))) {snd("S_Hazard")}) (:`1` (set `self.WantLeft` (not (`self.WantLeft`))) {snd("S_WindowKey")}) (:`2` (set `self.WantRight` (not (`self.WantRight`))) {snd("S_WindowKey")})))
(fn `AskPress`
  (params (Which :type Integer))
  ; in the cabin the driver's finger presses the button when it is free. Seen from outside it works at once
  (if (`self.Inside`) (`{DRIVER}.AskPress` {D_} Which) (else (`self.Pressed` Which))))
(fn `MoveItems`
  (params (Dt :type Float))
  ; everything loose feels the car: its speed-ups, bends, bumps and slopes. Forces are in the car's own directions, in metres per second squared
  (bind _h (`KismetMathLibrary.FMin` Dt 0.033)) (bind _v (* 0.01 (`self.GetVelocity`)))
  (set `self.Accel` (`KismetMathLibrary.VInterpTo` (`self.Accel`) (`KismetMathLibrary.LessLess_VectorRotator` (+ (* (- _v (`self.SpeedWas`)) (/ 1.0 (`KismetMathLibrary.FMax` 0.002 Dt))) (0.0 0.0 9.81)) (`self.K2_GetActorRotation`)) Dt 14.0)) (set `self.SpeedWas` _v)
  (bind (_ax _ay _az) (`KismetMathLibrary.BreakVector` (`self.Accel`))) (bind _g (`KismetMathLibrary.FMax` 3.0 _az)) (bind _x {clamp("(/ (- 0.0 _ax) _g)", "-1.1", "1.1")}) (bind _y {clamp("(/ (- 0.0 _ay) _g)", "-1.1", "1.1")})
  ; the pennant is a pendulum of eight centimetres
  (set `self.SwingVX` (+ (`self.SwingVX`) (* _h (- (* 118.0 (- _x (`self.SwingX`))) (* 1.7 (`self.SwingVX`)))))) (set `self.SwingVY` (+ (`self.SwingVY`) (* _h (- (* 118.0 (- _y (`self.SwingY`))) (* 1.7 (`self.SwingVY`))))))
  (set `self.SwingX` {clamp("(+ (`self.SwingX`) (* _h (`self.SwingVX`)))", "-1.0", "1.0")}) (set `self.SwingY` {clamp("(+ (`self.SwingY`) (* _h (`self.SwingVY`)))", "-1.0", "1.0")})
  (`SceneComponent.K2_SetRelativeRotation` (`self.Charm`) {rotm("(* 57.3 (`self.SwingY`))", "(* 57.3 (`self.SwingX`))", "(+ 28.6 (* 3.0 (`self.SwingVY`)))")} false false)
  ; papers stay put until the push beats their friction, then they slide and creep back
  (bind _push {sf("(- _x (* 0.22 (`KismetMathLibrary.SignOfFloat` _x)))", "0.0", f"(> {ab('_x')} 0.22)")}) (bind _drift {sf("(- _y (* 0.22 (`KismetMathLibrary.SignOfFloat` _y)))", "0.0", f"(> {ab('_y')} 0.22)")})
  (set `self.SlideVX` (+ (* (`self.SlideVX`) (- 1.0 (* 7.0 _h))) (* _h (- (* 420.0 _push) (* 6.0 (`self.SlideX`)))))) (set `self.SlideVY` (+ (* (`self.SlideVY`) (- 1.0 (* 7.0 _h))) (* _h (- (* 420.0 _drift) (* 3.0 (`self.SlideY`))))))
  (set `self.SlideX` {clamp("(+ (`self.SlideX`) (* _h (`self.SlideVX`)))", "-3.0", "4.5")}) (set `self.SlideY` {clamp("(+ (`self.SlideY`) (* _h (`self.SlideVY`)))", "-7.0", "14.0")})
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.ItemPapers`) {vec(f"(+ {sheet[0]:.3f} (`self.SlideX`))", f"(+ {sheet[1]:.3f} (`self.SlideY`))", f"(+ {sheet[2]:.3f} (* 0.092 (`self.SlideX`)))")} {rotm(f"{sheetr.roll:.3f}", f"{sheetr.pitch:.3f}", f"(+ {sheetr.yaw:.3f} (* 1.6 (`self.SlideY`)))")} false false)
  ; the phone's holder is stiff and only trembles
  (`SceneComponent.K2_SetRelativeRotation` (`self.ItemPhone`) {rotm(f"(+ {phr.roll:.3f} (* 2.2 _y))", f"(+ {phr.pitch:.3f} (* 1.4 (- (`KismetMathLibrary.FMin` 20.0 _az) 9.81) 0.1))", f"{phr.yaw:.3f}")} false false))
(fn `MoveFaces`
  (params (Dt :type Float))
  ; what the display, the radio clock and the telephone need to know
  (set `self.Km` (+ (`self.Km`) (* Dt 0.00001 {ab(f"(`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})")})))
  (bind (_yy _mm _dd _hh _mi _ss _ms) (`KismetMathLibrary.BreakDateTime` (`KismetMathLibrary.Now`))) (bind _storm (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm")) (bind _night (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night"))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Dash" (`KismetMathLibrary.MakeColor` {I("_hh")} {I("_mi")} (- -6.0 (* 8.0 _storm) (* 5.0 _night)) (`self.Km`)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Lamps" (`KismetMathLibrary.MakeColor` {sf("1.0", "0.0", "(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) -1)))")} {sf("1.0", "0.0", "(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) 1)))")} {sf("1.0", "0.0", "(!= (`self.Beam`) 0)")} {sf("1.0", "0.0", "(or (`self.Flash`) (== (`self.Beam`) 2))")}))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Lamps2" (`KismetMathLibrary.MakeColor` {sf("1.0", "0.0", "(`self.HandOn`)")} {sf("1.0", "0.0", "(> " + ab("(`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`))") + " 220.0)")} (+ 1.0 {I(f"(`KismetMathLibrary.Clamp` (`{DRIVER}.LeverGear` (`self.Driver`)) -1 5)")}) (`self.WipePhase`)))
  ; frost grows in a storm and shrinks slowly. Snow lies on the bonnet and the mirrors, less of it at speed
  (set `self.FrostNow` (`KismetMathLibrary.FInterpTo` (`self.FrostNow`) _storm Dt {sf("0.10", "0.03", "(> _storm (`self.FrostNow`))")})) (bind _speed (* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`))))
  (set `self.CarSnow` (`KismetMathLibrary.FInterpTo` (`self.CarSnow`) (* _storm (`KismetMathLibrary.FMax` 0.35 (- 1.0 (* 0.03 _speed)))) Dt 0.06))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Frost" (`KismetMathLibrary.MakeColor` (`self.FrostNow`) (`self.CarSnow`) {sf('0.0', sf('1.0', '0.0', '(or (>= (`self.ChimeAge`) 14.0) (<= (`self.ChimeAge`) 0.0) (> (`self.ChimeWait`) 0.45))'), f'(`{DRIVER}.Belted` {D_})')} 0.0))
  ; driving without the belt: a red lamp, and for fourteen seconds a bell with it
  (if (`{DRIVER}.Belted` {D_}) (set `self.ChimeAge` 0.0) (set `self.ChimeWait` 0.0)
    (elif (and (> _speed 2.5) (< (`self.ChimeAge`) 14.0)) (set `self.ChimeAge` (+ (`self.ChimeAge`) Dt)) (set `self.ChimeWait` (- (`self.ChimeWait`) Dt))
      (if (<= (`self.ChimeWait`) 0.0) (set `self.ChimeWait` 0.95) (if (`self.Inside`) {snd("S_Chime")})))))
(fn `MoveMirrors`
  ; a picture every other frame: the inside mirror and the door mirror take turns, and only what the driver can see is drawn
  (set `self.MirrorTurn` (mod (+ 1 (`self.MirrorTurn`)) 4)) (bind _see (`SceneComponent.GetForwardVector` (`self.CabinCamera`))) (bind _eye (`SceneComponent.K2_GetComponentLocation` (`self.CabinCamera`))) (bind _on (and (`self.Inside`) (not (`self.MapOn`)) (< (`self.MirrorMode`) 2)))
''' + ''.join(f'''  (set `SceneCaptureComponent.bCaptureEveryFrame` (`self.MirrorCam{i}`) (and _on (== (`self.MirrorTurn`) {0 if i == 0 else 2}) (> (`KismetMathLibrary.Dot_VectorVector` _see (`KismetMathLibrary.Normal` (- (`SceneComponent.K2_GetComponentLocation` (`self.Mirror{i}`)) _eye) 0.0001)) 0.60)))\n''' for i in range(3)) + f'''  ; from the seat the snow at the wheels is out of sight: it can be cut into larger pieces
  (if (!= _on (`self.SeatWas`)) (set `self.SeatWas` _on) (`KismetSystemLibrary.ExecuteConsoleCommand` (select `bool` _on :`true` "r.Nanite.DicingRate 4" :`false` "r.Nanite.DicingRate 2") null)))
(fn `MoveDriver`
  (params (Dt :type Float))
  (bind _here (or (`self.Inside`) (and (`self.MapOn`) (== (`self.CamIndex`) 2))))
  (`self.MoveFaces` Dt) (`self.MoveMirrors`)
  {tell('Here', '_here')} {tell('Inside', '(`self.Inside`)')} {tell('MapOn', '(`self.MapOn`)')} {tell('HandOn', '(`self.HandOn`)')} {tell('Level', '(`self.Level`)')} {tell('Snowing', f'(* (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm") (`self.WinLeft`))')} (`{DRIVER}.Move` {D_} Dt)
  (if (>= (`{DRIVER}.Done` {D_}) 0) (`self.Pressed` (`{DRIVER}.Done` {D_})) {tell('Done', '-1')})
  (if _here (`self.MoveItems` Dt)))
''')
b.finish(Card=EAL.load_asset(f'{ROOT}/Cards/DA_Niva'))
