"""Menu, graphics settings, speed display and minimap. Run after atlas.py; level.py must have made the game mode."""
from wbp import *
tools = unreal.AssetToolsHelpers.get_asset_tools()
# made anew every time. The order matters: whatever uses an asset goes before it
if EAL.does_asset_exist(f'{ROOT}/Blueprints/BP_NivaController'):
    g = EAL.load_asset(f'{ROOT}/Blueprints/BP_SnowCarGameMode'); unreal.get_default_object(unreal.load_object(None, g.get_path_name() + '_C')).set_editor_property('player_controller_class', unreal.load_object(None, '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C')); EAL.save_loaded_asset(g, False)
    EAL.delete_asset(f'{ROOT}/Blueprints/BP_NivaController')
for n in ('WBP_T', 'WBP_Menu', 'WBP_Hud'):
    if EAL.does_asset_exist(f'{UI}/{n}'): EAL.delete_asset(f'{UI}/{n}')
unreal.SystemLibrary.collect_garbage()
# ---- the minimap
tasks = []
for n in ('T_Map', 'T_MapTest'):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=f'{IMPORT}/tex/{n}.png', destination_path=f'{ROOT}/Textures', destination_name=n, automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
    tasks.append(t)
tools.import_asset_tasks(tasks)
for n in ('T_Map', 'T_MapTest'): o = EAL.load_asset(f'{ROOT}/Textures/{n}'); o.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7); o.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI); o.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE); EAL.save_loaded_asset(o, False)
for n, picture in (('M_MiniMap', 'T_Map'), ('M_MiniMapTest', 'T_MapTest')): ui_mat(n, '''float2 q = UV0 * 2.0 - 1.0; float r = length(q), px = fwidth(r); float2 f = float2(cos(Car.w), sin(Car.w)), s = float2(-f.y, f.x); float2 w = Car.xy + s * q.x * 135.0 - f * q.y * 135.0;
float3 c = Map.SampleLevel(MapSampler, w / 1500.0 + 0.5, 0.6).rgb * 0.92; c *= 1.0 - 0.35 * smoothstep(0.7, 0.97, r); c = lerp(c, 1.0, smoothstep(0.93, 0.945, r)); float a = R.arrow(float2(q.x, -q.y) / 0.11); c = lerp(c, float3(0.03, 0.05, 0.09), smoothstep(-0.28, -0.2, a)); c = lerp(c, float3(1.0, 0.25, 0.06), smoothstep(-0.03, 0.05, a));
if (Goal.w > 0.5) { float2 g = Goal.xy - Car.xy; float2 o = float2(dot(g, s), -dot(g, f)) / 135.0; o *= min(1.0, 0.84 / max(length(o), 0.001)); float k = length(q - o); c = lerp(c, float3(0.01, 0.03, 0.05), 1.0 - smoothstep(0.085, 0.085 + px, k)); c = lerp(c, float3(0.06, 0.82, 0.90), 1.0 - smoothstep(0.06, 0.06 + px, k)); }
Alpha = 0.96 * (1.0 - smoothstep(0.985 - px, 0.985, r)); return c;''', Map=picture)

# ---- saved choices that Unreal does not keep by itself
def blueprint(name, parent, folder='Blueprints'):
    p = f'{ROOT}/{folder}/{name}'
    if EAL.does_asset_exist(p): return EAL.load_asset(p)
    f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent); return tools.create_asset(name, f'{ROOT}/{folder}', unreal.Blueprint, f)
blueprint('BP_Save', unreal.SaveGame); b = Bp('BP_Save'); b.var('Float', 'Volume'); b.var('Boolean', 'ShowFps', 'Manual', 'SideLamps'); b.var('Boolean', 'KeysJK'); b.var('Integer', 'Power', 'Glove', 'Grip', 'Head', 'HeadUp', 'HeadSide', 'HeadLean', 'HeadHit'); b.finish(Power=0, KeysJK=True, Volume=1.0, Glove=0, Grip=0, Head=2, HeadUp=100, HeadSide=100, HeadLean=100, HeadHit=100, ShowFps=False, Manual=False, SideLamps=False)
SAVE = f'{ROOT}/Blueprints/BP_Save.BP_Save_C'; NIVA = f'{ROOT}/Blueprints/BP_Niva.BP_Niva_C'; HUD = f'{UI}/WBP_Hud.WBP_Hud_C'; MENU = f'{UI}/WBP_Menu.WBP_Menu_C'

