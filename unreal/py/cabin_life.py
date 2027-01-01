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
P.add('ItemCup', unreal.StaticMeshComponent, static_mesh=None, visible=False) # the cup is gone, its old part stays empty
for n in ('Phone', 'Papers'): d = C['nodes'][f'Item{n}']; (P.add(f'Item{n}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Item_{n}'), relative_location=pos(d['p']), relative_rotation=rot(d['q']).rotator(), cast_shadow=n != 'Papers'))
# ---- knobs that turn: they lie over the fixed ones of the dash. The lamp in the roof
sx = lambda y: 0.235 - (y - 1) * 0.09; KNOBS = dict(KnobFan=((sx(0.988) - 0.0088, 0.988, 0.03), 4.27), KnobAir=((sx(0.988) - 0.0088, 0.988, 0.118), 4.27), KnobRadio=((sx(0.888) - 0.0107, 0.889, -0.039), 3.13), KnobLight=((0.2743, 1.045, -0.635), 4.13))
for n, (p, k) in KNOBS.items(): P.add(n, unreal.StaticMeshComponent, static_mesh=M_('SM_Niva_Knob'), relative_location=pos(p), relative_scale3d=unreal.Vector(k, k, k), cast_shadow=False)
P.add('RoofLight', unreal.PointLightComponent, relative_location=pos((-0.04, 1.555, 0)), intensity_units=unreal.LightUnits.CANDELAS, intensity=0.09, attenuation_radius=210.0, source_radius=4.0, light_color=unreal.Color(r=255, g=214, b=160, a=255), cast_shadows=False, visible=False)
P.add('RoofLens', unreal.StaticMeshComponent, static_mesh=EAL.load_asset('/Engine/BasicShapes/Plane'), relative_location=pos((-0.03, 1.5905, 0)), relative_rotation=unreal.Rotator(roll=180, pitch=0, yaw=0), relative_scale3d=unreal.Vector(0.046, 0.094, 1), cast_shadow=False, visible=False).set_material(0, EAL.load_asset(f'{ROOT}/Materials/M_RoofLens'))
P.save()
# ---- what they do
b = Bp('BP_Niva'); b.var(f'{DRIVER} Object Reference', 'Driver'); b.var(f'{CARD} Object Reference', 'Card')
b.var('Boolean', 'MapOn', 'Inside', 'HandOn', 'WantLeft', 'WantRight', 'Hazard', 'SeatWas', 'HandKey', 'HandLatch', 'AirUp', 'RoofOn', 'AskMap', 'BeltBell', 'English'); b.var('Integer', 'WipeMode', 'Station', 'LastStation', 'Heard', 'Fan'); b.var('Integer', 'MirrorMode', 'CamIndex', 'MirrorTurn', 'Signal', 'Beam'); b.var('Vector Structure', 'SpeedWas', 'Accel')
b.var('Float', 'Km', 'Volume', 'Level', 'SwingX', 'SwingY', 'SwingVX', 'SwingVY', 'SlideX', 'SlideY', 'SlideVX', 'SlideVY', 'WipePhase', 'WinLeft', 'FrostNow', 'CarSnow', 'ChimeAge', 'ChimeWait', 'GoalL', 'GoalR', 'LatchTime', 'WipeDry', 'TurnFan', 'TurnAir', 'TurnRadio', 'TurnLight', 'Music')
b.var('String', 'Name'); b.fn('StartDriver', 'AskPress', 'Pressed', 'Released', 'NameOf', 'MoveKnobs', 'MoveItems', 'MoveFaces', 'MoveMirrors', 'MoveDriver', 'MoveHits'); b.var('Float', 'HitWait', 'Struck', 'Shake', 'HitMost', 'Scrape', 'VolT'); b.var('Vector Structure', 'HitSpeed'); b.var('Integer', 'HitPick')
D_ = '(`self.Driver`)'; tell = lambda n, v: f'(set `{DRIVER}.{n}` {D_} {v})'
own = lambda n: snd(n).replace('(`self.Level`)', f"{dict(S_Lever=1.8, S_Knob=1.4).get(n, 1.0)} (`self.LevelS`)") # buttons and signals have their own slider
hitsnd = lambda n, v: f'(`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/{n}.{n}" (* (`self.Level`) (`self.VolT`) {v}) (`KismetMathLibrary.RandomFloatInRange` 0.92 1.07))' # v: how much of the file's full loudness
oneof = lambda n, v: f'(switch `int` (`self.HitPick`) ' + ' '.join(f'(:`{i}` {hitsnd(n + str(i), v)})' for i in range(3)) + ' (:`Default` _))' # crash.mjs makes three of every strength
hidden = lambda i: [f'(`self.{n}`)' for n in ('Glass', 'Film', 'MirrorPods', 'MirrorStalk', 'Mirror0', 'Mirror1', 'Mirror2', 'ItemPhone', 'Charm', 'Wiper0', 'Wiper1') + (('DoorGlassL', 'DoorGlassR') if i else ())] + [f'(`{DRIVER}.{n}` {D_})' for n in ('HandL', 'HandR', 'ArmL', 'ArmR', 'DriverBody', 'DriverLeg', 'Belt', 'Tongue', 'Strap', 'Strap2')]
chain = ' '.join(f'(`SceneCaptureComponent.HideComponent` (`self.MirrorCam{i}`) {n})' for i in range(3) for n in hidden(i))
d = C['nodes']['ItemPapers']; sheet = pos(d['p']).to_tuple(); sheetr = rot(d['q']).rotator(); ph = C['nodes']['ItemPhone']; phr = rot(ph['q']).rotator()
NAMES = '''(switch `int` (+ 4 Do) (:`4` (set `self.Name` (select `bool` (`self.Hazard`) :`true` "Qəza işığını söndür" :`false` "Qəza işığı")))
    (:`5` (set `self.Name` (select `bool` (`self.WantLeft`) :`true` "Sol şüşəni bağla" :`false` "Sol şüşəni aç"))) (:`6` (set `self.Name` (select `bool` (`self.WantRight`) :`true` "Sağ şüşəni bağla" :`false` "Sağ şüşəni aç")))
    (:`7` (set `self.Name` (select `int` (`self.Beam`) :`0` "Faraları yandır" :`1` "Uzaq işıq" :`2` "Faraları söndür"))) (:`8` (set `self.Name` (select `int` (+ 1 (`self.Signal`)) :`0` "Sağa dönmə işığı" :`1` "Sola dönmə işığı" :`2` "Dönmə işığını söndür")))
    (:`9` (set `self.Name` (select `int` (`self.WipeMode`) :`0` "Silənlər: avtomat" :`1` "Silənlər: işləyir" :`2` "Silənlər: sönülü"))) (:`10` (set `self.Name` (select `bool` (> (`self.Station`) 0) :`true` "Radionu söndür" :`false` "Radionu aç")))
    (:`11` (set `self.Name` (select `bool` (> (`self.Station`) 0) :`true` "Başqa kanal" :`false` "Radio sönülüdür"))) (:`12` (set `self.Name` (select `int` (`self.Fan`) :`0` "Qızdırıcı: sönülü" :`1` "Qızdırıcı: 1" :`2` "Qızdırıcı: 2" :`3` "Qızdırıcı: 3" :`4` "Qızdırıcı: 4")))
    (:`13` (set `self.Name` (select `bool` (`self.AirUp`) :`true` "İsti hava: şüşəyə" :`false` "İsti hava: ayağa"))) (:`14` (set `self.Name` (select `bool` (`self.RoofOn`) :`true` "Salon işığını söndür" :`false` "Salon işığı"))) (:`15` (set `self.Name` "Xəritəni aç"))
    (:`3` (set `self.Name` "")) (:`2` (set `self.Name` "Kəməri tax")) (:`1` (set `self.Name` "Kəməri aç")) (:`0` (set `self.Name` (select `bool` (`self.HandLatch`) :`true` "Dayanacaq əyləcini burax" :`false` "Dayanacaq əyləcini çək"))) (:`Default` (set `self.Name` "")))'''
