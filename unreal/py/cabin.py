"""The inside of the car: grained leather and plastic, stitching, seat cloth, living displays, ice on the glass, mirrors. The shader text is src/cabin-material.js and src/cabin.js carried over.
Parts to run can be named: STEPS. Run after materials.py; car.py puts the parts on the car."""
from mat import *
import bring, math
STEPS = globals().get('STEPS') or ('import', 'surfaces', 'faces', 'dress')
U, BM, SM = unreal.MaterialUsage, unreal.BlendMode, unreal.MaterialShadingModel; tools = unreal.AssetToolsHelpers.get_asset_tools(); C = layout('car'); PARTS = f'{ROOT}/Materials/Parts'
CHANGED = ['SM_Niva_Body', 'SM_Niva_Cabin', 'SM_Niva_Wheel', 'SM_Niva_Lever', 'SM_Niva_Handbrake', 'SM_Niva_Charm', 'SM_Niva_Mirror0', 'SM_Niva_Mirror1', 'SM_Niva_Mirror2', 'SM_Niva_MirrorStalk', 'SM_Niva_MirrorPods', 'SM_Niva_Film', 'SM_Niva_Knob', 'SM_Item_Phone', 'SM_Item_Papers']
if 'import' in STEPS:
    bring.textures(C['textures'], [n for n in C['textures'] if n.startswith(('T_cab', 'T_item', 'T_Glyphs', 'T_Lamps', 'T_Radio'))]); bring.meshes(CHANGED)
    for n in ('T_Glyphs', 'T_Lamps', 'T_Radio'): o = EAL.load_asset(f'{ROOT}/Textures/{n}'); o.set_editor_property('never_stream', True); EAL.save_loaded_asset(o, False)
# materials.py makes the shared values. Dash: hours, minutes, temperature, kilometres. Lamps: left, right, low, high. Lamps2: brake, slip, gear, wiper phase. Frost: ice on the glass, snow on the car, belt lamp, radio station (0 off)

# ---- surfaces with grain. The height of the surface is read at three points a hair apart, which gives the bumps
def local(m):
    """Rest position and normal in the game's axes: x forward, y up, z to the right, metres."""
    n = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL); m.link(m.node('VertexNormalWS'), n, ''); return m.scaled(m.node('LocalPosition')), n
def cabin(name, look, coat=False, extra=(), usage=(U.MATUSAGE_NANITE,)):
    m = Mat(name, shading_model=SM.MSM_CLEAR_COAT if coat else SM.MSM_DEFAULT_LIT, two_sided=True, tangent_space_normal=False); P, N = local(m)
    k = m.code('struct CB { Texture2D T; SamplerState S; float3 mask; float rep, depth;\n float2 at(float3 p, float3 n){ float3 a = abs(n); return a.x > a.y && a.x > a.z ? p.zy : (a.y > a.z ? p.xz : p.xy); }\n float box(float2 p, float2 h, float r){ float2 q = abs(p) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }\n float cut(float d){ return smoothstep(0.0021, 0.0009, abs(d)); }\n'
      ' void look(float3 p, float3 n, float3 zone, inout float3 c, inout float rough, inout float bump){ ' + look + ' }\n float h(float3 p, float3 n, float3 zone){ float3 c = 0; float r = 0, b = 0; look(p, n, zone, c, r, b); return b + dot(T.Sample(S, at(p, n) * rep).rgb, mask) * depth; } };\n'
      '''CB B; B.T = Grain; B.S = GrainSampler; B.mask = Mask.rgb; B.rep = Rep; B.depth = Deep * 0.001; float3 p = float3(L.x, L.z, L.y), n = normalize(float3(N.x, N.z, N.y)), zone = float3(UV1.y, UV2.x, UV2.y); float3 c = C.rgb; float rough = R, bump = 0; B.look(p, n, zone, c, rough, bump);
float g = dot(Grain.Sample(GrainSampler, B.at(p, n) * Rep).rgb, Mask.rgb); float3 t = normalize(cross(n, abs(n.y) < 0.8 ? float3(0, 1, 0) : float3(1, 0, 0))), b = cross(n, t); float e = 0.00022, h0 = B.h(p, n, zone); float2 s = float2(B.h(p + t * e, n, zone) - h0, B.h(p + b * e, n, zone) - h0) / e; s *= min(1.0, 0.9 / (length(s) + 1e-4));
float3 q = normalize(n - t * s.x - b * s.y); Nrm = float3(q.x, q.z, q.y); Rough = clamp(rough + (0.5 - g) * 0.10 * Worn, 0.03, 1.0); c *= lerp(1.0, 0.80 + 0.28 * g, Worn); float sn = 0.85 * Out * smoothstep(0.80, 0.97, n.y + 0.06 * (g - 0.5)) * smoothstep(0.12, 0.45, Frost.y * 1.4 + 0.25 * g - 0.1); Rough = lerp(Rough, 0.95, sn); c = lerp(c, float3(0.84, 0.89, 0.96), sn); return c * lerp(0.55, 1.0, saturate(UV1.x));''', 3,
      dict(Frost=m.world('Frost'), Out=m.scalar('Out', 0.0), L=P, N=N, UV1=m.uv(1), UV2=m.uv(2), Grain=m.tex('T_CabinGrain'), C=m.vector('Color', (0.02, 0.02, 0.02, 1)), Mask=m.vector('Mask', (1, 0, 0, 0)), Rep=m.scalar('Rep', 11.0), Deep=m.scalar('Deep', 0.1), R=m.scalar('Rough', 0.6), Worn=m.scalar('Worn', 1.0)), dict(Nrm=3, Rough=1))
    t = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); m.link(k, t, '', 'Nrm')
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_NORMAL, t); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_METALLIC, m.scalar('Metal', 0.0)); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.45)); m.set(MP.MP_AMBIENT_OCCLUSION, m.code('return saturate(UV1.x);', 1, dict(UV1=m.uv(1))))
    if coat: m.set(MP.MP_CUSTOM_DATA0, m.scalar('Coat', 1.0)); m.set(MP.MP_CUSTOM_DATA1, m.scalar('CoatRough', 0.04))
    m.done(list(usage))
