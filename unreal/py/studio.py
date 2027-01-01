"""The room the car stands in while the menu is open: a smooth shell, a floor and four lamps. Run before menu.py, which moves the car in and out."""
from mat import *
from bp import Parts, blueprint
MOV = unreal.ComponentMobility.MOVABLE
WALL = 'struct W { float3 wall(float h) { return lerp(float3(0.150, 0.172, 0.205), float3(0.020, 0.026, 0.036), smoothstep(0.0, 0.62, h)); } }; W w; ' # the wall at a height: 0 at the floor, 1 at the top
m = Mat('M_Studio', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
k = m.code(WALL + 'return w.wall(saturate(P.z / 50.0));', 3, dict(P=m.node('LocalPosition'))); m.set(MP.MP_EMISSIVE_COLOR, k); m.done()
# the floor takes light and shadow near the car and turns into the wall further out, so that no edge shows. Under the tyres and the body it is darker: a wide soft lamp leaves no shadow there
g = Mat('M_StudioFloor')
c = g.code(WALL + '''float r = smoothstep(0.16, 0.62, length(P.xy) / 50.0); Emit = w.wall(0.0) * r; float2 c = P.xy * 43.0, q = float2(abs(c.x) - 110.0, abs(c.y) - 73.0); float tyre = exp(-(q.x * q.x / 700.0 + q.y * q.y / 190.0)), body = exp(-pow(abs(c.x) / 190.0, 4.0) - pow(abs(c.y) / 92.0, 4.0));
return float3(0.115, 0.125, 0.140) * (1.0 - r) * (1.0 - 0.45 * body) * (1.0 - 0.9 * tyre);''', 3, dict(P=g.node('LocalPosition')), dict(Emit=3))
g.set(MP.MP_BASE_COLOR, c, 'return'); g.set(MP.MP_EMISSIVE_COLOR, c, 'Emit'); g.set(MP.MP_ROUGHNESS, g.scalar('Rough', 0.5)); g.set(MP.MP_SPECULAR, g.scalar('Spec', 0.25)); g.done()
blueprint('BP_Studio', unreal.Actor); P = Parts(EAL.load_asset(f'{ROOT}/Blueprints/BP_Studio'), 'DefaultSceneRoot'); S = lambda n: EAL.load_asset(f'/Engine/BasicShapes/{n}'); P.all['DefaultSceneRoot'][1].set_editor_property('mobility', MOV)
P.add('Shell', unreal.StaticMeshComponent, mobility=MOV, static_mesh=S('Sphere'), relative_scale3d=unreal.Vector(44, 44, 44), cast_shadow=False, override_materials=[EAL.load_asset(f'{ROOT}/Materials/M_Studio')])
P.add('Ground', unreal.StaticMeshComponent, mobility=MOV, static_mesh=S('Cylinder'), relative_location=unreal.Vector(0, 0, -5), relative_scale3d=unreal.Vector(43, 43, 0.1), cast_shadow=False, override_materials=[EAL.load_asset(f'{ROOT}/Materials/M_StudioFloor')])
for n, at, power, size, shadow, colour in (('Top', (40, 0, 620), 150.0, (700, 420), True, (255, 250, 242)), ('FrontL', (640, -560, 330), 85.0, (380, 260), True, (255, 244, 230)), ('FrontR', (560, 620, 260), 55.0, (380, 260), True, (226, 238, 255)), ('Back', (-760, 0, 380), 75.0, (620, 220), True, (226, 238, 255))):
    P.add(n, unreal.RectLightComponent, still=False, mobility=MOV, relative_location=unreal.Vector(*at), relative_rotation=unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*at), unreal.Vector(0, 0, 60)), intensity_units=unreal.LightUnits.CANDELAS, intensity=power, source_width=size[0], source_height=size[1], attenuation_radius=2200.0, cast_shadows=shadow, light_color=unreal.Color(r=colour[0], g=colour[1], b=colour[2], a=255))
P.save(); print('materials', [[str(x.get_name()) for x in P.all[n][1].get_editor_property('override_materials')] for n in ('Shell', 'Ground')]); print('OK')