EN = {'Qəza işığını söndür': 'Hazard lights off', 'Qəza işığı': 'Hazard lights', 'Sol şüşəni bağla': 'Close the left window', 'Sol şüşəni aç': 'Open the left window', 'Sağ şüşəni bağla': 'Close the right window', 'Sağ şüşəni aç': 'Open the right window', 'Faraları yandır': 'Headlamps on', 'Uzaq işıq': 'High beam', 'Faraları söndür': 'Headlamps off', 'Sağa dönmə işığı': 'Indicate right', 'Sola dönmə işığı': 'Indicate left', 'Dönmə işığını söndür': 'Indicator off',
  'Silənlər: avtomat': 'Wipers: automatic', 'Silənlər: işləyir': 'Wipers: on', 'Silənlər: sönülü': 'Wipers: off', 'Radionu söndür': 'Radio off', 'Radionu aç': 'Radio on', 'Başqa kanal': 'Next station', 'Radio sönülüdür': 'The radio is off', 'Qızdırıcı: sönülü': 'Heater: off', **{f'Qızdırıcı: {i}': f'Heater: {i}' for i in range(1, 5)}, 'İsti hava: şüşəyə': 'Warm air: to the glass', 'İsti hava: ayağa': 'Warm air: to the feet', 'Salon işığını söndür': 'Cabin lamp off', 'Salon işığı': 'Cabin lamp', 'Xəritəni aç': 'Open the map', 'Kəməri tax': 'Fasten the belt', 'Kəməri aç': 'Unfasten the belt', 'Dayanacaq əyləcini burax': 'Release the handbrake', 'Dayanacaq əyləcini çək': 'Pull the handbrake'}