if 'surfaces' in STEPS:
    CUT = 'c *= 1.0 - 0.88 * k; rough = lerp(rough, 0.95, k); bump -= 0.0009 * k;'
    cabin('M_Cab', ''); cabin('M_CabCoat', '', coat=True)
    cabin('M_CabDash', 'float k = step(p.x, 0.36) * step(n.x, -0.3) * max(max(cut(box(p.zy - float2(0.415, 1.0), float2(0.198, 0.082), 0.02)), cut(box(p.zy - float2(-0.52, 0.965), float2(0.1, 0.05), 0.014))), step(abs(p.z - 0.03), 0.142) * max(cut(p.y - 0.931), cut(p.y - 0.844))); ' + CUT)
    cabin('M_CabTrim', 'float k = max(cut(box(p.xy - float2(-0.93, 0.96), float2(0.34, 0.1), 0.03)), cut(box(p.xy - float2(-0.185, 1.013), float2(0.27, 0.052), 0.02))); ' + CUT)
    cabin('M_CabWheel', '''float r = length(p.yz), a = atan2(p.z, p.y), rim = smoothstep(0.1585, 0.1625, r); c = lerp(float3(0.036, 0.039, 0.043) * 0.55, float3(0.0165, 0.0170, 0.0180), rim); rough = lerp(0.68, 0.72, rim);
  float d = r - 0.1632, q = frac(a * 34.0), on = smoothstep(0.06, 0.16, q) * smoothstep(0.94, 0.84, q) * step(p.x, 0.004), x = saturate(1.0 - d * d / (0.00075 * 0.00075)); float st = smoothstep(0.0, 0.4, x) * on; c = lerp(c, float3(0.24, 0.125, 0.058), st * 0.9); rough = lerp(rough, 0.8, st); bump += 0.00042 * sqrt(x) * on - 0.00035 * exp(-pow(d / 0.0016, 2.0)) * step(p.x, 0.004);
  float cap = smoothstep(0.0016, 0.0006, abs(r - 0.0475)) * step(n.x, -0.4); c *= 1.0 - 0.8 * cap; bump -= 0.0007 * cap; float k = smoothstep(0.0022, 0.0, abs(abs(a) - 0.62)) + smoothstep(0.0022, 0.0, abs(abs(a) - 2.42)); c *= 1.0 - 0.7 * k * rim; bump -= 0.0006 * k * rim;''')
    cabin('M_CabSeat', '''float a = abs(zone.y), l = zone.x, back = step(0.5, zone.z), w = 0.148; float front = step(0.0, lerp(1.0, n.x, back)) * step(0.0, lerp(n.y, 1.0, back)), len = back > 0.5 ? step(l, 0.43) : step(l, 0.11), centre = smoothstep(w, w - 0.002, a) * len * front, strip = smoothstep(w - 0.001, w + 0.001, a) * smoothstep(w + 0.047, w + 0.044, a) * front * (back > 0.5 ? step(l, 0.56) : 1.0);
  float col = floor(zone.y / 0.021), flip = (frac(col * 0.5) > 0.25 ? 1.0 : 0.0) * 2.0 - 1.0, f = frac(zone.y / 0.021), th = frac((l + flip * (f - 0.5) * 0.021) / 0.0084), t = smoothstep(0.12, 0.32, th) * smoothstep(0.88, 0.68, th); float3 brown = float3(0.175, 0.075, 0.036), cloth = lerp(float3(0.020, 0.018, 0.018), brown * 1.15, t); c = lerp(lerp(c, brown, strip), cloth, centre); rough = lerp(lerp(rough, 0.80, strip), 0.95, centre); bump += t * 0.0003 * centre;
  float seam = max(smoothstep(0.0017, 0.0006, abs(a - w)), smoothstep(0.0017, 0.0006, abs(l - lerp(0.11, 0.43, back))) * step(a, w)) * front; c *= 1.0 - 0.75 * seam; bump -= 0.0006 * seam; float st = smoothstep(0.0011, 0.0005, abs(abs(a - w) - 0.0062)) * step(0.42, frac(l * 170.0)) * front * step(0.001, len + strip); c = lerp(c, float3(0.34, 0.20, 0.11), st * 0.9); bump += st * 0.0004;
  bump += 0.5 * sin(l * 46.0 + sin(zone.y * 31.0) * 1.6) * sin(zone.y * 38.0 + sin(l * 23.0) * 1.9) * 0.0012 * (1.0 - centre);''')

