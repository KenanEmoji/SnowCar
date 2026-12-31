"""Snowfall and chimney smoke: quads that the material moves and turns to the camera."""
from mat import *
BM, SM = unreal.BlendMode, unreal.MaterialShadingModel
pipe = unreal.InterchangeGenericAssetsPipeline(); mp = pipe.get_editor_property('mesh_pipeline'); mat_p = pipe.get_editor_property('material_pipeline')
mp.set_editor_property('build_nanite', False); mp.set_editor_property('generate_lightmap_u_vs', False); mp.set_editor_property('collision', False); mat_p.set_editor_property('import_materials', False)
pipe.get_editor_property('common_meshes_properties').set_editor_property('use_full_precision_u_vs', True); pipe.get_editor_property('common_meshes_properties').set_editor_property('remove_degenerates', False)
man = unreal.InterchangeManager.get_interchange_manager_scripted()
for n in ('SM_Flakes', 'SM_Smoke'):
    a = unreal.ImportAssetParameters(); a.set_editor_property('is_automated', True); a.set_editor_property('replace_existing', True); a.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
    man.import_asset(f'{ROOT}/Meshes', unreal.InterchangeManager.create_source_data(f'{IMPORT}/mesh/{n}.glb'), a)
    o = EAL.load_asset(f'{ROOT}/Meshes/{n}'); o.set_editor_property('positive_bounds_extension', unreal.Vector(4000, 4000, 3000)); o.set_editor_property('negative_bounds_extension', unreal.Vector(4000, 4000, 3000)); EAL.save_loaded_asset(o, False); print(n, o.get_num_triangles(0))
def cloud(name, move, colour, extra):
    m = Mat(name, blend_mode=BM.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT, two_sided=True)
    m.m.set_editor_property('used_with_nanite', False) if hasattr(m.m, 'used_with_nanite') else None
    base = dict(UV0=m.uv(0), UV1=m.uv(1), UV2=m.uv(2), Time=m.node('Time'), Storm=m.world('Storm'), Night=m.world('Night'), Vel=m.world('Velocity'), Inside=m.world('Inside'), Flight=m.world('Flight'))
    cam = m.node('CameraPositionWS'); tc = m.node('TruncateLWC'); m.link(cam, tc, ''); base['Eye'] = m.scaled(tc); base['P'] = m.metres()
    for k, v in dict(Right=(1, 0, 0), Up=(0, 1, 0), Fwd=(0, 0, 1)).items():
        c = m.node('Constant3Vector', constant=unreal.LinearColor(*v, 1)); t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_VIEW, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(c, t, ''); base[k] = t
    w = m.code(move, 3, base, dict(Alpha=1)); m.set(MP.MP_WORLD_POSITION_OFFSET, w, 'return')
    v = m.node('VertexInterpolator'); m.link(w, v, '', 'Alpha')
    m.set(MP.MP_EMISSIVE_COLOR, m.code(colour, 3, dict(Night=m.world('Night')))); m.set(MP.MP_OPACITY, m.code('float2 q = UV0 * 2.0 - 1.0; return A * (1.0 - smoothstep(0.0, 1.0, dot(q, q)));', 1, dict(UV0=m.uv(0), A=v))); m.done()
# wind and flake numbers are the game's. A flake is drawn as a short streak along its path relative to the car
cloud('M_Flakes', '''float4 seed = float4(UV1, UV2); float2 q = UV0 * 2.0 - 1.0; float3 box = float3(40, 40, 18); float gust = sin(Time * 1.8 + seed.x * 4.0);
float3 wind = float3(10.0 + seed.y * 5.0, 3.0 + 2.0 * seed.w, -2.0 - seed.x * 4.0) * lerp(0.25, 1.0, Storm); wind.z = min(wind.z, -1.2);
float3 p = seed.xzy * box + wind * Time + float3(1.8 * gust, gust, 0.45 * cos(Time * 2.0 + seed.z * 40.0)) - Eye + box * 0.5; p -= floor(p / box) * box; p -= box * 0.5;
float dist = length(p); float3 path = wind - Vel.xyz; float2 c = float2(dot(p, Right), dot(p, Up)); float depth = max(dot(p, Fwd), 0.2); float2 motion = float2(dot(path, Right), dot(path, Up)) - dot(path, Fwd) * c / depth; float2 dir = normalize(motion + 0.001);
float size = 0.006 + 0.018 * seed.w * seed.w + 0.0009 * dist; float2 o = dir * q.y * (size + min(0.24, length(motion) * 0.004)) + float2(-dir.y, dir.x) * q.x * size; float eye = Inside * 0.9;
Alpha = saturate(Storm * 1.2) * (1.0 - smoothstep(0.02, 0.35, Flight)) * step(seed.z, 0.35 + Storm) * (1.0 - smoothstep(12.0, 20.0, dist)) * smoothstep(0.22 + eye, 0.9 + eye, dist); return (Eye + p + Right * o.x + Up * o.y - P) * 100.0;''',
      'return float3(0.86, 0.93, 1.0) * lerp(1.6, 0.05, Night);', None)
cloud('M_Smoke', '''float2 q = UV0 * 2.0 - 1.0; float t = frac(UV1.x + Time * 0.16); float3 o = float3(t * t * (4.0 + Storm * 13.0) + t * sin(UV1.y * 73.0 + Time), t * (1.0 + sin(UV1.y * 34.0)), t * (8.0 - 4.0 * Storm)); float r = 0.5 + t * 1.9; float dist = length(P - Eye);
Alpha = 0.22 * (1.0 - t) * smoothstep(0.0, 0.08, t) * (1.0 - smoothstep(110.0, 220.0, dist)); return (o + Right * q.x * r + Up * q.y * r) * 100.0;''', 'return float3(0.54, 0.57, 0.61) * lerp(1.0, 0.03, Night);', None)
