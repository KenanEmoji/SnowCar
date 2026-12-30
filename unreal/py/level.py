"""The valley level: ground, houses, forest, sky and the game mode."""
import math
FLAGS = []
from common import *
BP, MAP, V = f'{ROOT}/Blueprints', f'{ROOT}/Maps/SnowValley', '/Game/VehicleTemplate/Blueprints'
W = layout('world')['world']; tools = unreal.AssetToolsHelpers.get_asset_tools()
def asset(name, folder, klass, factory):
    p = f'{ROOT}/{folder}/{name}'; return EAL.load_asset(p) if EAL.does_asset_exist(p) else tools.create_asset(name, f'{ROOT}/{folder}', klass, factory)
def blueprint(name, parent): f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent); return asset(name, 'Blueprints', unreal.Blueprint, f)
cls = lambda a: unreal.load_object(None, a.get_path_name() + '_C')
# ---- grip
for n, fr, mats in (('PM_Snow', 0.62, ['M_Land']), ('PM_Road', 0.72, ['M_Road']), ('PM_Ice', 0.22, ['M_Ice'])):
    pm = asset(n, 'Materials', unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew()); pm.set_editor_property('friction', fr); pm.set_editor_property('static_friction', fr); pm.set_editor_property('restitution', 0.05); EAL.save_loaded_asset(pm, False)
    for m in mats: o = EAL.load_asset(f'{ROOT}/Materials/{m}'); o.set_editor_property('phys_material', pm); EAL.save_loaded_asset(o, False)

