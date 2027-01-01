"""Snow that the car moves and carries: the heap in front of the bumper, lumps beside the track, lumps that fly, the layer on the roof and the bonnet. Shapes: snowparts.js (export.mjs ... snow).
Run after car_spray.py and car_drive.py, before car_logic.py. Parts: import, materials, logic."""
STEPS = globals().get('STEPS', ('import', 'materials', 'logic'))
from mat import *
from bp import *
import bring
X = layout('snow'); U, MATS = unreal.MaterialUsage, f'{ROOT}/Materials'
WHITE_ = 'float3(0.86, 0.90, 0.96)'
if 'import' in STEPS: bring.meshes(list(X['meshes']))
if 'materials' in STEPS:
    # ---- lying snow: the heap and the lumps beside the track. Roll: the heap turns over while it is pushed
    m = Mat('M_SnowLump')
    k = m.code(NOISE + 'float3 q = L * 9.0; float n = S.fbm(q.xy + q.z) * 0.6 + S.noise(q.yz * 3.1) * 0.4; Rough = 0.92; return ' + WHITE_ + ' * (0.80 + 0.26 * n) * lerp(0.72, 1.0, smoothstep(-0.6, 0.5, normalize(N).z));', 3, dict(L=m.scaled(m.node('LocalPosition')), N=m.node('VertexNormalWS')), dict(Rough=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.3)); m.done([U.MATUSAGE_INSTANCED_STATIC_MESHES])
    m = Mat('M_SnowHeap', tangent_space_normal=False)
    w = m.code(NOISE + 'float r = Dash.w * 1000.0; float n = S.fbm(float2(P0.y * 5.5, P0.x * 4.0 + r * 0.9)) - 0.45; return float3(0.6 * n, 0.0, n) * 17.0 * UV1.x;', 3, dict(P0=m.scaled(m.node('LocalPosition')), Dash=m.world('Dash'), UV1=m.uv(1)))
    t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(w, t, ''); m.set(MP.MP_WORLD_POSITION_OFFSET, t)
    k = m.code(NOISE + 'float2 q = float2(P0.y * 5.5, P0.x * 4.0 + Dash.w * 900.0), f = float2(cos(Car.w), sin(Car.w)); float e = 0.07, h = S.fbm(q); float2 d = float2(S.fbm(q + float2(0.0, e)) - h, S.fbm(q + float2(e, 0.0)) - h) / e * float2(4.0, 5.5) * 0.16 * UV1.x + (float2(S.noise(P0.xy * 31.0), S.noise(P0.yx * 31.0 + 7.0)) - 0.5) * 0.35; Nrm = normalize(normalize(N) - float3(f * d.x + float2(-f.y, f.x) * d.y, 0.0)); return ' + WHITE_ + ' * (0.84 + 0.22 * S.fbm(P0.xy * 9.0));', 3, dict(P0=m.scaled(m.node('LocalPosition')), Dash=m.world('Dash'), Car=m.world('Car'), UV1=m.uv(1), N=m.node('VertexNormalWS')), dict(Nrm=3))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.93)); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.3)); m.done()
    # ---- lumps in the air: a throw with gravity, turning, gone where they land
    m = Mat('M_SnowChunk'); data = {n: m.node('PerInstanceCustomData', data_index=i, const_default_value=0.0) for i, n in enumerate(('Birth', 'Size', 'VX', 'VY', 'VZ', 'Seed'))}
    k = m.code('''float a = Time - Birth; float3 v = float3(VX, VY, VZ), o = v * a - float3(0.0, 0.0, 4.9) * a * a; if (a < 0.0 || a > 2.2 || (a > 0.12 && o.z < -0.10)) return -P0 * 100.0;
float c, q; sincos(a * (5.0 + 9.0 * Seed), c, q); float3 p = P0 * Size; p = float3(p.x * q - p.z * c, p.y, p.x * c + p.z * q); sincos(a * 4.0 + Seed * 6.0, c, q); p = float3(p.x * q - p.y * c, p.x * c + p.y * q, p.z); return (o + p - P0) * 100.0;''', 3, dict(data, P0=m.scaled(m.node('LocalPosition')), Time=m.node('Time')))
    m.set(MP.MP_WORLD_POSITION_OFFSET, k); m.set(MP.MP_BASE_COLOR, m.vector('Color', (0.84, 0.88, 0.95, 1))); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.92)); m.done([U.MATUSAGE_INSTANCED_STATIC_MESHES])
    # ---- the layer on the car. Frost.y: how much of it lies there. uv1.x its share of the full 7 cm, uv1.y 1 on the headlamps
    m = Mat('M_SnowCap', blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, tangent_space_normal=False)
    grow = 'float n = S.fbm(P0.xy * 5.0 + 3.0), thick = UV1.x * smoothstep(0.02, 1.0, Frost.y) * (0.72 + 0.62 * n);'
    w = m.code(NOISE + grow + ' return float3(0.0, 0.0, UV1.y > 0.5 ? 0.0 : thick * 7.0 - 0.35);', 3, dict(P0=m.scaled(m.node('LocalPosition')), UV1=m.uv(1), Frost=m.world('Frost')))
    t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(w, t, ''); m.set(MP.MP_WORLD_POSITION_OFFSET, t)
    k = m.code(NOISE + '''float n = S.fbm(P0.xy * 5.0 + 3.0), fine = S.noise(P0.xy * 41.0); if (UV1.y > 0.5) { float2 q = P0.yz; float r = length(float2(abs(P0.y) - 0.578, P0.z - 0.823)) / 0.088; Mask = smoothstep(0.0, 0.25, Frost.y * 1.35 - 0.30 + 0.55 * (S.fbm(q * 34.0) - 0.45) + 0.30 * smoothstep(0.35, 1.0, r) - 0.25 * (P0.z - 0.823) / 0.088); Nrm = normalize(N); }
else { Mask = step(0.0015, UV1.x * smoothstep(0.02, 1.0, Frost.y) * (0.72 + 0.62 * n) - 0.05); float e = 0.06, h = S.fbm(P0.xy * 5.0 + 3.0); float2 f = float2(cos(Car.w), sin(Car.w)), d = float2(S.fbm(P0.xy * 5.0 + 3.0 + float2(e, 0.0)) - h, S.fbm(P0.xy * 5.0 + 3.0 + float2(0.0, e)) - h) / e * 5.0 * 0.045 * UV1.x * Frost.y + (float2(S.noise(P0.xy * 27.0), S.noise(P0.yx * 27.0 + 7.0)) - 0.5) * 0.22; Nrm = normalize(normalize(N) - float3(f * d.x + float2(-f.y, f.x) * d.y, 0.0)); }
return ''' + WHITE_ + ''' * (0.86 + 0.18 * fine);''', 3, dict(P=m.metres(), P0=m.scaled(m.node('LocalPosition')), N=m.node('VertexNormalWS'), UV1=m.uv(1), Frost=m.world('Frost'), Car=m.world('Car')), dict(Nrm=3, Mask=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_OPACITY_MASK, k, 'Mask'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.93)); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.3)); m.done()
    for n, mat in (('SM_Snow_Cap', 'M_SnowCap'), ('SM_Snow_Heap', 'M_SnowHeap'), ('SM_Snow_Lump', 'M_SnowLump')): bring.dress(n, lambda s, mat=mat: EAL.load_asset(f'{MATS}/{mat}'))