WX = f'{ROOT}/Blueprints/BP_Weather.BP_Weather_C'; ATLAS_M = f'{ROOT}/Blueprints/BP_Atlas'
SAVE_M, NIVA_M, HUD_M, MENU_M, WX_M = (x.split('.')[0] for x in (SAVE, NIVA, HUD, MENU, WX)) # members are named by the asset, classes by the asset and _C
DRIVER_M = f'{ROOT}/Blueprints/BP_Driver'; TEST_M = f'{ROOT}/Blueprints/BP_TestGround'
# ---- speed, gear, minimap
h = Wbp('WBP_Hud'); top = h.add('CanvasPanel', 'Root'); root = h.place(h.add('CanvasPanel', 'Drive', top, True), (0, 0, 1, 1), (0, 0, 0, 0)) # Drive fades out while the camera is over the map
h.place(h.add('Image', 'MiniMap', root, True, brush=brush_of('M_MiniMap', (236, 236)), visibility=SHOWN), (0, 1), (34, -34), (236, 236))
h.place(h.text('Speed', root, '0', 74, var=True, justification=unreal.TextJustify.RIGHT, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-122, -34), auto=True)
h.place(h.text('Unit', root, 'km/s', 17, DIM), (1, 1), (-52, -50), auto=True); h.place(h.text('Gear', root, 'N', 40, ORANGE, var=True, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-54, -78), auto=True)
h.place(h.text('Mode', root, 'A', 19, (1, 1, 1, 0.92), var=True, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-34, -88), auto=True)
h.place(h.text('Goal', root, '', 20, (0.35, 0.93, 1.0, 1), var=True, justification=unreal.TextJustify.CENTER, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.7))), (0, 1), (152, -278), pivot=(0.5, 1), auto=True)
h.place(h.text('Fps', top, '', 17, (0.55, 1.0, 0.6, 1), var=True), (0, 0), (20, 14), auto=True)
h.place(h.text('Hint', root, 'Esc / P  menyu     M  xəritə     C  kamera     G  avtomat / mexanika     B  kəmər     E  boran     T  gecə     H  göstəriciləri gizlət', 15, (0.85, 0.90, 0.96, 0.9), 'Regular', True, shadow_offset=unreal.Vector2D(0, 1), shadow_color_and_opacity=col((0, 0, 0, 0.7))), (0.5, 1), (0, -30), auto=True)
dot = h.add('Border', 'Dot', root, True); ring = unreal.SlateBrush(); ring.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); ring.set_editor_property('tint_color', slate((1, 1, 1, 0.95))); edge = unreal.SlateBrushOutlineSettings(); edge.set_editor_property('corner_radii', unreal.Vector4(5, 5, 5, 5)); edge.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); edge.set_editor_property('color', slate((0, 0, 0, 0.55))); edge.set_editor_property('width', 1.5); ring.set_editor_property('outline_settings', edge); dot.set_editor_property('background', ring); dot.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED); h.place(dot, (0.5, 0.5), (0, 0), size=(10, 10), pivot=(0.5, 0.5))
h.place(h.text('DotName', root, '', 19, (1, 1, 1, 0.96), var=True, shadow_offset=unreal.Vector2D(0, 1), shadow_color_and_opacity=col((0, 0, 0, 0.85))), (0.5, 0.5), (16, 0), pivot=(0, 0.5), auto=True)
# the test ground's readings, at the top left: on the right they would hide the mirror in the cabin
card = h.add('Border', 'Test', root, True); x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); x.set_editor_property('tint_color', slate((0.006, 0.012, 0.022, 0.78))); o = unreal.SlateBrushOutlineSettings(); o.set_editor_property('corner_radii', unreal.Vector4(6, 6, 6, 6)); o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); x.set_editor_property('outline_settings', o); card.set_editor_property('background', x); card.set_editor_property('padding', unreal.Margin(22, 14, 22, 16)); card.set_editor_property('visibility', COLLAPSED)
h.place(card, (0, 0), (34, 48), (360, 240), auto=True); wide = h.add('SizeBox', 'TestWide', card); wide.set_width_override(400); rows = h.add('VerticalBox', 'TestRows', wide)
for key, label in (('Kmh', 'Sürət'), ('Slope', 'Yoxuş'), ('Slip', 'Təkər boşa fırlanır'), ('Stop', 'Dayanma yolu'), ('Sprint', '0-dan 60-a')):
    line = h.add('HorizontalBox', f'Line{key}', rows); line.slot.set_editor_property('padding', unreal.Margin(0, 3, 0, 3)); a = h.text(f'Label{key}', line, label, 17, (0.78, 0.84, 0.91, 1), 'Regular'); a.slot.set_editor_property('size', unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL)); a.slot.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    h.text(f'Test{key}', line, '', 20, var=True, justification=unreal.TextJustify.RIGHT)
t = h.text('TestHint', rows, 'R  başa qayıt', 15, DIM, 'Regular'); t.slot.set_editor_property('padding', unreal.Margin(0, 9, 0, 0))
h.place(h.text('Stuck', root, 'Maşın ilişib: W və S ilə irəli-geri yellə', 22, (1, 1, 1, 0.96), var=True, visibility=COLLAPSED, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.8))), (0.5, 0.78), (0, 0), pivot=(0.5, 0.5), auto=True)
for g in ('Refresh', 'ShowGoal', 'ShowDot', 'ShowTest', 'ShowStuck'): bpcall(h, 'AddFunctionGraph', graphName=g)
bpcall(h, 'AddVariable', variableName='FpsNow', typeName='Float')
vis = lambda c: f'(select `bool` {c} :`false` "Collapsed" :`true` "HitTestInvisible" :!type `ESlateVisibility Enum`)'; num = lambda v: f'(`KismetTextLibrary.Conv_IntToText` (`KismetMathLibrary.Round` {v}))'
whole = lambda v: f'(`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` {v}))'; tens = lambda v: f'(`KismetMathLibrary.Round` (* 10.0 {v}))'
def glue(*a): return a[0] if len(a) == 1 else f'(`KismetStringLibrary.Concat_StrStr` {a[0]} {glue(*a[1:])})'
tenth = lambda v: glue(f'(`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Divide_IntInt` {tens(v)} 10))', '","', f'(`KismetStringLibrary.Conv_IntToString` (mod {tens(v)} 10))'); join = lambda *a: f'(`KismetTextLibrary.Conv_StringToText` {glue(*a)})'
h.write(f'''
(fn `Refresh`
  (params (Kmh :type Float) (GearNumber :type Integer) (ShowFps :type Boolean) (Dt :type Float) (Auto :type Boolean))
  (`TextBlock.SetText` (`self.Speed`) {num('(`KismetMathLibrary.Abs` Kmh)')})
  (`TextBlock.SetText` (`self.Gear`) (`KismetTextLibrary.Conv_StringToText` (select `int` (+ 1 (`KismetMathLibrary.Clamp` GearNumber -1 5)) :`0` "R" :`1` "N" :`2` "1" :`3` "2" :`4` "3" :`5` "4" :`6` "5")))
  (`TextBlock.SetText` (`self.Mode`) (select `bool` Auto :`true` "A" :`false` "M"))
  (if (> (`GameplayStatics.GetTimeSeconds`) 25.0) (`Widget.SetVisibility` (`self.Hint`) "Collapsed"))
  (set `self.FpsNow` (`KismetMathLibrary.FInterpTo` (`self.FpsNow`) (/ 1.0 (`KismetMathLibrary.FMax` 0.001 Dt)) Dt 3.0))
  (`TextBlock.SetText` (`self.Fps`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` (`self.FpsNow`))) " FPS")))
  (`Widget.SetVisibility` (`self.Fps`) {vis('ShowFps')}))
(fn `ShowStuck`
  (params (On :type Boolean))
  (`Widget.SetVisibility` (`self.Stuck`) {vis('On')}))
(fn `ShowTest`
  (params (Kmh :type Float) (Slope :type Float) (Slip :type Float) (From :type Float) (To :type Float) (Way :type Float) (Sprint :type Float) (Clock :type Float) (Running :type Boolean))
  (`Widget.SetVisibility` (`self.Test`) "HitTestInvisible")
  (`TextBlock.SetText` (`self.TestKmh`) {join(whole('Kmh'), '" km/s"')})
  (`TextBlock.SetText` (`self.TestSlope`) {join(whole('Slope'), '"°"')})
  (`TextBlock.SetText` (`self.TestSlip`) {join(whole('Slip'), '" %"')})
  (`TextBlock.SetText` (`self.TestStop`) (select `bool` (> From 1.0) :`false` {join('"—"')} :`true` {join(whole('From'), '" → "', whole('To'), '":  "', tenth('Way'), '" m"')}))
  (`TextBlock.SetText` (`self.TestSprint`) (select `bool` (and Running (> Clock 0.05)) :`true` {join(tenth('Clock'), '" …"')} :`false` (select `bool` (> Sprint 0.0) :`false` {join('"—"')} :`true` {join(tenth('Sprint'), '" san"')}))))
(fn `ShowDot`
  (params (On :type Boolean) (Words :type String))
  ; the aim is invisible until it rests on something that can be used
  (`Widget.SetVisibility` (links (`self.Dot`) (`self.DotName`)) {vis('On')}) (if On (`TextBlock.SetText` (`self.DotName`) (`KismetTextLibrary.Conv_StringToText` Words))))
(fn `ShowGoal`
  (params (Has :type Boolean) (Metres :type Float) (Seen :type Float))
  (`Widget.SetRenderOpacity` (`self.Drive`) Seen)
  (`Widget.SetVisibility` (`self.Goal`) {vis('Has')})
  (if Has (`TextBlock.SetText` (`self.Goal`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` Metres)) " m")))))
'''); h.done()

