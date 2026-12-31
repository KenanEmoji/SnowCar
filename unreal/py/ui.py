"""The display while driving and the small map. Run after atlas.py and options.py, then menu.py and controller.py. It deletes the controller and the menu, because they use what is made anew here."""
from wbp import *
tools = unreal.AssetToolsHelpers.get_asset_tools()
# made anew every time. The order matters: whatever uses an asset goes before it
if EAL.does_asset_exist(f'{ROOT}/Blueprints/BP_NivaController'):
    g = EAL.load_asset(f'{ROOT}/Blueprints/BP_SnowCarGameMode'); unreal.get_default_object(unreal.load_object(None, g.get_path_name() + '_C')).set_editor_property('player_controller_class', unreal.load_object(None, '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C')); EAL.save_loaded_asset(g, False)
    EAL.delete_asset(f'{ROOT}/Blueprints/BP_NivaController')
for n in ('WBP_T', 'WBP_Menu', 'WBP_Row', 'WBP_Hud'):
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
blueprint('BP_Save', unreal.SaveGame); b = Bp('BP_Save'); b.var('Array of Integer', 'V', 'K', 'P'); b.finish() # V: the settings, K: the keys, P: the gamepad buttons, by the numbers of options.json
# ---- speed, gear, minimap
h = Wbp('WBP_Hud'); top = h.add('CanvasPanel', 'Root'); root = h.place(h.add('CanvasPanel', 'Drive', top, True), (0, 0, 1, 1), (0, 0, 0, 0)) # Drive fades out while the camera is over the map
h.place(h.add('Image', 'MiniMap', root, True, brush=brush_of('M_MiniMap', (236, 236)), visibility=SHOWN), (0, 1), (34, -34), (236, 236))
h.place(h.text('Speed', root, '0', 74, var=True, justification=unreal.TextJustify.RIGHT, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-150, -34), auto=True)
h.place(h.text('Unit', root, 'km/s', 17, DIM, var=True), (1, 1), (-52, -50), auto=True); h.place(h.text('Gear', root, 'N', 40, ORANGE, var=True, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-54, -78), auto=True)
h.place(h.text('Mode', root, 'A', 19, (1, 1, 1, 0.92), var=True, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.55))), (1, 1), (-34, -88), auto=True)
h.place(h.text('Goal', root, '', 20, (0.35, 0.93, 1.0, 1), var=True, justification=unreal.TextJustify.CENTER, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.7))), (0, 1), (152, -278), pivot=(0.5, 1), auto=True)
h.place(h.text('Fps', top, '', 17, (0.55, 1.0, 0.6, 1), var=True), (0, 0), (20, 14), auto=True)
h.place(h.text('Hint', root, '', 15, (0.85, 0.90, 0.96, 0.9), 'Regular', True, shadow_offset=unreal.Vector2D(0, 1), shadow_color_and_opacity=col((0, 0, 0, 0.7))), (0.5, 1), (0, -30), auto=True)
dot = h.add('Border', 'Dot', root, True); ring = unreal.SlateBrush(); ring.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); ring.set_editor_property('tint_color', slate((1, 1, 1, 0.95))); edge = unreal.SlateBrushOutlineSettings(); edge.set_editor_property('corner_radii', unreal.Vector4(5, 5, 5, 5)); edge.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); edge.set_editor_property('color', slate((0, 0, 0, 0.55))); edge.set_editor_property('width', 1.5); ring.set_editor_property('outline_settings', edge); dot.set_editor_property('background', ring); dot.set_editor_property('visibility', unreal.SlateVisibility.COLLAPSED); h.place(dot, (0.5, 0.5), (0, 0), size=(10, 10), pivot=(0.5, 0.5))
h.place(h.text('DotName', root, '', 19, (1, 1, 1, 0.96), var=True, shadow_offset=unreal.Vector2D(0, 1), shadow_color_and_opacity=col((0, 0, 0, 0.85))), (0.5, 0.5), (16, 0), pivot=(0, 0.5), auto=True)
# the test ground's readings, at the top left: on the right they would hide the mirror in the cabin
card = h.add('Border', 'Test', root, True); x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); x.set_editor_property('tint_color', slate((0.006, 0.012, 0.022, 0.78))); o = unreal.SlateBrushOutlineSettings(); o.set_editor_property('corner_radii', unreal.Vector4(6, 6, 6, 6)); o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); x.set_editor_property('outline_settings', o); card.set_editor_property('background', x); card.set_editor_property('padding', unreal.Margin(22, 14, 22, 16)); card.set_editor_property('visibility', COLLAPSED)
h.place(card, (0, 0), (34, 48), (360, 240), auto=True); wide = h.add('SizeBox', 'TestWide', card); wide.set_width_override(400); rows = h.add('VerticalBox', 'TestRows', wide)
for key, label in (('Kmh', 'Sürət'), ('Slope', 'Yoxuş'), ('Slip', 'Təkər boşa fırlanır'), ('Stop', 'Dayanma yolu'), ('Sprint', '0-dan 60-a')):
    line = h.add('HorizontalBox', f'Line{key}', rows); line.slot.set_editor_property('padding', unreal.Margin(0, 3, 0, 3)); a = h.text(f'Label{key}', line, label, 17, (0.78, 0.84, 0.91, 1), 'Regular', var=True); a.slot.set_editor_property('size', unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL)); a.slot.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    h.text(f'Test{key}', line, '', 20, var=True, justification=unreal.TextJustify.RIGHT)
