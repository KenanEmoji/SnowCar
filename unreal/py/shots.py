"""Test pictures and a measuring drive for the cabin, only in test builds: 'ke * ShotCabin', 'ke * ShotAround', 'ke * BenchCabin'. A step is (wait seconds, what to do); 'shot' takes a picture.
Set LISTS before this file to photograph something else. Run after car_logic.py."""
from bp import *
mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; SHOT = '(`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui" null)'; V = lambda p: '(' + ' '.join(f'{float(x)}' for x in p) + ')'
pose = lambda f, t, fov: f'(`self.Pose` {V(f)} {V(t)} {float(fov)})'; steer = lambda x: f'(`ChaosVehicleMovementComponent.SetSteeringInput` {mv} {float(x)})'; gas = lambda x: f'(`ChaosVehicleMovementComponent.SetThrottleInput` {mv} {float(x)})'; put = lambda n, v: f'(set `self.{n}` {v})'; call = lambda f, *a: f'(`self.{f}` {" ".join(str(x) for x in a)})'
EYE, HANDS, SIT = (-35, -33, 140), ((-37, -33, 144), (12, -33, 106), 62), put('CamIndex', 2) + call('ApplyCamera')
def look(*places): return [s for p in places for s in ((0.1, pose(*p)), (0.6, 'shot'))]
LISTS = globals().get('LISTS') or dict(
  ShotCabin=[(6, SIT), (1.5, 'shot'), (0.3, '(`' + f'{ROOT}/Blueprints/BP_Driver' + '.AskGear` (`self.Driver`) 1)'), (0.85, 'shot'), (1.5, pose(*HANDS) + steer(1)), (0.42, 'shot'), (0.16, 'shot'), (0.2, 'shot'), (1.2, 'shot'), (0.3, steer(-1)), (0.5, 'shot'), (0.3, 'shot'), (0.3, steer(0)), (1.5, 'shot')] + look(((-32, -36, 139), (10, -49, 113), 26), ((34, -44, 121), (11, -49, 112), 55)),
  ShotAround=[(3, SIT + put('WantLeft', 'true')), (7, 'shot')] + look((EYE, (0, -85, 118), 80), (EYE, (31, -90, 125), 26), (EYE, (60, -33, 139), 60), ((-32, -36, 139), (10, -49, 113), 26), (EYE, (-5, -30, 80), 90), (EYE, (9.5, 0, 151), 26), (EYE, (45, -62, 132), 28)))
DRIVER = f'{ROOT}/Blueprints/BP_Driver'; b = Bp('BP_Niva'); b.fn('Pose')
b.write(f'''
(fn `Pose`
  (params (From :type "Vector Structure") (To :type "Vector Structure") (Fov :type Float))
  (set `{DRIVER}.Posed` (`self.Driver`) true) (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.CabinCamera`) From (`KismetMathLibrary.FindLookAtRotation` From To) false false) (`CameraComponent.SetFieldOfView` (`self.CabinCamera`) Fov))
''')
for n, L in LISTS.items(): b.write(f'(event `{n}`\n  ; for pictures in test builds only\n  ' + '\n  '.join(f'(`KismetSystemLibrary.Delay` {float(t)}) {SHOT if a == "shot" else a}' for t, a in L) + ')')
b.write(f'''(event `BenchCabin`
  ; for measuring the view from the seat while driving, only in test builds
  (`KismetSystemLibrary.Delay` 3.0) {SIT} (`KismetSystemLibrary.Delay` 1.0) {gas(0.7)} {steer(0.25)} (`KismetSystemLibrary.Delay` 4.0) {steer(-0.3)} (`KismetSystemLibrary.Delay` 4.0) {steer(0.2)})''')
FL = [f'{a}{c}' for a in ('From', 'To') for c in 'XYZ'] + ['Fov']
b.write('(event `LookFrom`\n  (params ' + ' '.join(f'({n} :type Float)' for n in FL) + f')\n  ; from any place around the car, in its own directions (cm): ke * LookFrom 420 -160 110 150 0 50 50\n  {put("CamIndex", 2)} {call("ApplyCamera")} (`self.Pose` {vec(*FL[:3])} {vec(*FL[3:6])} Fov))')
b.write('(event `Mirrors`\n  (params (Mode :type Integer))\n  ; 0 all, 2 none: what they cost\n  (set `self.MirrorMode` Mode))')
b.finish(Beam=1); print({n: sum(a == 'shot' for _, a in L) for n, L in LISTS.items()})
