"""The snow: fallen snow is real displacement and the tyres press it down. Used by materials.py for the valley and by testground.py."""
from mat import *
U = unreal.MaterialUsage
RT, MEMORY = f'{ROOT}/Materials/RT_Tracks', f'{ROOT}/Materials/RT_Memory'
def snow(name, road, test=False):
    """road: the rally road's ribbon. test: the field of the test ground, where uv1.x says how deep the snow lies (metres) and there is no map of the valley."""
    m = Mat(name, tangent_space_normal=False); m.m.set_editor_property('enable_tessellation', True)
    d = unreal.DisplacementScaling(); d.set_editor_property('magnitude', 60.0); d.set_editor_property('center', 0.0); m.m.set_editor_property('displacement_scaling', d)
    base = dict(P=m.metres(), Tracks=m.tex(RT), Memory=m.tex(MEMORY), Car=m.world('Car'), Depth=m.world('SnowDepth'), **(dict(UV1=m.uv(1)) if test else dict(World=m.tex('T_World'), Trails=m.tex('T_WorldTrails'))))
    head = NOISE + ('''float2 p = P.xy, mu = p / 1500.0 + 0.5; float inmap = 1.0 - smoothstep(730.0, 745.0, max(abs(p.x), abs(p.y))); float3 W = World.SampleLevel(WorldSampler, mu, 0).rgb; float trail = Trails.SampleLevel(TrailsSampler, mu, 0).r * inmap;
float3 t = S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p, Car.xy); float loose = S.loose(p, W.g, trail, P.z, Depth);
''' if not test else '''float2 p = P.xy; float inmap = 0.0, trail = 0.0; float3 W = float3(1, 0, 0);
float3 t = S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p, Car.xy); float loose = (UV1.x + Depth * smoothstep(0.0, 0.03, UV1.x)) * (0.90 + 0.18 * S.noise(p * 0.21) + 0.08 * (S.noise(p * 1.7) - 0.5));
''')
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
float press = t.x * smoothstep(0.02, 0.12, loose); c = lerp(c, float3(0.55, 0.63, 0.75) * (0.88 + 0.24 * n2), press * 0.62); c *= 1.0 + 0.05 * t.y * (1.0 - t.x); c = lerp(c, c * float3(0.74, 0.80, 0.88), t.x * (1.0 - smoothstep(0.02, 0.12, loose)) * (0.55 + 0.4 * n2)); pack = max(pack, press * 0.75); // on trodden snow only a print remains
float strata = S.fbm(float2(P.z * 0.055 + 0.6 * S.noise(p * 0.02), (P.x - P.y) * 0.012)), chunk = S.fbm(float2(P.x + P.y, P.z * 1.7) * 0.06 + 3.0); float steep = 1.0 - wn.z, streak = S.fbm(float2(P.x + P.y, P.z * 0.35) * 0.045) - 0.45 + (n2 - 0.5) * 0.35 * smoothstep(260.0, 60.0, Dist), rock = smoothstep(0.20, 0.31, steep + streak * 0.42) * smoothstep(10.0, 34.0, P.z);
{'rock *= smoothstep(230.0, 300.0, max(abs(p.x), abs(p.y))); // the ramps are not mountains' if test else ''}
float high = smoothstep(45.0, 130.0, P.z); rock *= lerp(1.0, smoothstep(0.30, 0.56, strata * 0.62 + chunk * 0.38 + steep * 0.42 - 0.10), high); c = lerp(c, lerp(float3(0.13, 0.125, 0.14) * (0.6 + n2), float3(0.085, 0.095, 0.115) * (0.45 + 1.5 * chunk), high), rock * 0.94); d = lerp(d, (float2(S.fbm(p * 0.05 + P.z * 0.05), S.fbm(p.yx * 0.055 - P.z * 0.045)) - 0.47) * 2.2 * high, rock);
float ice = rut * pack * smoothstep(0.3, 0.62, S.noise(p * 0.35) * 0.6 + n2 * 0.5); Rough = lerp(lerp(0.93, 0.6, pack * 0.55), 0.13 + 0.12 * n2, ice);
float glaze = smoothstep(0.55, 0.95, t.z); c = lerp(c, float3(0.20, 0.33, 0.43) * (0.70 + 0.55 * n2), glaze * 0.80); d *= 1.0 - 0.88 * glaze; ice = max(ice, glaze * smoothstep(0.02, 0.30, S.noise(p * 1.3) * 0.5 + n2 * 0.6)); Rough = lerp(Rough, 0.11 + 0.12 * n2, ice); // driven over again and again: ice
wn = normalize(wn + float3(d, 0.0) * 0.62);
if (near > 0.0) {{ float e = 0.047; float2 g = float2(S.height(loose, S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p + float2(e, 0), Car.xy).xy) - S.height(loose, S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p - float2(e, 0), Car.xy).xy), S.height(loose, S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p + float2(0, e), Car.xy).xy) - S.height(loose, S.tracks(Tracks, TracksSampler, Memory, MemorySampler, p - float2(0, e), Car.xy).xy)) / (2.0 * e); wn = normalize(wn - float3(g, 0.0) * near * (1.0 - 0.45 * glaze) * min(1.0, 1.6 / (length(g) + 0.001))); }}
// single crystals: a few of them lie exactly so that they throw the sun into the eye, others when the eye moves on. They turn to the middle between sun and eye, so the real light does the rest and there are none in the shade
float calm = smoothstep(34.0, 9.0, Dist) * (1.0 - 0.8 * t.x) * (1.0 - rock) * (1.0 - Storm);
if (calm > 0.01) {{ float3 H = normalize(normalize(Sun) + normalize(Cam)); for (int i = 0; i < 2; i++) {{ float2 g = p * (i == 0 ? 52.0 : 19.0) + i * 31.0, id = floor(g); float r = length(frac(g) - 0.5 - 0.3 * (float2(S.hash(id + 5.0), S.hash(id + 8.0)) - 0.5)), turn = floor(dot(Cam.xy, float2(41.0, 57.0)) + 9.0 * S.hash(id + 2.0)), on = step(0.982, S.hash(id + turn * 3.0)) * smoothstep(0.34, 0.12, r) * calm * (i == 0 ? smoothstep(13.0, 6.0, Dist) : smoothstep(5.0, 11.0, Dist)); wn = normalize(lerp(wn, H, on)); Rough = lerp(Rough, 0.13, on); }} }}
float blow = Dist < 160.0 ? S.blown(p, Time, Storm) * smoothstep(160.0, 60.0, Dist) * smoothstep(0.72, 0.9, normalize(N).z) : 0.0; c = lerp(c, float3(0.95, 0.97, 1.0), 0.55 * blow); Rough = lerp(Rough, 0.95, 0.8 * blow); wn = normalize(lerp(wn, normalize(N), 0.55 * blow));
Nrm = wn; AO = lerp(1.0, W.r, 0.7 * inmap) * (1.0 - 0.42 * t.x * smoothstep(0.03, 0.3, loose)); return c * lerp(1.0, AO, 0.25);''', 3,
        dict(base, Sun=m.node('SkyAtmosphereLightDirection', light_index=0), Cam=m.node('CameraVectorWS'), Time=m.node('Time'), Storm=m.world('Storm'), N=m.node('VertexNormalWS'), Dist=m.scaled(m.node('PixelDepth')), Snow=m.tex('T_SnowNormal'), Tread=m.tex('T_TreadNormal'), UV0=m.uv(0), UV1=m.uv(1)), dict(Rough=1, Nrm=3, AO=1))
    m.set(MP.MP_BASE_COLOR, k, 'return'); m.set(MP.MP_ROUGHNESS, k, 'Rough'); m.set(MP.MP_NORMAL, k, 'Nrm'); m.set(MP.MP_AMBIENT_OCCLUSION, k, 'AO'); m.set(MP.MP_SPECULAR, m.scalar('Spec', 0.35))
    h = m.code(head + 'return saturate(S.height(loose, t.xy) / 0.6);', 1, base); m.set(MP.MP_DISPLACEMENT, h); return m.done([U.MATUSAGE_NANITE])