# ---- weather actor: sun, sky, fog, falling snow, exposure. Logic is in weather_logic.py
if EAL.does_asset_exist(f'{BP}/BP_Weather') and '--fresh' in FLAGS: EAL.delete_asset(f'{BP}/BP_Weather')
bw = blueprint('BP_Weather', unreal.Actor); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def parts(): return {str(F.get_variable_name(F.get_data(h))): (h, F.get_associated_object(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(bw)}
P = parts(); root = ss.k2_gather_subobject_data_for_blueprint(bw)[0]
def add(name, klass, **k):
    if name not in P:
        a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', root); a.set_editor_property('new_class', klass); a.set_editor_property('blueprint_context', bw); h, why = ss.add_new_subobject(a); ss.rename_subobject(h, unreal.Text(name)); P.update(parts())
    for a, b in k.items(): P[name][1].set_editor_property(a, b)
    return P[name][1]
s = W['sun']; yaw = math.degrees(math.atan2(-s[2], -s[0])); pitch = -math.degrees(math.asin(s[1]))
MOV = unreal.ComponentMobility.MOVABLE
add('Sun', unreal.DirectionalLightComponent, mobility=MOV, relative_rotation=unreal.Rotator(0, pitch, yaw), intensity=9.0, light_color=unreal.Color(r=255, g=236, b=214, a=255), atmosphere_sun_light=True, dynamic_shadow_distance_movable_light=30000.0, volumetric_scattering_intensity=0.7)
add('Moon', unreal.DirectionalLightComponent, mobility=MOV, relative_rotation=unreal.Rotator(0, -34, yaw + 70), intensity=0.0, light_color=unreal.Color(r=170, g=196, b=255, a=255), atmosphere_sun_light=True, atmosphere_sun_light_index=1, forward_shading_priority=0)
add('Atmosphere', unreal.SkyAtmosphereComponent, mie_scattering_scale=0.006, rayleigh_scattering_scale=0.036)
add('SkyFill', unreal.SkyLightComponent, mobility=MOV, real_time_capture=True, intensity=1.0, lower_hemisphere_is_black=False)
add('Fog', unreal.ExponentialHeightFogComponent, mobility=MOV, fog_density=0.010, fog_height_falloff=0.06, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.55, volumetric_fog_distance=6000.0)
pp = add('Post', unreal.PostProcessComponent, unbound=True); st = pp.get_editor_property('settings')
for k, v in dict(auto_exposure_min_brightness=-3.0, auto_exposure_max_brightness=12.0, auto_exposure_bias=0.9, auto_exposure_speed_up=3.0, auto_exposure_speed_down=2.0, bloom_intensity=0.5, vignette_intensity=0.35, motion_blur_amount=0.35, film_slope=0.88, white_temp=6300.0).items(): st.set_editor_property('override_' + k, True); st.set_editor_property(k, v)
pp.set_editor_property('settings', st)
f = add('Flakes', unreal.StaticMeshComponent, mobility=MOV, static_mesh=EAL.load_asset(f'{ROOT}/Meshes/SM_Flakes'), cast_shadow=False); f.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
sk = add('Stars', unreal.StaticMeshComponent, mobility=MOV, static_mesh=EAL.load_asset('/Engine/BasicShapes/Sphere'), relative_scale3d=unreal.Vector(9000, 9000, 9000), cast_shadow=False); sk.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); sk.set_material(0, EAL.load_asset(f'{ROOT}/Materials/M_Sky'))
unreal.BlueprintEditorLibrary.compile_blueprint(bw); EAL.save_loaded_asset(bw, False)

gm = blueprint('BP_SnowCarGameMode', unreal.load_object(None, f'{V}/BP_VehicleAdvGameMode.BP_VehicleAdvGameMode_C')); g = unreal.get_default_object(cls(gm)); g.set_editor_property('default_pawn_class', unreal.load_object(None, f'{BP}/BP_Niva.BP_Niva_C'))
unreal.BlueprintEditorLibrary.compile_blueprint(gm); EAL.save_loaded_asset(gm, False)

# ---- level
les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if EAL.does_asset_exist(MAP): les.load_level(MAP); eas.destroy_actors([a for a in eas.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
else: les.new_level(MAP)
def put(name, folder, loc=(0, 0, 0), yaw=0.0, scale=None, asset_path=None, label=None):
    a = eas.spawn_actor_from_object(EAL.load_asset(asset_path or f'{ROOT}/Meshes/{name}'), unreal.Vector(*loc), unreal.Rotator(0, 0, yaw)); a.set_actor_label(label or name); a.set_folder_path(folder)
    if scale: a.set_actor_scale3d(unreal.Vector(*scale))
    return a
names = {p.split('.')[-1] for p in EAL.list_assets(f'{ROOT}/Meshes', False)}
for n in sorted(names):
    if n.startswith(('SM_Land', 'SM_Road', 'SM_FarHills')):
        a = put(n, 'Ground'); c = a.static_mesh_component
        if n == 'SM_FarHills': c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', False)
lk = W['lake']; a = put('Lake', 'Ground', (lk['x'] * 100, -5700, lk['y'] * 100), 0, (520, 570, 1), '/Engine/BasicShapes/Plane', 'Lake'); a.static_mesh_component.set_material(0, EAL.load_asset(f'{ROOT}/Materials/M_Ice'))
for i, h in enumerate(W['houses']): put(f'SM_House_{i}', 'Houses', pos(h['p']).to_tuple(), -math.degrees(h['angle']), label=f"House {i} {h['type']}")
put('SM_Settlement', 'Houses'); put('SM_RallyProps', 'Rally'); sm = put('SM_Smoke', 'Houses').static_mesh_component; sm.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); sm.set_editor_property('cast_shadow', False)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
def scatter(name, items, collide, cull=0):
    ft = asset(f'FT_{name[3:]}', 'Meshes', unreal.FoliageType_InstancedStaticMesh, unreal.FoliageType_InstancedStaticMeshFactory()); ft.set_editor_property('mesh', EAL.load_asset(f'{ROOT}/Meshes/{name}'))
    b = ft.get_editor_property('body_instance'); b.set_editor_property('collision_profile_name', 'BlockAll' if collide else 'NoCollision'); ft.set_editor_property('body_instance', b); EAL.save_loaded_asset(ft, False)
    X = [unreal.Transform(location=pos(t[:3]), rotation=rot(t[3:7]).rotator(), scale=unreal.Vector(t[7], t[9], t[8])) for t in items]
    unreal.InstancedFoliageActor.add_instances(world, ft, X); print(name, len(X))
for v in (0, 1): scatter(f'SM_Pine_{v}', [t for i, t in enumerate(W['trees']) if i % 2 == v], True)
scatter('SM_Rock', W['rocks'], True); scatter('SM_Pole', W['poles'], False)
sp = W['spawn']; a = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(sp['x'] * 100, sp['z'] * 100, sp['y'] * 100 + 60), unreal.Rotator(0, 0, math.degrees(sp['heading'])))
eas.spawn_actor_from_class(cls(bw), unreal.Vector(0, 0, 3000)).set_actor_label('Weather')
world.get_world_settings().set_editor_property('default_game_mode', cls(gm))
print('saved', les.save_current_level(), 'actors', len(eas.get_all_level_actors()))
