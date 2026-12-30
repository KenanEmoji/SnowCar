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
# the sky dome: evening clouds by day, stars by night, plain grey in a storm
SUN = layout('world')['world']['sun']
m = Mat('M_Sky', blend_mode=BM.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT, two_sided=True); m.m.set_editor_property('use_translucency_vertex_fog', False)
k = m.code(NOISE + f'''float3 d = -normalize(Cam), sun = float3({SUN[0]:.4f}, {SUN[2]:.4f}, {SUN[1]:.4f}); Alpha = 0; if (d.z <= 0.004) return 0; float up = d.z, clear = 1.0 - Storm;
float2 q = d.xy / (up + 0.16); float2x2 turn = float2x2(0.80, 0.60, -0.60, 0.80); float2 b = q * 0.8 + Time * 0.004, e = b; float n = 0, amp = 0.5; for (int i = 0; i < 6; i++) {{ float v = S.noise(e + n * 0.9); n += amp * v; amp *= 0.5; e = mul(turn, e) * 2.07 + 11.3; }} float wisps = 0; e = mul(turn, q * float2(1.3, 2.6)) + 9.0; amp = 0.5; for (int j = 0; j < 5; j++) {{ wisps += amp * S.noise(e + n * 1.6); amp *= 0.5; e = mul(turn, e) * 2.11 + 5.7; }} float cloud = smoothstep(0.46, 0.80, n * 0.78 + wisps * 0.30) * smoothstep(0.02, 0.20, up) * 0.8 * clear, mu = max(dot(d, sun), 0.0);
float3 day = lerp(float3(0.50, 0.44, 0.54), float3(1.75, 0.86, 0.44), pow(mu, 3.0)) * (0.75 + 0.5 * n) * Bright, dark = float3(0.018, 0.024, 0.040) * 0.5; float3 s = 0; float2 p = float2(atan2(d.y, d.x) * 60.0, asin(up) * 70.0);
if (Night > 0.02) for (int k = 0; k < 2; k++) {{ float2 c = floor(p), f = frac(p) - 0.5; float h = S.hash(c + float(k) * 71.0), a = S.hash(c.yx + 13.0); float2 o = (float2(a, S.hash(c + 5.0)) - 0.5) * 0.7; float r = length((f - o) * float2(cos(asin(up)), 1.0)); s += lerp(float3(0.75, 0.85, 1.0), float3(1.0, 0.86, 0.7), a) * step(0.87, h) * smoothstep(0.065, 0.0, r) * pow(h, 9.0) * (0.75 + 0.25 * sin(Time * (1.5 + a * 3.0) + h * 60.0)); p = p * 1.7 + 9.0; }}
s *= smoothstep(0.02, 0.22, up) * Night * clear * (1.0 - cloud) * 0.6; float star = saturate(dot(s, 1.0) * 4.0); Alpha = max(cloud * lerp(0.9, 0.6, Night), star); return lerp(s / max(star, 0.05), lerp(day, dark, Night), saturate(cloud / max(Alpha, 0.001)));''', 3, dict(Cam=m.node('CameraVectorWS'), Time=m.node('Time'), Night=m.world('Night'), Storm=m.world('Storm'), Bright=m.scalar('Bright', 1.6)), dict(Alpha=1))
m.set(MP.MP_EMISSIVE_COLOR, k, 'return'); m.set(MP.MP_OPACITY, k, 'Alpha'); m.done()

# snow dust behind the wheels: a pool of tiny planes, each grows into a drifting puff. Per instance: birth, life, size, velocity x y z, seed, strength
m = Mat('M_Spray', blend_mode=BM.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT, two_sided=True)
data = {n: m.node('PerInstanceCustomData', data_index=i, const_default_value=0.0) for i, n in enumerate(('Birth', 'Life', 'Size', 'VX', 'VY', 'VZ', 'Seed', 'Power'))}
for n, v in dict(Right=(1, 0, 0), Up=(0, 1, 0)).items():
    c = m.node('Constant3Vector', constant=unreal.LinearColor(*v, 1)); t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_VIEW, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(c, t, ''); data[n] = t
w = m.code('''float a = Time - Birth, t = saturate(a / max(Life, 0.05)); float2 q = UV0 * 2.0 - 1.0; float drag = (1.0 - exp(-2.2 * a)) / 2.2; float3 o = float3(VX, VY, VZ) * drag; o.z = max(o.z - 1.6 * a * a, -0.1); float r = Size * (0.35 + 1.5 * sqrt(t));
Alpha = (a < 0.0 || a > Life) ? 0.0 : Power * smoothstep(0.0, 0.08, t) * (1.0 - t) * (1.0 - t); if (Alpha <= 0.0) r = 0.0; return (o + Right * q.x * r + Up * q.y * r) * 100.0;''', 3, dict(data, UV0=m.uv(0), Time=m.node('Time')), dict(Alpha=1)); m.set(MP.MP_WORLD_POSITION_OFFSET, w, 'return')
v = m.node('VertexInterpolator'); m.link(w, v, '', 'Alpha'); sd = m.node('VertexInterpolator'); m.link(data['Seed'], sd, '')
m.set(MP.MP_EMISSIVE_COLOR, m.code('return lerp(float3(1.55, 1.35, 1.25), float3(0.05, 0.06, 0.085), Night) * lerp(0.92, 0.36, Storm * (1.0 - Night));', 3, dict(Night=m.world('Night'), Storm=m.world('Storm'))))
m.set(MP.MP_OPACITY, m.code(NOISE + 'float2 c = UV0 - 0.5; float r = length(c) * 2.0, n = S.fbm(c * 3.4 + Seed * 40.0); return saturate(A * pow(max(1.0 - r, 0.0), 1.3) * smoothstep(0.18, 0.75, n + 0.28 * (1.0 - r)) + A * 0.6 * step(0.94, S.noise(c * 46.0 + Seed * 90.0)) * (1.0 - r));', 1, dict(UV0=m.uv(0), A=v, Seed=sd))); m.done([U.MATUSAGE_INSTANCED_STATIC_MESHES])