# ---- displays. Texts are put together from a sheet of glyphs, so the clock, the gear and the kilometres are always true
GL = '''struct GX { Texture2D T; SamplerState S; float one(float2 px, float2 o, float s, int g){ float2 q = (px - o) / s + 0.5; if (g < 0 || q.x < 0.18 || q.x > 0.82 || q.y < 0.0 || q.y > 1.0) return 0.0; q.x = (q.x - 0.5) * 1.5 + 0.5; if (q.x < 0.0 || q.x > 1.0) return 0.0; float2 a = float2((g % 16 + q.x) * 128.0, (g / 16 + q.y) * 192.0); return T.SampleLevel(S, float2(a.x / 2048.0, 1.0 - a.y / 384.0), 0).r; }
 float digit(float2 px, float2 o, float s, float v, float p){ return one(px, o, s, int(floor(v / p + 0.0001)) % 10); } }; GX G; G.T = Glyph; G.S = GlyphSampler;
'''
def face(name, text, **more):
    m = Mat(name, shading_model=SM.MSM_UNLIT); k = m.code(GL + text, 3, dict(UV0=m.uv(0), Glyph=m.tex('T_Glyphs'), Dash=m.world('Dash'), Time=m.node('Time'), Night=m.world('Night'), Power=m.scalar('Power', 1.0), **{a: b(m) for a, b in more.items()})); m.set(MP.MP_EMISSIVE_COLOR, k); m.done([U.MATUSAGE_NANITE])
