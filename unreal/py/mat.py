"""Small layer over MaterialEditingLibrary: build a material from text and a few nodes."""
from common import *
ML, MP = unreal.MaterialEditingLibrary, unreal.MaterialProperty
OUT = unreal.CustomMaterialOutputType
F = {1: OUT.CMOT_FLOAT1, 2: OUT.CMOT_FLOAT2, 3: OUT.CMOT_FLOAT3, 4: OUT.CMOT_FLOAT4}
NOISE = '''struct SCN {
 float hash(float2 p){ int2 i = int2(floor(p * 8.0 + 0.5)); uint n = uint(i.x) * 374761393u + uint(i.y) * 668265263u; n = (n ^ (n >> 13)) * 1274126177u; return float((n ^ (n >> 16)) & 0xffffffu) / 16777216.0; }
 float noise(float2 p){ float2 i = floor(p), f = frac(p); f = f*f*(3.0-2.0*f); return lerp(lerp(hash(i), hash(i+float2(1,0)), f.x), lerp(hash(i+float2(0,1)), hash(i+float2(1,1)), f.x), f.y); }
 float fbm(float2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { s += a*noise(p); p = p*2.03 + 17.1; a *= 0.5; } return s; }
 // x pressed, y thrown up beside the tyre, z how often it was driven over. mem: the picture of the whole place, 18 cm to a dot
 float3 recall(Texture2D mem, SamplerState q, float2 p){ float2 m = mem.SampleLevel(q, p / 1500.0 + 0.5, 0).rg; return float3(saturate(m.x * 1.3), 0.0, m.y); }
 float3 tracks(Texture2D t, SamplerState q, Texture2D mem, SamplerState mq, float2 p, float2 car){ float2 d = abs(p - car); float w = 1.0 - smoothstep(38.0, 43.0, max(d.x, d.y)); float3 far = w < 1.0 ? recall(mem, mq, p) : 0.0; if (w <= 0.0) return far; float o = 0.034; float3 s = t.SampleLevel(q, (p + float2(o, o)) / 96.0, 0).rgb + t.SampleLevel(q, (p + float2(-o, o)) / 96.0, 0).rgb + t.SampleLevel(q, (p + float2(o, -o)) / 96.0, 0).rgb + t.SampleLevel(q, (p - float2(o, o)) / 96.0, 0).rgb; return lerp(far, saturate(s * 0.25), w); }
 // snow that the wind drives over the ground in long thin streaks, 0..1
 float blown(float2 p, float time, float storm){ float2 w = float2(0.86, 0.51); float a = dot(p, w), b = dot(p, float2(-w.y, w.x)); float gust = smoothstep(0.42, 0.75, noise(float2(a * 0.011 - time * 0.16, b * 0.006 + 4.0))); b += 1.6 * (noise(float2(a * 0.045 - time * 0.30, b * 0.05)) - 0.5); float s = noise(float2(a * 0.10 - time * 1.05, b * 1.15)) * 0.65 + noise(float2(a * 0.23 - time * 2.1, b * 2.9 + 9.0)) * 0.35; return smoothstep(0.50, 0.82, s) * max(gust, storm * 0.8) * lerp(0.55, 1.0, storm); }
 float loose(float2 p, float road, float trail, float y, float depth){ float dry = smoothstep(0.02, 0.2, y); float off = (1.0 - smoothstep(0.36, 0.47, road)) * (1.0 - smoothstep(0.1, 0.5, trail)) * dry; float drift = 0.72 + 0.56*noise(p*0.21) + 0.1*(noise(p*1.7) - 0.5); return (0.1*off + depth*lerp(0.62, 1.0, dry)) * drift; }
 float height(float l, float2 t){ return (l + t.y * min(l*0.55, 0.085)) * (1.0 - t.x); }
}; SCN S;
'''

