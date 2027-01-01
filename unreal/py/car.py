"""BP_Niva: the game's car on top of the template's vehicle pawn. Parts, physics, cameras and lamps. Logic is in car_logic.py."""
import math
from common import *
BP, V = f'{ROOT}/Blueprints', '/Game/VehicleTemplate/Blueprints'
C = layout('car'); PA = f'{ROOT}/Meshes/SK_Niva_PhysicsAsset.SK_Niva_PhysicsAsset'; PT = 'PhysicsToolsets.PhysicsAssetToolset'
R = lambda p: {'refPath': p}
# ---- collision hull: a low box for the body and a smaller one for the cabin, no wheels. feel.py replaces it, the springs too
for b in tool(PT, 'GetBodyNames', physicsAsset=R(PA))['returnValue']:
    if b != 'Root': tool(PT, 'RemoveBody', physicsAsset=R(PA), boneName=b)
if 'Root' not in tool(PT, 'GetBodyNames', physicsAsset=R(PA))['returnValue']: tool(PT, 'AddBody', physicsAsset=R(PA), boneName='Root')
for s in tool(PT, 'GetBodyShapes', physicsAsset=R(PA), boneName='Root')['returnValue']: print('old shape', s); tool(PT, 'RemoveShape', physicsAsset=R(PA), boneName='Root', shapeName=s.get('shapeName') or s.get('name'))
zero = dict(pitch=0, yaw=0, roll=0)
tool(PT, 'SetBox', physicsAsset=R(PA), boneName='Root', shapeName='Body', center=dict(x=-3, y=0, z=80), rotation=zero, extentX=346, extentY=156, extentZ=52)
tool(PT, 'SetBox', physicsAsset=R(PA), boneName='Root', shapeName='Cabin', center=dict(x=-50, y=0, z=136), rotation=zero, extentX=170, extentY=116, extentZ=55)
print('shapes', tool(PT, 'GetBodyShapes', physicsAsset=R(PA), boneName='Root')['returnValue'])
pa = EAL.load_asset(PA); EAL.save_loaded_asset(pa, False)

tools = unreal.AssetToolsHelpers.get_asset_tools()
def blueprint(name, parent):
    p = f'{BP}/{name}'
    if EAL.does_asset_exist(p): return EAL.load_asset(p)
    f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent); return tools.create_asset(name, BP, unreal.Blueprint, f)
cls = lambda a: unreal.load_object(None, a.get_path_name() + '_C')
# ---- wheels: 0.385 m tyres, soft long-travel springs, grip set for snow
wheels = []
for end, src in (('Front', 'OffroadCar_WheelsFront'), ('Rear', 'OffroadCar_WheelsRear')):
    w = blueprint(f'BP_NivaWheel{end}', unreal.load_object(None, f'{V}/OffroadCar/{src}.{src}_C')); d = unreal.get_default_object(cls(w))
    for k, v in dict(wheel_radius=38.5, wheel_width=24.0, wheel_mass=22.0, cornering_stiffness=900.0, friction_force_multiplier=3.2, side_slip_modifier=0.9, max_steer_angle=34.0 if end == 'Front' else 0.0, suspension_max_raise=11.0, suspension_max_drop=14.0, suspension_damping_ratio=0.55, spring_rate=130.0, spring_preload=60.0, rollbar_scaling=0.2, max_brake_torque=1900.0, max_hand_brake_torque=3600.0, abs_enabled=True).items(): d.set_editor_property(k, v)
    unreal.BlueprintEditorLibrary.compile_blueprint(w); EAL.save_loaded_asset(w, False); wheels.append(cls(w))

niva = blueprint('BP_Niva', unreal.load_object(None, f'{V}/BP_VehicleAdvPawnBase.BP_VehicleAdvPawnBase_C'))
ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def parts():
    out = {}
    for h in ss.k2_gather_subobject_data_for_blueprint(niva): d = F.get_data(h); out[str(F.get_variable_name(d))] = (h, F.get_associated_object(d) if hasattr(F, 'get_associated_object') else F.get_object(d))
    return out
