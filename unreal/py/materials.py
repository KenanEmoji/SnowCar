"""All SnowCar materials. The shader text is the game's GLSL carried over."""
from mat import *
U, BM, SM = unreal.MaterialUsage, unreal.BlendMode, unreal.MaterialShadingModel
tools = unreal.AssetToolsHelpers.get_asset_tools()

# shared state: written by the game blueprint every frame
p = f'{ROOT}/Materials/MPC_SnowCar'
mpc = EAL.load_asset(p) if EAL.does_asset_exist(p) else tools.create_asset('MPC_SnowCar', f'{ROOT}/Materials', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
for kind, cls, names, zero in (('scalar_parameters', unreal.CollectionScalarParameter, ('SnowDepth', 'Storm', 'Night', 'Inside', 'Flight', 'Chart'), 0.0), ('vector_parameters', unreal.CollectionVectorParameter, ('Car', 'Velocity', 'Goal', 'Dash', 'Lamps', 'Lamps2', 'Frost'), unreal.LinearColor(0, 0, 0, 0))):
    L = list(mpc.get_editor_property(kind)); have = [str(s.get_editor_property('parameter_name')) for s in L]
    for n in names:
        if n not in have: s = cls(); s.set_editor_property('parameter_name', n); s.set_editor_property('default_value', zero); L.append(s)
    if len(L) > len(have): mpc.set_editor_property(kind, L); EAL.save_loaded_asset(mpc, False)
p = f'{ROOT}/Materials/RT_Tracks'
if not EAL.does_asset_exist(p):
    rt = tools.create_asset('RT_Tracks', f'{ROOT}/Materials', unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
    for k, v in dict(size_x=2048, size_y=2048, render_target_format=unreal.TextureRenderTargetFormat.RTF_RGBA16F, address_x=unreal.TextureAddress.TA_WRAP, address_y=unreal.TextureAddress.TA_WRAP, clear_color=unreal.LinearColor(0, 0, 0, 0)).items(): rt.set_editor_property(k, v)
    EAL.save_loaded_asset(rt, False)
RT = p

# ---- plain surfaces: one master, one instance per game material
def standard(name, coat=False, translucent=False, textured=False):
    m = Mat(name, blend_mode=BM.BLEND_TRANSLUCENT if translucent else BM.BLEND_OPAQUE, shading_model=SM.MSM_CLEAR_COAT if coat else SM.MSM_DEFAULT_LIT, two_sided=True)
    if translucent: m.m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    col, em = m.vector('Color', (0.5, 0.5, 0.5, 1)), m.vector('Emissive', (0, 0, 0, 1)); ao = m.uv(1); glow = m.scalar('Glow', 1.0)
    inp = dict(C=col, E=em, UV1=ao, K=glow); body = 'float3 c = C.rgb; float3 e = E.rgb;'
    if textured: inp['T'] = (m.node('TextureSampleParameter2D', parameter_name='Map', texture=EAL.load_asset('/Engine/EngineResources/DefaultTexture')), 'RGB'); body += ' c *= T; e *= T;'
    k = m.code(body + ' Emit = e * K; return c * lerp(0.55, 1.0, saturate(UV1.x));', 3, inp, dict(Emit=3))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_EMISSIVE_COLOR, k, 'Emit'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.6)); m.set(MP.MP_METALLIC, m.scalar('Metal', 0.0))
    if coat: m.set(MP.MP_CUSTOM_DATA0, m.scalar('Coat', 1.0)); m.set(MP.MP_CUSTOM_DATA1, m.scalar('CoatRough', 0.05))
    if translucent: m.set(MP.MP_OPACITY, m.scalar('Opacity', 0.5))
    return m.done([U.MATUSAGE_SKELETAL_MESH, U.MATUSAGE_MORPH_TARGETS, U.MATUSAGE_NANITE] if not translucent else [])
masters = dict(std=standard('M_Std'), tex=standard('M_StdTex', textured=True), coat=standard('M_Coat', coat=True), coattex=standard('M_CoatTex', coat=True, textured=True), glass=standard('M_Glass', translucent=True), glasstex=standard('M_GlassTex', translucent=True, textured=True))

