"""Snowfall, piling snow, and evening or night. E: snowstorm, T: night."""
from bp import *
b = Bp('BP_Weather'); MPC = f'"{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar"'; RT = f'"{ROOT}/Materials/RT_Tracks.RT_Tracks"'; MEMORY = f'"{ROOT}/Materials/RT_Memory.RT_Memory"'
b.var('Boolean', 'WantStorm', 'WantNight', 'Following'); b.var('Float', 'WarmLeft', 'SkyAge', 'StormNow', 'NightNow', 'Depth', 'FillWait', 'FillAmount', 'FillFar', 'Fallen'); b.var('MaterialInstanceDynamic Object Reference', 'Fill', 'FillBig')
b.fn('Snowfall', 'Light')
ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary; bp = EAL.load_asset(f'{ROOT}/Blueprints/BP_Weather')
for h in ss.k2_gather_subobject_data_for_blueprint(bp):
    d = F.get_data(h)
    if str(F.get_variable_name(d)) == 'SkyFill': F.get_associated_object(d).set_editor_property('real_time_capture', True)
# looks that a setting blends in: no or strong motion blur, no or strong glow, a brighter or a darker picture. Their weight is set by the menu
P = Parts(bp, next(n for n in ('DefaultSceneRoot', 'Scene') if n in {str(F.get_variable_name(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(bp)}))
for n, look in dict(PostStill=dict(motion_blur_amount=0.0), PostSwift=dict(motion_blur_amount=0.8), PostDull=dict(bloom_intensity=0.0), PostGlow=dict(bloom_intensity=1.3), PostLight=dict(color_gamma=unreal.Vector4(1.35, 1.35, 1.35, 1.0)), PostDark=dict(color_gamma=unreal.Vector4(0.72, 0.72, 0.72, 1.0))).items():
    o = P.add(n, unreal.PostProcessComponent, still=False, unbound=True, priority=5.0, blend_weight=0.0); st = o.get_editor_property('settings')
    for k, v in look.items(): st.set_editor_property('override_' + k, True); st.set_editor_property(k, v)
    o.set_editor_property('settings', st)
P.save()
WARM = '(> (`self.WarmLeft`) 0.0)' # the first 0.6 seconds, and again behind the menu's preparing screen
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
  (`SceneComponent.SetVisibility` (`self.Flakes`) (or {WARM} (> (`self.StormNow`) 0.01)) false)
  ; new snow slowly fills the old wheel marks
  (set `self.FillWait` (+ Dt (`self.FillWait`)))
  (set `self.FillAmount` (+ (`self.FillAmount`) (`KismetMathLibrary.FMax` 0.0 (/ _fall (+ 0.1 (`self.Depth`))))))
  (set `self.Fallen` (+ (`self.Fallen`) (`KismetMathLibrary.FMax` 0.0 _fall)))
  (if (> (`self.FillWait`) 1.0)
    (set `self.FillWait` 0.0)
    (if (> (`self.FillAmount`) 0.002)
      (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Fill`) "Amount" (`self.FillAmount`))
      ; the big picture has only 256 steps, so it is filled rarely and in bigger portions
      (set `self.FillFar` (+ (`self.FillFar`) (`self.FillAmount`)))
      (if (> (`self.FillFar`) 0.08) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.FillBig`) "Amount" (`self.FillFar`)) (`KismetRenderingLibrary.DrawMaterialToRenderTarget` {MEMORY} (`self.FillBig`)) (set `self.FillFar` 0.0))
      (set `self.FillAmount` 0.0)
      (`KismetRenderingLibrary.DrawMaterialToRenderTarget` {RT} (`self.Fill`)))))

(fn `Light`
  (params (Dt :type Float))
  (set `self.NightNow` (`KismetMathLibrary.FInterpTo_Constant` (`self.NightNow`) {sf('1.0', '0.0', '(`self.WantNight`)')} Dt 0.35))
  (bind _n (* (`self.NightNow`) (`self.NightNow`) (- 3.0 (* 2.0 (`self.NightNow`))))) (bind _s (`self.StormNow`))
  {put('Night', '_n')}
  ; first the sun goes out, then the moon comes up: two lights with shadows at once cost twice
  (bind _sun (`KismetMathLibrary.FMax` 0.0 (- 1.0 (* 2.0 _n)))) (bind _moon (`KismetMathLibrary.FMax` 0.0 (- (* 2.0 _n) 1.0)))
  ; while the picture is still black everything is lit once: the graphics card prepares a light the first time it sees it, and that took 64 ms in the middle of the game
  (bind _only (and {WARM} (< (`self.WarmLeft`) 0.3)))
  (`SceneComponent.SetVisibility` (`self.Sun`) (and (> _sun 0.0) (not _only)) false) (`SceneComponent.SetVisibility` (`self.Moon`) (or {WARM} (> _moon 0.0)) false)
  ; the sky light follows the sky in small steps spread over many frames, and only while the sky changes. A full recapture stopped the game for 50-90 ms
  (set `self.SkyAge` {sf('0.0', '(+ Dt (`self.SkyAge`))', CHANGING)})
  (bind _follow (< (`self.SkyAge`) 1.5))
  (if (!= _follow (`self.Following`))
    (set `self.Following` _follow)
    (`KismetSystemLibrary.ExecuteConsoleCommand` (select `bool` _follow :`true` "r.SkyLight.RealTimeReflectionCapture.FreezeAfterCycles 0" :`false` "r.SkyLight.RealTimeReflectionCapture.FreezeAfterCycles 3") null))
  (`LightComponent.SetIntensity` (`self.Sun`) (* 9.0 (* _sun (- 1.0 (* 0.88 _s)))))
  (`LightComponent.SetIntensity` (`self.Moon`) (`KismetMathLibrary.FMax` {sf('0.05', '0.0', WARM)} (* 0.055 (* _moon (- 1.0 (* 0.8 _s))))))
  (`SkyLightComponent.SetIntensity` (`self.SkyFill`) {mix('1.0', '1.6', '_n')})
  ; the higher the camera flies over the map, the thinner the fog
  (bind _clear (- 1.0 (* {mix('0.55', '0.94', '_s')} (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Flight"))))
  (`ExponentialHeightFogComponent.SetFogDensity` (`self.Fog`) (* _clear {mix('0.010', '0.075', '_s')}))
  (`ExponentialHeightFogComponent.SetFogHeightFalloff` (`self.Fog`) {mix('0.06', '0.012', '_s')}))

(event `self.ReceiveBeginPlay`
  (set `self.Fill` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{ROOT}/Materials/M_BrushClear.M_BrushClear")) (set `self.FillBig` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` "{ROOT}/Materials/M_BrushClear.M_BrushClear")))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (> (`self.WarmLeft`) 0.0) (set `self.WarmLeft` (- (`self.WarmLeft`) (`KismetMathLibrary.FMin` 0.05 DeltaSeconds))))
  (`self.Snowfall` DeltaSeconds)
  (`self.Light` DeltaSeconds))
(event `BenchNight`
  ; for measuring: only the console command 'ke * BenchNight' of test builds reaches it
  (`KismetSystemLibrary.Delay` 7.0) (set `self.WantNight` true) (`KismetSystemLibrary.Delay` 6.0) (set `self.WantNight` false))
(event `Key|E` :consume false (:`Pressed` _)) ; the controller reads the keys now
(event `Key|T` :consume false (:`Pressed` _))
''')
b.finish(WarmLeft=0.6, auto_receive_input=unreal.AutoReceiveInput.PLAYER0)
