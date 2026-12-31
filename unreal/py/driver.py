"""The driver: gloves and sleeves moved bone by bone, body and foot, the parts of the cabin that live. Meshes and the grip table come from unreal/driver (export part 'driver').
STEPS can name single parts. Run after car.py and cabin.py, before car_logic.py, which calls MoveDriver every frame."""
import math
from mat import *
from bp import *
import bring
STEPS = globals().get('STEPS') or ('import', 'materials', 'parts', 'logic')
U, SM = unreal.MaterialUsage, unreal.MaterialShadingModel; D_ = layout('driver'); T = D_['driver']; BPS = f'{ROOT}/Blueprints'; tools = unreal.AssetToolsHelpers.get_asset_tools(); C = layout('car')
MESHES = ['SK_Glove', 'SK_Sleeve', 'SM_Driver_Body', 'SM_Driver_Leg']
if 'import' in STEPS: bring.textures(D_['textures'], list(D_['textures'])); bring.meshes(MESHES)
if 'materials' in STEPS:
    normal = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL; mask = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    def pic(m, n, kind=None): t = m.node('TextureSample', texture=EAL.load_asset(f'{ROOT}/Textures/{n}'), **({'sampler_type': kind} if kind else {})); return (t, 'RGB')
    # Flex: 0 open hand, 1 fist. Tone and Dye: other colours of leather. Snow: flakes lying on the back, Wet: what they leave behind
    m = Mat('M_Glove', two_sided=False); n = m.node('VertexNormalWS')
    k = m.code(NOISE + '''float3 c = Col; float lum = dot(c, float3(0.35, 0.45, 0.20)), thread = smoothstep(0.10, 0.22, lum); c = lerp(c, lerp(lum * 12.0 * Tone.rgb, c * lerp(1.0, Tone.rgb * 6.0, 0.35), thread), Dye); float3 n = normalize(lerp(N0, N1, Flex)); float r = Rgh.r;
float f = S.fbm(UV0 * 34.0), up = smoothstep(0.15, 0.75, N.z + 0.25 * n.y); float w = saturate(Wet * 1.5 - f * 0.7) * up; c *= lerp(1.0, 0.52, w); r = lerp(r, 0.24, w * 0.85); float fl = S.noise(UV0 * 1500.0) * 0.5 + S.noise(UV0 * 640.0 + 7.0) * 0.5, s = smoothstep(0.90 - 0.42 * Snow, 1.02 - 0.42 * Snow, fl * 0.75 + f * 0.45) * smoothstep(0.35, 0.85, N.z + 0.25 * n.y) * step(0.01, Snow) * 0.85; c = lerp(c, float3(0.86, 0.91, 0.97), s); Nrm = normalize(lerp(n, float3(0, 0, 1), s * 0.7)); Rough = lerp(r, 0.9, s); return c;''', 3,
        dict(Col=pic(m, 'T_Glove_C'), Rgh=pic(m, 'T_Glove_R', mask), N0=pic(m, 'T_Glove_N0', normal), N1=pic(m, 'T_Glove_N1', normal), N=n, UV0=m.uv(0), Flex=m.scalar('Flex', 1.0), Tone=m.vector('Tone', (0.03, 0.03, 0.033, 1)), Dye=m.scalar('Dye', 0.0), Snow=m.scalar('Snow', 0.0), Wet=m.scalar('Wet', 0.0)), dict(Nrm=3, Rough=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.42)); m.set(MP.MP_AMBIENT_OCCLUSION, m.code('return saturate(UV1.x);', 1, dict(UV1=m.uv(1)))); m.done([U.MATUSAGE_SKELETAL_MESH])
    m = Mat('M_Sleeve', two_sided=True); t = pic(m, 'T_Arm_C'); m.set(MP.MP_BASE_COLOR, m.code('return C * lerp(0.7, 1.0, saturate(UV1.x));', 3, dict(C=t, UV1=m.uv(1)))); m.set(MP.MP_NORMAL, pic(m, 'T_Arm_N', normal)[0], 'RGB'); m.set(MP.MP_ROUGHNESS, pic(m, 'T_Arm_R', mask)[0], 'R'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.32)); m.done([U.MATUSAGE_SKELETAL_MESH])
    # cloth and boot leather of the body, painted from the place on it
    m = Mat('M_Cloth', two_sided=True, tangent_space_normal=False); P = m.scaled(m.node('LocalPosition')); N = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL); m.link(m.node('VertexNormalWS'), N, '')
    k = m.code(NOISE + '''struct CL { SCN S; float2 at(float3 p, float3 n){ float3 a = abs(n); return a.x > a.y && a.x > a.z ? p.yz : (a.z > a.y ? p.xy : p.xz); } float h(float2 q, float twill){ float x = q.x / 0.00075, y = q.y / 0.00075; float w = lerp(sin(x * 3.14) * sin(y * 3.14), sin((x + y) * 3.14 * 0.7), twill); return w * 0.00004 + 0.0007 * S.fbm(q * 70.0) + 0.0016 * S.fbm(q * 23.0 + 4.0); } }; CL K;
float3 n = normalize(N); float2 q = K.at(L, n); float e = 0.0003; float3 t = normalize(cross(n, abs(n.z) < 0.8 ? float3(0, 0, 1) : float3(1, 0, 0))), b = cross(n, t); float h0 = K.h(q, Twill); float2 s = float2(K.h(K.at(L + t * e, n), Twill) - h0, K.h(K.at(L + b * e, n), Twill) - h0) / e; Nrm = normalize(n - (t * s.x + b * s.y) * 0.8); float f = S_fbm; return C.rgb * lerp(0.72, 1.25, f) * lerp(0.6, 1.0, saturate(UV1.x));'''.replace('S_fbm', 'K.S.fbm(q * 31.0)'), 3, dict(L=P, N=N, C=m.vector('Color', (0.015, 0.02, 0.035, 1)), Twill=m.scalar('Twill', 0.0), UV1=m.uv(1)), dict(Nrm=3))
    t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(k, t, '', 'Nrm'); m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_NORMAL, t); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.88)); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.3)); m.done([U.MATUSAGE_NANITE])
    def inst(slot, base, **k):
        path = f'{ROOT}/Materials/Parts/MI_{slot}'; mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(f'MI_{slot}', f'{ROOT}/Materials/Parts', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(mi, EAL.load_asset(f'{ROOT}/Materials/{base}'))
        for a, v in k.items(): (ML.set_material_instance_vector_parameter_value(mi, a, unreal.LinearColor(*v, 1)) if isinstance(v, tuple) else ML.set_material_instance_scalar_parameter_value(mi, a, v))
        ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
    inst('drv_glove', 'M_Glove'); inst('drv_sleeve', 'M_Sleeve'); inst('drv_buckle', 'M_Std', Color=(0.55, 0.53, 0.49), Rough=0.26, Metal=1.0); inst('drv_jacket', 'M_Cloth', Color=(0.0155, 0.0215, 0.0370), Rough=0.86); inst('drv_jeans', 'M_Cloth', Color=(0.0120, 0.0180, 0.0310), Twill=1.0, Rough=0.95); inst('drv_jeans2', 'M_Cloth', Color=(0.0120, 0.0180, 0.0310), Twill=1.0, Rough=0.95); inst('drv_boot', 'M_Cloth', Color=(0.0200, 0.0125, 0.0080), Rough=0.62, Spec=0.45)
    for n in MESHES: bring.dress(n, lambda s: EAL.load_asset(f'{ROOT}/Materials/Parts/MI_{s}'), nanite=n.startswith('SM_'))
# ---- conversions: the game's axes to Unreal's
xf = lambda a: unreal.Transform(location=pos(a[:3]), rotation=rot(a[3:7]).rotator(), scale=unreal.Vector(1, 1, 1))
if 'parts' in STEPS:
    niva = EAL.load_asset(f'{BPS}/BP_Niva'); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
    def parts(): return {str(F.get_variable_name(F.get_data(h))): (h, F.get_associated_object(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(niva)}
    P = parts()
    if 'Driver' in P: ss.delete_subobject(P['Mesh'][0], P['Driver'][0], niva); P = parts()
    def add(name, klass, parent='Mesh', **props):
        if name not in P:
            a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', P[parent][0]); a.set_editor_property('new_class', klass); a.set_editor_property('blueprint_context', niva); h, why = ss.add_new_subobject(a); ss.rename_subobject(h, unreal.Text(name)); P.update(parts())
        for a, b in props.items(): P[name][1].set_editor_property(a, b)
        return P[name][1]
    off = lambda o: (o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION), o.set_editor_property('generate_overlap_events', False))
    for s, y in (('L', -1.0), ('R', 1.0)):
        for n, a in (('Hand', 'SK_Glove'), ('Arm', 'SK_Sleeve')): off(add(n + s, unreal.PoseableMeshComponent, skinned_asset=EAL.load_asset(f'{ROOT}/Meshes/{a}'), relative_scale3d=unreal.Vector(1, y, 1), bounds_scale=4.0, cast_shadow=True, visible=False))
    M_ = lambda n: EAL.load_asset(f'{ROOT}/Meshes/{n}')
    off(add('DriverBody', unreal.StaticMeshComponent, static_mesh=M_('SM_Driver_Body'), cast_shadow=False, visible=False)); off(add('DriverLeg', unreal.StaticMeshComponent, static_mesh=M_('SM_Driver_Leg'), relative_location=pos(T['knee']), cast_shadow=False, visible=False))
    for n, mesh in (('MirrorPods', 'SM_Niva_MirrorPods'), ('MirrorStalk', 'SM_Niva_MirrorStalk'), ('Film', 'SM_Niva_Film')): off(add(n, unreal.StaticMeshComponent, static_mesh=M_(mesh), cast_shadow=n == 'MirrorPods'))
    P['Film'][1].set_editor_property('translucency_sort_priority', 5)
    cams = json.load(open(f'{IMPORT}/mirrors.json')); FLAGS = {n: False for n in ('VolumetricFog', 'LumenGlobalIllumination', 'LumenReflections', 'AmbientOcclusion', 'DistanceFieldAO', 'ScreenSpaceReflections', 'SSRTracing', 'Bloom', 'MotionBlur', 'EyeAdaptation', 'ContactShadows', 'DepthOfField', 'LensFlares', 'Vignette', 'LocalExposure', 'TemporalAA', 'ScreenSpaceAO', 'Decals', 'SkinCaching')}
    for i in range(3):
        d = C['nodes'][f'Mirror{i}']; off(add(f'Mirror{i}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Niva_Mirror{i}'), relative_location=pos(d['p']), relative_rotation=rot(d['q']).rotator(), cast_shadow=False)); q = cams[str(i)]
        o = add(f'MirrorCam{i}', unreal.SceneCaptureComponent2D, relative_location=pos(q['p']), relative_rotation=unreal.MathLibrary.make_rot_from_xz(pos(q['f']), pos(q['u'])), fov_angle=q['fov'], texture_target=EAL.load_asset(f'{ROOT}/Materials/RT_Mirror{i}'), capture_source=unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, capture_every_frame=False, capture_on_movement=False, always_persist_rendering_state=True, max_view_distance_override=-1.0)
        o.set_editor_property('override_custom_near_clipping_plane', True); o.set_editor_property('custom_near_clipping_plane', q['near'] * 100)
        L = []
        for n, v in FLAGS.items(): x = unreal.EngineShowFlagsSetting(); x.set_editor_property('show_flag_name', n); x.set_editor_property('enabled', v); L.append(x)
        o.set_editor_property('show_flag_settings', L)
    for n in ('Phone', 'Cup', 'Papers'): d = C['nodes'][f'Item{n}']; off(add(f'Item{n}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Item_{n}'), relative_location=pos(d['p']), relative_rotation=rot(d['q']).rotator(), cast_shadow=n != 'Papers'))
    unreal.BlueprintEditorLibrary.compile_blueprint(niva); EAL.save_loaded_asset(niva, False); print('parts', [n for n in P if n.startswith(('Hand', 'Arm', 'Driver', 'Mirror', 'Item', 'Film'))])