# ---- menu. Every settings row: name, label, how to read it as text, what a step does
Q = ['Aşağı', 'Orta', 'Yüksək', 'Ultra']; S = '(`GameUserSettings.GetGameUserSettings`)'; pick = lambda v, names: f'(select `int` {v} ' + ' '.join(f':`{i}` "{n}"' for i, n in enumerate(names)) + ')'
clampi = lambda v, lo, hi: f'(`KismetMathLibrary.Clamp` {v} {lo} {hi})'
def quality(name, label, prop): return (name, label, pick(clampi(f'(`GameUserSettings.Get{prop}` {S})', 0, 3), Q), f'(`GameUserSettings.Set{prop}` {S} {clampi(f"(+ Dir (`GameUserSettings.Get{prop}` {S}))", 0, 3)})')
def percent(name, label): return (name, label, f'(`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`self.{name}`)) " %")', f'(set `self.{name}` {clampi(f"(+ (`self.{name}`) (* 10 Dir))", 0, 200)})')
scale = f'(`GameUserSettings.GetResolutionScaleNormalized` {S})'; LIMITS = [30, 60, 75, 90, 120, 144, 165, 240, 0]; limit = f'(`KismetMathLibrary.Round` (`GameUserSettings.GetFrameRateLimit` {S}))'
ROWS = [('Preset', 'Ümumi keyfiyyət', f'(select `int` (+ 1 {clampi(f"(`GameUserSettings.GetOverallScalabilityLevel` {S})", -1, 3)}) :`0` "Özəl" ' + ' '.join(f':`{i + 1}` "{n}"' for i, n in enumerate(Q)) + ')', f'(`GameUserSettings.SetOverallScalabilityLevel` {S} {clampi(f"(+ Dir {clampi(f"(`GameUserSettings.GetOverallScalabilityLevel` {S})", 0, 3)})", 0, 3)})'),
  ('Scale', 'Render dəqiqliyi', f'(`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`self.ScaleNow`)) " %")', f'(`GameUserSettings.SetResolutionScaleValueEx` {S} (`KismetMathLibrary.Conv_IntToDouble` {clampi("(+ (`self.ScaleNow`) (* 10 Dir))", 40, 100)}))'),
  quality('Shadow', 'Kölgələr', 'ShadowQuality'), quality('Light', 'İşıqlandırma', 'GlobalIlluminationQuality'), quality('Reflect', 'Güzgü əksləri', 'ReflectionQuality'), quality('Effect', 'Effektlər və duman', 'VisualEffectQuality'), quality('Post', 'Son emal', 'PostProcessingQuality'), quality('Smooth', 'Kənarların hamarlığı', 'AntiAliasingQuality'), quality('Texture', 'Teksturalar', 'TextureQuality'), quality('Trees', 'Bitkilər', 'FoliageQuality'),
  ('Window', 'Ekran rejimi', f'(select `EWindowMode` (`GameUserSettings.GetFullscreenMode` {S}) :`Fullscreen` "Tam ekran" :`WindowedFullscreen` "Çərçivəsiz" :`Windowed` "Pəncərə")', '(`self.StepWindow` Dir)'),
  ('Size', 'Ekran ölçüsü', f'(`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`self.SizeX`)) (`KismetStringLibrary.Concat_StrStr` " × " (`KismetStringLibrary.Conv_IntToString` (`self.SizeY`))))', '(`self.StepSize` Dir)'),
  ('Limit', 'FPS həddi', f'(select `bool` (== {limit} 0) :`true` "Limitsiz" :`false` (`KismetStringLibrary.Conv_IntToString` {limit}))', f'(`self.StepLimit` Dir)'),
  ('Sync', 'V-Sync', f'(select `bool` (`GameUserSettings.IsVSyncEnabled` {S}) :`true` "Açıq" :`false` "Bağlı")', f'(`GameUserSettings.SetVSyncEnabled` {S} (not (`GameUserSettings.IsVSyncEnabled` {S})))'),
  ('Gearbox', 'Sürət qutusu', '(select `bool` (`self.Manual`) :`true` "Mexanika" :`false` "Avtomat")', '(set `self.Manual` (not (`self.Manual`))) (set `self.Fresh` true)'),
  ('Power', 'Mühərrik', '(select `int` (`self.Power`) :`0` "Real" :`1` "Güclü")', '(set `self.Power` (mod (+ 2 Dir (`self.Power`)) 2))'),
  ('SideLamps', 'Gabarit işıqları', '(select `bool` (`self.SideLamps`) :`true` "Açıq" :`false` "Bağlı")', '(set `self.SideLamps` (not (`self.SideLamps`)))'),
  ('Grip', 'Sükanı tutmaq', '(select `int` (`self.Grip`) :`0` "9 və 3" :`1` "10 və 2" :`2` "Bir əllə")', '(set `self.Grip` (mod (+ 3 Dir (`self.Grip`)) 3))'),
  ('Glove', 'Sürücünün əlcəyi', '(select `int` (`self.Glove`) :`0` "Qəhvəyi" :`1` "Qara" :`2` "Boz")', '(set `self.Glove` (mod (+ 3 Dir (`self.Glove`)) 3))'),
  ('KeysJK', 'J / K pəncərə düymələri', '(select `bool` (`self.KeysJK`) :`true` "Açıq" :`false` "Bağlı")', '(set `self.KeysJK` (not (`self.KeysJK`)))'),
  ('Head', 'Baş hərəkəti', '(select `int` (`self.Head`) :`0` "Sönülü" :`1` "Yüngül" :`2` "Real" :`3` "Güclü")', '(set `self.Head` (mod (+ 4 Dir (`self.Head`)) 4))'),
  percent('HeadUp', 'Yuxarı-aşağı'), percent('HeadSide', 'Sağa-sola'), percent('HeadLean', 'Baş əyilməsi'), percent('HeadHit', 'Zərbə'),
  ('Fps', 'FPS göstər', '(select `bool` (`self.ShowFps`) :`true` "Açıq" :`false` "Bağlı")', '(set `self.ShowFps` (not (`self.ShowFps`)))'),
  ('Volume', 'Səs', '(`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` (* 100.0 (`self.Volume`)))) " %")', '(set `self.Volume` (`KismetMathLibrary.FClamp` (+ (`self.Volume`) (* 0.1 (`KismetMathLibrary.Conv_IntToDouble` Dir))) 0.0 1.5))')]