P = parts()
def add(name, klass, parent='Mesh', **props):
    if name not in P:
        a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', P[parent][0]); a.set_editor_property('new_class', klass); a.set_editor_property('blueprint_context', niva)
        h, why = ss.add_new_subobject(a)
        if not unreal.SubobjectDataBlueprintFunctionLibrary.is_handle_valid(h): raise RuntimeError(f'{name}: {why}')
        ss.rename_subobject(h, unreal.Text(name)); P.update(parts())
    o = P[name][1]
    for k, v in props.items(): o.set_editor_property(k, v)
    return o
mesh = lambda n: EAL.load_asset(f'{ROOT}/Meshes/SM_Niva_{n}')
def static(name, m, parent='Mesh', loc=(0, 0, 0), rot=(0, 0, 0), **k):
    o = add(name, unreal.StaticMeshComponent, parent, static_mesh=mesh(m), relative_location=unreal.Vector(*loc), relative_rotation=unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]), **k)
    o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); o.set_editor_property('generate_overlap_events', False); o.set_editor_property('cast_shadow', name == 'Body' or name.startswith('Wheel')); return o
deg, at = math.degrees, lambda n: pos(C['nodes'][n]['p']).to_tuple()
base = P['Mesh'][1]; base.set_editor_property('skeletal_mesh_asset', EAL.load_asset(f'{ROOT}/Meshes/SK_Niva')); base.set_editor_property('anim_class', None); base.set_editor_property('visible', False)
static('Body', 'Body'); static('Axles', 'Axles'); static('Glass', 'Glass', cast_shadow=False); static('Cabin', 'Cabin'); static('DoorGlassL', 'DoorGlass_L', cast_shadow=False); static('DoorGlassR', 'DoorGlass_R', cast_shadow=False)
add('Column', unreal.SceneComponent, relative_location=unreal.Vector(*at('Wheel')), relative_rotation=unreal.Rotator(roll=0, pitch=-deg(0.42), yaw=0)); static('SteeringWheel', 'Wheel', 'Column')
static('Lever', 'Lever', loc=at('Lever'), rot=(0, deg(0.13), 0)); static('HandbrakeLever', 'Handbrake', loc=at('Handbrake'), rot=(0, deg(0.1), 0))
static('Charm', 'Charm', loc=(14.5, 0, 144) if C['nodes']['Charm']['p'] == [0, 0, 0] else at('Charm'))
for i in (0, 1): static(f'Needle{i}', f'Needle{i}', loc=at(f'Needle{i}')); static(f'Wiper{i}', f'Wiper{i}', loc=at(f'Wiper{i}'), rot=(deg(-0.1), deg(0.831), 0))
for k, w in zip(('FL', 'FR', 'RL', 'RR'), C['car']['wheels']): static(f'Wheel{k}', 'WheelTire', loc=pos(w).to_tuple(), rot=(0, 0, 180 if w[2] < 0 else 0))
eye = pos(C['car']['eye']).to_tuple()
add('CabinCamera', unreal.CameraComponent, relative_location=unreal.Vector(*eye), relative_rotation=unreal.Rotator(0, -13.5, 0), field_of_view=92.0, auto_activate=False)
mc = add('MapCamera', unreal.CameraComponent, field_of_view=78.0, auto_activate=False); s = mc.get_editor_property('post_process_settings') # flies up to the map, moved by BP_Atlas. The eye gets used to the light faster than in the car
for k, v in dict(auto_exposure_speed_up=8.0, auto_exposure_speed_down=7.0).items(): s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
mc.set_editor_property('post_process_settings', s)
# in the seat the eye sees into the shade while the snow outside is bright
cc = P['CabinCamera'][1]; s = cc.get_editor_property('post_process_settings')
for k, v in dict(local_exposure_shadow_contrast_scale=0.62, local_exposure_highlight_contrast_scale=0.55, auto_exposure_bias=0.75).items(): s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
cc.set_editor_property('post_process_settings', s)
for s, p in zip('LR', C['car']['headlights']):
    x, y, z = pos(p).to_tuple(); add(f'Head{s}', unreal.SpotLightComponent, relative_location=unreal.Vector(x + 6, y, z), relative_rotation=unreal.Rotator(0, -3.5, 0), intensity=0.0, attenuation_radius=9000.0, outer_cone_angle=34.0, inner_cone_angle=12.0, light_color=unreal.Color(r=255, g=226, b=184, a=255), cast_shadows=s == 'L', volumetric_scattering_intensity=1.5)
    if f'Tail{s}' in P: ss.delete_subobject(P['Mesh'][0], P[f'Tail{s}'][0], niva); P.pop(f'Tail{s}')
    add(f'Rear{s}', unreal.SpotLightComponent, relative_location=unreal.Vector(-196, y, 85), relative_rotation=unreal.Rotator(0, -12, 180), intensity=0.0, attenuation_radius=520.0, outer_cone_angle=72.0, inner_cone_angle=20.0, light_color=unreal.Color(r=255, g=20, b=12, a=255), cast_shadows=False)
