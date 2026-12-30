"""Materials, Nanite and collision for the imported meshes."""
from common import *
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
DIRECT = dict(car_body='M_Body', world_land='M_Land', world_road='M_Road', world_house='M_House', world_pine='M_Pine', world_rock='M_Rock')
def material(slot):
    if slot == 'fx_cloud': return None
    return EAL.load_asset(f'{ROOT}/Materials/{DIRECT[slot]}' if slot in DIRECT else f'{ROOT}/Materials/Parts/MI_{slot}')
import os
DONE = f'{IMPORT}/meshes_done.txt'; done = set(open(DONE).read().split()) if os.path.exists(DONE) else set()
for p in sorted(EAL.list_assets(f'{ROOT}/Meshes', False)):
    n = p.split('.')[-1]
    if n in done: continue
    o = EAL.load_asset(p)
    if isinstance(o, unreal.SkeletalMesh):
        ms = o.get_editor_property('materials'); out = []
        for m in ms: m.set_editor_property('material_interface', material(str(m.get_editor_property('material_slot_name')))); out.append(m)
        o.set_editor_property('materials', out); EAL.save_loaded_asset(o, False); continue
    if not isinstance(o, unreal.StaticMesh): continue
    for i, m in enumerate(o.static_materials):
        s = str(m.material_slot_name); mat = EAL.load_asset(f'{ROOT}/Materials/M_{n[3:]}') if s == 'fx_cloud' else material(s)
        if not mat: print('no material', n, s)
        else: o.set_material(i, mat)
    solid = n.startswith(('SM_Land', 'SM_Road', 'SM_FarHills'))
    nan = solid or n in ('SM_Rock', 'SM_Pine_0', 'SM_Pine_1', 'SM_Niva_Body', 'SM_Niva_Cabin', 'SM_Niva_WheelTire', 'SM_Niva_Wheel', 'SM_Niva_Axles', 'SM_Settlement', 'SM_RallyProps') or n.startswith('SM_House')
    if nan:
        s = o.get_editor_property('nanite_settings'); s.set_editor_property('enabled', True)
        if solid or n.startswith('SM_House'): s.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.RELATIVE_ERROR); s.set_editor_property('fallback_relative_error', 0.0)
        if 'Pine' in n: s.set_editor_property('shape_preservation', unreal.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(o, s, apply_changes=True)
    b = o.get_editor_property('body_setup')
    if n.startswith(('SM_Land', 'SM_Road', 'SM_House', 'SM_Settlement', 'SM_RallyProps')): b.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if n.startswith('SM_Pine'):
        c = unreal.KSphylElem(); c.set_editor_property('center', unreal.Vector(0, 0, 45)); c.set_editor_property('radius', 1.8); c.set_editor_property('length', 88)
        g = b.get_editor_property('agg_geom'); g.set_editor_property('sphyl_elems', [c]); b.set_editor_property('agg_geom', g)
    if n == 'SM_Rock': sub.add_simple_collisions(o, unreal.ScriptCollisionShapeType.NDOP18)
    EAL.save_loaded_asset(o, False); open(DONE, 'a').write(n + '\n'); del o, b; unreal.SystemLibrary.collect_garbage()
print('done')