# ---- body paint: shut lines, badges and road dirt in object space
m = Mat('M_Body', shading_model=SM.MSM_CLEAR_COAT, two_sided=True)
loc = m.scaled(m.node('LocalPosition')); n = m.node('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL); m.link(m.node('VertexNormalWS'), n, '')
k = m.code(NOISE + '''float3 o = float3(L.x, L.z, L.y), n = normalize(float3(N.x, N.z, N.y)), a = abs(n); float inside = UV1.y;
float2 us = float2((o.x + 2.0) / 4.0, o.y / 2.0), uf = float2((o.z + 1.0) / 2.0, o.y / 2.0); float3 d = 0;
float3 side = Texture2DSample(Side, SideSampler, us).rgb, tr = Texture2DSample(TextR, TextRSampler, us).rgb, tl = Texture2DSample(TextL, TextLSampler, us).rgb, top = Texture2DSample(Top, TopSampler, float2((o.x + 2.0) / 4.0, (o.z + 1.0) / 2.0)).rgb, rear = Texture2DSample(Rear, RearSampler, uf).rgb, front = Texture2DSample(Front, FrontSampler, uf).rgb;
if (a.z > 0.42 && a.z >= a.x * 0.8) d = side + (n.z > 0.0 ? tr : tl); else if (a.y > 0.62 && o.y > 0.95) d = top; else if (n.x < -0.3) d = rear; else if (n.x > 0.5) d = front;
d *= 1.0 - inside;
float2 q = a.y > 0.7 ? o.xz : (a.x > 0.7 ? o.zy : o.xy); float f = S.fbm(q * 9.0 + o.x * 2.0), fine = 0.5 * S.noise(q * 83.0) + 0.5 * S.noise(q.yx * 191.0 + 7.3);
float low = smoothstep(0.98, 0.42, o.y), behind = max(smoothstep(0.75, 0.1, length(o.xy - float2(0.72, 0.52))), smoothstep(0.7, 0.1, length(o.xy - float2(-1.5, 0.55))));
float g = low * 0.62 + behind * 0.34, grit = 0.35 + 0.65 * smoothstep(0.3, 0.75, fine); g = 0.62 * smoothstep(0.62, 1.25, g + f * 0.7) * grit + 0.5 * smoothstep(0.7, 0.86, fine) * smoothstep(0.42, 0.95, g + f * 0.4);
g = saturate(g + smoothstep(0.8, 1.0, n.y) * smoothstep(0.5, 0.75, f) * (0.16 + 0.5 * Storm) * grit) * (1.0 - inside);
float3 c = lerp(C.rgb, float3(0.66, 0.70, 0.76), g); c = lerp(c, float3(0.62, 0.64, 0.66), d.g * (1.0 - g)); c = lerp(c, 0.0025, max(d.r, d.b) * 0.96); c = lerp(c, o.y > 1.19 ? float3(0.36, 0.365, 0.375) : float3(0.024, 0.026, 0.029), inside);
float trim = max(max(d.r, d.b), inside); Rough = lerp(lerp(0.32, 0.92, g), 0.95, trim); Metal = 0.35 * (1.0 - trim) * (1.0 - g); Coat = (1.0 - g) * (1.0 - trim);
float sn = smoothstep(0.50, 0.86, n.y + 0.30 * (f - 0.5)) * smoothstep(0.10, 0.50, Frost.y * 1.5 + (f - 0.5) * 0.9 + (fine - 0.5) * 0.3 - 0.12) * (1.0 - inside); c = lerp(c, float3(0.84, 0.89, 0.96) * (0.86 + 0.2 * fine), sn); Rough = lerp(Rough, 0.95, sn); Metal *= 1.0 - sn; Coat *= 1.0 - sn; return c; // snow that settled on the car''', 3,
    dict(Frost=m.world('Frost'), L=loc, N=n, UV1=m.uv(1), C=m.vector('Color', (0.002, 0.003, 0.008, 1)), Storm=m.world('Storm'), **{a: m.tex(f'T_Body_{a}') for a in ('Side', 'TextR', 'TextL', 'Top', 'Rear', 'Front')}), dict(Rough=1, Metal=1, Coat=1))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_METALLIC, k, 'Metal'); m.set(MP.MP_CUSTOM_DATA0, k, 'Coat'); m.set(MP.MP_CUSTOM_DATA1, m.scalar('CoatRough', 0.035)); m.done([U.MATUSAGE_NANITE])