t = h.text('TestHint', rows, '', 15, DIM, 'Regular', var=True); t.slot.set_editor_property('padding', unreal.Margin(0, 9, 0, 0))
h.place(h.text('Stuck', root, '', 22, (1, 1, 1, 0.96), var=True, visibility=COLLAPSED, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.8))), (0.5, 0.78), (0, 0), pivot=(0.5, 0.5), auto=True)
for g in ('Refresh', 'ShowGoal', 'ShowDot', 'ShowTest', 'ShowStuck', 'Speak', 'Layout'): bpcall(h, 'AddFunctionGraph', graphName=g)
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
  (set `self.FpsNow` (`KismetMathLibrary.FInterpTo` (`self.FpsNow`) (/ 1.0 (`KismetMathLibrary.FMax` 0.001 Dt)) Dt 3.0))
  (`TextBlock.SetText` (`self.Fps`) (`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` (`self.FpsNow`))) " FPS")))
  (`Widget.SetVisibility` (`self.Fps`) {vis('ShowFps')}))
(fn `Speak`
  (params (UnitWord :type String) (Speed :type String) (SlopeWord :type String) (Spin :type String) (Stop :type String) (Sprint :type String) (HomeLine :type String) (HintLine :type String) (StuckLine :type String))
  ; the words, from the controller, in the chosen language and with the chosen keys
  {' '.join(f'(`TextBlock.SetText` (`self.{w}`) (`KismetTextLibrary.Conv_StringToText` {v}))' for w, v in (('Unit', 'UnitWord'), ('LabelKmh', 'Speed'), ('LabelSlope', 'SlopeWord'), ('LabelSlip', 'Spin'), ('LabelStop', 'Stop'), ('LabelSprint', 'Sprint'), ('TestHint', 'HomeLine'), ('Hint', 'HintLine'), ('Stuck', 'StuckLine')))})
(fn `Layout`
  (params (Level :type Integer) (Map :type Boolean) (Hints :type Boolean))
  ; 0 nothing, 1 the speed, 2 everything
  (`Widget.SetVisibility` (`self.MiniMap`) {vis('(and (== Level 2) Map)')}) (`Widget.SetVisibility` (links (`self.Speed`) (`self.Unit`) (`self.Gear`) (`self.Mode`)) {vis('(> Level 0)')})
  (`Widget.SetVisibility` (`self.Hint`) {vis('(and Hints (== Level 2) (< (`GameplayStatics.GetTimeSeconds`) 25.0))')}))
(fn `ShowStuck`
  (params (On :type Boolean))
  (`Widget.SetVisibility` (`self.Stuck`) {vis('On')}))
(fn `ShowTest`
  (params (Kmh :type Float) (Slope :type Float) (Slip :type Float) (From :type Float) (To :type Float) (Way :type Float) (Sprint :type Float) (Clock :type Float) (Running :type Boolean) (UnitWord :type String) (Second :type String))
  (`Widget.SetVisibility` (`self.Test`) "HitTestInvisible")
  (`TextBlock.SetText` (`self.TestKmh`) {join(whole('Kmh'), '" "', 'UnitWord')})
  (`TextBlock.SetText` (`self.TestSlope`) {join(whole('Slope'), '"°"')})
  (`TextBlock.SetText` (`self.TestSlip`) {join(whole('Slip'), '" %"')})
  (`TextBlock.SetText` (`self.TestStop`) (select `bool` (> From 1.0) :`false` {join('"—"')} :`true` {join(whole('From'), '" – "', whole('To'), '":  "', tenth('Way'), '" m"')}))
  (`TextBlock.SetText` (`self.TestSprint`) (select `bool` (and Running (> Clock 0.05)) :`true` {join(tenth('Clock'), '" …"')} :`false` (select `bool` (> Sprint 0.0) :`false` {join('"—"')} :`true` {join(tenth('Sprint'), '" "', 'Second')}))))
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
print('OK')