class Mat:
    def __init__(self, name, **props):
        path = f'{ROOT}/Materials/{name}'
        if EAL.does_asset_exist(path): self.m = EAL.load_asset(path); ML.delete_all_material_expressions(self.m)
        else: self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
        for k, v in props.items(): self.m.set_editor_property(k, v)
        self.y = 0; self.path = path
    def node(self, cls, **props):
        self.y += 140; n = ML.create_material_expression(self.m, getattr(unreal, f'MaterialExpression{cls}'), -900, self.y)
        for k, v in props.items(): n.set_editor_property(k, v)
        return n
    def link(self, a, b, pin, out=''):
        if not ML.connect_material_expressions(a, out, b, pin): raise RuntimeError(f'{self.path}: cannot link {out} -> {pin}; inputs {ML.get_material_expression_input_names(b)}')
    def set(self, prop, a, out=''):
        if not ML.connect_material_property(a, out, prop): raise RuntimeError(f'{self.path}: cannot set {prop}')
    def scalar(self, name, v): return self.node('ScalarParameter', parameter_name=name, default_value=v)
    def vector(self, name, c): return self.node('VectorParameter', parameter_name=name, default_value=unreal.LinearColor(*c))
    def uv(self, i): return self.node('TextureCoordinate', coordinate_index=i)
    def world(self, name): return self.node('CollectionParameter', collection=EAL.load_asset(f'{ROOT}/Materials/MPC_SnowCar'), parameter_name=name)
    def tex(self, name): return self.node('TextureObject', texture=EAL.load_asset(name if name.startswith('/') else f'{ROOT}/Textures/{name}'))
    def metres(self):
        """World position in game metres: x, y (game z), height."""
        w = self.node('WorldPosition'); t = self.node('TruncateLWC'); self.link(w, t, ''); return self.scaled(t)
    def scaled(self, n):
        k = self.node('Multiply', const_b=0.01); self.link(n, k, 'A'); return k
    def code(self, text, size, inputs, extra=None):
        c = self.node('Custom', code=text, output_type=F[size]); arr = []
        for k in inputs: i = unreal.CustomInput(); i.set_editor_property('input_name', k); arr.append(i)
        c.set_editor_property('inputs', arr); ex = []
        for k, s in (extra or {}).items(): o = unreal.CustomOutput(); o.set_editor_property('output_name', k); o.set_editor_property('output_type', F[s]); ex.append(o)
        if ex: c.set_editor_property('additional_outputs', ex)
        for k, v in inputs.items(): self.link(v[0] if isinstance(v, tuple) else v, c, k, v[1] if isinstance(v, tuple) else '')
        return c
    def done(self, usage=()):
        for u in usage: ML.set_base_material_usage(self.m, u, True)
        e = ML.recompile_material(self.m); EAL.save_loaded_asset(self.m, False); print(self.path.split('/')[-1], 'ERRORS ' + ' | '.join(str(x) for x in e)[:900] if e else 'ok'); return self.m

def instance(n, d, opacity=None):
    """A plain material of the exported models as an instance of its master."""
    solid, tex, coat = not d['transparent'], d['map'], d['coat'] > 0.5
    base = 'M_' + (('StdTex' if tex else 'Std') if solid and not coat else 'CoatTex' if solid and tex else 'Coat' if solid else 'GlassTex' if tex else 'Glass')
    path = f'{ROOT}/Materials/Parts/MI_{n}'; mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(f'MI_{n}', f'{ROOT}/Materials/Parts', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(mi, EAL.load_asset(f'{ROOT}/Materials/{base}')); c, e = d['color'], d['emissive']
    if d['type'] == 'MeshBasicMaterial': e, c = c, [0, 0, 0]
    ML.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(*c, 1)); ML.set_material_instance_vector_parameter_value(mi, 'Emissive', unreal.LinearColor(*e, 1))
    ML.set_material_instance_scalar_parameter_value(mi, 'Rough', d['rough']); ML.set_material_instance_scalar_parameter_value(mi, 'Metal', d['metal'])
    if not solid: ML.set_material_instance_scalar_parameter_value(mi, 'Opacity', d['opacity'] if opacity is None else opacity)
    if tex: ML.set_material_instance_texture_parameter_value(mi, 'Map', EAL.load_asset(f'{ROOT}/Textures/{tex}'))
    ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False); return mi