if 'logic' in STEPS:
    b = Bp('BP_Niva'); mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; MPC = f'"{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar"'
    b.var('Boolean', 'MapOn', 'Inside', 'HandOn', 'QueueJ', 'QueueK', 'QueueX', 'WantLeft', 'WantRight', 'Hazard', 'Shifted', 'Posed', 'SeatWas'); b.var('Integer', 'MirrorMode', 'CamIndex', 'LeverGear', 'LeverFrom', 'WantGear', 'MirrorTurn', 'PressJob', 'GloveColor', 'GripStyle', 'Signal', 'Beam')
    b.var('Float', 'SteerNow', 'SteerSoft', 'WheelTurn', 'Steady', 'Linger', 'LastShift', 'SinceShift', 'Home', 'LeverP', 'LeverRoll', 'LeverPitch', 'LeverWait', 'PressTime', 'LegSide', 'LegPush', 'GloveSnow', 'GloveWet', 'Km', 'Volume', 'Level', 'SwingX', 'SwingY', 'SwingVX', 'SwingVY', 'SlideX', 'SlideY', 'SlideVX', 'SlideVY', 'LookYaw', 'LookPitch', 'LookIdle', 'Glance', 'WipePhase', 'StormWas', 'WinLeft', 'FrostNow', 'CarSnow')
    b.var('Vector Structure', 'SpeedWas', 'Accel'); b.var('Array of Transform Structure', 'RimHand', 'RimFingers', 'Poses', 'Targets', 'SnapL', 'SnapR', 'BonesL', 'BonesR'); b.var('Array of Name', 'BoneNames'); b.var('Transform Structure', 'Aim', 'Finger')
    b.var('MaterialInstanceDynamic Object Reference', 'GloveL', 'GloveR')
    for s in 'LR': b.var('Float', f'Th{s}', f'Go{s}', f'Time{s}', f'Loose{s}', f'Flex{s}'); b.var('Integer', f'Job{s}'); b.var('Transform Structure', f'From{s}', f'Now{s}')
    b.fn('RimAt', 'FingerAt', 'SendL', 'SendR', 'TurnL', 'TurnR', 'HoldL', 'HoldR', 'SleeveL', 'SleeveR', 'MoveWheel', 'MoveLever', 'MoveJobs', 'MoveFeet', 'MoveItems', 'MoveMirrors', 'MoveFaces', 'LookAround', 'MoveDriver', 'StartDriver', 'AskGear', 'AskPress', 'ApplyGlove')
    sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'; soft = lambda lo, hi, x: f'(`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 {clamp(f"(/ (- {x} {lo}) {hi - lo:.4f})", "0.0", "1.0")} 2.0)'
    rotm = lambda r, p, y: f'(`KismetMathLibrary.MakeRotator` {r} {p} {y})'; vec = lambda *a: f'(`KismetMathLibrary.MakeVector` {" ".join(str(x) for x in a)})'; I = lambda n: f'(`KismetMathLibrary.Conv_IntToDouble` {n})'; TL = lambda a, c, t: f'(`KismetMathLibrary.TLerp` {a} {c} {t} "QuatInterp")'; at = lambda arr, i: f'(`KismetArrayLibrary.Array_Get` (`self.{arr}`) {i})'
    LO, STEP, ROWS_ = T['rim']['from'], T['rim']['step'], len(T['rim']['table']); SIDE = abs(T['side']) * 100; HOME = 1.30
    # where a hand may be on the rim, from twelve o'clock towards its own side: driver/steer.mjs reads these numbers and checks that the arms never touch
    RULES = dict(home=1.30, top=0.60, low=2.25, drop=2.00, reach=0.75, alone=0.00, side=0.88, wait=1.10, free=1.20)
    b.write(f'''
(fn `RimAt`
  (params (A :type Float))
  ; the hand on the rim, A from twelve o'clock towards its own side, in right-hand space with the wheel in the middle of the car
  (bind _x {clamp(f"(/ (- A {LO}) {STEP})", "0.0", f"{ROWS_ - 1.001}")}) (bind _i (`KismetMathLibrary.FFloor` _x))
  (set `self.Aim` {TL(at("RimHand", "_i"), at("RimHand", "(+ 1 _i)"), "(- _x " + I("_i") + ")")}))
(fn `FingerAt`
  (params (Bone :type Integer) (Job :type Integer) (A :type Float) (Loose :type Float))
  ; one finger bone: on the rim it follows the table, elsewhere it has the shape of the thing that is held. A loose hand lets the rim slip
  (if (== Job 0)
    (bind _x {clamp(f"(/ (- A {LO}) {STEP})", "0.0", f"{ROWS_ - 1.001}")}) (bind _i (`KismetMathLibrary.FFloor` _x))
    (set `self.Finger` {TL(at("RimFingers", "(+ Bone (* 15 _i))"), at("RimFingers", "(+ Bone (* 15 (+ 1 _i)))"), "(- _x " + I("_i") + ")")})
    (if (> Loose 0.01) (set `self.Finger` {TL("(`self.Finger`)", at("Poses", "(+ 30 Bone)"), "(* 0.17 Loose)")}))
    (else (set `self.Finger` {at("Poses", "(+ Bone (* 15 (- Job 1)))")}))))
''')
    # poses are stored as lever, brake, open, point; jobs are 0 rim, 1 lever, 2 handbrake, 3 press. Press uses the fourth pose
    for s, sign in (('L', -1), ('R', 1)):
        zc = SIDE if s == 'L' else -SIDE; o = 'R' if s == 'L' else 'L'; home = '(* -1.0 (`self.Home`))' if s == 'L' else '(`self.Home`)'; out = lambda v: f'(- 0.0 {v})' if s == 'L' else v
        b.write(f'''
(fn `Send{s}`
  (params (Job :type Integer) (Th :type Float) (Time :type Float))
  ; the hand leaves whatever it holds and goes somewhere else
  (set `self.From{s}` (`self.Now{s}`)) (set `self.Snap{s}` (`self.Bones{s}`))
  (set `self.Job{s}` Job) (set `self.Go{s}` 0.0) (set `self.Time{s}` Time) (if (== Job 0) (set `self.Th{s}` Th)))
(fn `Turn{s}`
  (params (Dw :type Float) (Dt :type Float))
  ; how this hand works the wheel. Each hand keeps to its own half, so the arms never cross: it travels with the rim, and at the end of its reach it takes a new hold
  ; while the other one holds the side or the bottom, or lets the rim slip through the palm
  (if (and (== (`self.Job{s}`) 0) (>= (`self.Go{s}`) 1.0))
    (bind _a {out(f"(`self.Th{s}`)")}) (bind _b {'(`self.ThR`)' if s == 'L' else '(- 0.0 (`self.ThL`))'}) (bind _da {out('Dw')})
    (bind _alone (or (!= (`self.Job{o}`) 0) (< (`self.Go{o}`) 1.0))) (bind _more (> {ab("(- (`self.WheelTurn`) (`self.SteerNow`))")} 0.45))
    (bind _near {sf(RULES['alone'], sf(RULES['wait'], RULES['top'], f"(and (< (`self.Go{o}`) 1.0) (< _b {RULES['side']}))"), f"(!= (`self.Job{o}`) 0)")}) (bind _next (+ _a _da))
    (if (and (not _alone) (< _a {RULES['top'] - 0.06:.2f}))
      ; it steered alone and went over the top: the other hand is back, so it leaves the middle
      (`self.Send{s}` 0 {home} 0.30)
      (elif (and (not _alone) (< _a {RULES['side']}) (< _b {RULES['side']}) (<= _a _b))
        ; never both hands high up: the higher one goes down
        (`self.Send{s}` 0 {sf(out(RULES['drop']), home, '(and (< _da 0.0) _more)')} 0.27)
      (elif (and (< {ab("(`self.WheelTurn`)")} 0.25) (> {ab("(`self.SteerNow`)")} 0.12))
        ; the driver lets go: the wheel runs back through the palms by itself
        (set `self.Loose{s}` (`KismetMathLibrary.FInterpTo` (`self.Loose{s}`) 1.0 Dt 14.0)) (set `self.Th{s}` (`KismetMathLibrary.FInterpTo` (`self.Th{s}`) {home} Dt 5.0))
      (elif (or (and (> _da 0.0) (> _next {RULES['low']})) (and (< _da 0.0) (< _next _near)))
        (if (and (not _alone) _more (or (< _da 0.0) (> _b {RULES['free']})))
          (`self.Send{s}` 0 {sf(out(RULES['reach']), out(RULES['drop']), '(> _da 0.0)')} 0.27)
          (else (set `self.Loose{s}` (`KismetMathLibrary.FInterpTo` (`self.Loose{s}`) 1.0 Dt 20.0)) (set `self.Th{s}` (`KismetMathLibrary.FInterpTo` (`self.Th{s}`) {out(clamp('_a', '_near', RULES['low']))} Dt 12.0))))
      (else
        (set `self.Loose{s}` (`KismetMathLibrary.FInterpTo` (`self.Loose{s}`) 0.0 Dt 10.0)) (set `self.Th{s}` (+ (`self.Th{s}`) Dw))
        ; in a long bend or on a straight the hands go back to nine and three, one after the other
        (if (and (> (`self.Steady`) {0.45 if s == 'R' else 0.75}) (> {ab(f"(- (`self.Th{s}`) {home})")} 0.30) (not _alone)) (`self.Send{s}` 0 {home} 0.42)))))))))
(fn `Hold{s}`
  (params (Dt :type Float))
  (set `self.Go{s}` (`KismetMathLibrary.FMin` 1.0 (+ (`self.Go{s}`) (/ Dt (`KismetMathLibrary.FMax` 0.05 (`self.Time{s}`))))))
  (bind _job (`self.Job{s}`)) (bind _a {out(f"(`self.Th{s}`)")})
  (if (== _job 0) (`self.RimAt` _a) (set `self.Aim` (`KismetMathLibrary.MakeTransform` (+ (`KismetMathLibrary.TransformLocation` (`self.Aim`) (0.0 0.0 0.0)) (0.0 {zc} 0.0)) (`KismetMathLibrary.TransformRotation` (`self.Aim`) (struct :`Yaw` 0)) (1.0 1.0 1.0))))
''' + (f'''  (if (== _job 1) (set `self.Aim` (`KismetMathLibrary.ComposeTransforms` {at("Targets", "0")} (`SceneComponent.GetRelativeTransform` (`self.Lever`)))))
  (if (== _job 2) (set `self.Aim` (`KismetMathLibrary.ComposeTransforms` {at("Targets", "1")} (`SceneComponent.GetRelativeTransform` (`self.HandbrakeLever`)))))
  (if (== _job 3) (set `self.Aim` {at("Targets", "(+ 2 (`self.PressJob`))")}))
''' if s == 'R' else '') + f'''  (bind _go (`self.Go{s}`))
  (if (< _go 1.0)
    (bind _t (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 _go 2.0)) (bind _lift (`KismetMathLibrary.Sin` (* 3.14159 _t)))
    (set `self.Aim` {TL(f"(`self.From{s}`)", "(`self.Aim`)", "_t")})
    ; over the rim or up from the lever in an arc, never straight through things
    (set `self.Aim` (`KismetMathLibrary.MakeTransform` (+ (`KismetMathLibrary.TransformLocation` (`self.Aim`) (0.0 0.0 0.0)) (* _lift (`KismetMathLibrary.SelectVector` (-11.0 0.0 6.0) (-3.0 0.0 5.0) (== _job 0)))) (`KismetMathLibrary.TransformRotation` (`self.Aim`) (struct :`Yaw` 0)) (1.0 1.0 1.0))))
  (set `self.Now{s}` (`self.Aim`))
  (bind (_loc _rot _scale) (`KismetMathLibrary.BreakTransform` (`self.Aim`)))
''' + (f'''  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` _loc)) (bind (_roll _pitch _yaw) (`KismetMathLibrary.BreakRotator` _rot))
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.HandL`) {vec("_x", "(- 0.0 _y)", "_z")} {rotm("(- 0.0 _roll)", "_pitch", "(- 0.0 _yaw)")} false false)
''' if s == 'L' else '''  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.HandR`) _loc _rot false false)
''') + f'''  (bind _open {sf("0.0", sf(soft(0.0, 0.32, "_go"), "(- 1.0 " + soft(0.55, 1.0, "_go") + ")", "(< _go 0.5)"), "(>= _go 1.0)")})
  (set `self.Flex{s}` (`KismetMathLibrary.FInterpTo` (`self.Flex{s}`) (- 1.0 (* 0.85 _open)) Dt 18.0))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Glove{s}`) "Flex" (`self.Flex{s}`))
  (bind _shape (select `int` _job :`0` 0 :`1` 1 :`2` 2 :`3` 4))
  (for _k (range 0 15)
    (`self.FingerAt` _k _shape _a (`self.Loose{s}`))
    (if (< _go 0.5) (set `self.Finger` {at(f"Snap{s}", "_k")}))
    (if (> _open 0.001) (set `self.Finger` {TL("(`self.Finger`)", at("Poses", "(+ 30 _k)"), "_open")}))
    (`KismetArrayLibrary.Array_Set` (`self.Bones{s}`) _k (`self.Finger`) true)
    (`PoseableMeshComponent.SetBoneTransformByName` (`self.Hand{s}`) {at("BoneNames", "_k")} (`self.Finger`) "ComponentSpace")))
''')
        L1, L2, sh, el = T['L1'] * 100, T['L2'] * 100, T['shoulder'], T['elbow']
        b.write(f'''
(fn `Sleeve{s}`
  ; shoulder, elbow and wrist from two lengths; the elbow hangs out to the side. All in right-hand space, the left sleeve is mirrored by its scale
  (bind _hand (`self.Now{s}`)) (bind _wrist (`KismetMathLibrary.TransformLocation` _hand {vec(*pos(T["wrist"]).to_tuple())})) 
  (bind _shoulder {vec(sh[0] * 100, sh[2] * 100 + zc, sh[1] * 100)})
  (bind _d (`KismetMathLibrary.Normal` (- _wrist _shoulder) 0.0001)) (bind _dist (`KismetMathLibrary.FMin` (`KismetMathLibrary.VSize` (- _wrist _shoulder)) {L1 + L2 - 0.2}))
  (bind _along (/ (+ {L1 * L1 - L2 * L2:.4f} (* _dist _dist)) (* 2.0 _dist))) (bind _up (`KismetMathLibrary.Sqrt` (`KismetMathLibrary.FMax` 0.0 (- {L1 * L1:.4f} (* _along _along)))))
  (bind _hint {vec(el[0], el[2], el[1])}) (bind _side (`KismetMathLibrary.Normal` (- _hint (* _d (`KismetMathLibrary.Dot_VectorVector` _hint _d))) 0.0001))
  (bind _elbow (+ _shoulder (* _d _along) (* _side _up)))
  (bind _f (`KismetMathLibrary.Normal` (- _elbow _wrist) 0.0001)) (bind _u (`KismetMathLibrary.Normal` (- _shoulder _elbow) 0.0001)) (bind _in (`KismetMathLibrary.Normal` (- _u _f) 0.0001))
  (bind _back (* -1.0 (`KismetMathLibrary.TransformDirection` _hand (0.0 0.0 1.0)))) (bind _palm (`KismetMathLibrary.TransformDirection` _hand (0.0 1.0 0.0)))
''' + ''.join(f'''  (`PoseableMeshComponent.SetBoneTransformByName` (`self.Arm{s}`) "{n}" (`KismetMathLibrary.MakeTransform` {p} (`KismetMathLibrary.MakeRotFromZY` {z} {y}) (1.0 1.0 1.0)) "ComponentSpace")\n''' for n, p, z, y in (('Wrist', '_wrist', '(+ _f _back)', '_palm'), ('Fore', '_elbow', '_f', '_in'), ('Half', '_elbow', '(+ _f _u)', '_in'), ('Upper', '_shoulder', '_u', '_in'))) + ')\n')
    GEAR = lambda i, tab: f'(select `int` {i} ' + ' '.join(f':`{k}` {v}' for k, v in enumerate(tab)) + ')'
    ROLL, PITCH = (11.5, 0.0, -11.5, -11.5, 0.0, 0.0, 11.5), (17.2, 7.4, -2.3, 17.2, -2.3, 17.2, -2.3)
    snd = lambda n: f'(`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/{n}.{n}" (* (`self.Level`) {1 / json.load(open(f"{IMPORT}/snd/sounds.json"))[n]["gain"]:.5f}))'
    getgear = f'(`ChaosVehicleMovementComponent.GetTargetGear` {mv})'
    b.write(f'''
(fn `MoveWheel`
  (params (Dt :type Float))
  ; the wheel in the driver's hands turns up to 195 degrees each way, as fast as arms can do it
  ; the inner front wheel turns further than the outer one: the middle of both is the same to the left and to the right
  (bind _front (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 0)) (bind _other (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 1))
  (if (and (`KismetSystemLibrary.IsValid` _front) (`KismetSystemLibrary.IsValid` _other)) (set `self.WheelTurn` {clamp("(* (+ (`ChaosVehicleWheel.GetSteerAngle` _front) (`ChaosVehicleWheel.GetSteerAngle` _other)) 0.0585)", "-3.4", "3.4")}))
  (set `self.SteerSoft` (`KismetMathLibrary.FInterpTo` (`self.SteerSoft`) (`self.WheelTurn`) Dt 11.0))
  (bind _was (`self.SteerNow`)) (set `self.LeverWait` (`self.SteerNow`))
  (set `self.SteerNow` (`KismetMathLibrary.FInterpTo_Constant` (`self.SteerNow`) (`self.SteerSoft`) Dt 8.0))
  (bind _dw (- (`self.SteerNow`) (`self.LeverWait`)))
  (set `self.Steady` {sf("(+ (`self.Steady`) Dt)", "0.0", f"(< {ab('_dw')} (* 0.35 Dt))")})
  (`SceneComponent.K2_SetRelativeRotation` (`self.SteeringWheel`) {rotm("(* (`self.SteerNow`) 57.2958)", "0.0", "0.0")} false false)
  (if (or (`self.Inside`) (`self.MapOn`)) (`self.TurnL` _dw Dt) (`self.TurnR` _dw Dt)))
(fn `MoveLever`
  (params (Dt :type Float))
  ; the lever leaves its old gate, crosses neutral and goes into the new one. In the cabin it waits for the hand
  (bind _gear {getgear})
  (if (and (!= _gear (`self.LeverGear`)) (>= (`self.LeverP`) 1.0))
    (if (or (not (`self.Inside`)) (and (== (`self.JobR`) 1) (>= (`self.GoR`) 0.96)) (> (`self.LastShift`) 0.7))
      (set `self.LeverFrom` (`self.LeverGear`)) (set `self.LeverGear` _gear) (set `self.LeverP` 0.0) (set `self.LastShift` 0.0) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) {sf('1.30', '0.55', '(< (`self.SinceShift`) 3.0)')})) (set `self.SinceShift` 0.0)
      (else (set `self.LastShift` (+ (`self.LastShift`) Dt)) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.35)))))
  (set `self.LeverP` (`KismetMathLibrary.FMin` 1.0 (+ (`self.LeverP`) (/ Dt 0.40)))) (bind _p (`self.LeverP`))
  (bind _i (+ 1 (`KismetMathLibrary.Clamp` (`self.LeverFrom`) -1 5))) (bind _j (+ 1 (`KismetMathLibrary.Clamp` (`self.LeverGear`) -1 5)))
  (bind _r0 {GEAR("_i", ROLL)}) (bind _r1 {GEAR("_j", ROLL)}) (bind _q0 {GEAR("_i", PITCH)}) (bind _q1 {GEAR("_j", PITCH)})
  (bind _pitch (+ 7.4 (* (- _q0 7.4) (- 1.0 {soft(0.0, 0.34, "_p")})) (* (- _q1 7.4) {soft(0.62, 1.0, "_p")})))
  (`SceneComponent.K2_SetRelativeRotation` (`self.Lever`) {rotm("(`KismetMathLibrary.Lerp` _r0 _r1 " + soft(0.28, 0.68, "_p") + ")", "(+ _pitch (* 0.10 (`KismetMathLibrary.Sin` (* 95.0 (`GameplayStatics.GetTimeSeconds`)))))", "0.0")} false false))
(fn `AskGear`
  (params (Step :type Integer))
  ; Shift and F. In the cabin the hand has to get to the lever first
  (bind _next (`KismetMathLibrary.Clamp` (+ Step {getgear}) -1 5))
  (if (and (== _next {getgear}) (> Step 0)) {snd("S_NoShift")}
    (else (set `self.WantGear` _next) (set `self.Shifted` true) (set `self.Linger` 1.0)))
  (if (not (`self.Inside`)) (set `self.Shifted` false) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} _next false)))
(fn `AskPress`
  (params (Which :type Integer))
  ; a button wants a finger. Seen from outside it works at once; in the cabin it waits until the right hand is free
  (if (`self.Inside`) (switch `int` Which (:`0` (set `self.QueueJ` true)) (:`1` (set `self.QueueK` true)) (:`2` (set `self.QueueX` true)))
    (else (switch `int` Which (:`0` (set `self.WantLeft` (not (`self.WantLeft`))) {snd("S_WindowKey")}) (:`1` (set `self.WantRight` (not (`self.WantRight`))) {snd("S_WindowKey")}) (:`2` (set `self.Hazard` (not (`self.Hazard`))) {snd("S_Hazard")})))))
(fn `MoveJobs`
  (params (Dt :type Float))
  ; one hand, one job at a time: handbrake before gears, gears before buttons, and what has to wait comes afterwards
  ; between quick gear changes the hand waits on the lever. Style 0 holds nine and three, 1 ten and two, 2 drives with one hand and rests the other on the lever
  (set `self.SinceShift` (+ (`self.SinceShift`) Dt)) (set `self.Home` (select `int` (`self.GripStyle`) :`0` {HOME} :`1` 0.92 :`2` {HOME}))
  (if (and (== (`self.GripStyle`) 2) (< {ab('(`self.WheelTurn`)')} 0.6)) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.2)))
  (set `self.Linger` (- (`self.Linger`) Dt)) (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv})) (bind _gear {getgear})
  (if (and (`ChaosVehicleMovementComponent.GetUseAutoGears` {mv}) (> _gas 0.4) (> _gear 0) (< _gear 5) (> (`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv}) 3950.0)) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.30)))
  (bind _press (or (`self.QueueJ`) (`self.QueueK`) (`self.QueueX`) (and (== (`self.JobR`) 3) (> (`self.PressTime`) 0.0))))
  ; something to press: only wait until the lever is in
  (if (and _press (> (`self.Linger`) 0.5)) (set `self.Linger` 0.5))
  (bind _want (select `bool` (`self.HandOn`) :`true` 2 :`false` (select `bool` (or (> (`self.Linger`) 0.0) (`self.Shifted`)) :`true` 1 :`false` (select `bool` _press :`true` 3 :`false` 0))))
  ; a second button right after the first one is a new job too
  (if (and (or (!= _want (`self.JobR`)) (and (== _want 3) (<= (`self.PressTime`) 0.0))) (or (>= (`self.GoR`) 1.0) (== _want 2) (and (== (`self.JobR`) 0) (> _want 0))))
    (if (== _want 3) (set `self.PressJob` (select `bool` (`self.QueueX`) :`true` 2 :`false` (select `bool` (`self.QueueJ`) :`true` 0 :`false` 1))) (set `self.PressTime` 0.16))
    (`self.SendR` _want (`self.Home`) (select `int` _want :`0` 0.36 :`1` 0.30 :`2` 0.26 :`3` 0.34)))
  (if (and (== (`self.JobR`) 1) (>= (`self.GoR`) 0.98) (`self.Shifted`)) (set `self.Shifted` false) (set `self.Linger` 0.45) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} (`self.WantGear`) false))
  (if (and (== (`self.JobR`) 3) (>= (`self.GoR`) 1.0))
    (if (>= (`self.PressTime`) 0.16)
      (switch `int` (`self.PressJob`) (:`0` (set `self.QueueJ` false) (set `self.WantLeft` (not (`self.WantLeft`))) {snd("S_WindowKey")}) (:`1` (set `self.QueueK` false) (set `self.WantRight` (not (`self.WantRight`))) {snd("S_WindowKey")}) (:`2` (set `self.QueueX` false) (set `self.Hazard` (not (`self.Hazard`))) {snd("S_Hazard")})))
    (set `self.PressTime` (- (`self.PressTime`) Dt))))
(fn `MoveFeet`
  (params (Dt :type Float))
  (bind _brake (`ChaosVehicleMovementComponent.GetBrakeInput` {mv})) (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (set `self.LegSide` (`KismetMathLibrary.FInterpTo` (`self.LegSide`) {sf("1.0", "0.0", "(> _brake 0.05)")} Dt 13.0)) (set `self.LegPush` (`KismetMathLibrary.FInterpTo` (`self.LegPush`) (`KismetMathLibrary.FMax` _brake _gas) Dt 11.0))
  (`SceneComponent.K2_SetRelativeRotation` (`self.DriverLeg`) {rotm("0.0", "(+ (* 4.5 (`self.LegPush`)) (* 3.0 (`KismetMathLibrary.Sin` (* 3.14159 (`self.LegSide`)))))", "(* -15.5 (`self.LegSide`))")} false false))
(fn `ApplyGlove`
  ; 0 brown, 1 black, 2 grey
  (bind _dye {sf("0.0", "1.0", "(== (`self.GloveColor`) 0)")}) (bind _tone (`KismetMathLibrary.SelectColor` (struct :`R` 0.017 :`G` 0.0165 :`B` 0.017 :`A` 1) (struct :`R` 0.135 :`G` 0.133 :`B` 0.130 :`A` 1) (== (`self.GloveColor`) 1)))
  {' '.join(f'(if (`KismetSystemLibrary.IsValid` (`self.Glove{s}`)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Glove{s}`) "Dye" _dye) (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Glove{s}`) "Tone" _tone))' for s in 'LR')})
''')
    chain = ' '.join(f'(`SceneCaptureComponent.HideComponent` (`self.MirrorCam{i}`) (`self.{n}`))' for i in range(3) for n in ('Glass', 'Film', 'MirrorPods', 'MirrorStalk', 'Mirror0', 'Mirror1', 'Mirror2', 'HandL', 'HandR', 'ArmL', 'ArmR', 'DriverBody', 'DriverLeg', 'ItemPhone', 'Charm', 'Wiper0', 'Wiper1') + (('DoorGlassL', 'DoorGlassR') if i else ()))
    H, S_ = C['nodes']['Charm']['p'], None; d = C['nodes']['ItemPapers']; sheet = pos(d['p']).to_tuple(); sheetr = rot(d['q']).rotator(); ph = C['nodes']['ItemPhone']; phr = rot(ph['q']).rotator()
    b.write(f'''
(fn `StartDriver`
  (set `self.GloveL` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.HandL`) 0 null "None")) (set `self.GloveR` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.HandR`) 0 null "None")) (`self.ApplyGlove`)
  (set `self.Home` {HOME}) (set `self.SinceShift` 9.0) (set `self.ThL` {-HOME}) (set `self.ThR` {HOME}) (set `self.GoL` 1.0) (set `self.GoR` 1.0) (set `self.LeverP` 1.0) (set `self.JobL` 0) (set `self.JobR` 0) (set `self.Km` 24680.4)
  (set `self.BonesL` (`self.Poses`)) (set `self.BonesR` (`self.Poses`)) (set `self.SnapL` (`self.Poses`)) (set `self.SnapR` (`self.Poses`))
  ; a mirror does not show itself, the glass it looks through, or the driver who has no head
  {chain})
(fn `MoveItems`
  (params (Dt :type Float))
  ; everything loose feels the car: its speed-ups, bends, bumps and slopes. Forces are in the car's own directions, in metres per second squared
  (bind _h (`KismetMathLibrary.FMin` Dt 0.033)) (bind _v (* 0.01 (`self.GetVelocity`)))
  (set `self.Accel` (`KismetMathLibrary.VInterpTo` (`self.Accel`) (`KismetMathLibrary.LessLess_VectorRotator` (+ (* (- _v (`self.SpeedWas`)) (/ 1.0 (`KismetMathLibrary.FMax` 0.002 Dt))) (0.0 0.0 9.81)) (`self.K2_GetActorRotation`)) Dt 14.0)) (set `self.SpeedWas` _v)
  (bind (_ax _ay _az) (`KismetMathLibrary.BreakVector` (`self.Accel`))) (bind _g (`KismetMathLibrary.FMax` 3.0 _az)) (bind _x {clamp("(/ (- 0.0 _ax) _g)", "-1.1", "1.1")}) (bind _y {clamp("(/ (- 0.0 _ay) _g)", "-1.1", "1.1")})
  ; the pennant is a pendulum of eight centimetres
  (set `self.SwingVX` (+ (`self.SwingVX`) (* _h (- (* 118.0 (- _x (`self.SwingX`))) (* 1.7 (`self.SwingVX`)))))) (set `self.SwingVY` (+ (`self.SwingVY`) (* _h (- (* 118.0 (- _y (`self.SwingY`))) (* 1.7 (`self.SwingVY`))))))
  (set `self.SwingX` {clamp("(+ (`self.SwingX`) (* _h (`self.SwingVX`)))", "-1.0", "1.0")}) (set `self.SwingY` {clamp("(+ (`self.SwingY`) (* _h (`self.SwingVY`)))", "-1.0", "1.0")})
  (`SceneComponent.K2_SetRelativeRotation` (`self.Charm`) {rotm("(* 57.3 (`self.SwingY`))", "(* 57.3 (`self.SwingX`))", "(+ 28.6 (* 3.0 (`self.SwingVY`)))")} false false)
  ; papers stay put until the push beats their friction, then they slide and creep back
  (bind _push {sf("(- _x (* 0.22 (`KismetMathLibrary.SignOfFloat` _x)))", "0.0", f"(> {ab('_x')} 0.22)")}) (bind _drift {sf("(- _y (* 0.22 (`KismetMathLibrary.SignOfFloat` _y)))", "0.0", f"(> {ab('_y')} 0.22)")})
  (set `self.SlideVX` (+ (* (`self.SlideVX`) (- 1.0 (* 7.0 _h))) (* _h (- (* 420.0 _push) (* 6.0 (`self.SlideX`)))))) (set `self.SlideVY` (+ (* (`self.SlideVY`) (- 1.0 (* 7.0 _h))) (* _h (- (* 420.0 _drift) (* 3.0 (`self.SlideY`))))))
  (set `self.SlideX` {clamp("(+ (`self.SlideX`) (* _h (`self.SlideVX`)))", "-3.0", "4.5")}) (set `self.SlideY` {clamp("(+ (`self.SlideY`) (* _h (`self.SlideVY`)))", "-7.0", "14.0")})
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.ItemPapers`) {vec(f"(+ {sheet[0]:.3f} (`self.SlideX`))", f"(+ {sheet[1]:.3f} (`self.SlideY`))", f"(+ {sheet[2]:.3f} (* 0.092 (`self.SlideX`)))")} {rotm(f"{sheetr.roll:.3f}", f"{sheetr.pitch:.3f}", f"(+ {sheetr.yaw:.3f} (* 1.6 (`self.SlideY`)))")} false false)
  ; the phone's holder is stiff and only trembles
  (`SceneComponent.K2_SetRelativeRotation` (`self.ItemPhone`) {rotm(f"(+ {phr.roll:.3f} (* 2.2 _y))", f"(+ {phr.pitch:.3f} (* 1.4 (- (`KismetMathLibrary.FMin` 20.0 _az) 9.81) 0.1))", f"{phr.yaw:.3f}")} false false))
(fn `MoveFaces`
  (params (Dt :type Float))
  ; what the display, the radio clock and the telephone need to know
  (set `self.Km` (+ (`self.Km`) (* Dt 0.00001 {ab(f"(`ChaosVehicleMovementComponent.GetForwardSpeed` {mv})")})))
  (bind (_yy _mm _dd _hh _mi _ss _ms) (`KismetMathLibrary.BreakDateTime` (`KismetMathLibrary.Now`))) (bind _storm (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Storm")) (bind _night (`KismetMaterialLibrary.GetScalarParameterValue` {MPC} "Night"))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Dash" (`KismetMathLibrary.MakeColor` {I("_hh")} {I("_mi")} (- -6.0 (* 8.0 _storm) (* 5.0 _night)) (`self.Km`)))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Lamps" (`KismetMathLibrary.MakeColor` {sf("1.0", "0.0", "(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) -1)))")} {sf("1.0", "0.0", "(and (`self.Lit`) (or (`self.Hazard`) (== (`self.Signal`) 1)))")} {sf("1.0", "0.0", "(!= (`self.Beam`) 0)")} {sf("1.0", "0.0", "(or (`self.Flash`) (== (`self.Beam`) 2))")}))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Lamps2" (`KismetMathLibrary.MakeColor` {sf("1.0", "0.0", "(`self.HandOn`)")} {sf("1.0", "0.0", "(> " + ab("(`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`))") + " 220.0)")} (+ 1.0 {I("(`KismetMathLibrary.Clamp` (`self.LeverGear`) -1 5)")}) (`self.WipePhase`)))
  ; frost grows in a storm and shrinks slowly. Snow lies on the bonnet and the mirrors, less of it at speed
  (set `self.FrostNow` (`KismetMathLibrary.FInterpTo` (`self.FrostNow`) _storm Dt {sf("0.10", "0.03", "(> _storm (`self.FrostNow`))")})) (bind _speed (* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`))))
  (set `self.CarSnow` (`KismetMathLibrary.FInterpTo` (`self.CarSnow`) (* _storm (`KismetMathLibrary.FMax` 0.35 (- 1.0 (* 0.03 _speed)))) Dt 0.06))
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Frost" (`KismetMathLibrary.MakeColor` (`self.FrostNow`) (`self.CarSnow`) 0.0 0.0))
  ; an open window lets snow fall on the left glove; it melts and leaves the leather wet
  (bind _in (* _storm (`self.WinLeft`)))
  (set `self.GloveSnow` (`KismetMathLibrary.FInterpTo` (`self.GloveSnow`) _in Dt {sf("0.14", "0.45", "(> _in (`self.GloveSnow`))")})) (set `self.GloveWet` (`KismetMathLibrary.FInterpTo` (`self.GloveWet`) (`KismetMathLibrary.FMax` _in (`self.GloveSnow`)) Dt {sf("0.10", "0.035", "(> _in (`self.GloveWet`))")}))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.GloveL`) "Snow" (`self.GloveSnow`)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.GloveL`) "Wet" (`self.GloveWet`)))
(fn `MoveMirrors`
  ; a picture every other frame: the inside mirror and the door mirror take turns, and only what the driver can see is drawn
  (set `self.MirrorTurn` (mod (+ 1 (`self.MirrorTurn`)) 4)) (bind _see (`SceneComponent.GetForwardVector` (`self.CabinCamera`))) (bind _eye (`SceneComponent.K2_GetComponentLocation` (`self.CabinCamera`))) (bind _on (and (`self.Inside`) (not (`self.MapOn`)) (< (`self.MirrorMode`) 2)))
''' + ''.join(f'''  (set `SceneCaptureComponent.bCaptureEveryFrame` (`self.MirrorCam{i}`) (and _on (== (`self.MirrorTurn`) {0 if i == 0 else 2}) (> (`KismetMathLibrary.Dot_VectorVector` _see (`KismetMathLibrary.Normal` (- (`SceneComponent.K2_GetComponentLocation` (`self.Mirror{i}`)) _eye) 0.0001)) 0.60)))\n''' for i in range(3)) + f'''  ; from the seat the snow at the wheels is out of sight: it can be cut into larger pieces
  (if (!= _on (`self.SeatWas`)) (set `self.SeatWas` _on) (`KismetSystemLibrary.ExecuteConsoleCommand` (select `bool` _on :`true` "r.Nanite.DicingRate 4" :`false` "r.Nanite.DicingRate 2") null)))
(fn `LookAround`
  (params (Dt :type Float))
  ; the mouse turns the head. While driving it comes back to the road by itself
  (bind _pc (`GameplayStatics.GetPlayerController` 0)) (bind (_mx _my) (`PlayerController.GetInputMouseDelta` _pc))
  (if (> (+ {ab("_mx")} {ab("_my")}) 0.02) (set `self.LookIdle` 0.0) (else (set `self.LookIdle` (+ Dt (`self.LookIdle`)))))
  (set `self.LookYaw` {clamp("(+ (`self.LookYaw`) (* 2.0 _mx))", "-128.0", "128.0")}) (set `self.LookPitch` {clamp("(+ (`self.LookPitch`) (* 1.8 _my))", "-62.0", "38.0")})
  (if (and (> (`self.LookIdle`) 1.3) (> (`KismetMathLibrary.VSize` (`self.GetVelocity`)) 250.0)) (set `self.LookYaw` (`KismetMathLibrary.FInterpTo` (`self.LookYaw`) 0.0 Dt 3.2)) (set `self.LookPitch` (`KismetMathLibrary.FInterpTo` (`self.LookPitch`) 0.0 Dt 3.2)))
  ; the eyes follow the hand down to the lever for a moment
  (set `self.Glance` (`KismetMathLibrary.FInterpTo` (`self.Glance`) {sf("1.0", "0.0", "(== (`self.JobR`) 1)")} Dt 5.0))
  (bind _far (`KismetMathLibrary.FMax` 0.0 (/ (- {ab("(`self.LookYaw`)")} 40.0) 88.0))) (bind _turn (* _far (`KismetMathLibrary.SignOfFloat` (`self.LookYaw`))))
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.CabinCamera`) {vec(f"(+ {C['car']['eye'][0] * 100} (* 5.0 _far))", f"(+ {C['car']['eye'][2] * 100} (* 9.0 _turn))", f"{C['car']['eye'][1] * 100}")} {rotm("0.0", "(- (`self.LookPitch`) (+ 13.5 (* 3.5 (`self.Glance`))))", "(+ (`self.LookYaw`) (* 3.0 (`self.Glance`)))")} false false))
(fn `MoveDriver`
  (params (Dt :type Float))
  (bind _here (or (`self.Inside`) (and (`self.MapOn`) (== (`self.CamIndex`) 2))))
  (`SceneComponent.SetVisibility` (links (`self.HandL`) (`self.HandR`) (`self.ArmL`) (`self.ArmR`) (`self.DriverBody`) (`self.DriverLeg`)) _here false)
  (`self.MoveFaces` Dt) (`self.MoveMirrors`)
  (if _here (`self.MoveJobs` Dt) (`self.MoveWheel` Dt) (`self.MoveLever` Dt) (`self.HoldL` Dt) (`self.HoldR` Dt) (`self.SleeveL`) (`self.SleeveR`) (`self.MoveFeet` Dt) (`self.MoveItems` Dt)
    (if (and (`self.Inside`) (not (`self.MapOn`)) (not (`self.Posed`))) (`self.LookAround` Dt))
    (else (`self.MoveWheel` Dt) (`self.MoveLever` Dt) (set `self.LookYaw` 0.0) (set `self.LookPitch` 0.0) (set `self.Shifted` false) (set `self.Linger` 0.0))))
''')
    b.finish(); cdo = unreal.get_default_object(unreal.load_object(None, f'{BPS}/BP_Niva.BP_Niva_C')); F_ = lambda rows: [unreal.Transform(location=pos(r[:3]), rotation=rot(r[3:7]).rotator(), scale=unreal.Vector(1, 1, 1)) for r in rows]
    cdo.set_editor_property('RimHand', F_([r['hand'] for r in T['rim']['table']])); cdo.set_editor_property('RimFingers', F_([f for r in T['rim']['table'] for f in r['fingers']])); cdo.set_editor_property('Poses', F_([f for k in ('lever', 'brake', 'open', 'point') for f in T[k]['fingers']])); cdo.set_editor_property('Targets', F_([T['lever']['hand'], T['brake']['hand'], T['press']['left'], T['press']['right'], T['press']['hazard']])); cdo.set_editor_property('BoneNames', T['bones'])
    EAL.save_loaded_asset(EAL.load_asset(f'{BPS}/BP_Niva'), False); print('tables', len(cdo.get_editor_property('RimFingers')), len(cdo.get_editor_property('Poses')), len(cdo.get_editor_property('Targets')))
