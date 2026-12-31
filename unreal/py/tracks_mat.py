"""The pictures of the wheel marks and the brushes that draw them.
RT_Tracks: 96 m around the car, 4.7 cm to a dot. It repeats, so what lies behind makes room for what lies ahead. Red: pressed, green: thrown up beside the tyre, blue: how often it was driven over.
RT_Memory: the whole place, 18 cm to a dot (the editor allows only 2048 dots, car_logic.py makes it 8192 when the game starts). Red: pressed, green: how often. The car's window is copied here before a part of it is given up, and read back when the car returns (car_logic.py)."""
from mat import *
RT, MEMORY = f'{ROOT}/Materials/RT_Tracks', f'{ROOT}/Materials/RT_Memory'
FMT, WRAP, CLAMP = unreal.TextureRenderTargetFormat, unreal.TextureAddress.TA_WRAP, unreal.TextureAddress.TA_CLAMP
for path, size, fmt, edge in ((RT, 2048, FMT.RTF_RGBA16F, WRAP), (MEMORY, 2048, FMT.RTF_RG8, CLAMP)):
    rt = EAL.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(path.split('/')[-1], f'{ROOT}/Materials', unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
    for k, v in dict(render_target_format=fmt, size_x=size, size_y=size, address_x=edge, address_y=edge, clear_color=unreal.LinearColor(0, 0, 0, 0), auto_generate_mips=False).items(): rt.set_editor_property(k, v)
    EAL.save_loaded_asset(rt, False); print(path.split('/')[-1], rt.size_x, rt.render_target_format)
def brush(name, colour, amount, **more):
    m = Mat(name, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); inp = dict(UV=m.uv(0), A=m.scalar('Amount', 1.0), **{k: v(m) for k, v in more.items()})
    m.set(MP.MP_EMISSIVE_COLOR, m.code(NOISE + colour, 3, inp)); m.set(MP.MP_OPACITY, m.code(amount, 1, dict(UV=m.uv(0), A=m.scalar('Amount', 1.0)))); m.done()
brush('M_BrushPress', 'return float3(1.0, 0.0, Often);', 'float x = abs(UV.x - 0.5) * 2.0; return A * smoothstep(1.0, 0.78, x);', Often=lambda m: m.scalar('Often', 0.0))
brush('M_BrushBerm', 'return float3(0.0, 1.0, 0.0);', 'float x = abs(UV.x - 0.5) * 2.0; return A * smoothstep(1.0, 0.72, x);')
brush('M_BrushClear', 'return 0.0;', 'return A;')
# the car's window into the memory: four soft samples cover one dot of the big picture
brush('M_BrushSave', 'float o = 0.046 / 96.0; float3 s = 0.0; for (int i = 0; i < 4; i++) s += Tracks.SampleLevel(TracksSampler, UV + float2(i % 2 ? o : -o, i / 2 ? o : -o), 0).rgb; return float3(s.r, s.b, 0.0) * 0.25;', 'return A;', Tracks=lambda m: m.tex(RT))
# and back, with a sharp edge again: measured against the deepest dot nearby, so a mark that is half filled by new snow stays half filled. Middle: the centre of the window in metres, because a dot of the repeating picture can be this place or the one 96 m further
brush('M_BrushRecall', 'float2 p = Middle.xy + (frac(UV - Middle.xy / 96.0 + 0.5) - 0.5) * 96.0; float3 t = S.recall(Memory, MemorySampler, p); float2 u = p / 1500.0 + 0.5; float o = 0.17 / 1500.0, v = Memory.SampleLevel(MemorySampler, u, 0).r, most = v; for (int i = 0; i < 4; i++) most = max(most, Memory.SampleLevel(MemorySampler, u + float2(i < 2 ? (i ? o : -o) : 0.0, i < 2 ? 0.0 : (i > 2 ? o : -o)), 0).r); return float3(most < 0.04 ? 0.0 : saturate(most * 1.12) * smoothstep(0.25, 0.75, v / most), 0.0, t.z);', 'return A;', Memory=lambda m: m.tex(MEMORY), Middle=lambda m: m.vector('Middle', (0, 0, 0, 0)))