add('DashGlow', unreal.PointLightComponent, relative_location=unreal.Vector(2, -33, 122), intensity=0.0, attenuation_radius=130.0, source_radius=8.0, light_color=unreal.Color(r=255, g=196, b=132, a=255), cast_shadows=False)
P['BackSpringArm'][1].set_editor_property('relative_location', unreal.Vector(0, 0, 125)); P['BackSpringArm'][1].set_editor_property('target_arm_length', 560.0); P['BackSpringArm'][1].set_editor_property('relative_rotation', unreal.Rotator(0, -9, 0)); P['BackCamera'][1].set_editor_property('field_of_view', 72.0)
P['FrontSpringArm'][1].set_editor_property('relative_location', unreal.Vector(92, 0, 128)); P['FrontSpringArm'][1].set_editor_property('target_arm_length', 0.0); P['FrontCamera'][1].set_editor_property('field_of_view', 82.0)

# ---- movement: 1.7 petrol, five gears, permanent four-wheel drive
mv = P['VehicleMovementComponent'][1]; setups = []
for i, (bone, w) in enumerate((('Wheel_FL', 0), ('Wheel_FR', 0), ('Wheel_RL', 1), ('Wheel_RR', 1))): s = unreal.ChaosWheelSetup(); s.set_editor_property('wheel_class', wheels[w]); s.set_editor_property('bone_name', bone); setups.append(s)
mv.set_editor_property('wheel_setups', setups)
def struct(name, **k):
    s = mv.get_editor_property(name)
    for a, b in k.items(): s.set_editor_property(a, b)
    mv.set_editor_property(name, s)
struct('engine_setup', max_torque=265.0, max_rpm=5400.0, engine_idle_rpm=880.0, engine_brake_effect=0.05, engine_rev_up_moi=4.0, engine_rev_down_rate=700.0)
struct('transmission_setup', use_automatic_gears=True, use_auto_reverse=True, final_ratio=4.7, forward_gear_ratios=[3.67, 2.1, 1.36, 1.0, 0.82], reverse_gear_ratios=[3.53], change_up_rpm=4700.0, change_down_rpm=2100.0, gear_change_time=0.32, transmission_efficiency=0.92)
struct('differential_setup', differential_type=unreal.VehicleDifferential.ALL_WHEEL_DRIVE, front_rear_split=0.5)
for k, v in dict(mass=1285.0, chassis_width=168.0, chassis_height=164.0, drag_coefficient=0.45, downforce_coefficient=0.05, enable_center_of_mass_override=True, center_of_mass_override=unreal.Vector(4, 0, 58)).items(): mv.set_editor_property(k, v)
unreal.BlueprintEditorLibrary.compile_blueprint(niva); EAL.save_loaded_asset(niva, False)
print('parts', sorted(P)); print(mv.get_editor_property('engine_setup').export_text()[:300]); print([s.export_text() for s in mv.get_editor_property('wheel_setups')][:2])