GAME = ('KeysJK', 'Power', 'Gearbox', 'SideLamps', 'Grip', 'Glove', 'Head', 'HeadUp', 'HeadSide', 'HeadLean', 'HeadHit', 'Volume') # the second page; the rest is about the picture
m = Wbp('WBP_Menu'); root = m.add('CanvasPanel', 'Root')
def border(name, parent, c, var=False): x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE); x.set_editor_property('tint_color', slate((1, 1, 1, 1))); return m.add('Border', name, parent, var, background=x, brush_color=col(c))
m.place(border('Shade', root, (0.004, 0.008, 0.016, 0.30)), (0, 0, 1, 1), (0, 0, 0, 0)); side = m.place(border('Side', root, INK), (0, 0, 0, 1), (0, 0, 470, 0), pivot=(0, 0)); side.set_editor_property('padding', unreal.Margin(56, 70, 40, 40))
box = m.add('VerticalBox', 'Main', side); m.text('Title', box, 'SNOWCAR', 56, face='Bold'); t = m.text('Sub', box, 'Lada Niva Bronto  ·  4×4  ·  77-CU-234', 16, DIM, 'Regular'); t.slot.set_editor_property('padding', unreal.Margin(3, 0, 0, 46))
for n, s in (('Drive', 'SÜR'), ('Settings', 'AYARLAR'), ('Test', 'TEST MEYDANI'), ('Restart', 'BAŞLANĞICA QAYIT'), ('Quit', 'ÇIXIŞ')): w = m.button(n, box, s, 25); w.slot.set_editor_property('padding', unreal.Margin(-22, 3, 0, 3))
tool(UMG, 'ToggleWidgetAsVariable', widgetBlueprint=m.ref, widget={'refPath': m.found('TestText').get_path_name()}, bIsVariable=True, bMarkBlueprintModified=True)
t = m.text('Keys', box, 'W A S D  sürmək     Boşluq  əl əyləci\nC  kamera     V  salon     M  xəritə\nE  boran     T  gecə     L  faralar\nZ  dönmə işığı     X  qəza işığı\nSol klik  salondakı düymələr\nJ / K  pəncərələr     B  kəmər     N  səs\nShift / F  sürət     G  avtomat', 15, DIM, 'Regular'); t.slot.set_editor_property('padding', unreal.Margin(2, 48, 0, 0))
panel = m.place(border('Panel', root, INK, True), (0, 0, 0, 1), (490, 0, 760, 0), pivot=(0, 0)); panel.set_editor_property('padding', unreal.Margin(44, 58, 44, 30)); panel.set_editor_property('visibility', COLLAPSED); rows = m.add('VerticalBox', 'Rows', panel)
t = m.text('PanelTitle', rows, 'AYARLAR', 32); t.slot.set_editor_property('padding', unreal.Margin(0, 0, 0, 10)); tabs = m.add('HorizontalBox', 'Tabs', rows); tabs.slot.set_editor_property('padding', unreal.Margin(0, 0, 0, 14))
m.button('TabPicture', tabs, 'Görüntü', 20, (1, 1, 1, 0.16)); x = m.button('TabGame', tabs, 'Sürücü və oyun', 20, (1, 1, 1, 0.05)); x.slot.set_editor_property('padding', unreal.Margin(10, 0, 0, 0)); FILL = unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL)
for key, label, _, _ in ROWS:
    line = m.add('HorizontalBox', f'Row{key}', rows, True); line.slot.set_editor_property('padding', unreal.Margin(0, 2, 0, 2)); mid = unreal.VerticalAlignment.V_ALIGN_CENTER
    a = m.text(f'Name{key}', line, label, 18, (0.86, 0.90, 0.95, 1), 'Regular'); a.slot.set_editor_property('size', FILL); a.slot.set_editor_property('vertical_alignment', mid)
    m.button(f'Less{key}', line, '‹', 21, (1, 1, 1, 0.06), align='CENTER', pad=(15, 1, 15, 3)).slot.set_editor_property('vertical_alignment', mid)
    sb = m.add('SizeBox', f'Box{key}', line); sb.set_width_override(186); sb.slot.set_editor_property('vertical_alignment', mid); m.text(f'Value{key}', sb, '', 18, var=True, justification=unreal.TextJustify.CENTER)
    m.button(f'More{key}', line, '›', 21, (1, 1, 1, 0.06), align='CENTER', pad=(15, 1, 15, 3)).slot.set_editor_property('vertical_alignment', mid)
