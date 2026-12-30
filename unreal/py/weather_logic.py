"""Snowfall, piling snow, and evening or night. E: snowstorm, T: night."""
from bp import *
b = Bp('BP_Weather'); MPC = f'"{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar"'; RT = f'"{ROOT}/Materials/RT_Tracks.RT_Tracks"'
b.var('Boolean', 'WantStorm', 'WantNight'); b.var('Float', 'SkyWait', 'SkyAge', 'StormNow', 'NightNow', 'Depth', 'FillWait', 'FillAmount'); b.var('MaterialInstanceDynamic Object Reference', 'Fill')
b.fn('Snowfall', 'Light')
WANT = lambda n: f'(`KismetMathLibrary.SelectFloat` 1.0 0.0 (`self.{n}`))'
CHANGING = f'(or (> (`KismetMathLibrary.Abs` (- (`self.NightNow`) {WANT("WantNight")})) 0.001) (> (`KismetMathLibrary.Abs` (- (`self.StormNow`) {WANT("WantStorm")})) 0.01))'
mix = lambda a, c, k: f'(`KismetMathLibrary.Lerp` {a} {c} {k})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'
put = lambda n, v: f'(`KismetMaterialLibrary.SetScalarParameterValue` {MPC} "{n}" {v})'
b.write(f'''
(fn `Snowfall`
  (params (Dt :type Float))
  (set `self.StormNow` (`KismetMathLibrary.FInterpTo` (`self.StormNow`) {sf('1.0', '0.0', '(`self.WantStorm`)')} Dt 0.7))
  ; the game's numbers: 24 cm at most, 2.7 mm a second in a full storm, settles in eight minutes
  (bind _fall (* Dt {sf('(* 0.0027 (`self.StormNow`))', '-0.0005', '(> (`self.StormNow`) 0.05)')}))
  (set `self.Depth` (`KismetMathLibrary.FClamp` (+ (`self.Depth`) _fall) 0.0 0.24))
  {put('Storm', '(`self.StormNow`)')} {put('SnowDepth', '(`self.Depth`)')}
  (`SceneComponent.K2_SetWorldLocation` (`self.Flakes`) (`PlayerCameraManager.GetCameraLocation` (`GameplayStatics.GetPlayerCameraManager` 0)) false false)
  (`SceneComponent.SetVisibility` (`self.Flakes`) (> (`self.StormNow`) 0.01) false)
  ; new snow slowly fills the old wheel marks
  (set `self.FillWait` (+ Dt (`self.FillWait`)))
  (set `self.FillAmount` (+ (`self.FillAmount`) (`KismetMathLibrary.FMax` 0.0 (/ _fall (+ 0.1 (`self.Depth`))))))
  (if (> (`self.FillWait`) 1.0)
    (set `self.FillWait` 0.0)
    (if (> (`self.FillAmount`) 0.002)
      (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Fill`) "Amount" (`self.FillAmount`))
      (set `self.FillAmount` 0.0)
      (`KismetRenderingLibrary.DrawMaterialToRenderTarget` {RT} (`self.Fill`)))))

(fn `Light`
  (params (Dt :type Float))
  (set `self.NightNow` (`KismetMathLibrary.FInterpTo_Constant` (`self.NightNow`) {sf('1.0', '0.0', '(`self.WantNight`)')} Dt 0.35))
  (bind _n (* (`self.NightNow`) (`self.NightNow`) (- 3.0 (* 2.0 (`self.NightNow`))))) (bind _s (`self.StormNow`))
  {put('Night', '_n')}
  (`SceneComponent.SetVisibility` (`self.Sun`) (< _n 0.995) false) (`SceneComponent.SetVisibility` (`self.Moon`) (> _n 0.005) false)
  ; the sky light is refreshed only while the sky changes, not every frame
  (set `self.SkyWait` (+ Dt (`self.SkyWait`)))
  (set `self.SkyAge` {sf('0.0', '(+ Dt (`self.SkyAge`))', CHANGING)})
  (if (and (> (`self.SkyWait`) 0.4) (< (`self.SkyAge`) 1.6))
    (set `self.SkyWait` 0.0)
    (`SkyLightComponent.RecaptureSky` (`self.SkyFill`)))
  (`LightComponent.SetIntensity` (`self.Sun`) (* 9.0 (* (- 1.0 _n) (- 1.0 (* 0.88 _s)))))
  (`LightComponent.SetIntensity` (`self.Moon`) (* 0.055 (* _n (- 1.0 (* 0.8 _s)))))
  (`SkyLightComponent.SetIntensity` (`self.SkyFill`) {mix('1.0', '1.6', '_n')})
  (`ExponentialHeightFogComponent.SetFogDensity` (`self.Fog`) {mix('0.010', '0.075', '_s')})
  (`ExponentialHeightFogComponent.SetFogHeightFalloff` (`self.Fog`) {mix('0.06', '0.012', '_s')}))

(event `self.ReceiveBeginPlay`
  (set `self.Fill` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{ROOT}/Materials/M_BrushClear.M_BrushClear")))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`self.Snowfall` DeltaSeconds)
  (`self.Light` DeltaSeconds))
(event `Key|E` :consume false (:`Pressed` (set `self.WantStorm` (not (`self.WantStorm`)))))
(event `Key|T` :consume false (:`Pressed` (set `self.WantNight` (not (`self.WantNight`)))))
''')
b.finish(auto_receive_input=unreal.AutoReceiveInput.PLAYER0)