# ---- snow: land and road. Fallen snow is real displacement and the tyres press it down
def snow(name, road):
    m = Mat(name, tangent_space_normal=False); m.m.set_editor_property('enable_tessellation', True)
    d = unreal.DisplacementScaling(); d.set_editor_property('magnitude', 60.0); d.set_editor_property('center', 0.0); m.m.set_editor_property('displacement_scaling', d)
    base = dict(P=m.metres(), World=m.tex('T_World'), Trails=m.tex('T_WorldTrails'), Tracks=m.tex(RT), Car=m.world('Car'), Depth=m.world('SnowDepth'))
    head = NOISE + '''float2 p = P.xy, mu = p / 1500.0 + 0.5; float inmap = 1.0 - smoothstep(730.0, 745.0, max(abs(p.x), abs(p.y))); float3 W = World.SampleLevel(WorldSampler, mu, 0).rgb; float trail = Trails.SampleLevel(TrailsSampler, mu, 0).r * inmap;
float2 t = S.tracks(Tracks, TracksSampler, p, Car.xy); float loose = S.loose(p, W.g, trail, P.z, Depth);
'''
    k = m.code(head + f'''float near = 1.0 - smoothstep(60.0, 110.0, Dist);
float3 wn = normalize(N); float fresh = smoothstep(0.004, 0.07, Depth) * (1.0 - t.x), n1 = S.fbm(p * 0.09), n2 = S.fbm(p * 0.85 + n1 * 3.0), grain = lerp(0.5, S.noise(p * 38.0), smoothstep(26.0, 6.0, Dist)), rut = 0.0;
float3 c = lerp(float3(0.70, 0.78, 0.90), float3(0.93, 0.95, 0.98), smoothstep(0.25, 0.7, n2 * 0.7 + n1 * 0.4)) * (0.91 + 0.14 * grain);
float path = trail * (1.0 - fresh), pack = path; c *= 1.0 - path * (0.73 + 0.22 * n2) * 0.6; rut = smoothstep(0.46, 0.78, path);
float2 d = (Snow.Sample(SnowSampler, p / 7.3).xy * 2.0 - 1.0) * 0.75 * lerp(0.15, 1.0, smoothstep(420.0, 110.0, Dist)) + (Snow.Sample(SnowSampler, p.yx / 1.9 + 0.3).xy * 2.0 - 1.0) * 0.42 * smoothstep(60.0, 12.0, Dist);
#if {int(road)}
 float2 R = UV0; float a = abs(R.x), wander = (S.noise(float2(R.y * 0.05, 3.0)) - 0.5) * 0.7, l1 = R.x + wander, l2 = R.x - wander * 2.2 + 0.5, r1 = abs(abs(l1) - 0.76), r2 = abs(abs(l2) - 0.8);
 rut = max(smoothstep(0.24, 0.12, r1), 0.72 * smoothstep(0.2, 0.1, r2)) * (1.0 - fresh); pack = smoothstep(5.3, 3.6, a + (n2 - 0.5) * 1.8) * (1.0 - fresh);
 c = lerp(c, float3(0.56, 0.61, 0.69) * (0.84 + 0.28 * n2), pack * 0.86); float dirt = smoothstep(0.55, 0.8, S.fbm(float2(R.x * 1.4, R.y * 0.12) + 5.0) + rut * 0.12);
 c = lerp(c, float3(0.31, 0.28, 0.26), dirt * pack * 0.5); c = lerp(c, float3(0.33, 0.40, 0.49), rut * pack * 0.66); d *= lerp(1.0, 0.45, pack);
 float2 tan2 = normalize(UV1 + 1e-5), lat2 = float2(-tan2.y, tan2.x); float e1 = abs(l1) - 0.76, e2 = abs(l2) - 0.8, m1 = step(abs(e1), 0.22), m2 = step(abs(e2), 0.19) * (1.0 - m1);
 float2 tr = (Tread.Sample(TreadSampler, float2(e1 / 0.44 + 0.5, R.y / 1.1)).xy * 2.0 - 1.0) * m1 + (Tread.Sample(TreadSampler, float2(e2 / 0.38 + 0.5, R.y / 1.1 + 0.37)).xy * 2.0 - 1.0) * m2 * 0.7;
 float keep = smoothstep(0.2, 0.55, S.noise(float2(R.y * 0.13, 8.0))) * smoothstep(95.0, 25.0, Dist) * (1.0 - fresh); d = lerp(d, 0.0, (m1 + m2) * 0.65) + (lat2 * tr.x * sign(R.x) + tan2 * tr.y) * keep * 1.15;
#endif
float press = t.x * smoothstep(0.02, 0.12, loose); c = lerp(c, float3(0.55, 0.63, 0.75) * (0.88 + 0.24 * n2), press * 0.62); c *= 1.0 + 0.05 * t.y * (1.0 - t.x); pack = max(pack, press * 0.75);
float strata = S.fbm(float2(P.z * 0.055 + 0.6 * S.noise(p * 0.02), (P.x - P.y) * 0.012)), chunk = S.fbm(float2(P.x + P.y, P.z * 1.7) * 0.06 + 3.0); float steep = 1.0 - wn.z, streak = S.fbm(float2(P.x + P.y, P.z * 0.35) * 0.045) - 0.45 + (n2 - 0.5) * 0.35 * smoothstep(260.0, 60.0, Dist), rock = smoothstep(0.20, 0.31, steep + streak * 0.42) * smoothstep(10.0, 34.0, P.z);
float high = smoothstep(45.0, 130.0, P.z); rock *= lerp(1.0, smoothstep(0.30, 0.56, strata * 0.62 + chunk * 0.38 + steep * 0.42 - 0.10), high); c = lerp(c, lerp(float3(0.13, 0.125, 0.14) * (0.6 + n2), float3(0.085, 0.095, 0.115) * (0.45 + 1.5 * chunk), high), rock * 0.94); d = lerp(d, (float2(S.fbm(p * 0.05 + P.z * 0.05), S.fbm(p.yx * 0.055 - P.z * 0.045)) - 0.47) * 2.2 * high, rock);
float ice = rut * pack * smoothstep(0.3, 0.62, S.noise(p * 0.35) * 0.6 + n2 * 0.5); Rough = lerp(lerp(0.93, 0.6, pack * 0.55), 0.13 + 0.12 * n2, ice);
wn = normalize(wn + float3(d, 0.0) * 0.62);
if (near > 0.0) {{ float e = 0.047; float2 g = float2(S.height(loose, S.tracks(Tracks, TracksSampler, p + float2(e, 0), Car.xy)) - S.height(loose, S.tracks(Tracks, TracksSampler, p - float2(e, 0), Car.xy)), S.height(loose, S.tracks(Tracks, TracksSampler, p + float2(0, e), Car.xy)) - S.height(loose, S.tracks(Tracks, TracksSampler, p - float2(0, e), Car.xy))) / (2.0 * e); wn = normalize(wn - float3(g, 0.0) * near * min(1.0, 1.6 / (length(g) + 0.001))); }}
Nrm = wn; AO = lerp(1.0, W.r, 0.7 * inmap) * (1.0 - 0.42 * t.x * smoothstep(0.03, 0.3, loose)); return c * lerp(1.0, AO, 0.25);''', 3,
        dict(base, N=m.node('VertexNormalWS'), Dist=m.scaled(m.node('PixelDepth')), Snow=m.tex('T_SnowNormal'), Tread=m.tex('T_TreadNormal'), UV0=m.uv(0), UV1=m.uv(1)), dict(Rough=1, Nrm=3, AO=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_AMBIENT_OCCLUSION, k, 'AO'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.35))
    h = m.code(head + 'return saturate(S.height(loose, t) / 0.6);', 1, base); m.set(MP.MP_DISPLACEMENT, h); return m.done([U.MATUSAGE_NANITE])