if 'logic' in STEPS:
    niva = EAL.load_asset(f'{ROOT}/Blueprints/BP_Niva'); P = Parts(niva, 'Mesh'); mesh = lambda n: EAL.load_asset(f'{ROOT}/Meshes/{n}'); LUMPS, CHUNKS = 640, 70
    P.add('SnowCap', unreal.StaticMeshComponent, static_mesh=mesh('SM_Snow_Cap'), cast_shadow=False, visible=False); P.add('SnowHeap', unreal.StaticMeshComponent, static_mesh=mesh('SM_Snow_Heap'), relative_location=unreal.Vector(186, 0, 0), cast_shadow=False, visible=False, bounds_scale=1.5)
    P.add('RoofTail', unreal.StaticMeshComponent, relative_location=unreal.Vector(-110, 0, 196)) # where the powder leaves the roof
    for n, y in (('BowL', -62), ('BowR', 62)): P.add(n, unreal.StaticMeshComponent, relative_location=unreal.Vector(178, y, 30)) # where the bumper parts deep snow
    free = dict(cast_shadow=False, absolute_location=True, absolute_rotation=True, absolute_scale=True, affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False)
    P.add('Lumps', unreal.InstancedStaticMeshComponent, static_mesh=mesh('SM_Snow_Lump'), **free); c = P.add('Chunks', unreal.InstancedStaticMeshComponent, static_mesh=mesh('SM_Snow_Lump'), num_custom_data_floats=6, bounds_scale=8.0, **free); c.set_material(0, EAL.load_asset(f'{MATS}/M_SnowChunk')); P.save()
    b = Bp('BP_Niva'); b.var('Integer', 'NextLump', 'NextChunk'); b.var('Float', 'LumpWay', 'ChunkDebt', 'DepthWas', 'CarSnow', 'SlabWait', 'PaceWas', 'Pull'); b.var('Boolean', 'SimpleSnow', 'BowWave'); b.var('Float', 'BowDebt'); b.fn('MakeSnow', 'Chunk', 'DropLump', 'MoveSnow')
    rnd = lambda lo, hi: f'(`KismetMathLibrary.RandomFloatInRange` {lo} {hi})'; mv = '(`self.Chaos Wheeled Vehicle Movement Component`)'; flag = lambda n, v: f'(`SceneComponent.SetVisibility` (`self.{n}`) {v} false)'
    data = ['(`GameplayStatics.GetTimeSeconds`)', f"(* Size {rnd('0.45', '1.15')})", f"(+ (* 0.55 _vx) (* _fx Back) {rnd('-1.1', '1.1')})", f"(+ (* 0.55 _vy) (* _fy Back) {rnd('-1.1', '1.1')})", f"(+ Up {rnd('0.0', '1.6')})", rnd('0.0', '1.0')]
    b.write(f'''
(fn `MakeSnow`
  (for _i (range {LUMPS}) (`InstancedStaticMeshComponent.AddInstance` (`self.Lumps`) (`KismetMathLibrary.MakeTransform` (0.0 0.0 -50000.0) {rotm('0.0', '0.0', '0.0')} (0.01 0.01 0.01)) true))
  (for _j (range {CHUNKS}) (`InstancedStaticMeshComponent.AddInstance` (`self.Chunks`) (`KismetMathLibrary.MakeTransform` (0.0 0.0 -50000.0) {rotm('0.0', '0.0', '0.0')} (1.0 1.0 1.0)) true)))
(fn `Chunk`
  (params (At :type "Vector Structure") (Size :type Float) (Back :type Float) (Up :type Float))
  ; one lump flies. Back: how fast it is thrown against the way the car looks, in metres per second
  (bind (_vx _vy _vz) (`KismetMathLibrary.BreakVector` (* 0.01 (`self.GetVelocity`)))) (bind (_fx _fy _fz) (`KismetMathLibrary.BreakVector` (* -1.0 (`self.GetActorForwardVector`))))
  (`InstancedStaticMeshComponent.UpdateInstanceTransform` (`self.Chunks`) (`self.NextChunk`) (`KismetMathLibrary.MakeTransform` At {rotm('0.0', '0.0', '0.0')} (1.0 1.0 1.0)) true false true)
''' + '\n'.join(f'  (`InstancedStaticMeshComponent.SetCustomDataValue` (`self.Chunks`) (`self.NextChunk`) {i} {v} {"true" if i == len(data) - 1 else "false"})' for i, v in enumerate(data)) + f'''
  (set `self.NextChunk` (mod (+ 1 (`self.NextChunk`)) {CHUNKS})))
(fn `DropLump`
  (params (Part :type "StaticMeshComponent Object Reference") (Side :type Float))
  ; a lump stays beside the wheel mark, half sunk
  (bind _s (* {rnd('0.05', '0.15')} {clamp('(+ 0.55 (* 3.0 (`self.Deep`)))', '0.6', '1.5')}))
  (`InstancedStaticMeshComponent.UpdateInstanceTransform` (`self.Lumps`) (`self.NextLump`)
    (`KismetMathLibrary.MakeTransform` (+ (`SceneComponent.K2_GetComponentLocation` Part) (* (`self.GetActorRightVector`) (* Side {rnd('19.0', '44.0')})) {vec('0.0', '0.0', '(+ -38.5 (* 98.0 (`self.Deep`)))')}) {rotm(rnd('0.0', '360.0'), rnd('0.0', '360.0'), rnd('0.0', '360.0'))} {vec('_s', '_s', '_s')}) true true true)
  (set `self.NextLump` (mod (+ 1 (`self.NextLump`)) {LUMPS})))
(fn `MoveSnow`
  (params (Dt :type Float))
  (bind _v (* 0.01 (`ChaosVehicleMovementComponent.GetForwardSpeed` {mv}))) (bind _fast {ab('_v')})
  ; what melts takes the lumps down with it. They never come up again: new ones are put on the snow of that moment
  (bind _depth (`KismetMaterialLibrary.GetScalarParameterValue` "{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar" "SnowDepth"))
  (if (< _depth (- (`self.DepthWas`) 0.002)) (`SceneComponent.K2_AddWorldOffset` (`self.Lumps`) {vec('0.0', '0.0', '(* 220.0 (- _depth (`self.DepthWas`)))')} false false) (set `self.DepthWas` _depth))
  (if (> _depth (`self.DepthWas`)) (set `self.DepthWas` _depth))
  ; lumps beside the marks: only snow that is deep enough to break into pieces has them, a thin layer is just pressed flat
  (if (and (`self.Grounded`) (not (`self.SimpleSnow`)) (> (`self.Deep`) 0.12) (< (`self.Packed`) 0.6))
    (set `self.LumpWay` (+ (`self.LumpWay`) (* Dt _fast)))
    (if (> (`self.LumpWay`) 0.5) (set `self.LumpWay` {rnd('0.0', '0.2')}) (if (`KismetMathLibrary.RandomBool`) (`self.DropLump` (`self.WheelRL`) -1.0) (else (`self.DropLump` (`self.WheelRR`) 1.0)))))
  ; lumps in the air: from wheels that spin or run fast through deep snow, and from the roof in the wind
  (bind _roof (* (`self.CarSnow`) {clamp('(* 0.12 (- _fast 9.0))', '0.0', '1.0')}))
  (set `self.ChunkDebt` (`KismetMathLibrary.FMin` 3.0 (+ (`self.ChunkDebt`) (* Dt {sf(f"(* {clamp('(* 8.0 (- (`self.Deep`) 0.08))', '0.0', '1.6')} (+ {clamp('(* 1.1 (- _fast 2.0))', '0.0', '13.0')} (* 26.0 (`self.Spin`)) (* 1.6 _fast (`self.LockF`))))", '0.0', '(and (`self.Grounded`) (not (`self.SimpleSnow`)))')}))))
  (if (> (`self.ChunkDebt`) 1.0)
    (set `self.ChunkDebt` (- (`self.ChunkDebt`) 1.0))
    (bind _part (select `int` (mod (`self.NextChunk`) 4) :`0` (`self.WheelRL`) :`1` (`self.WheelRR`) :`2` (`self.WheelFL`) :`3` (`self.WheelFR`)))
    (`self.Chunk` (- (`SceneComponent.K2_GetComponentLocation` _part) (* (`self.GetActorForwardVector`) 24.0) (0.0 0.0 22.0)) 0.10 (+ (* 0.25 _fast) (* 6.0 (`self.Spin`))) (+ 1.1 (* 0.10 _fast) (* 1.6 (`self.Spin`)))))
  (if (< (`KismetMathLibrary.RandomFloat`) (* Dt 16.0 _roof))
    (`self.Chunk` (`KismetMathLibrary.TransformLocation` (`self.GetTransform`) {vec(rnd('-130.0', '10.0'), rnd('-55.0', '55.0'), '172.0')}) 0.16 (* 0.5 _fast) 0.8) (`self.Puff` (`self.RoofTail`) 0.35))
  ; a wave of powder on both sides of the bumper in deep snow: only while the car moves, nothing stays on it. Off until the player has seen it and likes it
  (bind _wave (* {clamp('(* 9.0 (- (`self.Deep`) 0.12))', '0.0', '1.0')} {clamp('(* 0.16 (- _v 2.0))', '0.0', '1.0')} (- 1.0 (* 0.8 (`self.Packed`)))))
  (if (and (`self.BowWave`) (`self.Grounded`) (> _wave 0.05)) (set `self.BowDebt` (+ (`self.BowDebt`) (* Dt 34.0 _wave)))
    (if (> (`self.BowDebt`) 1.0) (set `self.BowDebt` 0.0) (`self.Puff` (`self.BowL`) (+ 0.35 (* 0.5 _wave))) (`self.Puff` (`self.BowR`) (+ 0.35 (* 0.5 _wave)))))
  ; a slab slides off the roof when the car brakes hard or hits a bump with a thick layer on it
  (set `self.SlabWait` (- (`self.SlabWait`) Dt)) (set `self.Pull` (/ (- (`self.PaceWas`) _v) (`KismetMathLibrary.FMax` 0.002 Dt))) (set `self.PaceWas` _v)
  (if (and (> (`self.CarSnow`) 0.30) (< (`self.SlabWait`) 0.0) (> _fast 2.0) (or (> (`self.Pull`) 3.2) (> (`self.Jolt`) 34.0)))
    (set `self.SlabWait` 5.0) (set `self.CarSnow` (* 0.6 (`self.CarSnow`))) (`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/S_SnowFall.S_SnowFall" (* 0.25 (`self.Level`) (`self.VolT`)))
    (for _i (range 16) (`self.Chunk` (`KismetMathLibrary.TransformLocation` (`self.GetTransform`) {vec(rnd('-60.0', '25.0'), rnd('-56.0', '56.0'), rnd('162.0', '172.0'))}) 0.26 -1.6 0.2)))
  {flag('SnowCap', '(> (`self.CarSnow`) 0.03)')})
''')
    b.finish()
print('OK')
