"""The test ground: its own level with ramps, snow lanes, a bumpy road and a dark hall, and BP_TestGround, which measures the car. The models and all sizes come from testground.js (export.mjs ... test).
Run after car_logic.py, cabin_life.py and level.py, before atlas.py and ui.py. Parts: import, materials, meshes, meter, level."""
STEPS = globals().get('STEPS', ('import', 'materials', 'meshes', 'meter', 'level'))
import math
from mat import *
from bp import *
import bring
X = layout('test'); C = X['test']; MESH, MATS = f'{ROOT}/Meshes', f'{ROOT}/Materials'; MAP = f'{ROOT}/Maps/TestGround'; tools = unreal.AssetToolsHelpers.get_asset_tools()
SOLID = [n for n in X['meshes'] if n.startswith(('SM_Test_Field', 'SM_Test_Clean', 'SM_Test_Snow', 'SM_Test_Props'))]
def asset(name, folder, klass, factory): p = f'{ROOT}/{folder}/{name}'; return EAL.load_asset(p) if EAL.does_asset_exist(p) else tools.create_asset(name, f'{ROOT}/{folder}', klass, factory)
def stuff(mi, pm): mi.set_editor_property('override_phys_material', True); mi.set_editor_property('phys_material', EAL.load_asset(f'{MATS}/{pm}')) # without the first one an instance keeps its parent's

if 'import' in STEPS:
    bring.textures(X['textures'], list(X['textures'])); o = EAL.load_asset(f'{ROOT}/Textures/T_MapTest')
    for k, v in dict(virtual_texture_streaming=False, never_stream=True).items(): o.set_editor_property(k, v)
    EAL.save_loaded_asset(o, False); bring.meshes(list(X['meshes']))

if 'materials' in STEPS:
    for n, fr in (('PM_Clean', 0.72), ('PM_Snow5', 0.62), ('PM_Snow24', 0.62)): # what the car makes of them: FEEL in car_sound.py
        pm = asset(n, 'Materials', unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew()); pm.set_editor_property('friction', fr); pm.set_editor_property('static_friction', fr); pm.set_editor_property('restitution', 0.05); EAL.save_loaded_asset(pm, False)
    from snow_mat import snow
    m = snow('M_TestSnow', False, test=True); m.set_editor_property('phys_material', EAL.load_asset(f'{MATS}/PM_Snow')); EAL.save_loaded_asset(m, False)
    for n in ('5', '24'):
        mi = asset(f'MI_TestSnow{n}', 'Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(mi, m); stuff(mi, f'PM_Snow{n}'); ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
    # concrete, and old asphalt where uv1.x is 1: slabs with joints, stains and hair cracks. A storm covers it
    m = Mat('M_TestClean', tangent_space_normal=True)
    k = m.code(NOISE + '''float2 p = UV0; float old = saturate(UV1.x), n1 = S.fbm(p * 0.11), n2 = S.fbm(p * 0.9 + n1 * 2.0), grain = lerp(0.5, S.noise(p * 61.0), smoothstep(22.0, 4.0, Dist)), px = Dist * 0.0012;
float2 g = abs(frac(p / 6.0 + 0.5) - 0.5) * 6.0; float joint = (1.0 - smoothstep(0.008 + px * 0.5, 0.022 + px, min(g.x, g.y))) * (1.0 - old) * smoothstep(160.0, 40.0, Dist); float2 slab = floor(p / 6.0 + 0.5);
float3 c = lerp(float3(0.255, 0.250, 0.240) * (0.86 + 0.20 * S.hash(slab)), float3(0.070, 0.072, 0.076), old) * (0.74 + 0.36 * n2 + 0.16 * n1) * (0.86 + 0.28 * grain);
float stain = smoothstep(0.55, 0.78, S.fbm(p * 0.23 + 7.0)); c *= 1.0 - 0.28 * stain; float a = S.fbm(p * 0.55 + 3.0), crack = (1.0 - smoothstep(0.0, 0.006 + px * 0.12, abs(a - 0.5))) * smoothstep(0.52, 0.62, S.fbm(p * 0.13 + 21.0)) * smoothstep(70.0, 20.0, Dist); c *= (1.0 - 0.75 * joint) * (1.0 - 0.55 * crack);
float damp = smoothstep(0.50, 0.72, n1) * 0.7, up = saturate(normalize(N).z); c *= 1.0 - 0.32 * damp; Rough = lerp(0.88, 0.52, damp);
float dust = smoothstep(0.62, 0.80, S.fbm(p * float2(0.16, 0.42) + 11.0)) * 0.30 * up, cover = smoothstep(0.35, 0.65, up) * saturate(smoothstep(0.004, 0.06, Depth) * (0.75 + 0.5 * n2)); cover = max(cover, max(dust, 0.75 * S.blown(P.xy, Time, Storm) * up * smoothstep(160.0, 60.0, Dist))); c = lerp(c, float3(0.80, 0.85, 0.93) * (0.88 + 0.16 * n2), cover); Rough = lerp(Rough, 0.92, cover); return c;''', 3,
        dict(UV0=m.uv(0), UV1=m.uv(1), P=m.metres(), Time=m.node('Time'), Storm=m.world('Storm'), N=m.node('VertexNormalWS'), Dist=m.scaled(m.node('PixelDepth')), Depth=m.world('SnowDepth')), dict(Rough=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.4)); m.m.set_editor_property('phys_material', EAL.load_asset(f'{MATS}/PM_Clean')); m.done([unreal.MaterialUsage.MATUSAGE_NANITE])
    m = Mat('M_TestNum', blend_mode=unreal.BlendMode.BLEND_MASKED); t = m.node('TextureSample', texture=EAL.load_asset(f"{ROOT}/Textures/{X['materials']['test_num']['map']}")) # numbers painted on the concrete: only the digits stay
    m.set(MP.MP_BASE_COLOR, m.vector('Paint', (0.62, 0.58, 0.46, 1))); m.set(MP.MP_OPACITY_MASK, m.code('return (T.r - 0.36) / 0.57;', 1, dict(T=(t, 'RGB')))); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.75)); m.done([unreal.MaterialUsage.MATUSAGE_NANITE])
    for n, d in X['materials'].items():
        if n in ('test_snow', 'test_snow5', 'test_snow24', 'test_clean', 'test_num'): continue
        mi = instance(n, d)
        if n in ('test_kerb', 'test_wall'): stuff(mi, 'PM_Clean'); EAL.save_loaded_asset(mi, False)

