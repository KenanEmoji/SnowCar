"""Snow thrown up by the tyres. Run after car_sound.py and before car_logic.py."""
from bp import *
niva = EAL.load_asset(f'{ROOT}/Blueprints/BP_Niva'); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def parts(): return {str(F.get_variable_name(F.get_data(h))): (h, F.get_associated_object(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(niva)}
P = parts(); N = 150
if 'Puffs' not in P:
    a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', P['Mesh'][0]); a.set_editor_property('new_class', unreal.InstancedStaticMeshComponent); a.set_editor_property('blueprint_context', niva); h, why = ss.add_new_subobject(a); ss.rename_subobject(h, unreal.Text('Puffs')); P = parts()
c = P['Puffs'][1]
for k, v in dict(static_mesh=EAL.load_asset('/Engine/BasicShapes/Plane'), num_custom_data_floats=8, cast_shadow=False, absolute_location=True, absolute_rotation=True, absolute_scale=True, bounds_scale=6.0, affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False).items(): c.set_editor_property(k, v)
c.set_material(0, EAL.load_asset(f'{ROOT}/Materials/M_Spray')); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); EAL.save_loaded_asset(niva, False)
b = Bp('BP_Niva'); b.var('Integer', 'NextPuff'); b.var('Float', 'PuffDebt'); b.fn('Spray', 'Puff', 'MakePuffs')
rnd = lambda lo, hi: f'(`KismetMathLibrary.RandomFloatInRange` {lo} {hi})'; clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'
VALUES = ['(`GameplayStatics.GetTimeSeconds`)', rnd('0.7', '1.5'), rnd('0.3', '0.62'), f"(+ (* 0.42 _vx) {rnd('-0.9', '0.9')})", f"(+ (* 0.42 _vy) {rnd('-0.9', '0.9')})", rnd('0.7', '2.3'), rnd('0.0', '1.0'), 'Power']
DATA = '\n'.join(f'  (`InstancedStaticMeshComponent.SetCustomDataValue` (`self.Puffs`) (`self.NextPuff`) {i} {v} {"true" if i == 7 else "false"})' for i, v in enumerate(VALUES))
b.write(f'''
(fn `MakePuffs`
  (for _i (range {N}) (`InstancedStaticMeshComponent.AddInstance` (`self.Puffs`) (`KismetMathLibrary.MakeTransform` (0.0 0.0 -50000.0) (`KismetMathLibrary.MakeRotator` 0.0 0.0 0.0) (0.01 0.01 0.01)) true)))
(fn `Puff`
  (params (Part :type "StaticMeshComponent Object Reference") (Power :type Float))
  (bind (_px _py _pz) (`KismetMathLibrary.BreakVector` (`SceneComponent.K2_GetComponentLocation` Part)))
  (bind (_vx _vy _vz) (`KismetMathLibrary.BreakVector` (* (`self.GetVelocity`) 0.01)))
  (`InstancedStaticMeshComponent.UpdateInstanceTransform` (`self.Puffs`) (`self.NextPuff`) (`KismetMathLibrary.MakeTransform` (`KismetMathLibrary.MakeVector` _px _py (- _pz 26.0)) (`KismetMathLibrary.MakeRotator` 0.0 0.0 0.0) (0.01 0.01 0.01)) true false true)
{DATA}
  (set `self.NextPuff` (mod (+ 1 (`self.NextPuff`)) {N})))
(fn `Spray`
  (params (Dt :type Float))
  (bind _v (* 0.01 (`KismetMathLibrary.VSize` (`self.GetVelocity`))))
  (bind _side (* 0.01 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`)))))
  (bind _depth (`KismetMaterialLibrary.GetScalarParameterValue` "{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar" "SnowDepth"))
  (if (and (`self.Grounded`) (> _v 2.0))
    (set `self.PuffDebt` (`KismetMathLibrary.FMin` 5.0 (+ (`self.PuffDebt`) (* Dt {clamp('(+ (* 2.6 _v) (* 16.0 _side))', '0.0', '95.0')}))))
    (while (> (`self.PuffDebt`) 1.0)
      (set `self.PuffDebt` (- (`self.PuffDebt`) 1.0))
      (bind _w (mod (`self.NextPuff`) 4))
      (`self.Puff` (select `int` _w :`0` (`self.WheelRL`) :`1` (`self.WheelRR`) :`2` (`self.WheelRL`) :`3` (`self.WheelFR`)) {clamp('(* (`self.Ground`) (+ 0.35 (* 0.045 _v) (* 0.12 _side)) (+ 1.0 (* 3.5 _depth)))', '0.0', '0.85')}))))
''')
b.finish()