def english(t):
    for az, en in EN.items(): t = t.replace(f'"{az}"', f'"{en}"')
    left = [c for c in t if ord(c) > 127]
    if left: raise RuntimeError(f'not translated: {"".join(left)[:60]}')
    return t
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
  ; what the buttons of the Niva's card do, in the card's order. 100: the handbrake was clicked and stays as it is now
  (if (== Which 100) (set `self.HandLatch` (not (`self.HandLatch`))) (set `self.LatchTime` 0.0)
  (else (switch `int` Which (:`0` (set `self.Hazard` (not (`self.Hazard`))) {own("S_Hazard")})
    (:`1` (set `self.WantLeft` (not (`self.WantLeft`))) (set `self.GoalL` {sf('1.0', '0.0', '(`self.WantLeft`)')}) {own("S_WindowKey")})
    (:`2` (set `self.WantRight` (not (`self.WantRight`))) (set `self.GoalR` {sf('1.0', '0.0', '(`self.WantRight`)')}) {own("S_WindowKey")})
    (:`3` (set `self.Beam` (select `int` (`self.Beam`) :`0` 1 :`1` 2 :`2` 0)) {own("S_Lever")})
    (:`4` (set `self.BlinkTime` 0.0) (set `self.Armed` 0.0) (set `self.Signal` (select `int` (+ 1 (`self.Signal`)) :`0` 1 :`1` -1 :`2` 0)) {own("S_Lever")})
    (:`5` (set `self.WipeMode` (mod (+ 1 (`self.WipeMode`)) 3)) {own("S_Lever")})
    (:`6` (if (> (`self.Station`) 0) (set `self.LastStation` (`self.Station`)) (set `self.Station` 0) (else (set `self.Station` (`KismetMathLibrary.Max` 1 (`self.LastStation`))))) {own("S_Knob")})
    (:`7` (if (> (`self.Station`) 0) (set `self.Station` (+ 1 (mod (`self.Station`) 3)))) {own("S_RelayOff")})
    (:`8` (set `self.Fan` (mod (+ 1 (`self.Fan`)) 5)) {own("S_Knob")})
    (:`9` (set `self.AirUp` (not (`self.AirUp`))) {own("S_Knob")})
    (:`10` (set `self.RoofOn` (not (`self.RoofOn`))) (`SceneComponent.SetVisibility` (links (`self.RoofLight`) (`self.RoofLens`)) (`self.RoofOn`) false) {own("S_Switch")})
    (:`11` (set `self.AskMap` true) {own("S_RelayOff")})))))
(fn `Released`
  (params (Which :type Integer))
  ; a window button that was held down: the glass stops where it is
  (if (== Which 1) (set `self.GoalL` (`self.WinLeft`))) (if (== Which 2) (set `self.GoalR` (`self.WinRight`))))
(fn `NameOf`
  (params (Do :type Integer))
  (returns (Out :type String))
  ; the words beside the dot
  (if (`self.English`) {english(NAMES)} (else {NAMES}))
  (return (`self.Name`)))