snow('M_Land', False); snow('M_Road', True)

# ---- frozen lake
m = Mat('M_Ice', tangent_space_normal=False)
k = m.code(NOISE + '''struct CR { float2 cell(float2 p, SCN S){ float2 n = floor(p), f = frac(p); float a = 8.0, b = 8.0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { float2 g = float2(i, j), o = float2(S.hash(n + g), S.hash(n + g + 31.7)); float d = length(g + o - f); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return float2(b - a, a); } }; CR R;
float2 p = P.xy; float road = World.SampleLevel(WorldSampler, p / 1500.0 + 0.5, 0).g; float lane = smoothstep(0.45, 0.72, road), n = S.fbm(p * float2(0.05, 0.09) + 3.0), mm = S.fbm(p * 0.7); float2 t = S.tracks(Tracks, TracksSampler, p, Car.xy);
float drift = smoothstep(0.50, 0.66, n + (mm - 0.5) * 0.35 - lane * 0.22), cover = smoothstep(0.004, 0.07, Depth); drift = lerp(drift, 0.93 + 0.07 * mm, cover) * (1.0 - 0.8 * t.x * cover);
float2 q = p + (float2(S.noise(p * 0.8), S.noise(p * 0.8 + 9.0)) - 0.5) * 1.5; float px = Dist * 0.0011, k1 = R.cell(q * 0.13, S).x / 0.13, k2 = R.cell(q * 0.42 + 4.0, S).x / 0.42, breaks = smoothstep(0.35, 0.6, S.noise(p * 0.31));
float crack = min(1.0, max(smoothstep(0.045 + px, 0.0, k1) + 0.22 * smoothstep(0.5, 0.0, k1), smoothstep(0.03 + px, 0.0, k2) * breaks * 0.7)) * smoothstep(120.0, 30.0, Dist);
float3 ice = lerp(float3(0.035, 0.085, 0.125), float3(0.10, 0.19, 0.25), S.fbm(p * 0.22)); ice = lerp(ice, float3(0.55, 0.68, 0.76), crack * 0.55) + smoothstep(0.72, 0.9, S.noise(p * 9.0)) * 0.05;
float2 b = (Snow.Sample(SnowSampler, p / 5.0).xy * 2.0 - 1.0) * lerp(0.012, 0.4, drift) + (Snow.Sample(SnowSampler, p.yx / 0.9).xy * 2.0 - 1.0) * 0.012; Nrm = normalize(float3(b, 1.0)); Rough = lerp(0.07 + crack * 0.3, 0.92, drift);
return lerp(ice, float3(0.80, 0.86, 0.94) * (0.86 + 0.2 * mm), drift);''', 3, dict(P=m.metres(), World=m.tex('T_World'), Tracks=m.tex(RT), Car=m.world('Car'), Depth=m.world('SnowDepth'), Dist=m.scaled(m.node('PixelDepth')), Snow=m.tex('T_SnowNormal')), dict(Rough=1, Nrm=3))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.done()

