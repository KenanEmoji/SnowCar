"""The driver: a Blueprint of its own, BP_Driver, that can sit in any car. Hands and sleeves are moved bone by bone; it steers, shifts, pulls the handbrake, presses buttons, puts on the belt, and its head sways on its neck.
What it has to know about a car is on that car's cabin card (unreal/cars/<car>.js, worked out by driver/card.mjs): here every card_<car>.json becomes a data asset DA_<car>.
The car hands over its card and its moving parts, tells the driver every frame what it sees, and does what a pressed button means: cabin_life.py. STEPS can name single parts. Run after cabin.py and before cabin_life.py."""
import math
from mat import *
from bp import *
import bring, glob
STEPS = globals().get('STEPS') or ('import', 'materials', 'card', 'parts', 'logic')
U, SM = unreal.MaterialUsage, unreal.MaterialShadingModel; D_ = layout('driver'); T = json.load(open(f'{IMPORT}/card_niva.json', encoding='utf8')); BPS = f'{ROOT}/Blueprints'; tools = unreal.AssetToolsHelpers.get_asset_tools(); CARD, DRIVER = f'{BPS}/BP_CabinCard', f'{BPS}/BP_Driver'
MESHES = list(D_['meshes']) + [n for f in glob.glob(f'{IMPORT}/layout_driver_*.json') for n in json.load(open(f, encoding='utf8'))['meshes']] # the last ones: bodies in the seats of other cars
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
    # webbing: diagonal ribs across the strap, a smooth edge, a little shine where it is worn. uv0: across the strap, along it in strap widths
    m = Mat('M_Belt', two_sided=True); k = m.code('''float2 q = float2(UV0.x, UV0.y); float edge = smoothstep(0.045, 0.075, min(q.x, 1.0 - q.x)), rib = sin((q.x * 9.0 + abs(frac(q.y * 0.5) - 0.5) * 0.0 + q.y * 30.0) * 6.28318), fine = sin((q.x * 46.0 - q.y * 12.0) * 6.28318); float h = lerp(0.4, 0.5 + 0.35 * rib + 0.15 * fine, edge); Rough = lerp(0.52, 0.72, h); Nrm = normalize(float3(0.10 * fine * edge, 0.24 * cos((q.x * 9.0 + q.y * 30.0) * 6.28318) * edge, 1.0)); return C.rgb * (0.70 + 0.55 * h);''', 3, dict(UV0=m.uv(0), C=m.vector('Color', (0.021, 0.022, 0.025, 1))), dict(Rough=1, Nrm=3))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.35)); m.done([U.MATUSAGE_NANITE])
    def inst(slot, base, **k):
        path = f'{ROOT}/Materials/Parts/MI_{slot}'; mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(f'MI_{slot}', f'{ROOT}/Materials/Parts', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(mi, EAL.load_asset(f'{ROOT}/Materials/{base}'))
        for a, v in k.items(): (ML.set_material_instance_vector_parameter_value(mi, a, unreal.LinearColor(*v, 1)) if isinstance(v, tuple) else ML.set_material_instance_scalar_parameter_value(mi, a, v))
        ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
    inst('drv_belt', 'M_Belt'); inst('drv_plastic', 'M_Std', Color=(0.011, 0.0115, 0.0125), Rough=0.48, Metal=0.0)
    inst('drv_glove', 'M_Glove'); inst('drv_sleeve', 'M_Sleeve'); inst('drv_buckle', 'M_Std', Color=(0.55, 0.53, 0.49), Rough=0.26, Metal=1.0); inst('drv_jacket', 'M_Cloth', Color=(0.0155, 0.0215, 0.0370), Rough=0.86); inst('drv_jeans', 'M_Cloth', Color=(0.0120, 0.0180, 0.0310), Twill=1.0, Rough=0.95); inst('drv_jeans2', 'M_Cloth', Color=(0.0120, 0.0180, 0.0310), Twill=1.0, Rough=0.95); inst('drv_boot', 'M_Cloth', Color=(0.0200, 0.0125, 0.0080), Rough=0.62, Spec=0.45)
    for n in MESHES: bring.dress(n, lambda s: EAL.load_asset(f'{ROOT}/Materials/Parts/MI_{s}'), nanite=n.startswith('SM_'))
# ---- conversions: the game's axes to Unreal's
xf = lambda a: unreal.Transform(location=pos(a[:3]), rotation=rot(a[3:7]).rotator(), scale=unreal.Vector(1, 1, 1))
if 'card' in STEPS:
    # ---- the card: data only. Lengths in centimetres; hands and fingers in right-hand space with the wheel in the middle, a right-hand drive car seen in a mirror
    blueprint('BP_CabinCard', unreal.PrimaryDataAsset); k = Bp('BP_CabinCard'); k.var('Boolean', 'Mirror', 'HasBrake', 'HasBelt'); k.var('Integer', 'Gears', 'Buttons'); k.var('Float', 'Side', 'Turn', 'Ratio', 'Look', 'View', 'Swing', 'Ready'); k.var('Vector Structure', 'Shoulder', 'Knee', 'EyeAt', 'Ring', 'Hang', 'Buckle', 'Floor'); k.var('Array of Vector Structure', 'Gates', 'Arcs', 'Avoid')
    k.var('Float', 'Early', 'Sure'); k.var('Array of Transform Structure', 'RimHand', 'RimFingers', 'RimBehind', 'Poses', 'Targets', 'BeltHands'); k.var('Array of Transform Structure', 'Moves'); k.var('Array of Float', 'ButtonSide', 'SpotSize'); k.var('Array of Boolean', 'ButtonKnob'); k.var('Array of Integer', 'SpotDo'); k.var('Array of Vector Structure', 'SpotAt', 'SpotHalf'); k.var('StaticMesh Object Reference', 'Body', 'Leg', 'Belt'); k.finish()
    for f in sorted(glob.glob(f'{IMPORT}/card_*.json')):
        q = json.load(open(f, encoding='utf8')); n = 'DA_' + q['name']; path = f'{ROOT}/Cards/{n}'; F_ = lambda rows: [xf(r) for r in rows]; vec3 = lambda v: unreal.Vector(*v); rim = q['rim']['table']
        if EAL.does_asset_exist(path): a = EAL.load_asset(path)
        else: fa = unreal.DataAssetFactory(); fa.set_editor_property('data_asset_class', unreal.load_object(None, f'{CARD}.BP_CabinCard_C')); a = tools.create_asset(n, f'{ROOT}/Cards', unreal.DataAsset, fa)
        mesh = lambda part: EAL.load_asset(next(p for p in (f'{ROOT}/Meshes/SM_Driver_{part}_{q["name"]}', f'{ROOT}/Meshes/SM_Driver_{part}') if EAL.does_asset_exist(p)))
        for p, v in dict(Mirror=q['mirror'], HasBrake=q['hasBrake'], Gears=q['gears'], Buttons=len(q['buttons']), Side=abs(q['side']) * 100, Turn=q['turn'], Ratio=q['ratio'], Look=q['look'], View=q['view'], Swing=q['swing'], Ready=q['ready'], Shoulder=pos(q['shoulder']), Knee=pos(q['knee']), EyeAt=pos(q['eye']),
            Gates=[vec3((r, p_, 0)) for r, p_ in q['gates']] or [vec3((0, 0, 0))], RimHand=F_([r['hand'] for r in rim]), RimFingers=F_([x for r in rim for x in r['fingers']]), RimBehind=F_([x for r in rim for x in r['behind']]), Early=q['spokes']['early'], Sure=q['spokes']['sure'], Arcs=[vec3((*v, 0)) for v in q['spokes']['arcs']], Avoid=[vec3((*v, z)) for z, k_ in ((1, 'avoidR'), (-1, 'avoidL')) for v in q['spokes'][k_]], Poses=F_([x for j in ('lever', 'brake', 'open', 'point', 'pinch') for x in q[j]['fingers']]), Targets=F_([q['lever']['hand'], q['brake']['hand']] + [b['from'] for b in q['buttons']]), Moves=F_([b['to'] for b in q['buttons']]), ButtonSide=[float(b['side']) for b in q['buttons']], ButtonKnob=[bool(b['knob']) for b in q['buttons']],
            SpotDo=[u['do'] for u in q['spots']], SpotSize=[u['size'] * 100.0 for u in q['spots']], SpotAt=[pos(u['at']) for u in q['spots']], SpotHalf=[vec3((u['half'][0] * 100, 0, u['half'][1] * 100)) if u.get('half') else vec3((0, 0, 0)) for u in q['spots']], Body=mesh('Body'), Leg=mesh('Leg'), Belt=mesh('Belt'), HasBelt=bool(q['belt']), **({n_: pos(q['belt'][n_.lower()]) for n_ in ('Ring', 'Hang', 'Buckle', 'Floor')} if q['belt'] else {}), BeltHands=F_([q['belt']['hands'][h_] for h_ in ('hang', 'buckle')]) if q['belt'] else []).items(): a.set_editor_property(p, v)
        EAL.save_loaded_asset(a, False); print('card', n, len(a.get_editor_property('RimFingers')), 'fingers', len(a.get_editor_property('Targets')), 'targets')
if 'parts' in STEPS:
    P = Parts(blueprint('BP_Driver', unreal.Actor), 'DefaultSceneRoot'); M_ = lambda n: EAL.load_asset(f'{ROOT}/Meshes/{n}')
    for s, y in (('L', -1.0), ('R', 1.0)):
        for n, a in (('Hand', 'SK_Glove'), ('Arm', 'SK_Sleeve')): P.add(n + s, unreal.PoseableMeshComponent, skinned_asset=M_(a), relative_scale3d=unreal.Vector(1, y, 1), bounds_scale=4.0, cast_shadow=True, visible=False)
    for n in ('Driver_Belt', 'Belt_Tongue', 'Belt_Strap', 'Belt_Strap2'): P.add(n.replace('Driver_', '').replace('Belt_', ''), unreal.StaticMeshComponent, static_mesh=M_('SM_' + n.rstrip('2')), cast_shadow=n == 'Driver_Belt', visible=False)
    for n in ('Body', 'Leg'): P.add(f'Driver{n}', unreal.StaticMeshComponent, static_mesh=M_(f'SM_Driver_{n}'), cast_shadow=False, visible=False)
    P.save(); print('parts', list(P.all))

if 'logic' in STEPS:
    b = Bp('BP_Driver'); mv = '(`self.Motor`)'
    # set by the car: its card and parts once, the rest every frame. Inside: seen from the seat; Here: visible at all; Snowing: flakes coming in through the window on the driver's side. Done: the button just pressed, the car takes it and sets -1
    b.var(f'{CARD} Object Reference', 'Card'); b.var('Actor Object Reference', 'Car'); b.var('ChaosWheeledVehicleMovementComponent Object Reference', 'Motor'); b.var('SceneComponent Object Reference', 'Rim', 'LeverPart', 'BrakePart'); b.var('PrimitiveComponent Object Reference', 'Frame'); b.var('CameraComponent Object Reference', 'Eye'); b.var('Boolean', 'Inside', 'Here', 'MapOn', 'HandOn', 'Posed'); b.var('Float', 'Level', 'Snowing'); b.var('Integer', 'Done', 'GloveColor', 'GripStyle')
    # copied from the card when the driver sits down. Flip is -1 in a right-hand drive car
    b.var('Float', 'Early', 'Sure', 'Weight', 'Good', 'Flip', 'Side', 'Turn', 'Ratio', 'Rest', 'Look', 'Swing', 'Ready'); b.var('Integer', 'Gears', 'GateLast', 'Buttons'); b.var('Vector Structure', 'Shoulder', 'EyeAt'); b.var('Array of Vector Structure', 'Gates', 'Arcs', 'Avoid'); b.var('Array of Float', 'CoverL', 'CoverR'); b.var('Array of Transform Structure', 'RimHand', 'RimFingers', 'RimBehind', 'Poses', 'Targets', 'SnapL', 'SnapR', 'BonesL', 'BonesR')
    b.var('Boolean', 'HasLever', 'HasBrake', 'Shifted'); b.var('Array of Boolean', 'AskedR', 'AskedL', 'ButtonKnob'); b.var('Array of Transform Structure', 'Moves'); b.var('Array of Float', 'ButtonSide', 'SpotSize'); b.var('Array of Integer', 'SpotDo'); b.var('Array of Vector Structure', 'SpotAt', 'SpotHalf')
    # Spot: what the eyes rest on, -1 nothing. Let: the button that was held down and has just been let go, the car sets it back to -1
    b.var('Integer', 'Spot', 'Seen', 'Let', 'HoldJob', 'PressJobR', 'PressJobL', 'LookTurn'); b.var('Boolean', 'Holding', 'FiredR', 'FiredL'); b.var('Float', 'PressTimeR', 'PressTimeL', 'HeldTime', 'Near'); b.var('Array of Name', 'BoneNames'); b.var('Integer', 'LeverGear', 'LeverFrom', 'WantGear'); b.var('Transform Structure', 'Aim', 'Finger'); b.var('MaterialInstanceDynamic Object Reference', 'GloveL', 'GloveR')
    b.var('Float', 'SteerNow', 'SteerSoft', 'WheelTurn', 'Steady', 'Linger', 'LastShift', 'SinceShift', 'Home', 'LeverP', 'LeverWait', 'LegSide', 'LegPush', 'GloveSnow', 'GloveWet', 'LookYaw', 'LookPitch', 'LookIdle', 'Glance', 'MouseSpeed', 'MouseWay', 'StickX', 'StickY', 'SeatUp')
    # belt: 0 nothing, 1 the hand goes to the tongue or the buckle, 2 it pulls the strap across, 3 a moment of rest. Head: how strongly it moves up and down, sideways, leans and feels a hit
    b.var('Boolean', 'LookBack', 'HasBelt', 'Belted', 'BeltAsked', 'TongueHeld', 'HeadOn'); b.var('Integer', 'BeltStep', 'BeltAt'); b.var('Float', 'BeltTime', 'BeltFly', 'HeadUp', 'HeadSide', 'HeadLean', 'HeadHit', 'Closer', 'Gaze', 'BeltYaw', 'BeltPitch'); b.var('Vector Structure', 'Ring', 'Hang', 'Buckle', 'Floor', 'TongueAt', 'HeadAt', 'HeadSpeed', 'Felt', 'SeatSpeed'); b.var('Array of Transform Structure', 'BeltHands')
    for s in 'LR': b.var('Float', f'Th{s}', f'Go{s}', f'Time{s}', f'Loose{s}', f'Flex{s}', f'Place{s}'); b.var('Integer', f'Job{s}'); b.var('Transform Structure', f'From{s}', f'Now{s}')
    b.fn('RimAt', 'FingerAt', 'SpokeAt', 'GoodHold', 'SameGate', 'SendL', 'SendR', 'TurnL', 'TurnR', 'HoldL', 'HoldR', 'SleeveL', 'SleeveR', 'MoveWheel', 'MoveLever', 'MoveJobs', 'MoveFeet', 'PressR', 'PressL', 'LookFor', 'Click', 'Unclick', 'MoveBelt', 'MoveHead', 'LookAround', 'AskGear', 'AskPress', 'AskBelt', 'ApplyGlove', 'Sit', 'Move')
    TL = lambda a, c, t: f'(`KismetMathLibrary.TLerp` {a} {c} {t} "QuatInterp")'; at = lambda arr, i: f'(`KismetArrayLibrary.Array_Get` (`self.{arr}`) {i})'; gate = lambda g: at('Gates', f'(`KismetMathLibrary.Clamp` (+ 1 {g}) 0 (`self.GateLast`))')
    LO, STEP, ROWS_ = T['rim']['from'], T['rim']['step'], len(T['rim']['table'])
    # where a hand may be on the rim, from twelve o'clock towards its own side: driver/steer.mjs reads these numbers and checks that the arms never touch
    RULES = dict(home=1.13, top=0.60, low=2.25, drop=2.00, reach=0.75, alone=0.00, side=0.88, wait=1.10, free=1.20); HOME = RULES['home']
    b.write(f'''
(fn `RimAt`
  (params (A :type Float))
  ; the hand on the rim, A from twelve o'clock towards its own side, in right-hand space with the wheel in the middle of the car
  (bind _x {clamp(f"(/ (- A {LO}) {STEP})", "0.0", f"{ROWS_ - 1.001}")}) (bind _i (`KismetMathLibrary.FFloor` _x))
  (set `self.Aim` {TL(at("RimHand", "_i"), at("RimHand", "(+ 1 _i)"), "(- _x " + I("_i") + ")")}))
(fn `SameGate`
  (params (A :type Integer) (B :type Integer))
  (returns (Same :type Boolean))
  ; whether the lever stays where it is between two gears: always in a car without one, and in the forward gears of an automatic
  (return (`KismetMathLibrary.EqualEqual_VectorVector` {gate('A')} {gate('B')} 0.01)))
(fn `SpokeAt`
  (params (A :type Float))
  (returns (Out :type Float))
  ; 0 where the rim is free, 1 where a spoke or the plate meets it. A: degrees clockwise from the wheel's own top. It rises before the edge, so that a finger is out of the way when the spoke comes
  (set `self.Weight` 0.0)
  (for _k (range 0 (`KismetArrayLibrary.Array_Length` (`self.Arcs`)))
    (bind (_mid _half _z) (`KismetMathLibrary.BreakVector` {at('Arcs', '_k')})) (bind _t {clamp("(/ (- (`self.Early`) (- " + ab("(`KismetMathLibrary.NormalizeAxis` (- A _mid))") + " _half)) (- (`self.Early`) (`self.Sure`)))", "0.0", "1.0")})
    (set `self.Weight` (`KismetMathLibrary.FMax` (`self.Weight`) (* _t _t (- 3.0 (* 2.0 _t))))))
  (return (`self.Weight`)))
(fn `GoodHold`
  (params (A :type Float) (Hand :type Float))
  (returns (Out :type Float))
  ; the nearest place on the turned wheel where the whole hand lies the same way: all fingers around the free rim, or all behind the plate. Hand: 1 right, -1 left
  (set `self.Good` A)
  (for _k (range 0 (`KismetArrayLibrary.Array_Length` (`self.Avoid`)))
    (bind (_mid _half _z) (`KismetMathLibrary.BreakVector` {at('Avoid', '_k')})) (bind _d (`KismetMathLibrary.NormalizeAxis` (- (* 57.29578 (- (* Hand A) (`self.SteerNow`))) _mid)))
    (if (and (> (* _z Hand) 0.0) (< {ab('_d')} _half))
      (bind _near (+ A (* Hand 0.01745329 (- {sf('_half', '(- 0.0 _half)', '(>= _d 0.0)')} _d)))) (bind _far (+ A (* Hand 0.01745329 (- {sf('(- 0.0 _half)', '_half', '(>= _d 0.0)')} _d))))
      (set `self.Good` {sf('_near', sf('_far', 'A', '(and (>= _far 0.62) (<= _far 2.2))'), '(and (>= _near 0.62) (<= _near 2.2))')})))
  (return (`self.Good`)))
(fn `FingerAt`
  (params (Bone :type Integer) (Job :type Integer) (A :type Float) (Loose :type Float) (Cover :type Float))
  ; one finger bone: on the rim it follows the table, elsewhere it has the shape of the thing that is held. A loose hand lets the rim slip
  (if (== Job 0)
    (bind _x {clamp(f"(/ (- A {LO}) {STEP})", "0.0", f"{ROWS_ - 1.001}")}) (bind _i (`KismetMathLibrary.FFloor` _x))
    (set `self.Finger` {TL(at("RimFingers", "(+ Bone (* 15 _i))"), at("RimFingers", "(+ Bone (* 15 (+ 1 _i)))"), "(- _x " + I("_i") + ")")})
    (if (> Loose 0.01) (set `self.Finger` {TL("(`self.Finger`)", at("Poses", "(+ 30 Bone)"), "(* 0.17 Loose)")}))
    ; where a spoke meets the rim the finger lies behind it
    (if (> Cover 0.001) (set `self.Finger` {TL("(`self.Finger`)", TL(at("RimBehind", "(+ Bone (* 15 _i))"), at("RimBehind", "(+ Bone (* 15 (+ 1 _i)))"), "(- _x " + I("_i") + ")"), "Cover")}))
    (else (set `self.Finger` {at("Poses", "(+ Bone (* 15 (- Job 1)))")}))))
''')
    # a hand on a moving part goes where the part goes; in a right-hand drive car the part is seen in the mirror
    held = lambda job, i, part: f'''(if (== _job {job}) (bind (_ploc{job} _prot{job} _psc{job}) (`KismetMathLibrary.BreakTransform` (`SceneComponent.GetRelativeTransform` (`self.{part}`)))) (bind (_px{job} _py{job} _pz{job}) (`KismetMathLibrary.BreakVector` _ploc{job})) (bind (_pr{job} _pp{job} _pw{job}) (`KismetMathLibrary.BreakRotator` _prot{job}))
    (set `self.Aim` (`KismetMathLibrary.ComposeTransforms` {at('Targets', i)} (`KismetMathLibrary.MakeTransform` {vec(f'_px{job}', f'(* (`self.Flip`) _py{job})', f'_pz{job}')} {rotm(f'(* (`self.Flip`) _pr{job})', f'_pp{job}', f'(* (`self.Flip`) _pw{job})')} (1.0 1.0 1.0)))))'''
    # a finger pushes a little, two fingers turn a knob: from the place where the hand arrives to where it ends
    long = lambda s: sf('0.30', '0.16', at('ButtonKnob', f'(`self.PressJob{s}`)')); pushed = lambda s: TL(at('Targets', f'(+ 2 (`self.PressJob{s}`))'), at('Moves', f'(`self.PressJob{s}`)'), f'(`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 {clamp(f"(- 1.0 (/ (`self.PressTime{s}`) {long(s)}))", "0.0", "1.0")} 2.0)')
    # poses are stored as lever, brake, open, point; jobs are 0 rim, 1 lever, 2 handbrake, 3 press. Press uses the fourth pose
    for s, sign in (('L', -1), ('R', 1)):
        zc = '(`self.Side`)' if s == 'L' else '(- 0.0 (`self.Side`))'; o = 'R' if s == 'L' else 'L'; side = '-1.0' if s == 'L' else '1.0'; home = '(* -1.0 (`self.Home`))' if s == 'L' else '(`self.Home`)'; out = lambda v: f'(- 0.0 {v})' if s == 'L' else v
        b.write(f'''
(fn `Send{s}`
  (params (Job :type Integer) (Th :type Float) (Time :type Float))
  ; the hand leaves whatever it holds and goes somewhere else
  (set `self.From{s}` (`self.Now{s}`)) (set `self.Snap{s}` (`self.Bones{s}`))
  (set `self.Job{s}` Job) (set `self.Go{s}` 0.0) (set `self.Time{s}` Time) (if (== Job 0) (set `self.Th{s}` Th) (bind _good (`self.GoodHold` {out('Th')} {side})) (set `self.Place{s}` _good)))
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
        (if (> (`self.Steady`) 0.05) (bind _home (`self.GoodHold` (`self.Home`) {side}))
          (if (and (> (`self.Steady`) {0.45 if s == 'R' else 0.75}) (> {ab("(- " + out(f"(`self.Th{s}`)") + " _home)")} 0.30) (not _alone)) (`self.Send{s}` 0 {home} 0.42)
            ; the rim slipped and stopped under half a hand: it slides on a little
            (else (bind _here (`self.GoodHold` {out(f"(`self.Th{s}`)")} {side})) (set `self.Th{s}` {out(f"(`KismetMathLibrary.FInterpTo` " + out(f"(`self.Th{s}`)") + " _here Dt 7.0)")})))))))))))
(fn `Hold{s}`
  (params (Dt :type Float))
  ; on its way to the rim the hand looks for a place where all its fingers lie the same way
  (if (and (== (`self.Job{s}`) 0) (< (`self.Go{s}`) 1.0)) (bind _good (`self.GoodHold` {out(f"(`self.Th{s}`)")} {side})) (set `self.Place{s}` (`KismetMathLibrary.FInterpTo` (`self.Place{s}`) _good Dt 20.0))
    (else (set `self.Place{s}` {out(f"(`self.Th{s}`)")})))
  (set `self.Go{s}` (`KismetMathLibrary.FMin` 1.0 (+ (`self.Go{s}`) (/ Dt (`KismetMathLibrary.FMax` 0.05 (`self.Time{s}`))))))
  (if (and (== (`self.Job{s}`) 0) (>= (`self.Go{s}`) 1.0)) (set `self.Th{s}` {out(f"(`self.Place{s}`)")}))
  (bind _job (`self.Job{s}`)) (bind _a (`self.Place{s}`))
  (if (== _job 0) (`self.RimAt` _a) (set `self.Aim` (`KismetMathLibrary.MakeTransform` (+ (`KismetMathLibrary.TransformLocation` (`self.Aim`) (0.0 0.0 0.0)) {vec('0.0', zc, '0.0')}) (`KismetMathLibrary.TransformRotation` (`self.Aim`) (struct :`Yaw` 0)) (1.0 1.0 1.0))))
''' + (f'''  {held(1, "0", "LeverPart")}
  {held(2, "1", "BrakePart")}
  (if (== _job 3) (set `self.Aim` {pushed('R')}))
''' if s == 'R' else f'''  (if (== _job 4) (set `self.Aim` (`KismetArrayLibrary.Array_Get` (`self.BeltHands`) (`self.BeltAt`))))
  (if (== _job 5) (set `self.Aim` {pushed('L')}))
''') + f'''  (bind _go (`self.Go{s}`))
  (if (< _go 1.0)
    (bind _t (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 _go 2.0)) (bind _lift (`KismetMathLibrary.Sin` (* 3.14159 _t)))
    (set `self.Aim` {TL(f"(`self.From{s}`)", "(`self.Aim`)", "_t")})
    ; over the rim or up from the lever in an arc, never straight through things
    (set `self.Aim` (`KismetMathLibrary.MakeTransform` (+ (`KismetMathLibrary.TransformLocation` (`self.Aim`) (0.0 0.0 0.0)) (* _lift (`KismetMathLibrary.SelectVector` (-11.0 0.0 6.0) {'(-3.0 0.0 5.0)' if s == 'R' else '(`KismetMathLibrary.SelectVector` (15.0 0.0 3.0) (2.0 5.0 4.0) (== (`self.BeltStep`) 2))'} (== _job 0)))) (`KismetMathLibrary.TransformRotation` (`self.Aim`) (struct :`Yaw` 0)) (1.0 1.0 1.0))))
  (set `self.Now{s}` (`self.Aim`))
  (bind (_loc _rot _scale) (`KismetMathLibrary.BreakTransform` (`self.Aim`)))
''' + (f'''  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` _loc)) (bind (_roll _pitch _yaw) (`KismetMathLibrary.BreakRotator` _rot))
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.HandL`) {vec("_x", "(- 0.0 _y)", "_z")} {rotm("(- 0.0 _roll)", "_pitch", "(- 0.0 _yaw)")} false false)
''' if s == 'L' else '''  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.HandR`) _loc _rot false false)
''') + f'''  (bind _open {sf("0.0", sf(soft(0.0, 0.32, "_go"), "(- 1.0 " + soft(0.55, 1.0, "_go") + ")", "(< _go 0.5)"), "(>= _go 1.0)")})
  (set `self.Flex{s}` (`KismetMathLibrary.FInterpTo` (`self.Flex{s}`) (- 1.0 (* 0.85 _open)) Dt 18.0))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Glove{s}`) "Flex" (`self.Flex{s}`))
  (bind _shape (select `int` _job :`0` 0 :`1` 1 :`2` 2 :`3` (select `bool` {at('ButtonKnob', f'(`self.PressJob{s}`)')} :`true` 5 :`false` 4) :`4` 5 :`5` (select `bool` {at('ButtonKnob', f'(`self.PressJob{s}`)')} :`true` 5 :`false` 4)))
  (if (== _job 0) (for _f (range 0 4) (bind _w (`self.SpokeAt` (* 57.29578 (- (* {side} (+ _a (select `int` _f :`0` {T['places'][0]} :`1` {T['places'][1]} :`2` {T['places'][2]} :`3` {T['places'][3]}))) (`self.SteerNow`))))) (`KismetArrayLibrary.Array_Set` (`self.Cover{s}`) _f _w true)))
  (for _k (range 0 15)
    (`self.FingerAt` _k _shape _a (`self.Loose{s}`) (`KismetArrayLibrary.Array_Get` (`self.Cover{s}`) (`KismetMathLibrary.Divide_IntInt` _k 3)))
    (if (< _go 0.5) (set `self.Finger` {at(f"Snap{s}", "_k")}))
    (if (> _open 0.001) (set `self.Finger` {TL("(`self.Finger`)", at("Poses", "(+ 30 _k)"), "_open")}))
    (`KismetArrayLibrary.Array_Set` (`self.Bones{s}`) _k (`self.Finger`) true)
    (`PoseableMeshComponent.SetBoneTransformByName` (`self.Hand{s}`) {at("BoneNames", "_k")} (`self.Finger`) "ComponentSpace")))
''')
        L1, L2, el = T['L1'] * 100, T['L2'] * 100, T['elbow']
        b.write(f'''
(fn `Sleeve{s}`
  ; shoulder, elbow and wrist from two lengths; the elbow hangs out to the side. All in right-hand space, the left sleeve is mirrored by its scale
  (bind _hand (`self.Now{s}`)) (bind _wrist (`KismetMathLibrary.TransformLocation` _hand {vec(*pos(T["wrist"]).to_tuple())})) 
  ; what is out of reach pulls the shoulder along
  (bind _sit (+ (`self.Shoulder`) {vec('0.0', zc, '0.0')})) (bind _shoulder (+ _sit (* (`KismetMathLibrary.Normal` (- _wrist _sit) 0.0001) (`KismetMathLibrary.FMax` 0.0 (- (`KismetMathLibrary.VSize` (- _wrist _sit)) {L1 + L2 - 1.5:.2f})))))
  (bind _d (`KismetMathLibrary.Normal` (- _wrist _shoulder) 0.0001)) (bind _dist (`KismetMathLibrary.FMin` (`KismetMathLibrary.VSize` (- _wrist _shoulder)) {L1 + L2 - 0.2}))
  (bind _along (/ (+ {L1 * L1 - L2 * L2:.4f} (* _dist _dist)) (* 2.0 _dist))) (bind _up (`KismetMathLibrary.Sqrt` (`KismetMathLibrary.FMax` 0.0 (- {L1 * L1:.4f} (* _along _along)))))
  (bind _hint {vec(el[0], el[2], el[1])}) (bind _side (`KismetMathLibrary.Normal` (- _hint (* _d (`KismetMathLibrary.Dot_VectorVector` _hint _d))) 0.0001))
  (bind _elbow (+ _shoulder (* _d _along) (* _side _up)))
  (bind _f (`KismetMathLibrary.Normal` (- _elbow _wrist) 0.0001)) (bind _u (`KismetMathLibrary.Normal` (- _shoulder _elbow) 0.0001)) (bind _in (`KismetMathLibrary.Normal` (- _u _f) 0.0001))
  (bind _back (* -1.0 (`KismetMathLibrary.TransformDirection` _hand (0.0 0.0 1.0)))) (bind _palm (`KismetMathLibrary.TransformDirection` _hand (0.0 1.0 0.0)))
''' + ''.join(f'''  (`PoseableMeshComponent.SetBoneTransformByName` (`self.Arm{s}`) "{n}" (`KismetMathLibrary.MakeTransform` {p} (`KismetMathLibrary.MakeRotFromZY` {z} {y}) (1.0 1.0 1.0)) "ComponentSpace")\n''' for n, p, z, y in (('Wrist', '_wrist', '(+ _f _back)', '_palm'), ('Fore', '_elbow', '_f', '_in'), ('Half', '_elbow', '(+ _f _u)', '_in'), ('Upper', '_shoulder', '_u', '_in'))) + ')\n')
    getgear = f'(`ChaosVehicleMovementComponent.GetTargetGear` {mv})'
    b.write(f'''
(fn `MoveWheel`
  (params (Dt :type Float))
  ; the wheel in the driver's hands turns as far as the card says, as fast as arms can do it
  ; the inner front wheel turns further than the outer one: the middle of both is the same to the left and to the right
  (bind _front (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 0)) (bind _other (`KismetArrayLibrary.Array_Get` (`ChaosWheeledVehicleMovementComponent.Wheels` {mv}) 1))
  (if (and (`KismetSystemLibrary.IsValid` _front) (`KismetSystemLibrary.IsValid` _other)) (set `self.WheelTurn` {clamp("(* (+ (`ChaosVehicleWheel.GetSteerAngle` _front) (`ChaosVehicleWheel.GetSteerAngle` _other)) (* 0.5 (`self.Flip`) (`self.Ratio`)))", "(- 0.0 (`self.Turn`))", "(`self.Turn`)")}))
  (set `self.SteerSoft` (`KismetMathLibrary.FInterpTo` (`self.SteerSoft`) (`self.WheelTurn`) Dt 11.0))
  (bind _was (`self.SteerNow`)) (set `self.LeverWait` (`self.SteerNow`))
  (set `self.SteerNow` (`KismetMathLibrary.FInterpTo_Constant` (`self.SteerNow`) (`self.SteerSoft`) Dt 8.0))
  (bind _dw (- (`self.SteerNow`) (`self.LeverWait`)))
  (set `self.Steady` {sf("(+ (`self.Steady`) Dt)", "0.0", f"(< {ab('_dw')} (* 0.35 Dt))")})
  (`SceneComponent.K2_SetRelativeRotation` (`self.Rim`) {rotm("(* (`self.SteerNow`) (`self.Flip`) 57.2958)", "0.0", "0.0")} false false)
  (if (or (`self.Inside`) (`self.MapOn`)) (`self.TurnL` _dw Dt) (`self.TurnR` _dw Dt)))
(fn `MoveLever`
  (params (Dt :type Float))
  ; the lever leaves its old gate, crosses neutral and goes into the new one. In the cabin it waits for the hand
  (bind _gear {getgear})
  (if (and (!= _gear (`self.LeverGear`)) (>= (`self.LeverP`) 1.0))
    (bind _same (`self.SameGate` (`self.LeverGear`) _gear))
    (if _same (set `self.LeverGear` _gear)
    (elif (or (not (`self.Inside`)) (and (== (`self.JobR`) 1) (>= (`self.GoR`) 0.96)) (> (`self.LastShift`) 0.7))
      (set `self.LeverFrom` (`self.LeverGear`)) (set `self.LeverGear` _gear) (set `self.LeverP` 0.0) (set `self.LastShift` 0.0) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) {sf('1.30', '0.55', '(< (`self.SinceShift`) 3.0)')})) (set `self.SinceShift` 0.0)
      (else (set `self.LastShift` (+ (`self.LastShift`) Dt)) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.35))))))
  (set `self.LeverP` (`KismetMathLibrary.FMin` 1.0 (+ (`self.LeverP`) (/ Dt 0.40)))) (bind _p (`self.LeverP`))
  (if (`self.HasLever`)
  (bind (_r0 _q0 _z0) (`KismetMathLibrary.BreakVector` {gate('(`self.LeverFrom`)')})) (bind (_r1 _q1 _z1) (`KismetMathLibrary.BreakVector` {gate('(`self.LeverGear`)')}))
  (bind _pitch (+ (`self.Rest`) (* (- _q0 (`self.Rest`)) (- 1.0 {soft(0.0, 0.34, "_p")})) (* (- _q1 (`self.Rest`)) {soft(0.62, 1.0, "_p")})))
  (`SceneComponent.K2_SetRelativeRotation` (`self.LeverPart`) {rotm("(`KismetMathLibrary.Lerp` _r0 _r1 " + soft(0.28, 0.68, "_p") + ")", "(+ _pitch (* 0.10 (`KismetMathLibrary.Sin` (* 95.0 (`GameplayStatics.GetTimeSeconds`)))))", "0.0")} false false)))
(fn `AskGear`
  (params (Step :type Integer))
  ; Shift and F. In the cabin the hand has to get to the lever first
  (bind _next (`KismetMathLibrary.Clamp` (+ Step {getgear}) -1 (`self.Gears`)))
  (if (and (== _next {getgear}) (> Step 0)) {snd("S_NoShift")}
    (else (set `self.WantGear` _next) (set `self.Shifted` true) (set `self.Linger` 1.0)))
  (bind _same (`self.SameGate` {getgear} _next))
  (if (or (not (`self.Inside`)) (and _same (!= _next {getgear}))) (set `self.Shifted` false) (set `self.Linger` 0.0) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} _next false)))
(fn `AskPress`
  (params (Which :type Integer))
  ; a button wants a finger: it waits until the hand is free. The numbers are those of the card
  (if (< Which (`self.Buttons`)) (if (> {at('ButtonSide', 'Which')} 0.0) (`KismetArrayLibrary.Array_Set` (`self.AskedR`) Which true true) (else (`KismetArrayLibrary.Array_Set` (`self.AskedL`) Which true true)))))
''' + ''.join(f'''(fn `Press{s}`
  (params (Dt :type Float))
  ; the finger is there: the button works at once. As long as the mouse holds it, the finger stays, and letting go is told to the car
  (if (not (`self.Fired{s}`)) (set `self.Fired{s}` true) (set `self.HeldTime` 0.0) (`KismetArrayLibrary.Array_Set` (`self.Asked{s}`) (`self.PressJob{s}`) false true) (set `self.Done` (`self.PressJob{s}`)))
  (set `self.PressTime{s}` (- (`self.PressTime{s}`) Dt))
  (if (and (`self.Holding`) (== (`self.HoldJob`) (`self.PressJob{s}`))) (set `self.PressTime{s}` (`KismetMathLibrary.FMax` (`self.PressTime{s}`) 0.01)) (set `self.HeldTime` (+ (`self.HeldTime`) Dt))
    (elif (> (`self.HeldTime`) 0.35) (set `self.Let` (`self.PressJob{s}`)) (set `self.HeldTime` 0.0))))
''' for s in 'RL') + f'''(fn `MoveJobs`
  (params (Dt :type Float))
  ; one hand, one job at a time: handbrake before gears, gears before buttons, and what has to wait comes afterwards
  ; between quick gear changes the hand waits on the lever. Style 0 holds nine and three, 1 ten and two, 2 drives with one hand and rests the other on the lever
  (set `self.SinceShift` (+ (`self.SinceShift`) Dt)) (set `self.Home` (select `int` (`self.GripStyle`) :`0` {HOME} :`1` 0.92 :`2` {HOME}))
  (if (and (`self.HasLever`) (== (`self.GripStyle`) 2) (< {ab('(`self.WheelTurn`)')} 0.6)) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.2)))
  (set `self.Linger` (- (`self.Linger`) Dt)) (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv})) (bind _gear {getgear})
  (if (and (`ChaosVehicleMovementComponent.GetUseAutoGears` {mv}) (> _gas 0.4) (> _gear 0) (< _gear (`self.Gears`)) (> (`ChaosWheeledVehicleMovementComponent.GetEngineRotationSpeed` {mv}) (`self.Ready`))) (bind _same (`self.SameGate` _gear (+ 1 _gear))) (if (not _same) (set `self.Linger` (`KismetMathLibrary.FMax` (`self.Linger`) 0.30))))
  (bind _press (or (`KismetArrayLibrary.Array_Contains` (`self.AskedR`) true) (and (== (`self.JobR`) 3) (> (`self.PressTimeR`) 0.0))))
  ; something to press: only wait until the lever is in
  (if (and _press (> (`self.Linger`) 0.5)) (set `self.Linger` 0.5))
  (bind _want (select `bool` (and (`self.HandOn`) (`self.HasBrake`)) :`true` 2 :`false` (select `bool` (or (> (`self.Linger`) 0.0) (`self.Shifted`)) :`true` 1 :`false` (select `bool` _press :`true` 3 :`false` 0))))
  ; a second button right after the first one is a new job too
  (if (and (or (!= _want (`self.JobR`)) (and (== _want 3) (<= (`self.PressTimeR`) 0.0))) (or (>= (`self.GoR`) 1.0) (== _want 2) (and (== (`self.JobR`) 0) (> _want 0)))
      ; while the left hand is busy with the belt the right one keeps the wheel
      (or (== (`self.JobL`) 0) (== _want 0) (== _want 2)))
    (if (== _want 3) (set `self.PressJobR` (`KismetArrayLibrary.Array_Find` (`self.AskedR`) true)) (set `self.PressTimeR` {long('R')}) (set `self.FiredR` false))
    (`self.SendR` _want (`self.Home`) (select `int` _want :`0` 0.36 :`1` 0.30 :`2` 0.26 :`3` 0.34)))
  (if (and (== (`self.JobR`) 1) (>= (`self.GoR`) 0.98) (`self.Shifted`)) (set `self.Shifted` false) (set `self.Linger` 0.45) (`ChaosVehicleMovementComponent.SetTargetGear` {mv} (`self.WantGear`) false))
  (if (and (== (`self.JobR`) 3) (>= (`self.GoR`) 1.0)) (`self.PressR` Dt)))
(fn `MoveFeet`
  (params (Dt :type Float))
  (bind _brake (`ChaosVehicleMovementComponent.GetBrakeInput` {mv})) (bind _gas (`ChaosVehicleMovementComponent.GetThrottleInput` {mv}))
  (set `self.LegSide` (`KismetMathLibrary.FInterpTo` (`self.LegSide`) {sf("1.0", "0.0", "(> _brake 0.05)")} Dt 13.0)) (set `self.LegPush` (`KismetMathLibrary.FInterpTo` (`self.LegPush`) (`KismetMathLibrary.FMax` _brake _gas) Dt 11.0))
  (`SceneComponent.K2_SetRelativeRotation` (`self.DriverLeg`) {rotm("0.0", "(+ (* 4.5 (`self.LegPush`)) (* 3.0 (`KismetMathLibrary.Sin` (* 3.14159 (`self.LegSide`)))))", "(* (`self.Swing`) (`self.LegSide`))")} false false))
(fn `ApplyGlove`
  ; 0 brown, 1 black, 2 grey
  (bind _dye {sf("0.0", "1.0", "(== (`self.GloveColor`) 0)")}) (bind _tone (`KismetMathLibrary.SelectColor` (struct :`R` 0.017 :`G` 0.0165 :`B` 0.017 :`A` 1) (struct :`R` 0.135 :`G` 0.133 :`B` 0.130 :`A` 1) (== (`self.GloveColor`) 1)))
  {' '.join(f'(if (`KismetSystemLibrary.IsValid` (`self.Glove{s}`)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Glove{s}`) "Dye" _dye) (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Glove{s}`) "Tone" _tone))' for s in 'LR')})
''')
    strap = lambda n, a: f'(bind _d{n} (- (`self.TongueAt`) {a})) (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.{n}`) {a} (`KismetMathLibrary.MakeRotFromXZ` _d{n} (1.0 0.0 0.35)) false false) (`SceneComponent.SetRelativeScale3D` (`self.{n}`) {vec(f"(* 0.01 (`KismetMathLibrary.VSize` _d{n}))", "1.0", "1.0")})'
    # how the head answers. x forwards, y sideways, z up: cm it moves for the car's acceleration; spring: 2.3 to 3.2 swings a second; brake: how fast a swing dies
    HEAD = dict(x=1.35, y=1.9, z=1.5, hit=0.8, spring=(200.0, 260.0, 400.0), brake=(9.0, 9.0, 8.0))
    card = lambda n: f'(`{CARD}.{n}` (`self.Card`))'; copy = lambda *names: ' '.join(f'(set `self.{n}` {card(n)})' for n in names)
    b.write(f'''
(fn `MoveHead`
  (params (Dt :type Float))
  ; the head is a weight on a spring: when the car moves away under it, it stays behind and swings back. It feels the change of speed at the seat, bumps and slopes included, in the car's own directions (m/s2)
  (bind _h (`KismetMathLibrary.FMin` Dt 0.033)) (bind _seat (`KismetMathLibrary.TransformLocation` (`SceneComponent.K2_GetComponentToWorld` (`self.Frame`)) (`self.EyeAt`))) (bind _v (* 0.01 (`PrimitiveComponent.GetPhysicsLinearVelocityAtPoint` (`self.Frame`) _seat "None")))
  (if (not (`self.HeadOn`)) (set `self.HeadOn` true) (set `self.HeadAt` (0.0 0.0 0.0)) (set `self.HeadSpeed` (0.0 0.0 0.0)) (set `self.Felt` (0.0 0.0 0.0))
    (else (set `self.Felt` (`KismetMathLibrary.VInterpTo` (`self.Felt`) (`KismetMathLibrary.ClampVectorSize` (- (`KismetMathLibrary.LessLess_VectorRotator` (+ (* (- _v (`self.SeatSpeed`)) (/ 1.0 (`KismetMathLibrary.FMax` 0.002 Dt))) (0.0 0.0 9.81)) (`Actor.K2_GetActorRotation` (`self.Car`))) (0.0 0.0 9.81)) 0.0 45.0) Dt 24.0))))
  (set `self.SeatSpeed` _v)
  ; ordinary driving and a hit are two things: what is stronger than nine has its own setting. The belt holds half of it back
  (bind _soft (`KismetMathLibrary.ClampVectorSize` (`self.Felt`) 0.0 9.0)) (bind _belt {sf('0.5', '1.0', '(`self.Belted`)')})
  (bind _push (* -100.0 _belt (+ (* _soft {vec(f'(* {HEAD["x"]} (`self.HeadLean`))', f'(* {HEAD["y"]} (`self.HeadSide`))', f'(* {HEAD["z"]} (`self.HeadUp`))')}) (* {HEAD["hit"]} (`self.HeadHit`) (- (`self.Felt`) _soft)))))
  (set `self.HeadSpeed` (+ (`self.HeadSpeed`) (* _h (- _push (* (`self.HeadAt`) {vec(*HEAD["spring"])}) (* (`self.HeadSpeed`) {vec(*HEAD["brake"])})))))
  (bind (_nx _ny _nz) (`KismetMathLibrary.BreakVector` (+ (`self.HeadAt`) (* _h (`self.HeadSpeed`))))) (set `self.HeadAt` {vec(clamp('_nx', '-7.0', '11.0'), clamp('_ny', '-9.0', '9.0'), clamp('_nz', '-7.0', '7.0'))})
  ; the eyes go ahead into the bend
  (set `self.Gaze` (`KismetMathLibrary.FInterpTo` (`self.Gaze`) (* (`KismetMathLibrary.FMin` 1.0 (`self.HeadLean`)) {clamp('(* 3.6 (`self.Flip`) (`self.SteerNow`))', '-8.0', '8.0')} {clamp('(* 0.2 (`KismetMathLibrary.VSize` _v))', '0.0', '1.0')}) Dt 2.4)))
(fn `AskBelt`
  ; B. In the cabin the left hand does it, seen from outside it is done at once
  (if (`self.HasBelt`) (if (`self.Here`) (if (== (`self.BeltStep`) 0) (set `self.BeltAsked` true))
    (else (set `self.Belted` (not (`self.Belted`))) (if (`self.Belted`) {snd("S_BeltClick")} (else {snd("S_BeltOff")}))))))
(fn `MoveBelt`
  (params (Dt :type Float))
  (set `self.BeltTime` (+ (`self.BeltTime`) Dt)) (set `self.BeltFly` (`KismetMathLibrary.FMin` 1.0 (+ (`self.BeltFly`) (/ Dt 0.55))))
  (if (== (`self.BeltStep`) 0)
    (if (and (`self.BeltAsked`) (== (`self.JobL`) 0) (>= (`self.GoL`) 1.0) (== (`self.JobR`) 0) (>= (`self.GoR`) 1.0) (< {ab('(`self.SteerNow`)')} 1.2))
      (set `self.BeltAsked` false) (set `self.BeltAt` (select `bool` (`self.Belted`) :`true` 1 :`false` 0)) (set `self.BeltStep` 1) (`self.SendL` 4 0.0 0.50)
      ; its buttons: the light switch and the stalk
      (elif (and (== (`self.JobL`) 5) (>= (`self.GoL`) 1.0)) (`self.PressL` Dt) (if (<= (`self.PressTimeL`) 0.0) (`self.SendL` 0 (* -1.0 (`self.Home`)) 0.36))
      (elif (and (`KismetArrayLibrary.Array_Contains` (`self.AskedL`) true) (== (`self.JobL`) 0) (>= (`self.GoL`) 1.0) (== (`self.JobR`) 0) (>= (`self.GoR`) 1.0) (< {ab('(`self.SteerNow`)')} 1.2))
        (set `self.PressJobL` (`KismetArrayLibrary.Array_Find` (`self.AskedL`) true)) (set `self.PressTimeL` {long('L')}) (set `self.FiredL` false) (`self.SendL` 5 0.0 0.34))))
    (elif (== (`self.BeltStep`) 3) (if (> (`self.BeltTime`) 0.16) (set `self.BeltStep` 0) (`self.SendL` 0 (* -1.0 (`self.Home`)) 0.42))
    (elif (>= (`self.GoL`) 1.0)
      (if (== (`self.BeltStep`) 2) (set `self.TongueHeld` false) (set `self.Belted` true) (set `self.BeltTime` 0.0) (set `self.BeltStep` 3) {snd("S_BeltClick")}
        (elif (`self.Belted`) (set `self.Belted` false) (set `self.BeltFly` 0.0) (set `self.BeltTime` 0.0) (set `self.BeltStep` 3) {snd("S_BeltOff")}
        (else (set `self.TongueHeld` true) (set `self.BeltAt` 1) (set `self.BeltStep` 2) (`self.SendL` 4 0.0 0.75) {snd("S_BeltPull")}))))))
  ; the tongue is in the hand, on its way back to the pillar, or hangs there. The hand is known in a mirrored car
  (bind _held (* (`KismetMathLibrary.TransformLocation` (`self.NowL`) {vec(*pos(T['pinch']['at']).to_tuple())}) (1.0 -1.0 1.0)))
  (set `self.TongueAt` (`KismetMathLibrary.SelectVector` _held (`KismetMathLibrary.VLerp` (+ (`self.Buckle`) (1.2 0.0 3.4)) (`self.Hang`) (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.BeltFly`) 2.0)) (`self.TongueHeld`)))
  (bind _out (and (not (`self.Belted`)) (or (`self.TongueHeld`) (< (`self.BeltFly`) 1.0)))) (bind _way (- (`self.TongueAt`) (`self.Ring`)))
  (`SceneComponent.SetVisibility` (`self.Belt`) (`self.Belted`) false) (`SceneComponent.SetVisibility` (`self.Tongue`) (and (`self.HasBelt`) (not (`self.Belted`))) false) (`SceneComponent.SetVisibility` (links (`self.Strap`) (`self.Strap2`)) _out false)
  (if (not (`self.Belted`)) (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.Tongue`) (`self.TongueAt`) (`KismetMathLibrary.MakeRotFromXZ` (`KismetMathLibrary.SelectVector` _way (0.0 -0.13 -1.0) _out) (1.0 0.0 0.25)) false false))
  (if _out {strap('Strap', '(`self.Ring`)')} {strap('Strap2', '(`self.Floor`)')}))
(fn `LookFor`
  ; what can be used and lies in the middle of the picture. A small thing wins over a window behind it, the nearest to the middle wins of all. Looked up every second frame
  (set `self.LookTurn` (- 1 (`self.LookTurn`)))
  (if (== (`self.LookTurn`) 0) (set `self.Seen` -1) (set `self.Near` 9.0) (bind _from (`SceneComponent.GetRelativeTransform` (`self.Eye`))) (bind _eye (`KismetMathLibrary.TransformLocation` _from (0.0 0.0 0.0))) (bind _dir (`KismetMathLibrary.TransformDirection` _from (1.0 0.0 0.0)))
    (for _k (range 0 (`KismetArrayLibrary.Array_Length` (`self.SpotDo`)))
      (bind _do {at('SpotDo', '_k')}) (bind _half {at('SpotHalf', '_k')}) (bind (_hx _hy _hz) (`KismetMathLibrary.BreakVector` _half)) (bind _v (- {at('SpotAt', '_k')} _eye)) (bind _t (`KismetMathLibrary.Dot_VectorVector` _v _dir))
      (if (not (or (and (== _do -2) (`self.Belted`)) (and (== _do -3) (not (`self.Belted`)))))
        (if (> _hx 0.0)
          (bind (_vx _vy _vz) (`KismetMathLibrary.BreakVector` _v)) (bind (_dx _dy _dz) (`KismetMathLibrary.BreakVector` _dir)) (bind _far (`KismetMathLibrary.SafeDivide` _vy _dy))
          (if (and (> _far 1.0) (< {ab('(- (* _dx _far) _vx)')} _hx) (< {ab('(- (* _dz _far) _vz)')} _hz) (> (`self.Near`) 2.0)) (set `self.Near` 2.0) (set `self.Seen` _k))
          (else (bind _off (/ (`KismetMathLibrary.VSize` (- _v (* _dir _t))) (+ {at('SpotSize', '_k')} (* 0.012 _t))))
            (if (and (> _t 0.0) (< _off 1.0) (< _off (`self.Near`))) (set `self.Near` _off) (set `self.Seen` _k))))))
    (set `self.Spot` (`self.Seen`))))
(fn `Click`
  ; the mouse button: the hand goes and does it. Done 100 is the handbrake, which the car keeps pulled
  (if (and (`self.Inside`) (not (`self.MapOn`)) (not (`self.Holding`)) (>= (`self.Spot`) 0)) (bind _do {at('SpotDo', '(`self.Spot`)')})
    (if (>= _do 0) (set `self.HoldJob` _do) (set `self.Holding` true) (`self.AskPress` _do)
      (elif (== _do -4) (set `self.HoldJob` -1) (set `self.Holding` true) (set `self.Done` 100) (else (set `self.HoldJob` -1) (set `self.Holding` true) (`self.AskBelt`))))))
(fn `Unclick`
  (set `self.Holding` false))
(fn `LookAround`
  (params (Dt :type Float))
  ; the mouse turns the head. While driving it comes back to the road by itself
  (bind _pc (`GameplayStatics.GetPlayerController` 0)) (bind (_mx _my) (`PlayerController.GetInputMouseDelta` _pc))
  (if (or (> (+ {ab("_mx")} {ab("_my")} {ab("(`self.StickX`)")} {ab("(`self.StickY`)")}) 0.02) (and (>= (`self.Spot`) 0) (< (`self.LookIdle`) 1.2) (`self.Holding`))) (set `self.LookIdle` 0.0) (else (set `self.LookIdle` (+ Dt (`self.LookIdle`)))))
  (set `self.LookYaw` {clamp("(+ (`self.LookYaw`) (* 2.0 (- 1.0 (* 0.6 (`self.Closer`))) (`self.MouseSpeed`) _mx) (* 130.0 Dt (`self.StickX`)))", "-128.0", "128.0")}) (set `self.LookPitch` {clamp("(+ (`self.LookPitch`) (* 1.8 (- 1.0 (* 0.6 (`self.Closer`))) (`self.MouseSpeed`) (`self.MouseWay`) _my) (* 90.0 Dt (`self.StickY`)))", "-62.0", "38.0")})
  (if (and (`self.LookBack`) (> (`self.LookIdle`) 3.0) (> (`KismetMathLibrary.VSize` (`Actor.GetVelocity` (`self.Car`))) 250.0)) (set `self.LookYaw` (`KismetMathLibrary.FInterpTo` (`self.LookYaw`) 0.0 Dt 2.2)) (set `self.LookPitch` (`KismetMathLibrary.FInterpTo` (`self.LookPitch`) 0.0 Dt 2.2)))
  ; the eyes follow the hand down to the lever for a moment
  (set `self.Glance` (`KismetMathLibrary.FInterpTo` (`self.Glance`) {sf("1.0", "0.0", "(== (`self.JobR`) 1)")} Dt 5.0))
  (bind _far (`KismetMathLibrary.FMax` 0.0 (/ (- {ab("(`self.LookYaw`)")} 40.0) 88.0))) (bind _turn (* _far (`KismetMathLibrary.SignOfFloat` (`self.LookYaw`))))
  ; and the hand with the belt: to the pillar, then to the buckle. At speed they hardly leave the road
  (bind _road {sf('0.35', '1.0', '(> (`KismetMathLibrary.VSize` (`self.SeatSpeed`)) 4.0)')}) (bind _pull (or (== (`self.BeltStep`) 2) (== (`self.BeltStep`) 3) (and (== (`self.BeltStep`) 1) (`self.Belted`))))
  (set `self.BeltYaw` (`KismetMathLibrary.FInterpTo` (`self.BeltYaw`) (* _road (`self.Flip`) {sf('10.0', sf('-58.0', '0.0', '(== (`self.BeltStep`) 1)'), '_pull')}) Dt 6.5)) (set `self.BeltPitch` (`KismetMathLibrary.FInterpTo` (`self.BeltPitch`) (* _road {sf('46.0', sf('14.0', '0.0', '(== (`self.BeltStep`) 1)'), '_pull')}) Dt 6.5))
  (bind (_hx _hy _hz) (`KismetMathLibrary.BreakVector` (`self.HeadAt`))) (bind _time (`GameplayStatics.GetTimeSeconds`))
  ; the engine is felt too: a fraction of a millimetre
  (bind _hum (* (`self.HeadUp`) {sf('0.012', '0.006', '(< (`KismetMathLibrary.VSize` (`self.SeatSpeed`)) 1.0)')}))
  (`SceneComponent.K2_SetRelativeLocationAndRotation` (`self.Eye`) (+ (`self.EyeAt`) (`self.HeadAt`) {vec('(* 5.0 _far)', '(+ (* 9.0 _turn) (* _hum (`KismetMathLibrary.Sin` (* 71.0 _time))))', '(+ (`self.SeatUp`) (* _hum (`KismetMathLibrary.Sin` (* 88.0 _time))))')})
    {rotm('(* 0.55 (`self.HeadLean`) _hy)', '(- (`self.LookPitch`) (+ (`self.Look`) (`self.BeltPitch`) (* 3.5 (`self.Glance`)) (* 0.42 (`self.HeadLean`) _hx)))', '(+ (`self.LookYaw`) (`self.BeltYaw`) (`self.Gaze`) (* 3.0 (`self.Flip`) (`self.Glance`)))')} false false))
(fn `Sit`
  ; the driver takes a seat: everything about this car comes from its card. The car has already given its parts
  {copy('Side', 'Turn', 'Ratio', 'Look', 'Swing', 'Ready', 'Gears', 'Buttons', 'Shoulder', 'EyeAt', 'Gates', 'RimHand', 'RimFingers', 'RimBehind', 'Poses', 'Targets', 'Early', 'Sure', 'Arcs', 'Avoid', 'HasBelt', 'Ring', 'Hang', 'Buckle', 'Floor', 'BeltHands', 'Moves', 'ButtonSide', 'ButtonKnob', 'SpotDo', 'SpotSize', 'SpotAt', 'SpotHalf')} (set `self.Spot` -1) (set `self.Let` -1) (`KismetArrayLibrary.Array_Resize` (`self.CoverL`) 5) (`KismetArrayLibrary.Array_Resize` (`self.CoverR`) 5)
  (set `self.Flip` {sf('-1.0', '1.0', card('Mirror'))}) (set `self.GateLast` (`KismetArrayLibrary.Array_LastIndex` (`self.Gates`))) (set `self.HasLever` (`KismetSystemLibrary.IsValid` (`self.LeverPart`))) (set `self.HasBrake` (and {card('HasBrake')} (`KismetSystemLibrary.IsValid` (`self.BrakePart`))))
  (bind (_nr _np _nz) (`KismetMathLibrary.BreakVector` {gate('0')})) (set `self.Rest` _np)
  (`SceneComponent.SetRelativeScale3D` (`self.DefaultSceneRoot`) {vec('1.0', '(`self.Flip`)', '1.0')})
  ; a mirrored hand shows its inside until the engine makes it anew, and a change of the shadow does that
  (if {card('Mirror')} {' '.join(f'(`PrimitiveComponent.SetCastShadow` (`self.{n}`) {v})' for n in ('HandL', 'HandR', 'ArmL', 'ArmR') for v in ('false', 'true'))})
  (`StaticMeshComponent.SetStaticMesh` (`self.DriverBody`) {card('Body')}) (`StaticMeshComponent.SetStaticMesh` (`self.DriverLeg`) {card('Leg')}) (`StaticMeshComponent.SetStaticMesh` (`self.Belt`) {card('Belt')}) (set `self.BeltFly` 1.0) (`SceneComponent.K2_SetRelativeLocation` (`self.DriverLeg`) {card('Knee')} false false) (`CameraComponent.SetFieldOfView` (`self.Eye`) {card('View')})
  (set `self.GloveL` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.HandL`) 0 null "None")) (set `self.GloveR` (`PrimitiveComponent.CreateDynamicMaterialInstance` (`self.HandR`) 0 null "None")) (`self.ApplyGlove`)
  (set `self.Home` {HOME}) (set `self.SinceShift` 9.0) (set `self.ThL` {-HOME}) (set `self.ThR` {HOME}) (set `self.GoL` 1.0) (set `self.GoR` 1.0) (set `self.LeverP` 1.0) (set `self.JobL` 0) (set `self.JobR` 0) (set `self.Done` -1)
  (set `self.BonesL` (`self.Poses`)) (set `self.BonesR` (`self.Poses`)) (set `self.SnapL` (`self.Poses`)) (set `self.SnapR` (`self.Poses`)) (`KismetArrayLibrary.Array_Resize` (`self.AskedR`) (`self.Buttons`)) (`KismetArrayLibrary.Array_Resize` (`self.AskedL`) (`self.Buttons`)))
(fn `Move`
  (params (Dt :type Float))
  ; once a frame, called by the car
  (`SceneComponent.SetVisibility` (links (`self.HandL`) (`self.HandR`) (`self.ArmL`) (`self.ArmR`) (`self.DriverBody`) (`self.DriverLeg`)) (`self.Here`) false)
  ; an open window lets snow fall on the glove beside it; it melts and leaves the leather wet
  (set `self.GloveSnow` (`KismetMathLibrary.FInterpTo` (`self.GloveSnow`) (`self.Snowing`) Dt {sf("0.14", "0.45", "(> (`self.Snowing`) (`self.GloveSnow`))")})) (set `self.GloveWet` (`KismetMathLibrary.FInterpTo` (`self.GloveWet`) (`KismetMathLibrary.FMax` (`self.Snowing`) (`self.GloveSnow`)) Dt {sf("0.10", "0.035", "(> (`self.Snowing`) (`self.GloveWet`))")}))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.GloveL`) "Snow" (`self.GloveSnow`)) (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.GloveL`) "Wet" (`self.GloveWet`))
  (if (`self.Here`) (`self.MoveJobs` Dt) (`self.MoveWheel` Dt) (`self.MoveLever` Dt) (`self.HoldL` Dt) (`self.HoldR` Dt) (`self.SleeveL`) (`self.SleeveR`) (`self.MoveFeet` Dt) (`self.MoveBelt` Dt)
    (if (and (`self.Inside`) (not (`self.MapOn`)) (not (`self.Posed`))) (`self.MoveHead` Dt) (`self.LookAround` Dt) (`self.LookFor`) (else (set `self.HeadOn` false) (set `self.Spot` -1)))
    (else (`self.MoveWheel` Dt) (`self.MoveLever` Dt) (set `self.HeadOn` false) (set `self.Spot` -1) (set `self.Holding` false)
      ; a belt that was half on when the view changed is simply done
      (if (!= (`self.BeltStep`) 0) (if (< (`self.BeltStep`) 3) (set `self.Belted` (not (`self.Belted`)))) (set `self.BeltStep` 0) (set `self.TongueHeld` false) (set `self.BeltFly` 1.0) (set `self.JobL` 0) (set `self.GoL` 1.0))
      (`SceneComponent.SetVisibility` (links (`self.Belt`) (`self.Tongue`) (`self.Strap`) (`self.Strap2`)) false false) (set `self.LookYaw` 0.0) (set `self.LookPitch` 0.0) (set `self.Shifted` false) (set `self.Linger` 0.0))))
''')
    b.finish(Done=-1, Let=-1, Spot=-1, BoneNames=T['bones'], HeadUp=1.0, HeadSide=1.0, HeadLean=1.0, HeadHit=1.0, LookBack=True, MouseSpeed=1.0, MouseWay=1.0)
