"""Driving feel of the browser game on top of Chaos wheels: strong brakes, a car that turns in and slides on snow, handbrake drifts, and a firm stop.
Run after car_sound.py (it needs FeelGround) and before car_logic.py, which calls Handling every frame. The numbers are editable on BP_Niva."""
from bp import *
b = Bp('BP_Niva'); mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
b.var('Boolean', 'Grounded', 'Held', 'Rest', 'Honest'); b.var('Float', 'GroundDamping', 'AirDamping', 'BrakeForce', 'TurnForce', 'TurnGrip', 'SnowDrag', 'StopTime', 'RearSlide', 'DriftSlide', 'FrontGrip'); b.fn('Handling')
air = ' '.join(f'(`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) {i}))' for i in range(4))
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'
grip = lambda flat: f'(`KismetMathLibrary.Lerp` {flat} (`KismetMathLibrary.FMin` {flat} (`self.Bite`)) _steep)'
b.write(f'''
(fn `Handling`
  (params (Dt :type Float))
  ; while the player looks at the map nobody drives: the pedals are released and the car rolls to a stop
  (if (`self.Rest`) (`ChaosVehicleMovementComponent.SetThrottleInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetBrakeInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetSteeringInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetHandbrakeInput` {mv} false))
  ; Unreal takes the pull of the slope away from every car slower than 16 km/h, up to 45 degrees, whatever lies under the wheels. Here only up to 12 degrees: the number is the cosine
  (if (not (`self.Honest`)) (set `self.Honest` true) (`KismetSystemLibrary.ExecuteConsoleCommand` "p.Chaos.Suspension.SlopeThreshold 0.978" null))
  (set `self.Grounded` (not (and {air})))
  (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (bind _brake (`ChaosVehicleMovementComponent.GetBrakeInput` {mv}))
  (bind _steer (`ChaosVehicleMovementComponent.GetSteeringInput` {mv}))
  (bind _hand (`ChaosVehicleMovementComponent.GetHandbrakeInput` {mv}))
  (bind _v (* 0.01 (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})))
  ; the template damps every rotation as if the car were always in the air, which made it turn like a train
  (`PrimitiveComponent.SetAngularDamping` (`self.Mesh`) {sf('(`self.GroundDamping`)', '(`self.AirDamping`)', '(`self.Grounded`)')})
  ; on slopes above 10 degrees the tyres get the real grip of the ground, fully from 20 on: snow then carries the car up to about 22 degrees, clean concrete up to 45. The rally road is never steeper than 8
  (bind _k {clamp('(* 0.1 (- (`self.Slope`) 10.0))', '0.0', '1.0')}) (bind _steep (* _k _k (- 3.0 (* 2.0 _k))))
  (bind _front {grip('(`self.FrontGrip`)')}) (bind _rear {grip(sf('(`self.DriftSlide`)', '(`self.RearSlide`)', '_hand'))})
  ; sliding: less grip at the back than at the front, much less with the handbrake
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 0 _front) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 1 _front)
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 2 _rear) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 3 _rear)
  (if (`self.Grounded`)
    ; brakes and the drag of loose snow, in metres per second squared
    (bind _slow (+ {sf('(* 3.2 ' + clamp('_v', '-1.0', '1.0') + ')', '0.0', '(`self.Rest`)')} (* (`self.BrakeForce`) (`KismetMathLibrary.Lerp` 1.0 (/ (`self.Bite`) (`self.FrontGrip`)) _steep) _brake {clamp('_v', '0.0', '1.0')} {sf('0.55', '1.0', '(`self.Icy`)')}) (* _v (+ {sf('0.0', '0.06', '(> (+ _gas _brake) 0.05)')} (* (`self.SnowDrag`) (`self.Ground`))))))
    (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetActorForwardVector`) (* -100.0 _slow)) "None" true)
    ; turning: the yaw the steering asks for, as far as the ground can give it
    (bind _angle (* _steer {clamp(f'(- 0.6 (* 0.01265 {ab("_v")}))', '0.17', '0.6')}))
    (bind _limit (/ (* (`self.TurnGrip`) {sf('0.72', '1.0', '(`self.Icy`)')} {sf('1.75', '1.0', '_hand')}) (`KismetMathLibrary.FMax` 8.0 {ab('_v')})))
    (bind _want {clamp('(/ (* _v (`KismetMathLibrary.Tan` _angle)) 2.2)', '(* -1.0 _limit)', '_limit')})
    (bind (_wx _wy _wz) (`KismetMathLibrary.BreakVector` (`PrimitiveComponent.GetPhysicsAngularVelocityInRadians` (`self.Mesh`) "None")))
    (if (> {ab('_v')} 0.8)
      (`PrimitiveComponent.AddTorqueInRadians` (`self.Mesh`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* (`self.TurnForce`) (- _want _wz))) "None" true)))
  ; a firm stop: the car stays put without any pedal, and brakes held to a standstill wait a moment before reverse. On a slope above 12 degrees it needs the brake or the handbrake, and the ground must be able to hold it
  (bind _braked (or _hand (> _brake 0.05))) (bind _holds (> (`self.Hold`) (`KismetMathLibrary.DegTan` (`self.Slope`))))
  (bind _still (< {ab('_v')} 0.45))
  (set `self.StopTime` {sf('(+ (`self.StopTime`) Dt)', '0.0', '(and _still (> _brake 0.05))')})
  (set `self.Held` (and _still (`self.Grounded`) _holds (or _braked (< (`self.Slope`) 12.0)) (< _gas 0.05) (or (< _brake 0.05) (< (`self.StopTime`) 0.45))))
  ; locked wheels alone let a car creep down, so while it stands on a steeper slope the pull is taken away here
  (bind (_nx _ny _nz) (`KismetMathLibrary.BreakVector` (`self.Normal`)))
  (if (and (`self.Held`) (> (`self.Slope`) 12.0)) (`PrimitiveComponent.AddForce` (`self.Mesh`) (- (0.0 0.0 981.0) (* (`self.Normal`) (* 981.0 _nz))) "None" true))
  ; snow too steep to stand on: with locked wheels the car digs in and slides down slowly
  (bind _speed (`KismetMathLibrary.VSize` (`self.GetVelocity`)))
  (if (and (`self.Grounded`) (not _holds) _braked (< (`self.Hold`) 1.0)) (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetVelocity`) (* -1.0 (`KismetMathLibrary.FMin` 3.0 (/ 340.0 (`KismetMathLibrary.FMax` 1.0 _speed))))) "None" true))
  (`ChaosVehicleMovementComponent.SetParked` {mv} (`self.Held`)))
''')
b.finish(GroundDamping=0.4, AirDamping=1.6, BrakeForce=4.0, TurnForce=6.0, TurnGrip=11.5, SnowDrag=0.12, RearSlide=3.3, DriftSlide=2.0, FrontGrip=3.25)