foot = m.add('HorizontalBox', 'Foot', rows); foot.slot.set_editor_property('padding', unreal.Margin(0, 18, 0, 0)); m.button('Auto', foot, 'Kompüterə görə seç', 18, (1, 1, 1, 0.10)); x = m.button('Back', foot, 'Bağla', 18, (1, 1, 1, 0.10)); x.slot.set_editor_property('padding', unreal.Margin(12, 0, 0, 0))
for k, v in dict(OnTest='Boolean', Power='Integer', KeysJK='Boolean', ShowFps='Boolean', Manual='Boolean', SideLamps='Boolean', Fresh='Boolean', Volume='Float', ScaleNow='Integer', Glove='Integer', Grip='Integer', Head='Integer', HeadUp='Integer', HeadSide='Integer', HeadLean='Integer', HeadHit='Integer', SizeX='Integer', SizeY='Integer', SizeIndex='Integer').items(): bpcall(m, 'AddVariable', variableName=k, typeName=v)
for g in ('ShowAll', 'ShowPage', 'OpenPage', 'Step', 'StepWindow', 'StepSize', 'StepLimit', 'LoadMine', 'SaveMine', 'OtherPlace', 'CloseMenu'): bpcall(m, 'AddFunctionGraph', graphName=g)
vis_ = lambda c: f'(select `bool` {c} :`false` "Collapsed" :`true` "SelfHitTestInvisible" :!type `ESlateVisibility Enum`)'; shade_ = lambda c: f'(`KismetMathLibrary.SelectColor` (struct :`R` 1.0 :`G` 1.0 :`B` 1.0 :`A` 1.0) (struct :`R` 1.0 :`G` 1.0 :`B` 1.0 :`A` 0.35) {c})'
say_ = lambda v: f'(`KismetTextLibrary.Conv_StringToText` {v})'; PC = '(`GameplayStatics.GetPlayerController` 0)'
m.write(f'''
(fn `LoadMine`
  (if (`GameplayStatics.DoesSaveGameExist` "SnowCar" 0)
    (bind _save (cast `{SAVE_M}` (`GameplayStatics.LoadGameFromSlot` "SnowCar" 0)))
    (set `self.Volume` (`{SAVE_M}.Volume` _save)) (set `self.ShowFps` (`{SAVE_M}.ShowFps` _save)) (set `self.Manual` (`{SAVE_M}.Manual` _save)) (set `self.SideLamps` (`{SAVE_M}.SideLamps` _save)) (set `self.Glove` (`{SAVE_M}.Glove` _save)) (set `self.Grip` (`{SAVE_M}.Grip` _save))
    (set `self.Power` (`{SAVE_M}.Power` _save)) (set `self.KeysJK` (`{SAVE_M}.KeysJK` _save)) (set `self.Head` (`{SAVE_M}.Head` _save)) (set `self.HeadUp` (`{SAVE_M}.HeadUp` _save)) (set `self.HeadSide` (`{SAVE_M}.HeadSide` _save)) (set `self.HeadLean` (`{SAVE_M}.HeadLean` _save)) (set `self.HeadHit` (`{SAVE_M}.HeadHit` _save))
    (else (set `self.Power` 0) (set `self.KeysJK` true) (set `self.Glove` 0) (set `self.Grip` 0) (set `self.Head` 2) (set `self.HeadUp` 100) (set `self.HeadSide` 100) (set `self.HeadLean` 100) (set `self.HeadHit` 100) (set `self.Volume` 1.0) (set `self.ShowFps` false) (set `self.Manual` false) (set `self.SideLamps` false)))
  (set `self.Fresh` true))
(fn `SaveMine`
  (bind _new (cast `{SAVE_M}` (`GameplayStatics.CreateSaveGameObject` "{SAVE}")))
  (set `{SAVE_M}.Volume` _new (`self.Volume`)) (set `{SAVE_M}.ShowFps` _new (`self.ShowFps`)) (set `{SAVE_M}.Manual` _new (`self.Manual`)) (set `{SAVE_M}.SideLamps` _new (`self.SideLamps`)) (set `{SAVE_M}.Glove` _new (`self.Glove`)) (set `{SAVE_M}.Grip` _new (`self.Grip`))
  (set `{SAVE_M}.Power` _new (`self.Power`)) (set `{SAVE_M}.KeysJK` _new (`self.KeysJK`)) (set `{SAVE_M}.Head` _new (`self.Head`)) (set `{SAVE_M}.HeadUp` _new (`self.HeadUp`)) (set `{SAVE_M}.HeadSide` _new (`self.HeadSide`)) (set `{SAVE_M}.HeadLean` _new (`self.HeadLean`)) (set `{SAVE_M}.HeadHit` _new (`self.HeadHit`))
  (`GameplayStatics.SaveGameToSlot` _new "SnowCar" 0))
(fn `StepWindow`
  (params (Dir :type Integer))
  (`GameUserSettings.SetFullscreenMode` {S} (select `EWindowMode` (`GameUserSettings.GetFullscreenMode` {S}) :`Fullscreen` "WindowedFullscreen" :`WindowedFullscreen` "Windowed" :`Windowed` "Fullscreen" :!type `EWindowMode Enum`))
  (`GameUserSettings.ApplyResolutionSettings` {S} false))
(fn `StepSize`
  (params (Dir :type Integer))
  (bind (_list _ok) (`KismetSystemLibrary.GetSupportedFullscreenResolutions`))
  (bind _last (- (`KismetArrayLibrary.Array_Length` _list) 1))
  (set `self.SizeIndex` _last)
  (for (_r _i) _list
    (bind (_rx _ry) (break `IntPoint` _r))
    (if (and (== _rx (`self.SizeX`)) (== _ry (`self.SizeY`))) (set `self.SizeIndex` _i)))
  (set `self.SizeIndex` (`KismetMathLibrary.Clamp` (+ Dir (`self.SizeIndex`)) 0 _last))
  (`GameUserSettings.SetScreenResolution` {S} (`KismetArrayLibrary.Array_Get` _list (`self.SizeIndex`)))
  (`GameUserSettings.ApplyResolutionSettings` {S} false))
(fn `StepLimit`
  (params (Dir :type Integer))
  (bind _now (select `bool` (== {limit} 0) :`true` 999 :`false` {limit}))
  (bind _at (+ ''' + ' '.join(f'(select `bool` (> _now {v}) :`true` 1 :`false` 0)' for v in LIMITS[:-1]) + f'''))
  (`GameUserSettings.SetFrameRateLimit` {S} (select `int` {clampi('(+ _at Dir)', 0, len(LIMITS) - 1)} ''' + ' '.join(f':`{i}` {float(v)}' for i, v in enumerate(LIMITS)) + f''')))
(fn `ShowAll`
  (bind _size (`GameUserSettings.GetScreenResolution` {S})) (bind (_sx _sy) (break `IntPoint` _size))
  (set `self.SizeX` _sx) (set `self.SizeY` _sy)
  (bind (_norm _value _min _max) (`GameUserSettings.GetResolutionScaleInformationEx` {S}))
  (set `self.ScaleNow` (`KismetMathLibrary.Round` _value))
''' + '\n'.join(f'  (`TextBlock.SetText` (`self.Value{k}`) {say_(v)})' for k, _, v, _ in ROWS) + f''')
(fn `ShowPage`
  (params (Game :type Boolean))
  ; two pages: the picture, and the driver with the game
''' + '\n'.join(f'  (`Widget.SetVisibility` (`self.Row{k}`) {vis_("Game" if k in GAME else "(not Game)")})' for k, _, _, _ in ROWS) + f'''
  (`Button.SetBackgroundColor` (`self.TabGame`) {shade_('Game')}) (`Button.SetBackgroundColor` (`self.TabPicture`) {shade_('(not Game)')}))
(fn `OpenPage`
  (params (Game :type Boolean))
  (`self.ShowAll`) (`self.ShowPage` Game) (`Widget.SetVisibility` (`self.Panel`) "Visible"))
(fn `Step`
  (params (Key :type Name) (Dir :type Integer))
  (switch `name` Key
''' + '\n'.join(f'    (:`{k}` {s})' for k, _, _, s in ROWS) + f''')
  (`GameUserSettings.ApplyNonResolutionSettings` {S})
  (`GameUserSettings.SaveSettings` {S})
  (`self.SaveMine`)
  (`self.ShowAll`))
(fn `OtherPlace`
  ; from the valley to the test ground and back, straight behind the wheel
  (`GameplayStatics.SetGamePaused` false) (if (`self.OnTest`) (`GameplayStatics.OpenLevel` "SnowValley" true "go") (else (`GameplayStatics.OpenLevel` "TestGround" true "go"))))
(fn `CloseMenu`
  (`Widget.SetVisibility` (`self.Panel`) "Collapsed")
  (`Widget.SetVisibility` self "Collapsed")
  (`GameplayStatics.SetGamePaused` false)
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` {PC} false)
  (set `PlayerController.bShowMouseCursor` {PC} false))
''')
m.write('(event `UserWidget.Construct`\n  (`self.LoadMine`)\n  (`self.ShowAll`)\n  (`self.ShowPage` false))\n' + ''.join(f'(event `self.{s}{k}.OnClicked` (`self.Step` "{k}" {d}))\n' for k, _, _, _ in ROWS for s, d in (('Less', -1), ('More', 1))) + f'''
(event `self.Drive.OnClicked` (`self.CloseMenu`))
(event `self.Settings.OnClicked` (if (`Widget.IsVisible` (`self.Panel`)) (`Widget.SetVisibility` (`self.Panel`) "Collapsed") (else (`self.OpenPage` false))))
(event `self.TabPicture.OnClicked` (`self.ShowPage` false))
(event `self.TabGame.OnClicked` (`self.ShowPage` true))
(event `self.Back.OnClicked` (`Widget.SetVisibility` (`self.Panel`) "Collapsed"))
(event `self.Restart.OnClicked` (`GameplayStatics.SetGamePaused` false) (if (`self.OnTest`) (`GameplayStatics.OpenLevel` "TestGround" true "") (else (`GameplayStatics.OpenLevel` "SnowValley" true ""))))
(event `self.Test.OnClicked` (`self.OtherPlace`))
(event `self.Quit.OnClicked` (`KismetSystemLibrary.QuitGame` {PC} "Quit" false))
(event `self.Auto.OnClicked` (`GameUserSettings.RunHardwareBenchmark` {S} 10 1.0 1.0) (`GameUserSettings.ApplyHardwareBenchmarkResults` {S}) (`GameUserSettings.SaveSettings` {S}) (`self.ShowAll`))
'''); m.done()

