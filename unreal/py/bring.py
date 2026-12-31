"""Imports named textures and meshes from the export. used by cabin.py and driver.py."""
from common import *
def textures(info, names):
    tasks = []
    for n in names:
        t = unreal.AssetImportTask()
        for k, v in dict(filename=f'{IMPORT}/tex/{n}.png', destination_path=f'{ROOT}/Textures', destination_name=n, automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks); C, G = unreal.TextureCompressionSettings, unreal.TextureMipGenSettings
    for n in names:
        o, i = EAL.load_asset(f'{ROOT}/Textures/{n}'), info[n]; normal = n.endswith(('_N', '_N0', '_N1')); o.set_editor_property('srgb', bool(i['srgb'])); o.set_editor_property('compression_settings', C.TC_NORMALMAP if normal else C.TC_BC7 if i['w'] % 4 == 0 and i['h'] % 4 == 0 else C.TC_EDITOR_ICON)
        o.set_editor_property('mip_gen_settings', G.TMGS_FROM_TEXTURE_GROUP); o.set_editor_property('virtual_texture_streaming', False); EAL.save_loaded_asset(o, False)
    print('textures', len(names))
def meshes(names):
    pipe = unreal.InterchangeGenericAssetsPipeline(); mp = pipe.get_editor_property('mesh_pipeline'); mp.set_editor_property('build_nanite', False); mp.set_editor_property('generate_lightmap_u_vs', False); mp.set_editor_property('collision', False); mp.set_editor_property('create_physics_asset', False); pipe.get_editor_property('material_pipeline').set_editor_property('import_materials', False); pipe.get_editor_property('material_pipeline').get_editor_property('texture_pipeline').set_editor_property('import_textures', False)
    c = pipe.get_editor_property('common_meshes_properties'); c.set_editor_property('recompute_normals', False); c.set_editor_property('recompute_tangents', True); c.set_editor_property('use_full_precision_u_vs', True); c.set_editor_property('use_high_precision_tangent_basis', True); pipe.set_editor_property('use_source_name_for_asset', True); man = unreal.InterchangeManager.get_interchange_manager_scripted()
    for n in names:
        a = unreal.ImportAssetParameters(); a.set_editor_property('is_automated', True); a.set_editor_property('replace_existing', True); a.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())]); man.import_asset(f'{ROOT}/Meshes', unreal.InterchangeManager.create_source_data(f'{IMPORT}/mesh/{n}.glb'), a); o = EAL.load_asset(f'{ROOT}/Meshes/{n}')
        if isinstance(o, unreal.SkeletalMesh): k = o.get_editor_property('skeleton'); EAL.save_loaded_asset(k, False); EAL.save_loaded_asset(o, False); print(n, 'skeleton', k.get_path_name()) # without its skeleton the mesh stops the game
def dress(name, pick, nanite=False):
    """Puts a material on every slot. pick(slot name) -> material asset."""
    o = EAL.load_asset(f'{ROOT}/Meshes/{name}')
    if isinstance(o, unreal.SkeletalMesh):
        L = []
        for m in o.get_editor_property('materials'): m.set_editor_property('material_interface', pick(str(m.get_editor_property('material_slot_name')))); L.append(m)
        o.set_editor_property('materials', L)
    else:
        for i, m in enumerate(o.static_materials):
            x = pick(str(m.material_slot_name))
            if not x: print('no material', name, m.material_slot_name)
            else: o.set_material(i, x)
        s = o.get_editor_property('nanite_settings')
        if s.get_editor_property('enabled') != nanite: s.set_editor_property('enabled', nanite); unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(o, s, apply_changes=True)
    EAL.save_loaded_asset(o, False)
