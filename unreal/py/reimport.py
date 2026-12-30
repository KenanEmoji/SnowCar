"""Imports again only the meshes named here, then meshes.py dresses them."""
from common import *
NAMES = ['SM_Niva_Body', 'SM_Niva_Cabin']
pipe = unreal.InterchangeGenericAssetsPipeline(); mp = pipe.get_editor_property('mesh_pipeline'); mp.set_editor_property('build_nanite', False); mp.set_editor_property('generate_lightmap_u_vs', False); mp.set_editor_property('collision', False); pipe.get_editor_property('material_pipeline').set_editor_property('import_materials', False)
c = pipe.get_editor_property('common_meshes_properties'); c.set_editor_property('recompute_normals', False); c.set_editor_property('use_full_precision_u_vs', True); c.set_editor_property('use_high_precision_tangent_basis', True)
man = unreal.InterchangeManager.get_interchange_manager_scripted()
for n in NAMES:
    a = unreal.ImportAssetParameters(); a.set_editor_property('is_automated', True); a.set_editor_property('replace_existing', True); a.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
    man.import_asset(f'{ROOT}/Meshes', unreal.InterchangeManager.create_source_data(f'{IMPORT}/mesh/{n}.glb'), a); print(n, EAL.load_asset(f'{ROOT}/Meshes/{n}').get_num_triangles(0))
d = f'{IMPORT}/meshes_done.txt'; keep = [x for x in open(d).read().split() if x not in NAMES]; open(d, 'w').write('\n'.join(keep) + '\n')
