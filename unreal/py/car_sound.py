"""How the car sounds, with the numbers of src/audio.js. Run before car_logic.py, which calls it every frame."""
from bp import *
b = Bp('BP_Niva'); G = {k: v['gain'] for k, v in json.load(open(f'{IMPORT}/snd/sounds.json')).items()}
b.var('Boolean', 'Grounded', 'Muted', 'Lit', 'WasLit'); b.var('Integer', 'SoundGear'); b.var('Float', 'LoadNow', 'SnowNow', 'Level', 'Ground', 'Volume', 'Slope', 'Bite', 'Hold', 'Loose', 'BrakeMost', 'Push'); b.var('Boolean', 'Icy'); b.var('Float', 'VolE', 'VolT', 'VolW', 'VolS', 'VolR', 'LevelS', 'Shut', 'SteerWas', 'RimMove', 'RattleWait', 'WipeWas', 'Jolt', 'ThumpWait', 'Scrape', 'LockF', 'LockR'); b.var('Boolean', 'HandWas'); b.var('Vector Structure', 'JoltSpeed'); b.var('Vector Structure', 'Normal'); b.fn('MoveSound', 'FeelGround', 'MoveCabinSound', 'Tape')
M = f'{ROOT}/Materials'; mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; path = lambda n: f'"{ROOT}/Sounds/{n}.{n}"'
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'
CHANNEL = dict(EngineIdle='VolE', EngineLoad='VolE', WindSound='VolW', SnowSound='VolT', SkidSound='VolT', WindowSound='VolS', DeepSound='VolT', ThinSound='VolT', IceSound='VolT', RoadSound='VolT', LeatherSound='VolS', ScrapeSound='VolT') # the sliders of the settings
vol = lambda part, v, name: f'(`AudioComponent.SetVolumeMultiplier` (`self.{part}`) (* (`self.Level`) (`self.{CHANNEL[part]}`) (/ {v} {G[name]:.4f})))'
pitch = lambda part, v: f'(`AudioComponent.SetPitchMultiplier` (`self.{part}`) {v})'
click = lambda name, v='1.0': f'(`GameplayStatics.PlaySound2D` {path(name)} (* (`self.LevelS`) (/ {v} {G[name]:.4f})))'
opened = '(`KismetMathLibrary.FMax` (`self.WinLeft`) (`self.WinRight`))'; walls, floor = '(- 1.0 (* 0.24 (`self.Shut`)))', '(- 1.0 (* 0.25 (`self.Shut`)))' # what the closed cabin takes from the engine and from the tyres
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
jolt = '(`KismetMathLibrary.Dot_VectorVector` (- (`self.GetVelocity`) (`self.JoltSpeed`)) (`self.GetActorUpVector`))'; rnd = lambda lo, hi: f'(`KismetMathLibrary.RandomFloatInRange` {lo} {hi})'
b.write('''
(fn `Tape`
  (params (On :type Boolean))
  ; for tape.mjs: writes what the game plays into Saved/BouncedWavFiles/tape.wav
  (if On (`AudioMixerBlueprintLibrary.StartRecordingOutput` 90.0) (else (`AudioMixerBlueprintLibrary.StopRecordingOutput` "WavFile" "tape" ""))))
''')
b.write(f'''
(fn `MoveCabinSound`
  (params (Dt :type Float))
  ; leather on the rim while the wheel turns
  (bind _steer (`ChaosVehicleMovementComponent.GetSteeringInput` {mv})) (set `self.RimMove` (`KismetMathLibrary.FInterpTo` (`self.RimMove`) {clamp('(* 0.55 (`KismetMathLibrary.Abs` (/ (- _steer (`self.SteerWas`)) (`KismetMathLibrary.FMax` 0.002 Dt))))', '0.0', '1.0')} Dt 11.0)) (set `self.SteerWas` _steer)
  {vol('LeatherSound', f'(* {sf("0.17", "0.0", "(`self.Inside`)")} (`self.RimMove`))', 'S_Leather')} {pitch('LeatherSound', '(+ 0.85 (* 0.35 (`self.RimMove`)))')}
  ; the handbrake: teeth on the way up, a knock when it drops
  (if (!= (`self.HandOn`) (`self.HandWas`)) (set `self.HandWas` (`self.HandOn`)) (if (`self.HandOn`) {click('S_Ratchet', sf('1.5', '0.2', '(`self.Inside`)'))} (else {click('S_RatchetOff', sf('1.3', '0.2', '(`self.Inside`)'))})))
  ; metal along something: for as long as they touch and the car moves
  (set `self.Scrape` (- (`self.Scrape`) Dt)) {vol('ScrapeSound', f'(* {sf(str(round(0.42 * G["S_Scrape"], 4)), "0.0", "(> (`self.Scrape`) 0.0)")} {clamp(f"(/ (- {speed} 0.8) 8.0)", "0.0", "1.0")})', 'S_Scrape')}
  ; every stroke of the wipers: rubber over the glass, a knock at the turn
  (if (and (> (`self.WipePhase`) 0.0) (or (== (`self.WipeWas`) 0.0) (< (`self.WipePhase`) (`self.WipeWas`)))) {click('S_WiperStroke', sf('0.85', '0.12', '(`self.Inside`)'))})
  (set `self.WipeWas` (`self.WipePhase`))
  ; bumps: how suddenly the car is pushed upwards, in centimetres per second within a sixtieth of a second; falling through the air is silent. Small things in the cabin ring, a hard one reaches the end of the springs.
  ; kept in a variable, because a value that is only bound is worked out again after JoltSpeed has moved on
  (set `self.Jolt` (/ {jolt} (`KismetMathLibrary.FMax` 0.25 (* 60.0 Dt)))) (bind _jolt (`self.Jolt`)) (set `self.JoltSpeed` (`self.GetVelocity`)) (set `self.RattleWait` (- (`self.RattleWait`) Dt))
  ; the knock has its own pause: the first light touch of a landing must not use up the hard one that follows
  (set `self.ThumpWait` (- (`self.ThumpWait`) Dt))
  (if (and (> _jolt 34.0) (< (`self.ThumpWait`) 0.0) (> (`GameplayStatics.GetTimeSeconds`) 2.0))
    (set `self.ThumpWait` 0.4) (set `self.RattleWait` -1.0) {click('S_Thump', f"(* {clamp('(/ _jolt 90.0)', '0.4', '1.0')} {sf('3.4', '2.2', '(`self.Inside`)')})").replace('LevelS', 'Level')})
  (if (and (> _jolt 9.0) (< (`self.RattleWait`) 0.0) (> (`GameplayStatics.GetTimeSeconds`) 2.0))
    (set `self.RattleWait` {rnd('0.10', '0.22')}) (bind _hard {clamp('(* 0.022 (- _jolt 5.0))', '0.0', '1.0')})
    (if (`self.Inside`) (bind _which (`KismetMathLibrary.RandomIntegerInRange` 0 2)) (switch `int` _which (:`0` {click('S_Rattle0', '(* 0.18 _hard)')}) (:`1` {click('S_Rattle1', '(* 0.28 _hard)')}) (:`2` {click('S_Rattle2', '(* 0.25 _hard)')}) (:`Default` _)))))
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
  {vol('EngineIdle', f'(* 1.55 {walls} (`KismetMathLibrary.Sqrt` (- 1.0 {mix})))', 'S_EngineIdle')}
  {vol('EngineLoad', f'(* {walls} (+ 1.45 (* 1.5 (`self.LoadNow`))) (`KismetMathLibrary.Sqrt` {mix}))', 'S_EngineLoad')}
  {pitch('EngineIdle', clamp(f'(/ {rpm} 900.0)', '0.4', '1.85'))}
  {pitch('EngineLoad', clamp(f'(/ {rpm} 3100.0)', '0.53', '2.0'))}
  (`AudioComponent.SetLowPassFilterFrequency` (links (`self.EngineIdle`) (`self.EngineLoad`)) (* (+ 1100.0 (* 0.46 {rpm}) (* 3900.0 (`self.LoadNow`))) {sf(f'(+ 0.45 (* 0.42 {opened}))', '1.0', '(`self.Inside`)')}))
  ; wind: speed and storm, quieter behind closed windows
  (bind _fast {clamp(f'(/ {speed} 45.0)', '0.0', '1.0')})
  {vol('WindSound', f'(* (+ (* 0.16 _fast _fast) (* (`self.Storm`) (+ 0.42 (* 0.12 (`KismetMathLibrary.Sin` (* 1.8 (`GameplayStatics.GetTimeSeconds`))))))) {sf(f"(+ 0.46 (* 0.75 {opened}))", "1.0", "(`self.Inside`)")})', 'S_Wind')}
  {pitch('WindSound', clamp(f'(/ (+ 350.0 (* 22.0 {speed})) 700.0)', '0.5', '2.0'))}
  (bind _down (`self.Grounded`))
  (set `self.SnowNow` (`KismetMathLibrary.FInterpTo` (`self.SnowNow`) {sf(f'(* (`self.Ground`) {clamp(f"(/ {speed} 25.0)", "0.0", "1.0")} (+ 1.0 (* 4.0 (`KismetMaterialLibrary.GetScalarParameterValue` "{M}/MPC_SnowCar.MPC_SnowCar" "SnowDepth"))))', '0.0', '_down')} Dt 14.0))
  ; what lies under the tyres has its own voice: the known crunch stays, below it the dull push of deep snow, above it the dry squeak of a thin or trodden layer; ice hisses, concrete hums
  (bind _roll {sf(clamp(f'(/ {speed} 22.0)', '0.0', '1.0'), '0.0', '_down')}) (bind _loose (- 1.0 (`self.Glazed`)))
  {vol('SnowSound', f'(* {floor} _loose (`self.SnowNow`))', 'S_Snow')}
  {vol('DeepSound', f'(* 2.4 {floor} _loose (`KismetMathLibrary.Sqrt` _roll) {clamp("(* 6.5 (- (`self.Deep`) 0.07))", "0.0", "1.0")} (- 1.0 (* 0.6 (`self.Packed`))))', 'S_SnowDeep')}
  {vol('ThinSound', f'(* 1.2 {floor} _loose _roll (`KismetMathLibrary.FMax` (* {sf("1.0", "0.0", "(> (+ (`self.Ground`) (`self.Deep`)) 0.01)")} {clamp("(- 1.0 (* 9.0 (`self.Deep`)))", "0.0", "1.0")}) (* 0.8 (`self.Packed`))))', 'S_SnowThin')}
  {vol('IceSound', f'(* 0.6 {floor} (`self.Glazed`) _roll)', 'S_IceRoll')}
  {vol('RoadSound', f'(* 0.8 {floor} _roll {sf("1.0", "0.0", "(and (< (+ (`self.Ground`) (`self.Deep`)) 0.01) (not (`self.Icy`)))")})', 'S_Tarmac')}
  {pitch('DeepSound', '(+ 0.72 (* 0.50 _roll))')} {pitch('ThinSound', '(+ 0.85 (* 0.40 _roll))')} {pitch('IceSound', '(+ 0.80 (* 0.55 _roll))')} {pitch('RoadSound', '(+ 0.70 (* 0.75 _roll))')}
  ; behind closed windows everything from outside is dull and quieter; an open window lets it in
  (set `self.Shut` (`KismetMathLibrary.FInterpTo` (`self.Shut`) {sf(f'(- 1.0 (* 0.85 {opened}))', '0.0', '(`self.Inside`)')} Dt 10.0))
  (`AudioComponent.SetLowPassFilterFrequency` (links (`self.SnowSound`) (`self.DeepSound`) (`self.ThinSound`) (`self.IceSound`) (`self.RoadSound`) (`self.SkidSound`) (`self.WindSound`)) (- 16000.0 (* 13600.0 (`KismetMathLibrary.Sqrt` (`self.Shut`)))))
  (`self.MoveCabinSound` Dt)
  ; sideways or with locked wheels: rubber on concrete, on snow only its deep part
  (bind _lock (* (`KismetMathLibrary.FMax` (* 0.5 (`self.LockR`)) (`self.LockF`)) {clamp(f'(/ {speed} 9.0)', '0.0', '1.0')} {sf('0.35', '1.0', '(> (+ (`self.Ground`) (`self.Deep`)) 0.01)')}))
  {vol('SkidSound', sf(f'(`KismetMathLibrary.FMax` (* 0.30 _lock) (* 0.16 {clamp("(/ (* 0.01 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`)))) 9.0)", "0.0", "1.0")}))', '0.0', '_down'), 'S_Skid')}
  {vol('WindowSound', sf('0.11', '0.0', f'(or (!= (`self.WinLeft`) (`self.GoalL`)) (!= (`self.WinRight`) (`self.GoalR`)))'), 'S_WindowMotor')}
  (bind _gear {gear})
  (if (!= _gear (`self.SoundGear`))
    ; in the cabin the lever itself is heard: out of its gate, across, into the next one
    (if (!= _gear 0) (if (`self.Inside`) {click('S_Shift')} (else {click('S_Gear', '0.6')})))
    (set `self.SoundGear` {gear}))
  (if (!= (`self.Lit`) (`self.WasLit`))
    (if (`self.Lit`) {click('S_RelayOn', sf('1.0', '0.35', '(`self.Inside`)'))} (else {click('S_RelayOff', sf('1.0', '0.35', '(`self.Inside`)'))}))
    (set `self.WasLit` (`self.Lit`))))
''')
b.finish(Volume=1.0, VolE=1.0, VolT=1.0, VolW=1.0, VolS=1.0, VolR=1.0)