(fn `MoveKnobs`
  (params (Dt :type Float))
  ; every knob turns to its place on the dial
  {' '.join(f'(set `self.Turn{n}` (`KismetMathLibrary.FInterpTo` (`self.Turn{n}`) {v} Dt 13.0)) (`SceneComponent.K2_SetRelativeRotation` (`self.Knob{n}`) {rotm(f"(`self.Turn{n}`)", "0.0", "0.0")} false false)' for n, v in (('Fan', '(* 38.96 (- ' + I('(`self.Fan`)') + ' 2.0))'), ('Air', sf('60.5', '-52.9', '(`self.AirUp`)')), ('Radio', sf('25.0', '-55.0', '(> (`self.Station`) 0)')), ('Light', '(* 35.0 ' + I('(`self.Beam`)') + ')')))}
  ; the fan, and the radio: from outside only what comes through the glass
  (bind _open (`KismetMathLibrary.FMax` (`self.WinLeft`) (`self.WinRight`))) (bind _near {sf('1.0', '(+ 0.10 (* 0.45 _open))', '(`self.Inside`)')})
  (`AudioComponent.SetVolumeMultiplier` (`self.FanSound`) (* 0.16 (`self.Level`) (`self.VolW`) _near {I('(`self.Fan`)')})) (`AudioComponent.SetPitchMultiplier` (`self.FanSound`) (+ 0.70 (* 0.13 {I('(`self.Fan`)')})))
  (set `self.Music` (`KismetMathLibrary.FInterpTo` (`self.Music`) (* _near {sf('0.55', '0.0', '(> (`self.Station`) 0)')}) Dt 9.0)) (`AudioComponent.SetVolumeMultiplier` (`self.RadioSound`) (* (`self.Level`) (`self.VolR`) (`self.Music`))) (`AudioComponent.SetLowPassFilterFrequency` (`self.RadioSound`) {sf('18000.0', '(+ 700.0 (* 5000.0 _open))', '(`self.Inside`)')})
  (if (and (> (`self.Station`) 0) (!= (`self.Station`) (`self.Heard`))) (set `self.Heard` (`self.Station`)) (`AudioComponent.SetSound` (`self.RadioSound`) (select `int` (- (`self.Station`) 1) :`0` "{ROOT}/Sounds/S_Radio0.S_Radio0" :`1` "{ROOT}/Sounds/S_Radio1.S_Radio1" :`2` "{ROOT}/Sounds/S_Radio2.S_Radio2" :!type `SoundBase Object Reference`)) (`AudioComponent.Play` (`self.RadioSound`) (* 7.0 {I('(`self.Station`)')}))))
(fn `AskPress`
  (params (Which :type Integer))
  ; in the cabin the driver's finger presses the button when it is free. Seen from outside it works at once
  (if (`self.Inside`) (`{DRIVER}.AskPress` {D_} Which) (else (`self.Pressed` Which))))
