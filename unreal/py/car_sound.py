"""How the car sounds, with the numbers of src/audio.js. Run before car_logic.py, which calls it every frame."""
from bp import *
b = Bp('BP_Niva'); G = {k: v['gain'] for k, v in json.load(open(f'{IMPORT}/snd/sounds.json')).items()}
b.var('Boolean', 'Grounded', 'Muted', 'Lit', 'WasLit'); b.var('Integer', 'SoundGear'); b.var('Float', 'LoadNow', 'SnowNow', 'Level', 'Ground', 'Volume', 'Slope', 'Bite', 'Hold', 'Loose', 'BrakeMost', 'Push'); b.var('Boolean', 'Icy'); b.var('Float', 'VolE', 'VolT', 'VolW', 'VolS', 'VolR', 'LevelS'); b.var('Vector Structure', 'Normal'); b.fn('MoveSound', 'FeelGround')
M = f'{ROOT}/Materials'; mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; path = lambda n: f'"{ROOT}/Sounds/{n}.{n}"'
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'
CHANNEL = dict(EngineIdle='VolE', EngineLoad='VolE', WindSound='VolW', SnowSound='VolT', SkidSound='VolT', WindowSound='VolS') # the sliders of the settings
vol = lambda part, v, name: f'(`AudioComponent.SetVolumeMultiplier` (`self.{part}`) (* (`self.Level`) (`self.{CHANNEL[part]}`) (/ {v} {G[name]:.4f})))'
pitch = lambda part, v: f'(`AudioComponent.SetPitchMultiplier` (`self.{part}`) {v})'
click = lambda name, v='1.0': f'(`GameplayStatics.PlaySound2D` {path(name)} (* (`self.LevelS`) (/ {v} {G[name]:.4f})))'
opened = '(`KismetMathLibrary.FMax` (`self.WinLeft`) (`self.WinRight`))'
rpm = f'(`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv})'; gear = f'(`ChaosVehicleMovementComponent.GetCurrentGear` {mv})'
speed = '(* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`)))'; mix = clamp(f'(/ (- {rpm} 1050.0) 1550.0)', '0.0', '1.0')
# what lies under the wheels: how loud the snow is, the grip on a steep slope (1: as much as the car weighs), the slope a standing car stays on, how deep the loose snow is (m), how hard the brakes can bite (m/s2), and the grip that pushes the car forward. The first line is any other ground: snow off the road
FEEL = {None: (0.42, 0.42, 0.42, 0.10, 4.6, 0.42), 'PM_Road': (0.20, 0.50, 0.50, 0.0, 5.0, 0.50), 'PM_Ice': (0.07, 0.15, 0.15, 0.0, 1.8, 0.16), 'PM_Clean': (0.0, 1.0, 1.1, 0.0, 8.6, 1.0), 'PM_Snow5': (0.25, 0.42, 0.42, 0.05, 4.6, 0.42), 'PM_Snow24': (0.90, 0.42, 0.42, 0.24, 4.6, 0.42)}
RUB = {None: 0.62, 'PM_Road': 0.72, 'PM_Ice': 0.22, 'PM_Clean': 0.72, 'PM_Snow5': 0.62, 'PM_Snow24': 0.62} # the friction of these materials: level.py and testground.py
def feel(i, scale=lambda k: 1.0):
    out = f'{FEEL[None][i] * scale(None):.4f}'
    for k, v in FEEL.items():
        if k: out = sf(f'{v[i] * scale(k):.4f}', out, f'(`KismetMathLibrary.EqualEqual_ObjectObject` _mat "{M}/{k}.{k}")')
    return out
b.write(f'''
(fn `FeelGround`
  ; how loud the snow is under the tyres: deep snow, packed road or lake ice
  (bind (_hit _found) (`KismetSystemLibrary.LineTraceSingle` (+ (`self.K2_GetActorLocation`) (0.0 0.0 60.0)) (- (`self.K2_GetActorLocation`) (0.0 0.0 250.0)) "TraceTypeQuery1" true (`|MakeArray`) "None" true))
  (bind (_b1 _b2 _t _d _l _p _n _i _mat) (`GameplayStatics.BreakHitResult` _hit))
  (set `self.Ground` {feel(0)}) (set `self.Hold` {feel(2)}) (set `self.Loose` {feel(3)}) (set `self.BrakeMost` {feel(4)}) (set `self.Push` {feel(5)})
  ; the tyre model loses a tenth when it slides
  (set `self.Bite` {feel(1, lambda k: 1 / (0.9 * RUB[k]))})
  (set `self.Icy` (`KismetMathLibrary.EqualEqual_ObjectObject` _mat "{M}/PM_Ice.PM_Ice"))
  (set `self.Normal` (select `bool` _found :`true` _i :`false` (0.0 0.0 1.0)))
  (bind (_nx _ny _nz) (`KismetMathLibrary.BreakVector` (`self.Normal`)))
  (set `self.Slope` (`KismetMathLibrary.DegAcos` {clamp('_nz', '0.0', '1.0')})))
''')
b.write(f'''
(fn `MoveSound`
  (params (Dt :type Float))
  ; far up over the map the car is quiet. 0.5 as in the browser, times 2.84: a recording showed that Unreal's headroom and mono panning take 9 dB
  (set `self.Level` (* (`self.Volume`) {sf('0.0', '1.42', '(`self.Muted`)')} (- 1.0 (* 0.8 (`KismetMaterialLibrary.GetScalarParameterValue` "{M}/MPC_SnowCar.MPC_SnowCar" "Flight")))))
  (set `self.LevelS` (* (`self.Level`) (`self.VolS`)))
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
  (bind _down (`self.Grounded`))
  (set `self.SnowNow` (`KismetMathLibrary.FInterpTo` (`self.SnowNow`) {sf(f'(* (`self.Ground`) {clamp(f"(/ {speed} 25.0)", "0.0", "1.0")} (+ 1.0 (* 4.0 (`KismetMaterialLibrary.GetScalarParameterValue` "{M}/MPC_SnowCar.MPC_SnowCar" "SnowDepth"))))', '0.0', '_down')} Dt 14.0))
  {vol('SnowSound', '(`self.SnowNow`)', 'S_Snow')}
  {vol('SkidSound', sf(f'(* 0.16 {clamp("(/ (* 0.01 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`)))) 9.0)", "0.0", "1.0")})', '0.0', '_down'), 'S_Skid')}
  {vol('WindowSound', sf('0.11', '0.0', f'(or (!= (`self.WinLeft`) (`self.GoalL`)) (!= (`self.WinRight`) (`self.GoalR`)))'), 'S_WindowMotor')}
  (bind _gear {gear})
  (if (!= _gear (`self.SoundGear`))
    (if (!= _gear 0) {click('S_Gear')})
    (set `self.SoundGear` {gear}))
  (if (!= (`self.Lit`) (`self.WasLit`))
    (if (`self.Lit`) {click('S_RelayOn', sf('1.0', '0.35', '(`self.Inside`)'))} (else {click('S_RelayOff', sf('1.0', '0.35', '(`self.Inside`)'))}))
    (set `self.WasLit` (`self.Lit`))))
''')
b.finish(Volume=1.0, VolE=1.0, VolT=1.0, VolW=1.0, VolS=1.0, VolR=1.0)