if 'meshes' in STEPS:
    PICK = dict(test_snow='M_TestSnow', test_snow5='MI_TestSnow5', test_snow24='MI_TestSnow24', test_clean='M_TestClean', test_num='M_TestNum'); sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in X['meshes']:
        o = EAL.load_asset(f'{MESH}/{n}')
        for i, m in enumerate(o.static_materials): s = str(m.material_slot_name); o.set_material(i, EAL.load_asset(f'{MATS}/{PICK[s]}' if s in PICK else f'{MATS}/Parts/MI_{s}'))
        if n in SOLID: # the wheels roll on the very triangles that are drawn
            s = o.get_editor_property('nanite_settings'); s.set_editor_property('enabled', True); s.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.RELATIVE_ERROR); s.set_editor_property('fallback_relative_error', 0.0); sub.set_nanite_settings(o, s, apply_changes=True)
            o.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if n == 'SM_Test_Cone': sub.remove_collisions(o); sub.add_simple_collisions(o, unreal.ScriptCollisionShapeType.NDOP26)
        EAL.save_loaded_asset(o, False)
    print('meshes', len(X['meshes']))

NIVA = f'{ROOT}/Blueprints/BP_Niva'
if 'meter' in STEPS:
    blueprint('BP_TestGround', unreal.Actor); b = Bp('BP_TestGround'); b.var(f'{NIVA} Object Reference', 'Niva'); b.var('Boolean', 'BrakeOn', 'Running', 'Dressed'); b.var('Float', 'Kmh', 'Slope', 'Slip', 'BrakeFrom', 'BrakeTo', 'BrakeWay', 'RunTime', 'Sprint', 'Top', 'TopX'); b.var('Vector Structure', 'LastAt'); b.fn('PutCar', 'Home', 'Measure')
    N = lambda n: f'(`{NIVA}.{n}` (`self.Niva`))'; MV = N('Chaos Wheeled Vehicle Movement Component'); BODY = N('Mesh'); at = '(`Actor.K2_GetActorLocation` (`self.Niva`))'; sp = C['spawn']
    wheel = lambda i: f'(* 38.5 (`ChaosVehicleWheel.GetWheelAngularVelocity` (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {MV}) {i})))'
    most = lambda a, c: f'(`KismetMathLibrary.FMax` {a} {c})'
    b.write(f'''
(fn `PutCar`
  (params (At :type "Vector Structure") (Yaw :type Float) (Speed :type Float))
  ; the car stands there at once, on its wheels, with this speed (km/h). The marks it made stay where they are
  (if (`KismetSystemLibrary.IsValid` (`self.Niva`))
    (`Actor.K2_SetActorLocationAndRotation` (`self.Niva`) At {rotm('0.0', '0.0', 'Yaw')} false true)
    (`PrimitiveComponent.SetPhysicsLinearVelocity` {BODY} (* (`KismetMathLibrary.GetForwardVector` {rotm('0.0', '0.0', 'Yaw')}) (/ Speed 0.036)) false "None")
    (`PrimitiveComponent.SetPhysicsAngularVelocityInDegrees` {BODY} (0.0 0.0 0.0) false "None")
    (set `{NIVA}.LastMark` (`self.Niva`) (`|MakeArray` (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0) (0.0 0.0 -999.0)))
    (if (> (`KismetArrayLibrary.Array_Length` {N('WheelPack')}) 3) (for _i (range 4) (`KismetArrayLibrary.Array_Set` {N('WheelPack')} _i 0.0 true) (`KismetArrayLibrary.Array_Set` {N('WheelCell')} _i 0 true)))
    (set `{NIVA}.HandLatch` (`self.Niva`) false) (set `self.BrakeOn` false) (set `self.Running` false) (set `self.Sprint` 0.0) (set `self.Top` 0.0) (set `self.TopX` 0.0)))
(fn `Home`
  (`self.PutCar` {vec(sp['x'] * 100, sp['z'] * 100, 12.0)} {math.degrees(sp['heading']):.2f} 0.0))
(fn `Measure`
  (params (Dt :type Float))
  (bind _v (* 0.036 (`KismetMathLibrary.Abs` (`ChaosVehicleMovementComponent.GetForwardSpeed` {MV})))) (set `self.Kmh` _v)
  (set `self.Slope` (`KismetMathLibrary.FInterpTo` (`self.Slope`) {N('Slope')} Dt 9.0))
  ; how much faster the fastest wheel turns than the car moves, in percent of its own speed
  (bind _turn {most(most(ab(wheel(0)), ab(wheel(1))), most(ab(wheel(2)), ab(wheel(3))))}) (bind _road {ab(f'(`ChaosVehicleMovementComponent.GetForwardSpeed` {MV})')})
  (set `self.Slip` (`KismetMathLibrary.FInterpTo` (`self.Slip`) {sf(clamp('(* 100.0 (/ (- _turn _road) (`KismetMathLibrary.FMax` 1.0 _turn)))', '0.0', '100.0'), '0.0', '(> (- _turn _road) 25.0)')} Dt 8.0))
  ; and what the ground did not take from the engine
  (set `self.Slip` (`KismetMathLibrary.FMax` (`self.Slip`) (/ (* 100.0 {N('Spin')}) (+ 1.0 {N('Spin')}))))
  ; the way from the first touch of a brake until the car stands or the brake is let go
  ; the S key slows a car that rolls forward and drives one that rolls back, so the direction counts
  (bind _ahead (`ChaosVehicleMovementComponent.GetForwardSpeed` {MV}))
  (bind _stop (or (and (> _ahead 0.0) (> (`ChaosVehicleMovementComponent.GetBrakeInput` {MV}) 0.3)) (and (< _ahead 0.0) (> (`ChaosVehicleMovementComponent.GetThrottleInput` {MV}) 0.3)) (`ChaosVehicleMovementComponent.GetHandbrakeInput` {MV})))
  (if (`self.BrakeOn`)
    (set `self.BrakeWay` (+ (`self.BrakeWay`) (* 0.01 (`KismetMathLibrary.VSize` (- {at} (`self.LastAt`)))))) (set `self.BrakeTo` {sf('0.0', '(`self.Kmh`)', '(< (`self.Kmh`) 1.0)')})
    (if (or (not _stop) (< (`self.Kmh`) 1.0)) (set `self.BrakeOn` false))
    (elif (and _stop (> (`self.Kmh`) 10.0)) (set `self.BrakeOn` true) (set `self.BrakeFrom` (`self.Kmh`)) (set `self.BrakeTo` (`self.Kmh`)) (set `self.BrakeWay` 0.0)))
  (set `self.LastAt` {at})
  ; 0 to 60: the clock starts when a standing car begins to move and is thrown away when the driver lets go
  (if (< (`self.Kmh`) 0.8) (set `self.Running` true) (set `self.RunTime` 0.0)
    (elif (`self.Running`)
      (set `self.RunTime` (+ Dt (`self.RunTime`)))
      (if (< (`ChaosVehicleMovementComponent.GetThrottleInput` {MV}) 0.05) (set `self.Running` false)
        (elif (>= (`self.Kmh`) 60.0) (set `self.Sprint` (`self.RunTime`)) (set `self.Running` false)))))
  ; for the tests: how high and how far the car came
  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` (* 0.01 {at}))) (if (> _z (`self.Top`)) (set `self.Top` _z)) (if (> _x (`self.TopX`)) (set `self.TopX` _x)))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (not (`KismetSystemLibrary.IsValid` (`self.Niva`))) (set `self.Niva` (cast `{NIVA}` (`GameplayStatics.GetPlayerPawn` 0)))
    (else
      ; the telephone shows this place, not the valley
      (if (not (`self.Dressed`)) (set `self.Dressed` true) (`PrimitiveComponent.SetMaterialByName` {N('ItemPhone')} "item_screen" "{MATS}/M_PhoneTest.M_PhoneTest"))
      (`self.Measure` DeltaSeconds))))
; for climb.mjs in test builds: the car stands (or already drives) before a ramp, on a ramp, or anywhere
(event `At`
  (params (AtX :type Float) (AtY :type Float) (AtZ :type Float) (Speed :type Float))
  (`self.PutCar` (`KismetMathLibrary.MakeVector` (* 100.0 AtX) (* 100.0 AtY) (* 100.0 AtZ)) 0.0 Speed))
(event `On`
  (params (AtX :type Float) (AtY :type Float) (AtZ :type Float) (Up :type Float))
  (`self.PutCar` (`KismetMathLibrary.MakeVector` (* 100.0 AtX) (* 100.0 AtY) (* 100.0 AtZ)) 0.0 0.0)
  (if (`KismetSystemLibrary.IsValid` (`self.Niva`)) (`Actor.K2_SetActorRotation` (`self.Niva`) {rotm('0.0', 'Up', '0.0')} true)))
(event `Key|R` (:`Pressed` _)) ; the controller calls Home
''')
    b.finish(auto_receive_input=unreal.AutoReceiveInput.PLAYER0)