# ---- houses: one material paints every surface from its kind
m = Mat('M_House', two_sided=True)
k = m.code(NOISE + '''struct H { SCN S;
 float2 cell(float2 p){ float2 n = floor(p), f = frac(p); float a = 8.0, b = 8.0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { float2 g = float2(i, j), o = 0.15 + 0.7 * float2(S.hash(n + g), S.hash(n + g + 17.3)), r = abs(g + o - f); float d = max(r.x, r.y) * 0.6 + length(r) * 0.4; if (d < a) { b = a; a = d; } else if (d < b) b = d; } return float2(b - a, a); }
 float bump(int k, float2 p){
  if (k == 2) { float x = p.x / 0.15, f = abs(frac(x) - 0.5) * 2.0; return -0.012 * smoothstep(0.88, 0.99, f) + 0.0022 * S.noise(float2(p.x * 70.0, p.y * 3.0 + floor(x) * 7.0)); }
  if (k == 3) { float y = frac(p.y / 0.16); return 0.016 * (1.0 - y) - 0.012 * smoothstep(0.1, 0.0, y) + 0.0018 * S.noise(float2(p.x * 3.0, p.y * 70.0)); }
  if (k == 1) return 0.006 * S.noise(float2(p.x * 2.2, p.y * 34.0)) + 0.003 * S.noise(float2(p.x * 9.0, p.y * 70.0));
  if (k == 4) { float2 c = cell(p * float2(2.3, 3.4)); return 0.03 * smoothstep(0.02, 0.2, c.x) + 0.008 * S.noise(p * 19.0); }
  if (k == 5) { float r = floor(p.y / 0.085), x = p.x / 0.26 + 0.5 * fmod(abs(r), 2.0); float2 f = float2(frac(x), frac(p.y / 0.085)), e = min(f, 1.0 - f) * float2(0.26, 0.085); return 0.009 * smoothstep(0.003, 0.012, min(e.x, e.y)) + 0.002 * S.noise(p * 60.0); }
  if (k == 6) { float x = abs(frac(p.x / 0.42) - 0.5) * 0.42; return 0.026 * smoothstep(0.022, 0.012, x); }
  if (k == 8) { float r = floor(p.y / 0.24), x = p.x / 0.19 + S.hash(float2(r, 3.0)); return 0.018 * frac(-p.y / 0.24) - 0.01 * smoothstep(0.42, 0.5, abs(frac(x) - 0.5)); }
  if (k == 7) return 0.03 * S.noise(p * 3.1) + 0.007 * S.noise(p * 17.0);
  if (k == 9) return 0.004 * S.noise(p * 14.0) + 0.002 * S.noise(p * 55.0); return 0.0; } }; H h;
int k = int(UV2.y + 0.5); float2 p = UV0; float3 c = float3(UV1, UV2.x); float big = S.fbm(p * 0.8 + 3.0), far = smoothstep(90.0, 25.0, Dist), snow = 0.0; float3 vn = normalize(N); Rough = 0.9; Emit = 0;
if (k == 2 || k == 3) { float id = floor(k == 2 ? p.x / 0.15 : p.y / 0.16), g = k == 2 ? S.noise(float2(p.x * 60.0, p.y * 2.4 + id * 9.0)) : S.noise(float2(p.x * 2.4 + id * 9.0, p.y * 60.0)), f = k == 2 ? abs(frac(p.x / 0.15) - 0.5) * 2.0 : 1.0 - frac(p.y / 0.16); c *= (0.80 + 0.30 * S.hash(float2(id, 5.0))) * lerp(1.0, 0.72 + 0.5 * g, far); c *= 1.0 - 0.62 * smoothstep(0.9, 0.99, f) * far; c = lerp(c, dot(c, 0.33) * 1.05, 0.28 * smoothstep(0.45, 0.8, big)); Rough = 0.82; }
else if (k == 1) { float g = S.noise(float2(p.x * 2.2, p.y * 34.0)), knot = smoothstep(0.86, 0.93, S.noise(p * float2(2.7, 9.0) + 4.0)); c *= 0.68 + 0.6 * g; c = lerp(c, c * 0.35, knot) * (0.85 + 0.3 * big); Rough = 0.85; }
else if (k == 13) { float r = length(p - 0.5) * 2.0; c = lerp(float3(0.42, 0.28, 0.16), float3(0.24, 0.15, 0.08), 0.5 + 0.5 * sin(r * 34.0 + 3.0 * S.noise(p * 6.0))) * (1.0 - 0.6 * smoothstep(0.86, 0.97, r)); }
else if (k == 4) { float2 q = p * float2(2.3, 3.4), v = h.cell(q); c *= 0.66 + 0.55 * S.noise(floor(q + 0.5) * 0.37 + 8.0) + 0.22 * (S.noise(p * 21.0) - 0.5); c = lerp(float3(0.40, 0.38, 0.35) * 0.8, c, smoothstep(0.02, 0.10, v.x)); Rough = 0.93; }
else if (k == 5) { float r = floor(p.y / 0.085), x = p.x / 0.26 + 0.5 * fmod(abs(r), 2.0); float2 f = float2(frac(x), frac(p.y / 0.085)), e = min(f, 1.0 - f) * float2(0.26, 0.085); c *= 0.62 + 0.62 * S.hash(float2(floor(x), r)); c = lerp(float3(0.42, 0.39, 0.36), c, lerp(0.86, smoothstep(0.003, 0.010, min(e.x, e.y)), far)); }
else if (k == 6) { c *= 0.86 + 0.24 * big; c = lerp(c, float3(0.24, 0.12, 0.06), 0.55 * smoothstep(0.62, 0.85, S.fbm(p * float2(3.0, 0.9) + 7.0))); Rough = 0.42; }
else if (k == 8) { float r = floor(p.y / 0.24), x = p.x / 0.19 + S.hash(float2(r, 3.0)); c *= 0.6 + 0.65 * S.hash(float2(floor(x), r)); c *= 1.0 - 0.5 * smoothstep(0.42, 0.5, abs(frac(x) - 0.5)) * far; }
else if (k == 7) { c = lerp(float3(0.58, 0.66, 0.78), float3(0.80, 0.83, 0.88), smoothstep(0.2, 0.75, 0.6 * big + 0.4 * S.noise(p * 5.0))) * lerp(0.72, 1.0, smoothstep(0.3, 0.85, vn.z)); Rough = 0.95; }
else if (k == 9) c *= 0.82 + 0.3 * big;
else if (k == 11) { c = float3(0.62, 0.78, 0.88); Rough = 0.08; }
else if (k == 12) Emit = c * 5.0;
else if (k == 10) { float on = smoothstep(0.24, 0.3, c.r), seed = frac(c.r * 91.7); float3 v = normalize(Cam), tx = normalize(cross(vn, float3(0, 0, 1)) + 1e-5); float2 q = p - float2(dot(v, tx), v.z) / max(dot(v, vn), 0.25) * 0.22;
 float3 room = lerp(float3(1.0, 0.56, 0.22), float3(1.0, 0.74, 0.42), seed); float2 lq = (q - float2(0.3 + 0.4 * seed, 0.72)) * float2(2.2, 2.0); float lamp = exp(-dot(lq, lq) * 2.0), wall = 0.42 + 0.75 * lamp; wall *= 1.0 - 0.55 * smoothstep(0.02, 0.0, abs(q.y - 0.3 + 0.1 * seed)) - 0.4 * step(q.y, 0.3 - 0.1 * seed) * step(abs(q.x - 0.5), 0.3);
 float hang = abs(p.x - 0.5) * 2.0, cur = smoothstep(0.52 + 0.1 * p.y, 0.6 + 0.1 * p.y, hang) * step(0.35, seed + 0.2); float3 cloth = lerp(float3(1.0, 0.82, 0.6), float3(0.9, 0.42, 0.3), step(0.7, seed)) * (0.62 + 0.3 * sin(p.x * 95.0)) * (0.5 + 0.7 * lamp);
 float frost = smoothstep(0.55, 1.15, max(abs(p.x - 0.5), abs(p.y - 0.42)) * 1.7 + 0.5 * S.fbm(p * 7.0 + seed * 9.0) - 0.1); Emit = lerp(room * wall, cloth * 0.8, cur * 0.85) * on * (1.0 - 0.55 * frost); c = lerp(float3(0.012, 0.016, 0.022), float3(0.62, 0.72, 0.82), frost * 0.5); Rough = lerp(0.06, 0.6, frost); }
if (k != 10 && k != 12 && k != 7) { c *= 0.72 + 0.28 * smoothstep(0.0, 0.9, L.z); float n = S.fbm(L.xy * 2.1 + L.z), foot = smoothstep(0.02, -0.3, L.z - n * 0.34) * 0.8, ledge = smoothstep(0.55, 0.85, vn.z) * smoothstep(0.25, 0.6, n + 0.35 + Depth * 2.0); snow = k == 11 ? 0.0 : max(foot, ledge); c = lerp(c, float3(0.72, 0.77, 0.85), snow); Rough = lerp(Rough, 0.95, snow); }
Emit *= Glow; float e = 0.004, b0 = h.bump(k, p), w = (1.0 - snow) * smoothstep(70.0, 25.0, Dist); Nrm = Dist < 70.0 && k != 0 && k < 10 ? normalize(float3(-(h.bump(k, p + float2(e, 0)) - b0) / e * w * 0.7, -(h.bump(k, p + float2(0, e)) - b0) / e * w * 0.7, 1.0)) : float3(0, 0, 1); return c;''', 3,
    dict(UV0=m.uv(0), UV1=m.uv(1), UV2=m.uv(2), N=m.node('VertexNormalWS'), Cam=m.node('CameraVectorWS'), L=m.scaled(m.node('LocalPosition')), Dist=m.scaled(m.node('PixelDepth')), Depth=m.world('SnowDepth'), Glow=m.scalar('Glow', 1.0)), dict(Rough=1, Nrm=3, Emit=3))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_EMISSIVE_COLOR, k, 'Emit'); m.done()