(fn `MoveHits`
  (params (Dt :type Float))
  ; a hit is speed that is gone at once, more than any brake takes. Up and down belongs to the springs (Jolt) and is left out. Struck: metres per second lost within this frame
  (bind _was (`self.HitSpeed`)) (bind _now (* 0.01 (`self.GetVelocity`))) (bind _up (`self.GetActorUpVector`)) (bind _lost (- _now _was)) (bind _flat (- _lost (* _up (`KismetMathLibrary.Dot_VectorVector` _lost _up))))
  (set `self.HitWait` (- (`self.HitWait`) Dt)) (set `self.Struck` (`KismetMathLibrary.VSize` _flat))
  (if (and (> (`self.Struck`) (+ 0.25 (* 32.0 Dt))) (< (`KismetMathLibrary.VSize` _now) (`KismetMathLibrary.VSize` _was)) (> (`GameplayStatics.GetTimeSeconds`) 2.5))
    (set `self.HitMost` (`self.Struck`))
    ; sheet metal gives way: most of what would throw the car back is swallowed
    (bind _dir (`KismetMathLibrary.Normal` _was 0.0001)) (bind _back (`KismetMathLibrary.Dot_VectorVector` _now _dir))
    (if (< _back 0.0) (`PrimitiveComponent.AddImpulse` (`self.Mesh`) (* _dir (* -80.0 _back)) "None" true))
    (set `self.Shake` {clamp('(`KismetMathLibrary.FMax` (`self.Shake`) (* 0.13 (`self.Struck`)))', '0.0', '1.0')})
    ; the head flies on, the things in the cabin too
    (bind _in (`KismetMathLibrary.LessLess_VectorRotator` _flat (`self.K2_GetActorRotation`))) (bind (_ix _iy _iz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.ClampVectorSize` _in 0.0 9.0)))
    (set `{DRIVER}.HeadSpeed` {D_} (+ (`{DRIVER}.HeadSpeed` {D_}) (* -11.0 (`{DRIVER}.HeadHit` {D_}) {sf('0.55', '1.0', f'(`{DRIVER}.Belted` {D_})')} {vec('_ix', '_iy', '(* 0.35 _ix)')})))
    (set `self.SwingVX` (- (`self.SwingVX`) (* 1.4 _ix))) (set `self.SwingVY` (- (`self.SwingVY`) (* 1.4 _iy))) (set `self.SlideVX` (- (`self.SlideVX`) (* 20.0 _ix))) (set `self.SlideVY` (- (`self.SlideVY`) (* 20.0 _iy)))
    (if (< (`self.HitWait`) 0.0) (set `self.HitWait` 0.22) (set `self.HitPick` (`KismetMathLibrary.RandomIntegerInRange` 0 2))
      (if (< (`self.Struck`) 1.6) {oneof('S_Hit0', '(+ 0.16 (* 0.24 (`self.Struck`)))')} (elif (< (`self.Struck`) 5.0) {oneof('S_Hit1', '(+ 0.34 (* 0.1 (`self.Struck`)))')} (else {oneof('S_Hit2', '1.05')})))
      (if (`self.Inside`) {hitsnd('S_Rattle1', '(* 0.35 (`self.Shake`))')})))
  (set `self.HitSpeed` (* 0.01 (`self.GetVelocity`)))
  ; the cameras outside shiver and come to rest
  (if (> (`self.Shake`) 0.002) (bind _t (`GameplayStatics.GetTimeSeconds`)) (bind _a (* 9.0 (`self.Shake`) (`self.Shake`)))
    (`SceneComponent.K2_SetRelativeLocation` (links (`self.BackCamera`) (`self.FrontCamera`)) {vec('0.0', '(* _a (`KismetMathLibrary.Sin` (* 67.0 _t)))', '(* _a (`KismetMathLibrary.Sin` (+ 1.3 (* 83.0 _t))))')} false false)
    (set `self.Shake` (`KismetMathLibrary.FInterpTo_Constant` (`self.Shake`) 0.0 Dt 1.7)) (if (<= (`self.Shake`) 0.002) (`SceneComponent.K2_SetRelativeLocation` (links (`self.BackCamera`) (`self.FrontCamera`)) (0.0 0.0 0.0) false false))))
(event `self.ReceiveHit`
  (params (MyComp) (Other) (OtherComp) (bSelfMoved) (HitLocation) (HitNormal) (NormalImpulse) (Hit))
  (set `self.Scrape` 0.1))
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
  (set `self.SlideX` (+ (`self.SlideX`) (* _h (`self.SlideVX`)))) (set `self.SlideY` (+ (`self.SlideY`) (* _h (`self.SlideVY`))))
  ; the raised edges of the dash stop them: they knock against it and lose their speed
  (if (or (> (`self.SlideX`) 0.5) (< (`self.SlideX`) -2.5)) (set `self.SlideX` {clamp('(`self.SlideX`)', '-2.5', '0.5')}) (set `self.SlideVX` (* -0.15 (`self.SlideVX`))))
  (if (> {ab('(`self.SlideY`)')} 4.0) (set `self.SlideY` {clamp('(`self.SlideY`)', '-4.0', '4.0')}) (set `self.SlideVY` (* -0.15 (`self.SlideVY`))))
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
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Lamps2" (`KismetMathLibrary.MakeColor` {sf("1.0", "0.0", "(`self.HandOn`)")} {sf("1.0", "0.0", "(> " + ab("(`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`))") + " 220.0)")} (+ 1.0 {I(f"(`KismetMathLibrary.Clamp` (`{DRIVER}.LeverGear` (`self.Driver`)) -1 5)")}) {sf('(- 0.0 (`self.WipeDry`))', '(`self.WipePhase`)', '(> (`self.WipeDry`) 0.0)')}))
  ; frost grows in a storm and shrinks slowly. Snow lies on the bonnet and the mirrors, less of it at speed
  ; the heater melts it, best when it blows at the glass
  (bind _warm (* {I('(`self.Fan`)')} {sf('0.25', '0.08', '(`self.AirUp`)')})) (bind _ice (- (* _storm (- 1.0 _warm)) (* 0.7 _warm)))
  (set `self.FrostNow` (`KismetMathLibrary.FInterpTo` (`self.FrostNow`) _ice Dt {sf("0.10", "(+ 0.03 (* 0.12 _warm))", "(> _ice (`self.FrostNow`))")})) (bind _speed (* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`))))
  ; a storm covers the car in half a minute. It stays there while the car stands and flies off from 30 km/h on
  (set `self.CarSnow` {clamp('(+ (`self.CarSnow`) (* Dt (- (* 0.034 _storm) (* (`self.CarSnow`) (+ 0.0015 (* 0.011 (`KismetMathLibrary.FMax` 0.0 (- _speed 8.0))))))))', '0.0', '1.0')})
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Frost" (`KismetMathLibrary.MakeColor` (`self.FrostNow`) (`self.CarSnow`) {sf('0.0', sf('1.0', '0.0', '(or (>= (`self.ChimeAge`) 14.0) (<= (`self.ChimeAge`) 0.0) (> (`self.ChimeWait`) 0.45))'), f'(or (`{DRIVER}.Belted` {D_}) (not (`self.BeltBell`)))')} {I('(`self.Station`)')}))
  ; driving without the belt: a red lamp, and for fourteen seconds a bell with it
  (if (or (`{DRIVER}.Belted` {D_}) (not (`self.BeltBell`))) (set `self.ChimeAge` 0.0) (set `self.ChimeWait` 0.0)
    (elif (and (> _speed 2.5) (< (`self.ChimeAge`) 14.0)) (set `self.ChimeAge` (+ (`self.ChimeAge`) Dt)) (set `self.ChimeWait` (- (`self.ChimeWait`) Dt))
      (if (<= (`self.ChimeWait`) 0.0) (set `self.ChimeWait` 0.95) (if (`self.Inside`) {own("S_Chime")})))))
