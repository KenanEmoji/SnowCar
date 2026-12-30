"""Rear lamps in four parts (side light, brake, indicator, reverse) as in the browser game, a glow around every lamp and light on the snow.
Run after car.py and before car_logic.py, which switches them."""
from mat import *
BP = f'{ROOT}/Blueprints'; BM, SM, U = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialUsage
# ---- the lens. Lamp: x side light, y brake, z indicator, w reverse, each 0..1
m = Mat('M_TailLamp', shading_model=SM.MSM_CLEAR_COAT, two_sided=True)
k = m.code('''float2 p = float2(UV0.x, UV0.y); float prism = 0.72 + 0.28 * sin(p.y * 250.0) * sin(p.x * 140.0);
float outer = smoothstep(0.565, 0.55, p.x), amber = outer * smoothstep(0.295, 0.31, p.y) * smoothstep(0.645, 0.63, p.y), clear = outer * smoothstep(0.31, 0.295, p.y), red = 1.0 - max(amber, clear);
float2 a = (p - float2(0.78, 0.5)) * float2(3.2, 1.9), b = (p - float2(0.28, 0.82)) * float2(3.0, 4.2), c = (p - float2(0.28, 0.47)) * float2(3.4, 5.0), d = (p - float2(0.28, 0.15)) * float2(3.4, 5.0);
float g1 = exp(-dot(a, a)) + 0.8 * exp(-dot(b, b)), g2 = exp(-dot(c, c)), g3 = exp(-dot(d, d));
Emit = prism * (red * float3(1.0, 0.035, 0.02) * (Lamp.x * (0.22 + 0.6 * g1) + Lamp.y * (1.1 + 4.6 * g1)) + amber * float3(1.0, 0.36, 0.03) * Lamp.z * (1.6 + 7.0 * g2) + clear * float3(1.0, 0.95, 0.86) * LampW * (1.2 + 5.0 * g3)) * lerp(Day, Dark, Night);
return T * (0.75 + 0.25 * prism);''', 3, dict(UV0=m.uv(0), T=(m.node('TextureSample', texture=EAL.load_asset(f'{ROOT}/Textures/T_ext_0')), 'RGB'), Lamp=m.vector('Lamp', (0, 0, 0, 0)), LampW=m.scalar('Back', 0.0), Day=m.scalar('Day', 1.7), Dark=m.scalar('Dark', 0.55), Night=m.world('Night')), dict(Emit=3))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_EMISSIVE_COLOR, k, 'Emit'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.2)); m.set(MP.MP_CUSTOM_DATA0, m.scalar('Coat', 1.0)); m.set(MP.MP_CUSTOM_DATA1, m.scalar('CoatRough', 0.05))
lens = m.done([U.MATUSAGE_NANITE])
for s in ('ext_0', 'ext_1'): mi = EAL.load_asset(f'{ROOT}/Materials/Parts/MI_{s}'); ML.set_material_instance_parent(mi, lens); ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False)

# ---- the glow: a small plane that turns to the camera. Side: 1 seen from the front, -1 from behind
m = Mat('M_Halo', blend_mode=BM.BLEND_ADDITIVE, shading_model=SM.MSM_UNLIT, two_sided=True)
def minus(a, b): s = m.node('Subtract'); m.link(a, s, 'A'); m.link(b, s, 'B'); t = m.node('TruncateLWC'); m.link(s, t, ''); return t
def view(v): c = m.node('Constant3Vector', constant=unreal.LinearColor(*v, 1)); t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_VIEW, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(c, t, ''); return t
obj = m.node('ObjectPositionWS'); back = minus(obj, m.node('WorldPosition')); cam = minus(m.node('CameraPositionWS'), obj); size = m.scalar('Size', 30.0); glow = m.scalar('Glow', 0.0)
w = m.code('float2 q = UV0 * 2.0 - 1.0; float s = Glow > 0.001 ? Size : 0.0; return Back + (Right * q.x + Up * q.y) * s + normalize(Cam) * 9.0;', 3, dict(UV0=m.uv(0), Back=back, Cam=cam, Right=view((1, 0, 0)), Up=view((0, 1, 0)), Size=size, Glow=glow)); m.set(MP.MP_WORLD_POSITION_OFFSET, w)
m.set(MP.MP_EMISSIVE_COLOR, m.code('''float2 q = UV0 * 2.0 - 1.0; float r = length(q), f = saturate(dot(float2(cos(Car.w), sin(Car.w)) * Side, normalize(Cam).xy)); float g = 0.5 * pow(saturate(1.0 - r), 3.0) + 1.2 * exp(-r * r * 60.0);
return C.rgb * Glow * g * smoothstep(0.05, 0.75, f) * lerp(Day, Dark, Night);''', 3, dict(UV0=m.uv(0), Car=m.world('Car'), Cam=cam, Side=m.scalar('Side', 1.0), Glow=glow, C=m.vector('Color', (1, 0.2, 0.02, 1)), Day=m.scalar('Day', 1.1), Dark=m.scalar('Dark', 0.22), Night=m.world('Night')))); m.done()

# ---- parts on the car
niva = EAL.load_asset(f'{BP}/BP_Niva'); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def parts(): return {str(F.get_variable_name(F.get_data(h))): (h, F.get_associated_object(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(niva)}
P = parts()
def add(name, klass, **props):
    if name not in P:
        a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', P['Mesh'][0]); a.set_editor_property('new_class', klass); a.set_editor_property('blueprint_context', niva); h, why = ss.add_new_subobject(a); ss.rename_subobject(h, unreal.Text(name)); P.update(parts())
    for a, b in props.items(): P[name][1].set_editor_property(a, b)
    return P[name][1]
plane = EAL.load_asset('/Engine/BasicShapes/Plane'); halo = EAL.load_asset(f'{ROOT}/Materials/M_Halo')
for s, y in (('L', -1), ('R', 1)):
    for n, x, w, z in (('HaloRear', -186, 69, 84.5), ('HaloStop', -187, 62, 87), ('HaloFront', 163, 65.5, 98.3), ('HaloHead', 172, 57.8, 82.3)):
        o = add(n + s, unreal.StaticMeshComponent, static_mesh=plane, relative_location=unreal.Vector(x, y * w, z), cast_shadow=False, bounds_scale=2.0, visible=False); o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); o.set_material(0, halo); o.set_editor_property('generate_overlap_events', False)
    add(f'Rear{s}', unreal.SpotLightComponent, relative_location=unreal.Vector(-190, y * 66, 86), relative_rotation=unreal.Rotator(0, -24, 180 - y * 10), intensity=0.0, attenuation_radius=900.0, outer_cone_angle=78.0, inner_cone_angle=10.0, cast_shadows=False)
    add(f'Side{s}', unreal.SpotLightComponent, relative_location=unreal.Vector(160, y * 72, 96), relative_rotation=unreal.Rotator(0, -26, y * 42), intensity=0.0, attenuation_radius=700.0, outer_cone_angle=76.0, inner_cone_angle=8.0, light_color=unreal.Color(r=255, g=122, b=18, a=255), cast_shadows=False, visible=False)
unreal.BlueprintEditorLibrary.compile_blueprint(niva); EAL.save_loaded_asset(niva, False); print('parts', [n for n in sorted(P) if n.startswith(('Halo', 'Rear', 'Side'))])