# ---- controller: opens the menu, feeds the display
blueprint('BP_NivaController', unreal.load_object(None, '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C'))
c = Bp('BP_NivaController'); c.var(f'{UI}/WBP_Hud Object Reference', 'Hud'); c.var(f'{UI}/WBP_Menu Object Reference', 'Menu'); c.var(f'{ATLAS_M} Object Reference', 'Atlas'); c.var(f'{TEST_M} Object Reference', 'Test'); c.var('Boolean', 'Ready', 'Hidden'); c.fn('ToggleMenu')
c.write(f'''
(fn `ToggleMenu`
  (if (`Widget.IsVisible` (`self.Menu`))
    (`{MENU_M}.CloseMenu` (`self.Menu`))
    ; over the map Esc only flies back to the car, and the menu waits until the camera has landed
    (elif (> (`{ATLAS_M}.T` (`self.Atlas`)) 0.0) (if (`{ATLAS_M}.Open` (`self.Atlas`)) (`{ATLAS_M}.Toggle` (`self.Atlas`)))
    (else
      (`{MENU_M}.ShowAll` (`self.Menu`))
      (`Widget.SetVisibility` (`self.Menu`) "Visible")
      (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` self (`self.Menu`) "DoNotLock" false false)
      (set `PlayerController.bShowMouseCursor` self true)
      (`GameplayStatics.SetGamePaused` true)))))
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  ; the first moments are black: lights and lamps are prepared behind it
  (`PlayerCameraManager.StartCameraFade` (`GameplayStatics.GetPlayerCameraManager` 0) 1.0 0.0 1.8 (struct :`R` 0 :`G` 0 :`B` 0 :`A` 1) false false)
  (set `self.Hud` (cast `{HUD_M}` (`|CreateWidget` "{HUD}" self)))
  (`UserWidget.AddToPlayerScreen` (`self.Hud`) 5)
  (set `self.Menu` (cast `{MENU_M}` (`|CreateWidget` "{MENU}" self)))
  (`UserWidget.AddToPlayerScreen` (`self.Menu`) 20)
  (set `self.Atlas` (`|SpawnActorFromClass` :`Class` "{ATLAS_M}.BP_Atlas_C" :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (0.0 0.0 0.0) (struct :`Yaw` 0) (1.0 1.0 1.0))))
  ; on the test ground: its own small map, its readings, and the way back to the valley in the menu. The cast is pure: in the valley it finds nothing and the rest must still run
  (bind (_ground _there) (cast `{TEST_M}` (`GameplayStatics.GetActorOfClass` "{TEST_M}.BP_TestGround_C") :!pure true))
  (if _there (set `self.Test` _ground)
    (`Image.SetBrushFromMaterial` (`{HUD_M}.MiniMap` (`self.Hud`)) "{ROOT}/Materials/M_MiniMapTest.M_MiniMapTest") (set `{MENU_M}.OnTest` (`self.Menu`) true)
    (`TextBlock.SetText` (`{MENU_M}.TestText` (`self.Menu`)) (`KismetTextLibrary.Conv_StringToText` "QAR VADİSİ")))
  ; first start: high quality with a slightly lower render size, sharp and fast on a 1440p screen
  (if (not (`GameplayStatics.DoesSaveGameExist` "SnowCar" 0))
    (`GameUserSettings.SetOverallScalabilityLevel` {S} 2) (`GameUserSettings.SetResolutionScaleValueEx` {S} 70.0) (`GameUserSettings.SetVSyncEnabled` {S} false)
    (`GameUserSettings.ApplyNonResolutionSettings` {S}) (`GameUserSettings.SaveSettings` {S})
    (`{MENU_M}.SaveMine` (`self.Menu`)) (`{MENU_M}.ShowAll` (`self.Menu`)))
  ; the editor starts with its own quality values, so the saved ones are applied again
  (`GameUserSettings.LoadSettings` {S} true)
  (bind (_norm _value _min _max) (`GameUserSettings.GetResolutionScaleInformationEx` {S}))
  (if (< _value 1.0) (`GameUserSettings.SetResolutionScaleValueEx` {S} 70.0))
  (`GameUserSettings.ApplyNonResolutionSettings` {S})
  (`{MENU_M}.ShowAll` (`self.Menu`))
  (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` self (`self.Menu`) "DoNotLock" false false)
  (set `PlayerController.bShowMouseCursor` self true)
  (if (`GameplayStatics.HasOption` (`GameModeBase.OptionsString` (`GameplayStatics.GetGameMode`)) "go") (`{MENU_M}.CloseMenu` (`self.Menu`)))
  (set `self.Ready` true))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`parent.ReceiveTick` DeltaSeconds)
  (if (`self.Ready`)
    (if (`KismetSystemLibrary.IsValid` (`self.VehicleHud`)) (`UserWidget.RemoveFromParent` (`self.VehicleHud`)))
    (bind (_niva _isniva) (cast `{NIVA_M}` (`self.K2_GetPawn`) :!pure true))
    (if _isniva
      (bind _move (`{NIVA_M}.Chaos Wheeled Vehicle Movement Component` _niva))
      (`{HUD_M}.Refresh` (`self.Hud`) (* 0.036 (`ChaosVehicleMovementComponent.GetForwardSpeed` _move)) (`ChaosVehicleMovementComponent.GetCurrentGear` _move) (`{MENU_M}.ShowFps` (`self.Menu`)) DeltaSeconds (`ChaosVehicleMovementComponent.GetUseAutoGears` _move))
      (bind _atlas (`self.Atlas`))
      (`{HUD_M}.ShowGoal` (`self.Hud`) (`{ATLAS_M}.HasGoal` _atlas) (`KismetMathLibrary.VSize` (* (- (`{ATLAS_M}.Goal` _atlas) (* 0.01 (`Actor.K2_GetActorLocation` _niva))) (1.0 1.0 0.0))) (`KismetMathLibrary.FMax` 0.0 (- 1.0 (* 4.0 (`{ATLAS_M}.T` _atlas)))))
      ; the menu sets the gearbox when it was just changed there, otherwise it follows the G key
      (if (`{MENU_M}.Fresh` (`self.Menu`))
        (set `{NIVA_M}.ManualGears` _niva (`{MENU_M}.Manual` (`self.Menu`))) (set `{NIVA_M}.ManualTime` _niva 99.0) (set `{MENU_M}.Fresh` (`self.Menu`) false)
        (else (set `{MENU_M}.Manual` (`self.Menu`) (`{NIVA_M}.ManualGears` _niva))))
      (set `{NIVA_M}.SideLamps` _niva (`{MENU_M}.SideLamps` (`self.Menu`)))
      (bind _driver (`{NIVA_M}.Driver` _niva))
      (if (`KismetSystemLibrary.IsValid` _driver) (set `{DRIVER_M}.GripStyle` _driver (`{MENU_M}.Grip` (`self.Menu`)))
        ; head motion: off, light, real (like a good on-board camera), strong; each part has its own share
        (set `{DRIVER_M}.HeadUp` _driver (* 0.01 (`KismetMathLibrary.Conv_IntToDouble` (`{MENU_M}.HeadUp` (`self.Menu`))) (select `int` (`{MENU_M}.Head` (`self.Menu`)) :`0` 0.0 :`1` 0.5 :`2` 1.0 :`3` 2.1)))
        (set `{DRIVER_M}.HeadSide` _driver (* 0.01 (`KismetMathLibrary.Conv_IntToDouble` (`{MENU_M}.HeadSide` (`self.Menu`))) (select `int` (`{MENU_M}.Head` (`self.Menu`)) :`0` 0.0 :`1` 0.5 :`2` 1.0 :`3` 3.0)))
        (set `{DRIVER_M}.HeadLean` _driver (* 0.01 (`KismetMathLibrary.Conv_IntToDouble` (`{MENU_M}.HeadLean` (`self.Menu`))) (select `int` (`{MENU_M}.Head` (`self.Menu`)) :`0` 0.0 :`1` 0.5 :`2` 1.0 :`3` 1.8)))
        (set `{DRIVER_M}.HeadHit` _driver (* 0.01 (`KismetMathLibrary.Conv_IntToDouble` (`{MENU_M}.HeadHit` (`self.Menu`))) (select `int` (`{MENU_M}.Head` (`self.Menu`)) :`0` 0.0 :`1` 0.5 :`2` 1.0 :`3` 1.6)))
        (if (!= (`{DRIVER_M}.GloveColor` _driver) (`{MENU_M}.Glove` (`self.Menu`))) (set `{DRIVER_M}.GloveColor` _driver (`{MENU_M}.Glove` (`self.Menu`))) (`{DRIVER_M}.ApplyGlove` _driver)))
      (set `{NIVA_M}.KeysJK` _niva (`{MENU_M}.KeysJK` (`self.Menu`)))
      ; the real 1.7 engine, or the quick one of the first versions
      (set `{NIVA_M}.EnginePower` _niva (select `int` (`{MENU_M}.Power` (`self.Menu`)) :`0` 150.0 :`1` 265.0))
      (`{HUD_M}.ShowStuck` (`self.Hud`) (> (`{NIVA_M}.StuckTime` _niva) 2.5))
      ; what the eyes rest on, in words; and the telephone opens the map
      (if (`KismetSystemLibrary.IsValid` _driver) (if (>= (`{DRIVER_M}.Spot` _driver) 0) (bind _words (`{NIVA_M}.NameOf` _niva (`KismetArrayLibrary.Array_Get` (`{DRIVER_M}.SpotDo` _driver) (`{DRIVER_M}.Spot` _driver)))) (`{HUD_M}.ShowDot` (`self.Hud`) true _words) (else (`{HUD_M}.ShowDot` (`self.Hud`) false ""))))
      (if (`KismetSystemLibrary.IsValid` (`self.Test`)) (bind _t (`self.Test`)) (`{HUD_M}.ShowTest` (`self.Hud`) (`{TEST_M}.Kmh` _t) (`{TEST_M}.Slope` _t) (`{TEST_M}.Slip` _t) (`{TEST_M}.BrakeFrom` _t) (`{TEST_M}.BrakeTo` _t) (`{TEST_M}.BrakeWay` _t) (`{TEST_M}.Sprint` _t) (`{TEST_M}.RunTime` _t) (`{TEST_M}.Running` _t)))
      (if (`{NIVA_M}.AskMap` _niva) (set `{NIVA_M}.AskMap` _niva false) (`{ATLAS_M}.Toggle` (`self.Atlas`)))
      (set `{NIVA_M}.Volume` _niva (`{MENU_M}.Volume` (`self.Menu`))))))
; the heaviest case for measuring: a full storm at full throttle. Only the console command 'ke * Bench' of test builds reaches it
(event `Bench`
  (`{MENU_M}.CloseMenu` (`self.Menu`))
  (bind _wx (cast `{WX_M}` (`GameplayStatics.GetActorOfClass` "{WX}")))
  (set `{WX_M}.WantStorm` _wx true) (set `{WX_M}.StormNow` _wx 1.0) (set `{WX_M}.Depth` _wx 0.2)
  (bind _car (cast `{NIVA_M}` (`self.K2_GetPawn`)))
  (`KismetSystemLibrary.Delay` 1.0)
  (`ChaosVehicleMovementComponent.SetThrottleInput` (`{NIVA_M}.Chaos Wheeled Vehicle Movement Component` _car) 0.75)
  (`ChaosVehicleMovementComponent.SetSteeringInput` (`{NIVA_M}.Chaos Wheeled Vehicle Movement Component` _car) 0.32)
  (`KismetSystemLibrary.Delay` 6.0)
  (`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui" self))
(event `Key|Escape` :paused true (:`Pressed` (`self.ToggleMenu`)))
(event `Key|P` :paused true (:`Pressed` (`self.ToggleMenu`)))
(event `Key|M` (:`Pressed` (`{ATLAS_M}.Toggle` (`self.Atlas`))))
(event `Key|H` (:`Pressed` (set `self.Hidden` (not (`self.Hidden`))) (`Widget.SetVisibility` (`self.Hud`) (select `bool` (`self.Hidden`) :`true` "Collapsed" :`false` "HitTestInvisible" :!type `ESlateVisibility Enum`))))
'''); c.finish()
g = EAL.load_asset(f'{ROOT}/Blueprints/BP_SnowCarGameMode'); d = unreal.get_default_object(unreal.load_object(None, g.get_path_name() + '_C')); d.set_editor_property('player_controller_class', unreal.load_object(None, f'{ROOT}/Blueprints/BP_NivaController.BP_NivaController_C')); EAL.save_loaded_asset(g, False)