if 'level' in STEPS:
    les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem); cls = lambda n: unreal.load_object(None, f'{ROOT}/Blueprints/{n}.{n}_C')
    if EAL.does_asset_exist(MAP): les.load_level(MAP); eas.destroy_actors([a for a in eas.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
    else: les.new_level(MAP)
    def put(name, folder, loc=(0, 0, 0), yaw=0.0, label=None):
        a = eas.spawn_actor_from_object(EAL.load_asset(f'{MESH}/{name}'), unreal.Vector(*loc), unreal.Rotator(0, 0, yaw)); a.set_actor_label(label or name); a.set_folder_path(folder); return a
    for n in sorted(X['meshes']):
        if n == 'SM_Test_Cone': continue
        c = put(n, 'Ground' if 'Field' in n else 'Test').static_mesh_component
        if n not in SOLID: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', False)
    c = put('SM_FarHills', 'Ground').static_mesh_component; c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', False)
    put(f'SM_House_{C["house"]["index"]}', 'Test', (C['yard']['x'] * 100, C['yard']['z'] * 100, C['house']['y'] * 100), 90, 'House')
    for i, q in enumerate(C['cones']): # they fall over when the car hits them
        a = put('SM_Test_Cone', 'Cones', (q['x'] * 100, q['z'] * 100, 1), label=f'Cone {i}'); c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_collision_profile_name('PhysicsActor'); c.set_simulate_physics(True); c.set_mass_override_in_kg('None', 2.5, True)
    for x, z in ((-206, -60), (-206, 60), (50, -80), (50, 80), (110, -80), (110, 80)):
        put('SM_Pole', 'Test', (x * 100, z * 100, 0)).static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for v in (0, 1): # the same kinds of trees as in the valley: level.py made them
        T = [t for i, t in enumerate(C['trees']) if i % 2 == v]; unreal.InstancedFoliageActor.add_instances(world, EAL.load_asset(f'{MESH}/FT_Pine_{v}'), [unreal.Transform(location=pos(t[:3]), rotation=rot(t[3:7]).rotator(), scale=unreal.Vector(t[7], t[9], t[8])) for t in T]); print('trees', len(T))
    sp = C['spawn']; eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(sp['x'] * 100, sp['z'] * 100, 60), unreal.Rotator(0, 0, math.degrees(sp['heading'])))
    eas.spawn_actor_from_class(cls('BP_Weather'), unreal.Vector(0, 0, 3000)).set_actor_label('Weather'); eas.spawn_actor_from_class(cls('BP_TestGround'), unreal.Vector(0, 0, 0)).set_actor_label('Meter')
    world.get_world_settings().set_editor_property('default_game_mode', cls('BP_SnowCarGameMode')); print('saved', les.save_current_level(), 'actors', len(eas.get_all_level_actors()))
print('OK')
