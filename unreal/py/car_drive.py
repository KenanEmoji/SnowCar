"""Driving feel of the browser game on top of Chaos wheels: strong brakes, a car that turns in and slides on snow, handbrake drifts, and a firm stop.
Run after car_sound.py (it needs FeelGround) and before car_logic.py, which calls Handling every frame. The numbers are editable on BP_Niva."""
from bp import *
b = Bp('BP_Niva'); mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
b.var('Boolean', 'Grounded', 'Held', 'Rest'); b.var('Float', 'GroundDamping', 'AirDamping', 'BrakeForce', 'TurnForce', 'TurnGrip', 'SnowDrag', 'StopTime', 'RearSlide', 'DriftSlide', 'FrontGrip'); b.fn('Handling')
air = ' '.join(f'(`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) {i}))' for i in range(4))
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'
b.write(f'''
(fn `Handling`
  (params (Dt :type Float))
  ; while the player looks at the map nobody drives: the pedals are released and the car rolls to a stop
  (if (`self.Rest`) (`ChaosVehicleMovementComponent.SetThrottleInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetBrakeInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetSteeringInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetHandbrakeInput` {mv} false))
  (set `self.Grounded` (not (and {air})))
  (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (bind _brake (`ChaosVehicleMovementComponent.GetBrakeInput` {mv}))
  (bind _steer (`ChaosVehicleMovementComponent.GetSteeringInput` {mv}))
  (bind _hand (`ChaosVehicleMovementComponent.GetHandbrakeInput` {mv}))
  (bind _v (* 0.01 (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})))
  ; the template damps every rotation as if the car were always in the air, which made it turn like a train
  (`PrimitiveComponent.SetAngularDamping` (`self.Mesh`) {sf('(`self.GroundDamping`)', '(`self.AirDamping`)', '(`self.Grounded`)')})
  ; sliding: less grip at the back than at the front, much less with the handbrake
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 0 (`self.FrontGrip`)) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 1 (`self.FrontGrip`))
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 2 {sf('(`self.DriftSlide`)', '(`self.RearSlide`)', '_hand')}) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 3 {sf('(`self.DriftSlide`)', '(`self.RearSlide`)', '_hand')})
  (if (`self.Grounded`)
    ; brakes and the drag of loose snow, in metres per second squared
    (bind _slow (+ {sf('(* 3.2 ' + clamp('_v', '-1.0', '1.0') + ')', '0.0', '(`self.Rest`)')} (* (`self.BrakeForce`) _brake {clamp('_v', '0.0', '1.0')} {sf('0.55', '1.0', '(< (`self.Ground`) 0.1)')}) (* _v (+ {sf('0.0', '0.06', '(> (+ _gas _brake) 0.05)')} (* (`self.SnowDrag`) (`self.Ground`))))))
    (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetActorForwardVector`) (* -100.0 _slow)) "None" true)
    ; turning: the yaw the steering asks for, as far as the ground can give it
    (bind _angle (* _steer {clamp(f'(- 0.6 (* 0.01265 {ab("_v")}))', '0.17', '0.6')}))
    (bind _limit (/ (* (`self.TurnGrip`) {sf('0.72', '1.0', '(< (`self.Ground`) 0.1)')} {sf('1.75', '1.0', '_hand')}) (`KismetMathLibrary.FMax` 8.0 {ab('_v')})))
    (bind _want {clamp('(/ (* _v (`KismetMathLibrary.Tan` _angle)) 2.2)', '(* -1.0 _limit)', '_limit')})
    (bind (_wx _wy _wz) (`KismetMathLibrary.BreakVector` (`PrimitiveComponent.GetPhysicsAngularVelocityInRadians` (`self.Mesh`) "None")))
    (if (> {ab('_v')} 0.8)
      (`PrimitiveComponent.AddTorqueInRadians` (`self.Mesh`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* (`self.TurnForce`) (- _want _wz))) "None" true)))
  ; a firm stop: the car stays put without any pedal, and brakes held to a standstill wait a moment before reverse
  (bind _still (< {ab('_v')} 0.45))
  (set `self.StopTime` {sf('(+ (`self.StopTime`) Dt)', '0.0', '(and _still (> _brake 0.05))')})
  (set `self.Held` (and _still (`self.Grounded`) (< _gas 0.05) (or (< _brake 0.05) (< (`self.StopTime`) 0.45))))
  (`ChaosVehicleMovementComponent.SetParked` {mv} (`self.Held`)))
''')
b.finish(GroundDamping=0.4, AirDamping=1.6, BrakeForce=4.0, TurnForce=6.0, TurnGrip=11.5, SnowDrag=0.12, RearSlide=3.3, DriftSlide=2.0, FrontGrip=3.25)