# ---- pines and rocks
m = Mat('M_Pine', blend_mode=BM.BLEND_MASKED, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=0.42)
t = m.node('TextureSample', texture=EAL.load_asset(f'{ROOT}/Textures/T_world_pine_0')); r = m.node('PerInstanceRandom')
k = m.code('float crown = saturate(length(L.xy) / (0.215 * pow(max(1.0 - L.z, 0.0), 0.8) + 0.03)); float occ = lerp(0.35, 1.0, crown) * lerp(0.62, 1.0, smoothstep(0.05, 0.5, L.z)); float3 c = T * (0.75 + 0.35 * R) * occ; c = lerp(c, float3(0.78, 0.83, 0.9), saturate(N.z) * smoothstep(0.02, 0.2, Depth) * 0.45); Sub = c * 0.25; return c;', 3, dict(T=(t, 'RGB'), L=m.scaled(m.node('LocalPosition')), N=m.node('VertexNormalWS'), R=r, Depth=m.world('SnowDepth')), dict(Sub=3))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_SUBSURFACE_COLOR, k, 'Sub'); m.set(MP.MP_OPACITY_MASK, t, 'A'); m.set(MP.MP_ROUGHNESS, m.scalar('Rough', 0.9)); m.done([U.MATUSAGE_INSTANCED_STATIC_MESHES, U.MATUSAGE_NANITE])
m = Mat('M_Rock')
k = m.code(NOISE + 'float r = S.noise(P.xy * 3.0 + P.z) * 0.6 + S.noise(P.xz * 11.0) * 0.4; float cap = smoothstep(0.42, 0.62, normalize(N).z + (r - 0.5) * 0.5); Rough = 0.92; return lerp(float3(0.09, 0.084, 0.102) * (0.5 + r), float3(0.86, 0.90, 0.96), cap);', 3, dict(P=m.metres(), N=m.node('VertexNormalWS')), dict(Rough=1))
m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.done([U.MATUSAGE_INSTANCED_STATIC_MESHES, U.MATUSAGE_NANITE])

