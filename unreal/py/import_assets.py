"""Textures and meshes from the game export into /Game/SnowCar."""
import glob, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

tools = unreal.AssetToolsHelpers.get_asset_tools()
info = {}
for p in ('car', 'world'): info.update(layout(p)['textures'])
tasks = []
for f in sorted(glob.glob(f'{IMPORT}/tex/*.png')):
    t = unreal.AssetImportTask(); n = os.path.splitext(os.path.basename(f))[0]
    for k, v in dict(filename=f, destination_path=f'{ROOT}/Textures', destination_name=n, automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
    tasks.append(t)
tools.import_asset_tasks(tasks)
for n, i in info.items():
    t = EAL.load_asset(f'{ROOT}/Textures/{n}')
    if not t: say('MISSING texture', n); continue
    t.set_editor_property('srgb', bool(i['srgb'])); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7 if i['w'] % 4 == 0 and i['h'] % 4 == 0 else unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    if n.startswith(('T_SnowNormal', 'T_TreadNormal', 'T_CabinGrain', 'T_World', 'T_Body')): t.set_editor_property('virtual_texture_streaming', False); t.set_editor_property('never_stream', True) # the shaders read them by place, so from high above Unreal would load only a few pixels of them
    t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
say('textures', len(tasks))

pipe = unreal.InterchangeGenericAssetsPipeline()
mesh, mat = pipe.get_editor_property('mesh_pipeline'), pipe.get_editor_property('material_pipeline')
mesh.set_editor_property('build_nanite', False); mesh.set_editor_property('generate_lightmap_u_vs', False); mesh.set_editor_property('create_physics_asset', True); mesh.set_editor_property('import_morph_targets', True)
mesh.set_editor_property('collision', False)
mat.set_editor_property('import_materials', False); mat.get_editor_property('texture_pipeline').set_editor_property('import_textures', False)
common = pipe.get_editor_property('common_meshes_properties'); common.set_editor_property('recompute_normals', False); common.set_editor_property('recompute_tangents', True); common.set_editor_property('use_full_precision_u_vs', True); common.set_editor_property('use_high_precision_tangent_basis', True)
pipe.set_editor_property('use_source_name_for_asset', True)
man = unreal.InterchangeManager.get_interchange_manager_scripted()
for f in sorted(glob.glob(f'{IMPORT}/mesh/*.glb')):
    a = unreal.ImportAssetParameters(); a.set_editor_property('is_automated', True); a.set_editor_property('replace_existing', True); a.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
    man.import_asset(f'{ROOT}/Meshes', unreal.InterchangeManager.create_source_data(f), a)
EAL.save_directory(ROOT, only_if_is_dirty=True, recursive=True)
for p in sorted(EAL.list_assets(ROOT, True)):
    o = EAL.load_asset(p)
    if isinstance(o, unreal.StaticMesh):
        b = o.get_bounding_box(); say(o.get_name(), 'tris', o.get_num_triangles(0), 'uv', unreal.EditorStaticMeshLibrary.get_num_uv_channels(o, 0), 'min', [round(v) for v in b.min.to_tuple()], 'max', [round(v) for v in b.max.to_tuple()], [str(m.material_slot_name) for m in o.static_materials][:30])
    elif not isinstance(o, unreal.Texture): say(o.get_class().get_name(), p)
