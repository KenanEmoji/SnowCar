"""Driving feel of the browser game on top of Chaos wheels: strong brakes, a car that turns in and slides on snow, handbrake drifts, and a firm stop.
Run after car_sound.py (it needs FeelGround) and before car_logic.py, which calls Handling every frame. The numbers are editable on BP_Niva."""
from bp import *
b = Bp('BP_Niva'); mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'
b.var('Boolean', 'Grounded', 'Held', 'Rest', 'Honest', 'NoHole', 'Abs', 'Pressed0', 'Foot', 'HandOn'); b.var('Vector Structure', 'LeanWas', 'Lean'); b.var('Float', 'GroundDamping', 'AirDamping', 'TurnForce', 'TurnGrip', 'SnowDrag', 'LockF', 'LockR', 'RollF', 'RollR', 'LeanPitch', 'LeanRoll', 'RearSlide', 'DriftSlide', 'FrontGrip'); b.fn('Handling', 'FeelSnow', 'Motor', 'Digging', 'LockWheels')
b.var('Float', 'Deep', 'Packed', 'Glazed', 'Spin', 'SpinTurn', 'Dig', 'DigWas', 'DigMost', 'DigWay', 'SpinTime', 'StandTime', 'WheelNow', 'EnginePower', 'Fallen', 'StuckTime'); b.var('Vector Structure', 'DigAt'); b.var('Array of Float', 'WheelPack')
air = ' '.join(f'(`ChaosVehicleWheel.IsInAir` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) {i}))' for i in range(4))
clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'
grip = lambda flat: f'(* (`KismetMathLibrary.Lerp` {flat} (`KismetMathLibrary.FMin` {flat} (`self.Bite`)) _steep) _dry)'
mpc = lambda n: f'(`KismetMaterialLibrary.GetScalarParameterValue` "{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar" "{n}")'; mix = lambda a, c, k: f'(`KismetMathLibrary.Lerp` {a} {c} {k})'
passes = '(* 0.25 (+ ' + ' '.join(f'(`KismetArrayLibrary.Array_Get` (`self.WheelPack`) {i})' for i in range(4)) + '))'
gear = f'(`ChaosVehicleMovementComponent.GetCurrentGear` {mv})'; lesser = lambda a, c: f'(`KismetMathLibrary.FMin` {a} {c})'
# the engine's torque curve: half of it at 1000 turns a minute, all of it from 3000 on
pull = lambda r: f'(`KismetMathLibrary.FMax` 0.5 {lesser("1.0", lesser(f"(+ 0.5 (* 0.000467 (- {r} 1000.0)))", f"(+ 0.733 (* 0.00018 (- {r} 1500.0)))"))})'
b.write(f'''
(fn `FeelSnow`
  (params (Dt :type Float))
  ; the storm's snow lies on top of what is always there. Driving in a track that exists already is easier, and after some passes it is ice
  (set `self.Deep` {sf('0.0', f"(+ (`self.Loose`) {mpc('SnowDepth')})", '(`self.Icy`)')})
  (set `self.Fallen` (+ (`self.Fallen`) (* 0.0027 Dt {sf(mpc('Storm'), '0.0', f"(> {mpc('Storm')} 0.05)")})))
  (bind _often {sf(passes, '0.0', '(> (`KismetArrayLibrary.Array_Length` (`self.WheelPack`)) 3)')})
  (set `self.Packed` {clamp('(/ _often 3.0)', '0.0', '1.0')})
  (bind _g {clamp('(/ (- _often 7.0) 7.0)', '0.0', '1.0')})
  (set `self.Glazed` {sf('1.0', sf('_g', '0.0', '(> (+ (`self.Loose`) (`self.Ground`)) 0.01)'), '(`self.Icy`)')}))

(fn `Motor`
  (params (Dt :type Float))
  ; what the engine wants to give and what the ground can take, in metres per second squared. The rest spins the wheels
  (bind _gas {sf(f'(`KismetMathLibrary.FMax` (`ChaosVehicleMovementComponent.GetBrakeInput` {mv}) (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))', f'(`ChaosVehicleMovementComponent.GetThrottleInput` {mv})', f'(< {gear} 0)')}) (bind _v (* 0.01 {ab(f'(`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})')}))
  ; with the handbrake pulled the driver's foot is on the clutch: gas does not reach the wheels
  (bind _on {sf('0.0', '1.0', f'(`ChaosVehicleMovementComponent.GetHandbrakeInput` {mv})')})
  ; on the spot in deep snow the wheels still spin and dig themselves in
  (bind _dig {sf('1.0', '_on', '(and (> (`self.Deep`) 0.1) (< _v 0.5))')})
  ; the low range of the transfer case goes in by itself on a steep slope and below 30 km/h, as a driver would do it
  (set `self.StandTime` {sf('(+ (`self.StandTime`) Dt)', '0.0', '(and (`self.Grounded`) (> (* _dig _gas) 0.6) (< _v 0.5))')})
  (bind _low (* {clamp('(/ (- (`self.Slope`) 14.0) 7.0)', '0.0', '1.0')} {clamp('(/ (- 9.0 _v) 3.0)', '0.0', '1.0')}))
  ; in the low range the engine turns twice as fast for the same speed, and to start the driver lets the clutch slip at 2000. A car that does not move although it gets gas revs up to 3700: then the wheels spin
  (bind _turns (`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv}))
  (bind _most (* (`self.EnginePower`) (+ 1.0 (* 1.135 _low)) {pull('(`KismetMathLibrary.FMax` (+ 2000.0 (* 1700.0 ' + clamp('(* 2.0 (`self.StandTime`))', '0.0', '1.0') + ')) (* _turns (+ 1.0 (* 1.135 _low))))')}))
  (bind _ratio (select `int` (+ 1 (`KismetMathLibrary.Clamp` {gear} -1 5)) :`0` 3.53 :`1` 0.0 :`2` 3.67 :`3` 2.1 :`4` 1.36 :`5` 1.0 :`6` 0.82))
  (bind _wish (* {4.7 * 0.92 / 0.385 / 1285:.6f} _gas _dig _most _ratio))
  (bind _grip (* 9.02 {mix('(`self.Push`)', '0.16', '(`self.Glazed`)')} (`KismetMathLibrary.DegCos` (`self.Slope`)) (+ 1.0 (* 0.6 {clamp('(* 0.1 (- (`self.Slope`) 10.0))', '0.0', '1.0')}))))
  (bind _share {sf('(/ _grip (`KismetMathLibrary.FMax` 0.01 _wish))', '1.0', '(> _wish _grip)')})
  ; a smaller wheel (see Digging) would push harder with the same torque
  (`ChaosWheeledVehicleMovementComponent.SetMaxEngineTorque` {mv} (/ (* _most _share _on (`self.WheelNow`)) (* 38.5 {pull('_turns')})))
  (set `self.Spin` (`KismetMathLibrary.FInterpTo` (`self.Spin`) {sf(clamp('(- (/ _wish (`KismetMathLibrary.FMax` 0.01 _grip)) 1.0)', '0.0', '1.5'), '0.0', '(and (`self.Grounded`) (> _wish _grip))')} Dt 9.0))
  ; the drawn wheels turn faster than the road goes by
  (set `self.SpinTurn` (mod (+ (`self.SpinTurn`) (* Dt 1100.0 (`self.Spin`) {sf('-1.0', '1.0', f'(< {gear} 0)')})) 360.0)))

(fn `Digging`
  (params (Dt :type Float))
  ; spinning on the spot in loose snow digs a hole of up to 13 cm under the wheels, and it pulls the car back to its middle. Every change between forward and back packs its walls and makes it flatter, so after some turns the car drives out
  (bind _along (* 0.01 (`KismetMathLibrary.Dot_VectorVector` (- (`self.K2_GetActorLocation`) (`self.DigAt`)) (`self.GetActorForwardVector`)))) (bind _away {ab('_along')})
  (bind _v (* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`))))
  (if (and (`self.Grounded`) (not (`self.NoHole`)) (> (`self.Deep`) 0.04) (> (`self.Spin`) 0.08) (< _v 0.5)) (set `self.SpinTime` (+ (`self.SpinTime`) Dt)) (else (set `self.SpinTime` 0.0)))
  ; a car that is only slow to start does not dig: it takes more than half a second on the spot
  (if (or (> (`self.SpinTime`) 0.6) (and (> (`self.SpinTime`) 0.0) (> (`self.Dig`) 0.03)))
    ; while it gets deeper the hole stays under the car, even if the car creeps
    (if (< (`self.Dig`) 0.03) (set `self.DigAt` (`self.K2_GetActorLocation`)) (elif (< (`self.Dig`) (* 0.9 (`self.DigMost`) {clamp('(* 5.0 (`self.Deep`))', '0.0', '1.0')})) (set `self.DigAt` (`KismetMathLibrary.VLerp` (`self.DigAt`) (`self.K2_GetActorLocation`) (* 4.0 Dt)))))
    (set `self.Dig` (`KismetMathLibrary.FMin` (* (`self.DigMost`) {clamp('(* 5.0 (`self.Deep`))', '0.0', '1.0')}) (+ (`self.Dig`) (* Dt 0.26 {clamp('(* 3.5 (`self.Spin`))', '0.0', '1.0')})))))
  (bind _go {sf('1.0', sf('-1.0', '0.0', f'(and (< {gear} 0) (> (`ChaosVehicleMovementComponent.GetBrakeInput` {mv}) 0.3))'), f'(and (> {gear} 0) (> (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}) 0.3))')})
  (if (and (!= _go 0.0) (!= _go (`self.DigWay`)))
    (if (and (!= (`self.DigWay`) 0.0) (> (`self.Dig`) 0.03)) (set `self.DigMost` (`KismetMathLibrary.FMax` 0.0 (- (`self.DigMost`) 0.22))) (set `self.Dig` (`KismetMathLibrary.FMin` (`self.Dig`) (`self.DigMost`))))
    (set `self.DigWay` _go))
  (if (> _away 0.95) (set `self.DigMost` 1.0))
  (if (> _away 0.95) (set `self.Dig` (`KismetMathLibrary.FInterpTo_Constant` (`self.Dig`) 0.0 Dt 2.2)))
  (if (and (> (`self.Dig`) 0.02) (`self.Grounded`))
    (bind _shape (* {clamp('(/ _along 0.3)', '-1.0', '1.0')} {clamp('(/ (- 0.95 _away) 0.45)', '0.0', '1.0')}))
    (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetActorForwardVector`) (* -600.0 (`self.Dig`) _shape)) "None" true))
  ; a smaller wheel lets the car down, while the drawn wheel keeps its size and stands in the hole
  (if (> {ab('(- (`self.Dig`) (`self.DigWas`))')} 0.004)
    (set `self.DigWas` (`self.Dig`))
    (set `self.WheelNow` (- 38.5 (* 13.0 (`self.Dig`) {clamp('(/ (- 1.2 _away) 0.4)', '0.0', '1.0')})))
    (for _i (range 4) (`ChaosWheeledVehicleMovementComponent.SetWheelRadius` {mv} _i (`self.WheelNow`))))
  (set `self.StuckTime` {sf('(+ (`self.StuckTime`) Dt)', '0.0', '(and (> (`self.Dig`) 0.45) (< _away 0.8))')}))
''')
b.write(f'''
(fn `LockWheels`
  (params (Dt :type Float))
  ; a pedal pressed to the floor stops the wheels at once and the car slides on. The handbrake does it with the rear ones. With ABS the foot brake never locks them
  (bind _v (* 0.01 (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv}))) (bind _hand (`ChaosVehicleMovementComponent.GetHandbrakeInput` {mv}))
  (bind _pedal {sf(f'(`ChaosVehicleMovementComponent.GetBrakeInput` {mv})', f'(`ChaosVehicleMovementComponent.GetThrottleInput` {mv})', '(> _v 0.0)')})
  ; the way back is earlier than the way in, so the wheels do not flutter
  (set `self.Foot` (and (not (`self.Abs`)) (or (> _v 0.5) (and (< _v -0.5) (< {gear} 0))) (> _pedal {sf('0.70', '0.92', '(`self.Foot`)')})))
  (set `self.LockF` (`KismetMathLibrary.FInterpTo_Constant` (`self.LockF`) {sf('1.0', '0.0', '(`self.Foot`)')} Dt 9.0))
  (set `self.LockR` (`KismetMathLibrary.FInterpTo_Constant` (`self.LockR`) {sf('1.0', '0.0', '(or (`self.Foot`) _hand)')} Dt 11.0))
  ; how far the drawn wheels have rolled, in degrees
  (set `self.RollF` (mod (+ (`self.RollF`) (* Dt {57.2958 / 0.385:.2f} _v (- 1.0 (`self.LockF`)))) 360.0)) (set `self.RollR` (mod (+ (`self.RollR`) (* Dt {57.2958 / 0.385:.2f} _v (- 1.0 (`self.LockR`)))) 360.0)))
''')
b.write(f'''
(fn `Handling`
  (params (Dt :type Float))
  ; while the player looks at the map nobody drives: the pedals are released and the car rolls to a stop
  (if (`self.Rest`) (`ChaosVehicleMovementComponent.SetThrottleInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetBrakeInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetSteeringInput` {mv} 0.0) (`ChaosVehicleMovementComponent.SetHandbrakeInput` {mv} false))
  ; what the hand holds is what the brake does
  (if (not (`self.Rest`)) (`ChaosVehicleMovementComponent.SetHandbrakeInput` {mv} (`self.HandOn`)))
  (`self.FeelSnow` Dt) (`self.LockWheels` Dt) (`self.Motor` Dt) (`self.Digging` Dt)
  ; Unreal takes the pull of the slope away from every car slower than 16 km/h, up to 45 degrees, whatever lies under the wheels. Here only up to 12 degrees: the number is the cosine
  (if (not (`self.Honest`)) (set `self.Honest` true) (`KismetSystemLibrary.ExecuteConsoleCommand` "p.Chaos.Suspension.SlopeThreshold 0.978" null))
  (set `self.Grounded` (not (and {air})))
  ; brakes: as much as the ground takes, a little more of it in front
  ; a sliding tyre holds worse than one that just does not slide, on ice much worse. Only loose snow it pushes together in front of itself and stops a little sooner
  (bind _slide (- 1.0 (* (`self.LockF`) {mix(sf('-0.05', '0.18', '(> (`self.Deep`) 0.06)'), '0.35', '(`self.Glazed`)')})))
  (bind _bite (* 136.0 _slide {mix('(`self.BrakeMost`)', '1.8', '(`self.Glazed`)')}))
  (for _i (range 4) (`ChaosWheeledVehicleMovementComponent.SetWheelMaxBrakeTorque` {mv} _i (* _bite {sf('1.12', '0.88', '(< _i 2)')})))
  (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (bind _brake (`ChaosVehicleMovementComponent.GetBrakeInput` {mv}))
  (bind _steer (`ChaosVehicleMovementComponent.GetSteeringInput` {mv}))
  (bind _hand (`ChaosVehicleMovementComponent.GetHandbrakeInput` {mv}))
  (bind _v (* 0.01 (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})))
  ; the template damps every rotation as if the car were always in the air, which made it turn like a train
  (`PrimitiveComponent.SetAngularDamping` (`self.Mesh`) {sf('(`self.GroundDamping`)', '(`self.AirDamping`)', '(`self.Grounded`)')})
  ; on slopes above 10 degrees the tyres get the real grip of the ground, fully from 20 on: snow then carries the car up to about 22 degrees, clean concrete up to 45. The rally road is never steeper than 8
  (bind _k {clamp('(* 0.1 (- (`self.Slope`) 10.0))', '0.0', '1.0')}) (bind _steep (* _k _k (- 3.0 (* 2.0 _k))))
    ; a track driven to ice holds the car as badly as the lake does
  (bind _dry {sf('1.0', '(- 1.0 (* 0.6 (`self.Glazed`)))', '(`self.Icy`)')})
  (bind _front {grip('(`self.FrontGrip`)')}) (bind _rear {grip(sf('(`self.DriftSlide`)', '(`self.RearSlide`)', '_hand'))})
  ; a front wheel that stands still cannot steer: for the road it points almost straight on. The drawn one keeps its angle (PlaceWheel)
  (for _w (range 2) (`ChaosWheeledVehicleMovementComponent.SetWheelMaxSteerAngle` {mv} _w (* 34.0 (- 1.0 (* 0.92 (`self.LockF`))))))
  ; sliding: less grip at the back than at the front, much less with the handbrake
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 0 _front) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 1 _front)
  (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 2 _rear) (`ChaosWheeledVehicleMovementComponent.SetWheelFrictionMultiplier` {mv} 3 _rear)
  (if (`self.Grounded`)
    ; brakes and the drag of loose snow, in metres per second squared
    ; loose snow must be pushed aside: 0.7 at 10 cm, 2 at 24 cm, 3 at 34 cm. In a track that is there already only two fifths of it
    (bind _slow (+ {sf('(* 3.2 ' + clamp('_v', '-1.0', '1.0') + ')', '0.0', '(`self.Rest`)')} (* _v (+ {sf('0.0', '0.06', '(> (+ _gas _brake) 0.05)')} (* (`self.SnowDrag`) (`self.Ground`))))
      (* 11.0 (`KismetMathLibrary.MultiplyMultiply_FloatFloat` (`KismetMathLibrary.FMax` 0.0001 (`self.Deep`)) 1.2) (- 1.0 (* 0.6 (`self.Packed`))) {clamp('(* 1.5 _v)', '-1.0', '1.0')})))
    (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetActorForwardVector`) (* -100.0 _slow)) "None" true)
    ; the weight of the body leans: the nose dives under the brakes and lifts with the gas, and the car leans out of a bend. The springs carry it back
    (set `self.Lean` (`KismetMathLibrary.VInterpTo` (`self.Lean`) (`KismetMathLibrary.ClampVectorSize` (`KismetMathLibrary.LessLess_VectorRotator` (* (- (* 0.01 (`self.GetVelocity`)) (`self.LeanWas`)) (/ 1.0 (`KismetMathLibrary.FMax` 0.002 Dt))) (`self.K2_GetActorRotation`)) 0.0 10.0) Dt 9.0))
    (bind (_lx _ly _lz) (`KismetMathLibrary.BreakVector` (`self.Lean`)))
    (`PrimitiveComponent.AddTorqueInRadians` (`self.Mesh`) (+ (* (`self.GetActorRightVector`) (* -1.0 (`self.LeanPitch`) _lx)) (* (`self.GetActorForwardVector`) (* (`self.LeanRoll`) _ly))) "None" true)
    ; turning: the yaw the steering asks for, as far as the ground can give it
    (bind _angle (* _steer (- 1.0 (`self.LockF`)) {clamp(f'(- 0.6 (* 0.01265 {ab("_v")}))', '0.17', '0.6')}))
    (bind _limit (/ (* (`self.TurnGrip`) (- 1.0 (* 0.28 (`self.Glazed`))) {sf('1.75', '1.0', '_hand')}) (`KismetMathLibrary.FMax` 8.0 {ab('_v')})))
    (bind _want {clamp('(/ (* _v (`KismetMathLibrary.Tan` _angle)) 2.2)', '(* -1.0 _limit)', '_limit')})
    (bind (_wx _wy _wz) (`KismetMathLibrary.BreakVector` (`PrimitiveComponent.GetPhysicsAngularVelocityInRadians` (`self.Mesh`) "None")))
    (if (> {ab('_v')} 0.8)
      (`PrimitiveComponent.AddTorqueInRadians` (`self.Mesh`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* (`self.TurnForce`) (- _want _wz))) "None" true)))
  (set `self.LeanWas` (* 0.01 (`self.GetVelocity`)))
  ; a firm stop: the car stays put without any pedal. Brakes held to a standstill keep it there: for reverse the pedal must be let go and pressed again. On a slope above 12 degrees it needs the brake or the handbrake, and the ground must be able to hold it
  (bind _braked (or _hand (> _brake 0.05))) (bind _holds (> (`self.Hold`) (`KismetMathLibrary.DegTan` (`self.Slope`))))
  (bind _still (< {ab('_v')} 0.45))
  (if (< _brake 0.05) (set `self.Pressed0` false) (elif (> _v 0.6) (set `self.Pressed0` true)))
  (set `self.Held` (and _still (`self.Grounded`) _holds (or _braked (< (`self.Slope`) 12.0)) (or _hand (and (< _gas 0.05) (or (< _brake 0.05) (`self.Pressed0`))))))
  ; locked wheels alone let a car creep down, so while it stands on a steeper slope the pull is taken away here
  (bind (_nx _ny _nz) (`KismetMathLibrary.BreakVector` (`self.Normal`)))
  (if (and (`self.Held`) (> (`self.Slope`) 12.0)) (`PrimitiveComponent.AddForce` (`self.Mesh`) (- (0.0 0.0 981.0) (* (`self.Normal`) (* 981.0 _nz))) "None" true))
  ; snow too steep to stand on: with locked wheels the car digs in and slides down slowly
  (bind _speed (`KismetMathLibrary.VSize` (`self.GetVelocity`)))
  (if (and (`self.Grounded`) (not _holds) _braked (< (`self.Hold`) 1.0)) (`PrimitiveComponent.AddForce` (`self.Mesh`) (* (`self.GetVelocity`) (* -1.0 (`KismetMathLibrary.FMin` 3.0 (/ 340.0 (`KismetMathLibrary.FMax` 1.0 _speed))))) "None" true))
  (`ChaosVehicleMovementComponent.SetParked` {mv} (`self.Held`)))
''')
b.finish(GroundDamping=0.4, AirDamping=1.6, EnginePower=150.0, DigMost=1.0, LeanPitch=0.5, LeanRoll=1.2, WheelNow=38.5, TurnForce=6.0, TurnGrip=11.5, SnowDrag=0.05, RearSlide=3.3, DriftSlide=2.25, FrontGrip=3.25)
# the controller moves the pedals and the wheel at the speeds of the settings, so the engine's own delays are switched off
niva = EAL.load_asset(f'{ROOT}/Blueprints/BP_Niva'); m = unreal.get_default_object(unreal.load_object(None, f'{ROOT}/Blueprints/BP_Niva.BP_Niva_C')).get_component_by_class(unreal.ChaosWheeledVehicleMovementComponent)
for n in ('throttle_input_rate', 'brake_input_rate', 'steering_input_rate'): r = m.get_editor_property(n); r.import_text('(RiseRate=1000.0,FallRate=1000.0,InputCurveFunction=LinearFunction)'); m.set_editor_property(n, r)
EAL.save_loaded_asset(niva, False); print('steering', m.get_editor_property('steering_input_rate').export_text()[:80])