if 'faces' in STEPS:
    face('M_Lcd', '''float2 px = float2(UV0.x * 420.0, (1.0 - UV0.y) * 900.0); float3 lit = Icons.SampleLevel(IconsSampler, UV0, 0).rgb, c = 0;
float on = px.y < 180.0 ? (px.x < 210.0 ? Lamps.x : Lamps.y) : px.y < 800.0 ? (px.x < 146.0 ? Lamps.z : px.x < 274.0 ? Lamps.w : Lamps2.x) : (px.x < 150.0 ? Frost.z : Lamps2.y); if (px.y < 190.0 || px.y > 655.0) c = lit * on * 1.6 + 0.012 * smoothstep(0.02, 0.3, max(lit.r, max(lit.g, lit.b)));
float2 b = abs(px - float2(210.0, 422.0)) - float2(184.0, 226.0) + 22.0; float d = length(max(b, 0.0)) + min(max(b.x, b.y), 0.0) - 22.0; c = lerp(c, float3(0.0040, 0.0103, 0.0137), smoothstep(1.0, -1.0, d));
int g = int(Lamps2.z + 0.5); float t = G.one(px, float2(210.0, 352.0), 268.0, g == 0 ? 16 : g == 1 ? 17 : g - 1); c = lerp(c, float3(0.81, 0.92, 1.0), t); float3 blue = float3(0.35, 0.53, 0.62); float s = 66.0, a = 27.0, y = 520.0, x = 66.0; float z = 0;
z += G.digit(px, float2(x, y), s, Dash.x, 10.0) + G.digit(px, float2(x + a, y), s, Dash.x, 1.0) + G.one(px, float2(x + a * 1.75, y), s, 10) + G.digit(px, float2(x + a * 2.5, y), s, Dash.y, 10.0) + G.digit(px, float2(x + a * 3.5, y), s, Dash.y, 1.0);
float T = abs(Dash.z); x = 248.0; z += (Dash.z < 0.0 ? G.one(px, float2(T >= 9.5 ? x : x + a, y), s, 11) : 0.0) + (T >= 9.5 ? G.digit(px, float2(x + a, y), s, round(T), 10.0) : 0.0) + G.digit(px, float2(x + a * 2.0, y), s, round(T), 1.0) + G.one(px, float2(x + a * 3.0, y), s, 13);
x = 96.0; y = 596.0; float km = floor(Dash.w * 10.0) / 10.0; for (int i = 0; i < 5; i++) z += G.digit(px, float2(x + a * i, y), s, km, pow(10.0, 4 - i)); z += G.one(px, float2(x + a * 4.75, y), s, 12) + G.digit(px, float2(x + a * 5.5, y), s, Dash.w * 10.0, 1.0) + G.one(px, float2(x + a * 6.9, y), s, 14) + G.one(px, float2(x + a * 8.1, y), s, 15); c = lerp(c, blue, saturate(z)); return c * Power;''', Icons=lambda m: m.tex('T_Lamps'), Lamps=lambda m: m.world('Lamps'), Lamps2=lambda m: m.world('Lamps2'), Frost=lambda m: m.world('Frost'))
    face('M_Radio', '''float2 px = float2(UV0.x * 1024.0, (1.0 - UV0.y) * 300.0); float st = Frost.w - 1.0, on = step(-0.5, st); float3 c = on > 0.5 ? Base.SampleLevel(BaseSampler, float2(UV0.x, 1.0 - (st + px.y / 300.0) / 3.0), 0).rgb : float3(0.00004, 0.00010, 0.00016); float beat = floor(Time * 9.0);
if (on > 0.5 && px.x > 520.0 && px.x < 1000.0 && px.y > 86.0 && px.y < 216.0) { float i = floor((px.x - 520.0) / 32.0), k = floor((216.0 - px.y) / 15.0); float bar = clamp(4.2 + 3.4 * sin(beat * 0.9 + i * 1.7) * cos(beat * 0.37 + i * 0.6) - abs(i - 5.0) * 0.14, 1.0, 9.0); float2 q = float2(frac((px.x - 520.0) / 32.0) * 32.0, frac((216.0 - px.y) / 15.0) * 15.0); float in_ = step(q.x, 25.0) * step(q.y, 10.0); c = lerp(c, k < bar ? (k > 6.0 ? float3(1.0, 0.07, 0.07) : k > 4.0 ? float3(1.0, 0.45, 0.06) : float3(0.05, 0.57, 1.0)) : float3(0.02, 0.05, 0.08), in_); }
float s = 58.0, a = 23.0, x = 880.0, y = 46.0; float z = G.digit(px, float2(x, y), s, Dash.x, 10.0) + G.digit(px, float2(x + a, y), s, Dash.x, 1.0) + G.one(px, float2(x + a * 1.75, y), s, 10) + G.digit(px, float2(x + a * 2.5, y), s, Dash.y, 10.0) + G.digit(px, float2(x + a * 3.5, y), s, Dash.y, 1.0); c = lerp(c, float3(0.73, 0.88, 1.0) * lerp(0.22, 1.0, on), saturate(z)); return c * Power;''', Base=lambda m: m.tex('T_Radio'), Frost=lambda m: m.world('Frost'))
    m = Mat('M_RoofLens', shading_model=SM.MSM_UNLIT, two_sided=True); m.set(MP.MP_EMISSIVE_COLOR, m.vector('Glow', (1.6, 1.15, 0.70, 1))); m.done([U.MATUSAGE_NANITE])
    for n, picture in (('M_Phone', 'T_Map'), ('M_PhoneTest', 'T_MapTest')): face(n, '''float2 px = float2(UV0.x * 480.0, (1.0 - UV0.y) * 1046.0), q = float2(px.x - 240.0, 610.0 - px.y) / 240.0; float2 f = float2(cos(Car.w), sin(Car.w)), r = float2(-f.y, f.x); float2 w = Car.xy + r * q.x * 85.0 + f * q.y * 85.0; float3 c = Map.SampleLevel(MapSampler, w / 1500.0 + 0.5, 0).rgb; c = lerp(c, c * float3(0.10, 0.13, 0.20), saturate(Night));
if (Goal.w > 0.5) { float2 g = Goal.xy - Car.xy, u = w - Car.xy; float len = max(length(g), 0.1), t = clamp(dot(u, g) / len, 0.0, len); c = lerp(c, float3(0.03, 0.42, 1.0), smoothstep(2.4, 1.6, length(u - g * t / len))); }
float2 a = q / 0.085; float ww = (1.0 - a.y) * 0.42, e = min(ww - abs(a.x), a.y + 1.0 - 0.55 * (1.0 - abs(a.x) / 0.84)); c = lerp(c, 1.0, smoothstep(-0.28, -0.20, e)); c = lerp(c, float3(0.03, 0.30, 1.0), smoothstep(-0.03, 0.05, e));
float top = smoothstep(152.0, 150.0, px.y); c = lerp(c, float3(0.006, 0.010, 0.018), top); float z = 0, s = 46.0, d = 18.5, x = 40.0, y = 34.0; z += G.digit(px, float2(x, y), s, Dash.x, 10.0) + G.digit(px, float2(x + d, y), s, Dash.x, 1.0) + G.one(px, float2(x + d * 1.75, y), s, 10) + G.digit(px, float2(x + d * 2.5, y), s, Dash.y, 10.0) + G.digit(px, float2(x + d * 3.5, y), s, Dash.y, 1.0);
float D = Goal.w > 0.5 ? min(round(length(Goal.xy - Car.xy)), 9999.0) : -1.0; s = 92.0; d = 37.0; x = 150.0; y = 102.0; if (D >= 0.0) { z += (D >= 1000.0 ? G.digit(px, float2(x, y), s, D, 1000.0) : 0.0) + (D >= 100.0 ? G.digit(px, float2(x + d, y), s, D, 100.0) : 0.0) + (D >= 10.0 ? G.digit(px, float2(x + d * 2.0, y), s, D, 10.0) : 0.0) + G.digit(px, float2(x + d * 3.0, y), s, D, 1.0) + G.one(px, float2(x + d * 4.4, y), s, 15); }
c = lerp(c, 1.0, saturate(z)); float2 b = abs(px - float2(240.0, 523.0)) - float2(240.0, 523.0) + 46.0; c *= smoothstep(1.0, -1.0, length(max(b, 0.0)) - 46.0); c = pow(saturate(c), 1.35); return c * Power * lerp(0.62, 0.30, Night);''', Map=lambda m: m.tex(picture), Car=lambda m: m.world('Car'), Goal=lambda m: m.world('Goal'))
    # frost that never quite leaves the edges, and in a storm wet snow that the wipers push away
    m = Mat('M_Film', blend_mode=BM.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); P, N = local(m)
    k = m.code(NOISE + '''float3 b = float3(L.x, L.z, L.y); float2 p = float2(b.z, (b.y - 1.225) * 1.46); float sweep = 0; for (int j = 0; j < 2; j++) { float2 q = p - float2(j * 0.537 - 0.48, 0.0); float a = atan2(q.y, q.x), ratio = clamp((a - 0.1) / 1.72, 0.0, 1.0), pass = acos(1.0 - ratio * 2.0) / 6.283, age = min(frac(Lamps2.w - pass), frac(Lamps2.w + pass)); sweep = max(sweep, (1.0 - smoothstep(0.37, 0.43, length(q))) * (1.0 - smoothstep(1.75, 1.83, a)) * exp(-age * 2.2)); } sweep *= 1.0 - saturate(-Lamps2.w); // below zero: the wipers have been off for so long
float edge = max(abs(p.x) * 1.66, abs(p.y - 0.255) * 3.8), f = S.fbm(p * 22.0), fern = pow(1.0 - abs(2.0 * S.noise(p * float2(70.0, 34.0) + f * 5.0) - 1.0), 3.0), ice = smoothstep(0.80 - 0.22 * Frost.x, 1.24 - 0.10 * Frost.x, edge + 0.42 * f - 0.13); float2 cells = p * float2(95.0, 108.0); float t = Time * 1.6 + S.hash(floor(cells)) * 14.0, dots = 1.0 - smoothstep(0.07, 0.48, length(frac(cells) - 0.5)), specks = dots * step(0.8, S.hash(floor(cells) + floor(t))) * (1.0 - frac(t));
Alpha = saturate(ice * (0.34 + 0.44 * Frost.x) * (0.62 + 0.55 * fern) * (1.0 - 0.75 * sweep * Frost.x) + Storm * (specks * 0.84 + 0.03 + 0.20 * ice) * (1.0 - sweep)) * Inside; return float3(0.80, 0.88, 0.95);''', 3, dict(L=P, Time=m.node('Time'), Storm=m.world('Storm'), Lamps2=m.world('Lamps2'), Frost=m.world('Frost'), Inside=m.world('Inside')), dict(Alpha=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_OPACITY, k, 'Alpha'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.7)); m.done()
    # a mirror shows the picture of its own camera, which stands where the driver's eye is reflected. Drops and snow gather on the outer ones
    if not EAL.does_asset_exist(f'{ROOT}/Materials/RT_Mirror0'):
        for i, (w, h) in enumerate(((768, 224), (448, 320), (448, 320))):
            rt = tools.create_asset(f'RT_Mirror{i}', f'{ROOT}/Materials', unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
            for a, v in dict(size_x=w, size_y=h, render_target_format=unreal.TextureRenderTargetFormat.RTF_RGBA16F, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): rt.set_editor_property(a, v)
            EAL.save_loaded_asset(rt, False)
    m = Mat('M_Mirror', shading_model=SM.MSM_UNLIT, two_sided=True); L = m.scaled(m.node('LocalPosition'))
    k = m.code(NOISE + '''float2 s = float2(L.x, L.z), half_ = Size.xy * 0.5; float3 v = float3(s.x, s.y, 0.0) - Eye.xyz; float wet = Outer * saturate(Storm * 1.5 + Frost.y), snow = 0; float2 off = 0; if (wet > 0.01) { for (int i = 0; i < 2; i++) { float2 g = s * (i == 0 ? 190.0 : 380.0) + i * 7.0, c = floor(g), q = frac(g) - 0.5; float r = S.hash(c + 3.0); float2 o = (float2(S.hash(c), S.hash(c + 9.0)) - 0.5) * 0.6; float d = length(q - o) / (0.12 + 0.26 * r); if (r > 1.0 - 0.28 * wet && d < 1.0) off += (q - o) * (1.0 - d * d) * 0.09; } float2 a = abs(s) / half_; snow = 0.55 * Outer * saturate(Frost.y * 1.6) * smoothstep(0.86, 1.02, max(a.x, a.y) + 0.10 * (S.fbm(s * 190.0) - 0.5)); } // a breath of frost at the edge, no snow in the picture
float z = dot(v, Fwd.xyz); float2 uv = float2(dot(v, Right.xyz), dot(v, Up.xyz)) / z / Tan.xy; uv = float2(0.5 + 0.5 * uv.x, 0.5 - 0.5 * uv.y) + off; float2 e = abs(s) / half_; float rim = max(e.x, e.y); float3 c = Texture2DSample(Pic, PicSampler, uv).rgb * lerp(float3(0.80, 0.84, 0.88), float3(0.50, 0.57, 0.64), smoothstep(0.93, 1.0, rim)); return lerp(c, float3(0.88, 0.94, 1.0) * lerp(lerp(1.5, 0.30, Storm), 0.012, Night), snow * 0.9);''', 3,
        dict(L=L, Pic=m.node('TextureObjectParameter', parameter_name='Pic', texture=EAL.load_asset(f'{ROOT}/Materials/RT_Mirror0')), Storm=m.world('Storm'), Frost=m.world('Frost'), Night=m.world('Night'), Outer=m.scalar('Outer', 0.0), **{n: m.vector(n, (0, 0, 1, 0)) for n in ('Eye', 'Fwd', 'Right', 'Up', 'Tan', 'Size')}))
    m.set(MP.MP_EMISSIVE_COLOR, k); m.done()
if 'dress' in STEPS:
    MASTER = {n: EAL.load_asset(f'{ROOT}/Materials/{n}') for n in ('M_Std', 'M_StdTex', 'M_Coat', 'M_CoatTex', 'M_Glass', 'M_GlassTex', 'M_Mask', 'M_Cab', 'M_CabCoat', 'M_CabDash', 'M_CabTrim', 'M_CabWheel', 'M_CabSeat')}
    R, G_, B_ = (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0) # leather, moulded plastic, weave
    GRAIN = dict(cab_dash=('M_CabDash', R, 17, 0.10, 1), cab_trim=('M_CabTrim', R, 17, 0.10, 1), cab_hard=('M_Cab', G_, 7, 0.045, 0.6), cab_satin=('M_Cab', G_, 6, 0.012, 0.2), cab_black=('M_Cab', G_, 6, 0.02, 0.4), cab_rubber=('M_Cab', G_, 7, 0.04, 0.7), cab_carpet=('M_Cab', G_, 3.4, 0.9, 1), cab_liner=('M_Cab', G_, 8, 0.13, 0.7), cab_seat=('M_CabSeat', R, 11, 0.20, 1), cab_wheel=('M_CabWheel', R, 19, 0.075, 0.8), cab_chrome=('M_Cab', G_, 6, 0.002, 0), cab_red=('M_Cab', G_, 4, 0.0, 0), cab_piano=('M_CabCoat', G_, 4, 0.0, 0),
        item_black=('M_Cab', G_, 9, 0.02, 0.3), item_rubber=('M_Cab', G_, 9, 0.05, 0.5), item_steel=('M_Cab', G_, 9, 0.004, 0), item_glass=('M_CabCoat', G_, 4, 0.0, 0), item_lid=('M_Cab', G_, 9, 0.02, 0.2), item_pen=('M_CabCoat', G_, 4, 0.0, 0))
    FACES = dict(cab_lcd='M_Lcd', cab_radio='M_Radio', cab_film='M_Film', item_screen='M_Phone'); ALBEDO = dict(cab_dash=1.25, cab_trim=1.25, cab_hard=1.35, cab_seat=1.2)
    # what is plastic, leather or cloth swallows the light: how rough at least, and how much it mirrors. Metal, glass and displays stay as they are
    MATTE = dict(cab_dash=(0.86, 0.22), cab_trim=(0.86, 0.22), cab_hard=(0.82, 0.24), cab_satin=(0.66, 0.30), cab_black=(0.74, 0.26), cab_rubber=(0.90, 0.20), cab_seat=(0.84, 0.22), cab_wheel=(0.72, 0.28), cab_liner=(0.95, 0.15))
    def inst(slot):
        if slot in FACES: return EAL.load_asset(f'{ROOT}/Materials/{FACES[slot]}')
        if slot == 'car_body': return EAL.load_asset(f'{ROOT}/Materials/M_Body')
        path = f'{PARTS}/MI_{slot}'; have = EAL.does_asset_exist(path)
        if slot.startswith('car_') or slot.startswith('ext_'): return EAL.load_asset(path)
        slot, outside = ('car_plastic', True) if slot == 'pod' else (slot, False); path = f'{PARTS}/MI_pod' if outside else path; have = EAL.does_asset_exist(path)
        d = C['materials'][slot]; mi = EAL.load_asset(path) if have else tools.create_asset(path.split('/')[-1], PARTS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.clear_all_material_instance_parameters(mi); c, e = d['color'], d['emissive']; basic = d['type'] == 'MeshBasicMaterial'
        if basic: c, e = [0, 0, 0], c
        V = lambda n, v: ML.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(*v)); S = lambda n, v: ML.set_material_instance_scalar_parameter_value(mi, n, v)
        if slot in GRAIN or outside:
            m, mask, rep, deep, worn = GRAIN.get(slot, ('M_Cab', R, 17, 0.08, 1)); ML.set_material_instance_parent(mi, MASTER[m]); S('Out', 1.0 if outside else 0.0); k = ALBEDO.get(slot, 1.0); V('Color', [x * k for x in c] + [1]); V('Mask', mask); S('Rep', rep); S('Deep', deep); S('Worn', worn); least, spec = MATTE.get(slot, (0.0, 0.45)); S('Rough', max(d['rough'], least)); S('Spec', spec); S('Metal', d['metal'])
        else:
            tex = d['map']; ML.set_material_instance_parent(mi, MASTER['M_Mask' if d['transparent'] else 'M_StdTex' if tex else 'M_Std']); V('Color', [*c, 1]); V('Emissive', [*e, 1]); S('Rough', d['rough'])
            if d['transparent']: S('Cut', 1.0 if tex else 0.0) # clear parts are cut out: Nanite knows no glass
            else: S('Metal', d['metal'])
            if tex: ML.set_material_instance_texture_parameter_value(mi, 'Map', EAL.load_asset(f'{ROOT}/Textures/{tex}'))
        ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False); return mi
    CACHE = {}
    def pick(slot):
        if slot not in CACHE: CACHE[slot] = inst(slot)
        return CACHE[slot]
    # what each mirror needs to know: the reflected eye in the pane's own space, and the camera that looks from there through the middle of the pane
    def rotate(q, v): x, y, z, w = q; t = (2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])); return [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0]]
    inv = lambda q: (-q[0], -q[1], -q[2], q[3]); dot = lambda a, b: sum(x * y for x, y in zip(a, b)); unit = lambda a: [x / math.sqrt(dot(a, a)) for x in a]; cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    CAMS = {}
    for i, (w, h, curve) in enumerate(((0.236, 0.062, 0.8), (0.196, 0.138, 0.5), (0.196, 0.138, 0.5))):
        n = C['nodes'][f'Mirror{i}']; e = [a - b for a, b in zip(C['car']['eye'], n['p'])]; e = [x * curve for x in rotate(inv(n['q']), e)]; eye = [e[0], e[1], -e[2]]; f = unit([-x for x in eye]); right = unit(cross(f, (0, 1, 0))); up = cross(right, f)
        tx = ty = 0
        for a in (-0.5, 0.5):
            for b in (-0.5, 0.5): v = [a * w - eye[0], b * h - eye[1], -eye[2]]; z = dot(v, f); tx = max(tx, abs(dot(v, right) / z)); ty = max(ty, abs(dot(v, up) / z))
        W, H = (768, 224) if i == 0 else (448, 320); tx = max(tx, ty * W / H) * 1.02; ty = tx * H / W; path = f'{PARTS}/MI_Mirror{i}'; mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(f'MI_Mirror{i}', PARTS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(mi, EAL.load_asset(f'{ROOT}/Materials/M_Mirror'))
        for k, v in dict(Eye=eye, Fwd=f, Right=right, Up=up, Tan=(tx, ty, 0), Size=(w, h, 0)).items(): ML.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 0))
        ML.set_material_instance_texture_parameter_value(mi, 'Pic', EAL.load_asset(f'{ROOT}/Materials/RT_Mirror{i}')); ML.set_material_instance_scalar_parameter_value(mi, 'Outer', 0.0 if i == 0 else 1.0); ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
        back = lambda v: rotate(n['q'], v); near = min(dot([a * w - eye[0], b * h - eye[1], -eye[2]], f) for a in (-0.5, 0.5) for b in (-0.5, 0.5)); CAMS[i] = dict(p=[a + b for a, b in zip(n['p'], back(eye))], f=back(f), u=back(up), fov=math.degrees(2 * math.atan(tx)), near=near * 0.97); print('mirror', i, 'fov', round(CAMS[i]['fov'], 1), 'near', round(near, 3), 'eye', [round(x, 3) for x in eye])
    json.dump(CAMS, open(f'{IMPORT}/mirrors.json', 'w'))
    for n in CHANGED: bring.dress(n, (lambda s, k=n[-1]: EAL.load_asset(f'{PARTS}/MI_Mirror{k}')) if n[:-1] == 'SM_Niva_Mirror' and n[-1] in '012' else (lambda s: pick('pod')) if n == 'SM_Niva_MirrorPods' else pick, nanite=n in ('SM_Niva_Body', 'SM_Niva_Cabin', 'SM_Niva_Wheel', 'SM_Niva_MirrorPods'))
    print('dressed', len(CACHE))