# ---- brushes that draw into the track map. Red: pressed, green: thrown up beside the tyre
def brush(name, text, colour):
    m = Mat(name, blend_mode=BM.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT); m.set(MP.MP_EMISSIVE_COLOR, m.vector('Colour', colour)); a = m.scalar('Amount', 1.0); m.set(MP.MP_OPACITY, m.code(text, 1, dict(UV=m.uv(0), A=a))); m.done()
brush('M_BrushPress', 'float x = abs(UV.x - 0.5) * 2.0; return A * smoothstep(1.0, 0.78, x);', (1, 0, 0, 1))
brush('M_BrushBerm', 'float x = abs(UV.x - 0.5) * 2.0; return A * smoothstep(1.0, 0.72, x);', (0, 1, 0, 1))
brush('M_BrushClear', 'return A;', (0, 0, 0, 1))

# ---- instances
made = 0
for part in ('car', 'world'):
    for n, d in layout(part)['materials'].items():
        if n in ('car_body', 'world_land', 'world_road', 'world_house', 'world_pine', 'world_rock'): continue
        solid, tex, coat = not d['transparent'], d['map'], d['coat'] > 0.5
        base = masters[('tex' if tex else 'std') if solid and not coat else 'coattex' if solid and tex else 'coat' if solid else 'glasstex' if tex else 'glass']
        path = f'{ROOT}/Materials/Parts/MI_{n}'; mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(f'MI_{n}', f'{ROOT}/Materials/Parts', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        ML.set_material_instance_parent(mi, base); c, e = d['color'], d['emissive']
        if d['type'] == 'MeshBasicMaterial': e, c = c, [0, 0, 0]
        ML.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(*c, 1)); ML.set_material_instance_vector_parameter_value(mi, 'Emissive', unreal.LinearColor(*e, 1))
        ML.set_material_instance_scalar_parameter_value(mi, 'Rough', d['rough']); ML.set_material_instance_scalar_parameter_value(mi, 'Metal', d['metal'])
        if not solid: ML.set_material_instance_scalar_parameter_value(mi, 'Opacity', {'car_glass': 0.45, 'car_doorGlass': 0.45}.get(n, d['opacity']))
        if tex: ML.set_material_instance_texture_parameter_value(mi, 'Map', EAL.load_asset(f'{ROOT}/Textures/{tex}'))
        ML.update_material_instance(mi); EAL.save_loaded_asset(mi, False); made += 1
print('instances', made)