(fn `MoveMirrors`
  ; a picture every other frame: the inside mirror and the door mirror take turns, and only what the driver can see is drawn
  (set `self.MirrorTurn` (mod (+ 1 (`self.MirrorTurn`)) 4)) (bind _see (`SceneComponent.GetForwardVector` (`self.CabinCamera`))) (bind _eye (`SceneComponent.K2_GetComponentLocation` (`self.CabinCamera`))) (bind _on (and (`self.Inside`) (not (`self.MapOn`)) (< (`self.MirrorMode`) 2)))
''' + ''.join(f'''  (set `SceneCaptureComponent.bCaptureEveryFrame` (`self.MirrorCam{i}`) (and _on {'(== (`self.MirrorMode`) 0)' if i else ''} (== (`self.MirrorTurn`) {0 if i == 0 else 2}) (> (`KismetMathLibrary.Dot_VectorVector` _see (`KismetMathLibrary.Normal` (- (`SceneComponent.K2_GetComponentLocation` (`self.Mirror{i}`)) _eye) 0.0001)) 0.60)))\n''' for i in range(3)) + f'''  ; from the seat the snow at the wheels is out of sight: it can be cut into larger pieces
  (if (!= _on (`self.SeatWas`)) (set `self.SeatWas` _on) (`KismetSystemLibrary.ExecuteConsoleCommand` (select `bool` _on :`true` "r.Nanite.DicingRate 4" :`false` "r.Nanite.DicingRate 2") null)))
(fn `MoveDriver`
  (params (Dt :type Float))
  (bind _here (or (`self.Inside`) (and (`self.MapOn`) (== (`self.CamIndex`) 2))))
  (set `self.LatchTime` (+ (`self.LatchTime`) Dt)) (set `self.HandOn` (or (`self.HandKey`) (`self.HandLatch`)))
  (`self.MoveFaces` Dt) (`self.MoveMirrors`)
  {tell('Here', '_here')} {tell('Inside', '(`self.Inside`)')} {tell('MapOn', '(`self.MapOn`)')} {tell('HandOn', '(or (`self.HandKey`) (< (`self.LatchTime`) 0.65))')} {tell('Level', '(`self.LevelS`)')} {tell('Snowing', f'(* (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm") (`self.WinLeft`))')} (`{DRIVER}.Move` {D_} Dt)
  (if (>= (`{DRIVER}.Done` {D_}) 0) (`self.Pressed` (`{DRIVER}.Done` {D_})) {tell('Done', '-1')})
  (if (>= (`{DRIVER}.Let` {D_}) 0) (`self.Released` (`{DRIVER}.Let` {D_})) {tell('Let', '-1')})
  (`self.MoveHits` Dt)
  (if _here (`self.MoveItems` Dt) (`self.MoveKnobs` Dt) (else (if (or (> (`self.Fan`) 0) (> (`self.Music`) 0.001) (> (`self.Station`) 0)) (`self.MoveKnobs` Dt)))))
''')
b.finish(Card=EAL.load_asset(f'{ROOT}/Cards/DA_Niva'), BeltBell=True, LatchTime=9.0, LastStation=1)
