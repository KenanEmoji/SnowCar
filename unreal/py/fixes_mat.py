"""Cut-out symbols for Nanite meshes, and the stars."""
from mat import *
U, BM, SM = unreal.MaterialUsage, unreal.BlendMode, unreal.MaterialShadingModel
m = Mat('M_Mask', blend_mode=BM.BLEND_MASKED, two_sided=True, opacity_mask_clip_value=0.4)
t = m.node('TextureSampleParameter2D', parameter_name='Map', texture=EAL.load_asset('/Engine/EngineResources/DefaultTexture')); c = m.vector('Color', (1, 1, 1, 1)); e = m.vector('Emissive', (0, 0, 0, 1))
k = m.code('Emit = E.rgb * T; return C.rgb * T;', 3, dict(T=(t, 'RGB'), C=c, E=e), dict(Emit=3)); m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_EMISSIVE_COLOR, k, 'Emit'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.5))
m.set(MP.MP_OPACITY_MASK, m.code('return A * K;', 1, dict(A=(t, 'A'), K=m.scalar('Cut', 1.0)))); base = m.done([U.MATUSAGE_NANITE])
for n in ('SM_Niva_Cabin', 'SM_Niva_Wheel'):
    for s in EAL.load_asset(f'{ROOT}/Meshes/{n}').static_materials:
        mi = s.material_interface; d = layout('car')['materials'][str(s.material_slot_name)]
        if not d['transparent']: continue
        ML.set_material_instance_parent(mi, base); basic = d['type'] == 'MeshBasicMaterial'; col = d['color']
        ML.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(*([0, 0, 0] if basic else col), 1)); ML.set_material_instance_vector_parameter_value(mi, 'Emissive', unreal.LinearColor(*(col if basic else d['emissive']), 1))
        if d['map']: ML.set_material_instance_texture_parameter_value(mi, 'Map', EAL.load_asset(f"{ROOT}/Textures/{d['map']}"))
        ML.set_material_instance_scalar_parameter_value(mi, 'Cut', 1.0 if d['map'] else 0.0); ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False); print(n, s.material_slot_name, d['map'])
m = Mat('M_Stars', blend_mode=BM.BLEND_ADDITIVE, shading_model=SM.MSM_UNLIT, two_sided=True); m.m.set_editor_property('use_translucency_vertex_fog', False)
k = m.code(NOISE + '''float3 d = -normalize(Cam); if (d.z <= 0.0) return 0; float3 s = 0; float2 p = float2(atan2(d.y, d.x) * 60.0, asin(d.z) * 70.0);
for (int k = 0; k < 2; k++) { float2 c = floor(p), f = frac(p) - 0.5; float h = S.hash(c + float(k) * 71.0), a = S.hash(c.yx + 13.0); float2 o = (float2(a, S.hash(c + 5.0)) - 0.5) * 0.7; float r = length((f - o) * float2(cos(asin(d.z)), 1.0)); s += lerp(float3(0.75, 0.85, 1.0), float3(1.0, 0.86, 0.7), a) * step(0.87, h) * smoothstep(0.065, 0.0, r) * pow(h, 9.0) * (0.75 + 0.25 * sin(Time * (1.5 + a * 3.0) + h * 60.0)); p = p * 1.7 + 9.0; }
return s * smoothstep(0.02, 0.22, d.z) * Night * (1.0 - Storm) * 0.6;''', 3, dict(Cam=m.node('CameraVectorWS'), Time=m.node('Time'), Night=m.world('Night'), Storm=m.world('Storm')))
m.set(MP.MP_EMISSIVE_COLOR, k); m.done()
