"""What the body of the car is for the world: its collision shape, how it bounces, its springs. Run after car.py, which makes the parts; these numbers have the last word."""
from common import *
PA = f'{ROOT}/Meshes/SK_Niva_PhysicsAsset.SK_Niva_PhysicsAsset'; PT = 'PhysicsToolsets.PhysicsAssetToolset'; R = lambda p: {'refPath': p}; zero = dict(pitch=0, yaw=0, roll=0)
# ---- shape: the full width only between the wheels, the nose and the tail narrower. A corner then slides off a tree instead of hooking on to it
for s in tool(PT, 'GetBodyShapes', physicsAsset=R(PA), boneName='Root')['returnValue']: tool(PT, 'RemoveShape', physicsAsset=R(PA), boneName='Root', shapeName=s.get('shapeName') or s.get('name'))
for name, x, z, lx, ly, lz in (('Body', -3, 80, 286, 156, 52), ('Ends', -3, 80, 322, 138, 50), ('Bumpers', -3, 76, 346, 112, 38), ('Cabin', -50, 136, 170, 116, 55)):
    tool(PT, 'SetBox', physicsAsset=R(PA), boneName='Root', shapeName=name, center=dict(x=x, y=0, z=z), rotation=zero, extentX=lx, extentY=ly, extentZ=lz)
print('shapes', len(tool(PT, 'GetBodyShapes', physicsAsset=R(PA), boneName='Root')['returnValue'])); EAL.save_loaded_asset(EAL.load_asset(PA), False)
# ---- sheet metal swallows a hit
p = f'{ROOT}/Materials/PM_Car'; pm = EAL.load_asset(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset('PM_Car', f'{ROOT}/Materials', unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
for k, v in dict(friction=0.35, static_friction=0.35, restitution=0.0, override_restitution_combine_mode=True, restitution_combine_mode=unreal.FrictionCombineMode.MIN).items(): pm.set_editor_property(k, v)
EAL.save_loaded_asset(pm, False)
niva = EAL.load_asset(f'{ROOT}/Blueprints/BP_Niva'); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
mesh = [F.get_associated_object(F.get_data(h)) for h in ss.k2_gather_subobject_data_for_blueprint(niva) if str(F.get_variable_name(F.get_data(h))) == 'Mesh'][0]; mesh.set_phys_material_override(pm); mesh.set_notify_rigid_body_collision(True)
unreal.BlueprintEditorLibrary.compile_blueprint(niva); EAL.save_loaded_asset(niva, False)
# ---- springs
SPRING = globals().get('SPRING') or dict(spring_rate=290.0, spring_preload=60.0, suspension_damping_ratio=0.42, rollbar_scaling=0.1, suspension_max_drop=7.6)
for end in ('Front', 'Rear'):
    w = EAL.load_asset(f'{ROOT}/Blueprints/BP_NivaWheel{end}'); d = unreal.get_default_object(unreal.load_object(None, w.get_path_name() + '_C'))
    for k, v in SPRING.items(): d.set_editor_property(k, v)
    unreal.BlueprintEditorLibrary.compile_blueprint(w); EAL.save_loaded_asset(w, False)
print('OK')
