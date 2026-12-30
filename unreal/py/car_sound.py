"""How the car sounds, with the numbers of src/audio.js. Run before car_logic.py, which calls it every frame."""
from bp import *
b = Bp('BP_Niva'); G = {k: v['gain'] for k, v in json.load(open(f'{IMPORT}/snd/sounds.json')).items()}
b.var('Boolean', 'Muted', 'Lit', 'WasLit'); b.var('Integer', 'SoundGear'); b.var('Float', 'LoadNow', 'SnowNow', 'Level', 'Ground'); b.fn('MoveSound', 'FeelGround')
M = f'{ROOT}/Materials'; mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; path = lambda n: f'"{ROOT}/Sounds/{n}.{n}"'
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'
vol = lambda part, v, name: f'(`AudioComponent.SetVolumeMultiplier` (`self.{part}`) (* (`self.Level`) (/ {v} {G[name]:.4f})))'
pitch = lambda part, v: f'(`AudioComponent.SetPitchMultiplier` (`self.{part}`) {v})'
click = lambda name, v='1.0': f'(`GameplayStatics.PlaySound2D` {path(name)} (* (`self.Level`) (/ {v} {G[name]:.4f})))'
opened = '(`KismetMathLibrary.FMax` (`self.WinLeft`) (`self.WinRight`))'
rpm = f'(`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv})'; gear = f'(`ChaosVehicleMovementComponent.GetCurrentGear` {mv})'
speed = '(* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`)))'; mix = clamp(f'(/ (- {rpm} 1050.0) 1550.0)', '0.0', '1.0')
b.write(f'''
(fn `FeelGround`
  ; how loud the snow is under the tyres: deep snow, packed road or lake ice
  (bind (_hit _found) (`KismetSystemLibrary.LineTraceSingle` (+ (`self.K2_GetActorLocation`) (0.0 0.0 60.0)) (- (`self.K2_GetActorLocation`) (0.0 0.0 250.0)) "TraceTypeQuery1" true (`|MakeArray`) "None" true))
  (bind (_b1 _b2 _t _d _l _p _n _i _mat) (`GameplayStatics.BreakHitResult` _hit))
  (set `self.Ground` {sf('0.07', sf('0.2', '0.42', f'(`KismetMathLibrary.EqualEqual_ObjectObject` _mat "{M}/PM_Road.PM_Road")'), f'(`KismetMathLibrary.EqualEqual_ObjectObject` _mat "{M}/PM_Ice.PM_Ice")')}))
''')
b.write(f'''
(fn `MoveSound`
  (params (Dt :type Float))
  ; 0.5 as in the browser, times 2.84: a recording showed that Unreal's headroom and mono panning take 9 dB
  (set `self.Level` {sf('0.0', '1.42', '(`self.Muted`)')})
  (`self.FeelGround`)
  (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (set `self.LoadNow` (`KismetMathLibrary.FInterpTo` (`self.LoadNow`) {sf('0.1', clamp('_gas', '0.0', '1.0'), f'(== {gear} 0)')} Dt 14.0))
  ; engine: the idle loop hands over to the pulling loop between 1050 and 2600 rpm
  {vol('EngineIdle', f'(* 1.55 (`KismetMathLibrary.Sqrt` (- 1.0 {mix})))', 'S_EngineIdle')}
  {vol('EngineLoad', f'(* (+ 1.45 (* 1.5 (`self.LoadNow`))) (`KismetMathLibrary.Sqrt` {mix}))', 'S_EngineLoad')}
  {pitch('EngineIdle', clamp(f'(/ {rpm} 900.0)', '0.4', '1.85'))}
  {pitch('EngineLoad', clamp(f'(/ {rpm} 3100.0)', '0.53', '2.0'))}
  (`AudioComponent.SetLowPassFilterFrequency` (links (`self.EngineIdle`) (`self.EngineLoad`)) (* (+ 1100.0 (* 0.46 {rpm}) (* 3900.0 (`self.LoadNow`))) {sf(f'(+ 0.45 (* 0.42 {opened}))', '1.0', '(`self.Inside`)')}))
  ; wind: speed and storm, quieter behind closed windows
  (bind _fast {clamp(f'(/ {speed} 45.0)', '0.0', '1.0')})
  {vol('WindSound', f'(* (+ (* 0.16 _fast _fast) (* (`self.Storm`) (+ 0.42 (* 0.12 (`KismetMathLibrary.Sin` (* 1.8 (`GameplayStatics.GetTimeSeconds`))))))) {sf(f"(+ 0.46 (* 0.75 {opened}))", "1.0", "(`self.Inside`)")})', 'S_Wind')}
  {pitch('WindSound', clamp(f'(/ (+ 350.0 (* 22.0 {speed})) 700.0)', '0.5', '2.0'))}
  (bind _down (not (and (`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 0)) (`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 1)) (`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 2)) (`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 3)))))
  (set `self.SnowNow` (`KismetMathLibrary.FInterpTo` (`self.SnowNow`) {sf(f'(* (`self.Ground`) {clamp(f"(/ {speed} 25.0)", "0.0", "1.0")} (+ 1.0 (* 4.0 (`KismetMaterialLibrary.GetScalarParameterValue` "{M}/MPC_SnowCar.MPC_SnowCar" "SnowDepth"))))', '0.0', '_down')} Dt 14.0))
  {vol('SnowSound', '(`self.SnowNow`)', 'S_Snow')}
  {vol('SkidSound', sf(f'(* 0.16 {clamp("(/ (* 0.01 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`)))) 9.0)", "0.0", "1.0")})', '0.0', '_down'), 'S_Skid')}
  {vol('WindowSound', sf('0.11', '0.0', f'(or (!= (`self.WinLeft`) {sf("1.0", "0.0", "(`self.WantLeft`)")}) (!= (`self.WinRight`) {sf("1.0", "0.0", "(`self.WantRight`)")}))'), 'S_WindowMotor')}
  (bind _gear {gear})
  (if (!= _gear (`self.SoundGear`))
    (if (!= _gear 0) {click('S_Gear')})
    (set `self.SoundGear` {gear}))
  (if (!= (`self.Lit`) (`self.WasLit`))
    (if (`self.Lit`) {click('S_RelayOn', sf('1.0', '0.35', '(`self.Inside`)'))} (else {click('S_RelayOff', sf('1.0', '0.35', '(`self.Inside`)'))}))
    (set `self.WasLit` (`self.Lit`))))
''')
b.finish()
