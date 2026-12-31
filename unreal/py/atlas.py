"""The map: M lifts the camera from the car up into the sky over the real valley and brings it back. The path is the browser's (src/navigation.js).
BP_Atlas flies the camera and takes the mouse, WBP_Map holds the names, M_Atlas draws the roads onto the ground. Run after car_logic.py and before ui.py."""
import math
from wbp import *
tools = unreal.AssetToolsHelpers.get_asset_tools(); W = layout('world')['world']
BLUE, NIVA = f'{ROOT}/Blueprints', f'{ROOT}/Blueprints/BP_Niva'; MAPW = f'{UI}/WBP_Map'; MPC = f'"{ROOT}/Materials/MPC_SnowCar.MPC_SnowCar"'
FOV, BOUND, HALF = 78.0, 720.0, 775.0  # degrees across; metres from the middle where the map ends; metres shown above and below the middle
TAN = math.tan(math.radians(FOV / 2))
SPOTS = (('Böyük göl', 35, -246), ('Dağ keçidi', -410, -375), ('Ralli', -260, 300), ('Qar kəndi', 147, 182), ('Şamlıq', 387, 91))

vec2 = lambda x, y: f'(`KismetMathLibrary.MakeVector2D` {x} {y})'; clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'

# ---- lines on the ground: a full-screen material that knows where every pixel lies in the valley
t = unreal.AssetImportTask()
for k, v in dict(filename=f'{IMPORT}/tex/T_Lines.png', destination_path=f'{ROOT}/Textures', destination_name='T_Lines', automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
tools.import_asset_tasks([t]); o = EAL.load_asset(f'{ROOT}/Textures/T_Lines')
for k, v in dict(srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): o.set_editor_property(k, v)
EAL.save_loaded_asset(o, False)
m = Mat('M_Atlas', material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
cam = m.node('CameraPositionWS'); tc = m.node('TruncateLWC'); m.link(cam, tc, ''); inv = m.node('EyeAdaptationInverse'); one = m.node('Constant', r=1.0); m.link(one, inv, 'LightValueInput'); m.link(one, inv, 'AlphaInput')
k = m.code(f'''float3 c = Scene.rgb; if (Chart <= 0.0) return c; float2 p = P.xy; float u = max(Eye.z - P.z, 1.0) * {2 * TAN / 1600:.7f}, k = Inv; // u: metres per 1/1600 of the screen
float edge = max(abs(p.x), abs(p.y)), inside = 1.0 - smoothstep({BOUND} - u, {BOUND} + u, edge); float2 d = float2(UV0.x - 0.5, (UV0.y - 0.5) * ResolvedView.ViewSizeAndInvSize.y * ResolvedView.ViewSizeAndInvSize.z);
float wash = lerp(0.42, 0.86, smoothstep(0.19, 0.54, length(d))) * (1.0 - inside); c = lerp(c, float3(0.010, 0.022, 0.040) * k, wash * Chart);
float2 q = Lines.SampleLevel(LinesSampler, p / 1500.0 + 0.5, 0).rg; float road = q.r * q.r * 64.0, trail = q.g * q.g * 64.0; float2 g = abs(frac(p / 200.0 + 0.5) - 0.5) * 200.0;
float a = max(1.0 - smoothstep(0.3 * u, 1.0 * u, min(g.x, g.y)), 1.0 - smoothstep(0.3 * u, 1.1 * u, abs(edge - {BOUND}))) * 0.22 * smoothstep({BOUND} + 2.0 * u, {BOUND}, edge); c = lerp(c, float3(0.9, 0.95, 1.0) * k, a * Chart);
float far = smoothstep(0.12, 0.5, u), w = max(1.0 * u, 0.5); // close to the ground the real road shows, so the painted one steps back
a = (1.0 - smoothstep(w * 0.9, w * 0.9 + 0.8 * u, trail)) * 0.5 * inside * far; c = lerp(c, float3(0.05, 0.10, 0.17) * k, a * Chart);
w = max(1.5 * u, 0.7); a = inside * lerp(0.55, 1.0, far) * Chart; c = lerp(c, float3(0.012, 0.020, 0.035) * k, (1.0 - smoothstep(w * 2.0, w * 2.0 + u, road)) * 0.62 * a); c = lerp(c, float3(1.0, 0.30, 0.07) * k, (1.0 - smoothstep(w, w + 0.8 * u, road)) * a);
if (Goal.w > 0.5) {{ float2 s = Goal.xy - Car.xy, r = p - Car.xy; float len = max(length(s), 0.1), t = clamp(dot(r, s) / len, 0.0, len), off = length(r - s * t / len); float dash = smoothstep(0.62, 0.56, abs(frac(t / (13.0 * u)) - 0.5) * 2.0) * step(9.0 * u, t);
 c = lerp(c, float3(0.012, 0.020, 0.035) * k, (1.0 - smoothstep(2.6 * u, 3.6 * u, off)) * dash * 0.6 * Chart); c = lerp(c, float3(0.06, 0.78, 0.86) * k, (1.0 - smoothstep(1.2 * u, 2.0 * u, off)) * dash * Chart); }}
return c;''', 3, dict(Scene=(m.node('SceneTexture', scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), 'Color'), P=m.metres(), Eye=m.scaled(tc), Inv=inv, UV0=m.uv(0), Lines=m.tex('T_Lines'), Car=m.world('Car'), Goal=m.world('Goal'), Chart=m.world('Chart')))
m.set(MP.MP_EMISSIVE_COLOR, k); m.done()
ui_mat('M_Arrow', '''float2 q = (UV0 * 2.0 - 1.0) * float2(1.0, -1.0); float a = R.arrow(q / 0.40), r = length(q), beat = frac(Time * 0.7), ring = (1.0 - smoothstep(0.02, 0.07, abs(r - 0.35 - 0.6 * beat))) * (1.0 - beat);
float white = smoothstep(-0.30, -0.22, a), red = smoothstep(-0.03, 0.05, a), dark = smoothstep(-0.75, -0.3, a) * 0.35; Alpha = max(max(white, dark), ring * 0.9); return lerp(lerp(lerp(0.01, float3(1.0, 0.25, 0.06), ring), 1.0, white), float3(1.0, 0.22, 0.05), red);''')
ui_mat('M_Dot', '''float r = length(UV0 * 2.0 - 1.0), p = fwidth(r); Alpha = 1.0 - smoothstep(1.0 - p * 1.5, 1.0, r); return lerp(float3(0.06, 0.82, 0.90), float3(0.01, 0.03, 0.05), smoothstep(0.66, 0.66 + p * 1.5, r));''')
ui_mat('M_Shade', 'float t = UV0.y; Alpha = 0.72 * pow(1.0 - t, 1.6); return float3(0.004, 0.010, 0.020);')

# ---- the sheet over the map. Everything that moves sits at the top left corner and is shifted by Draw
if EAL.does_asset_exist(f'{BLUE}/BP_NivaController'): # it uses the map, and ui.py makes it anew
    g = EAL.load_asset(f'{BLUE}/BP_SnowCarGameMode'); unreal.get_default_object(unreal.load_object(None, g.get_path_name() + '_C')).set_editor_property('player_controller_class', unreal.load_object(None, '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C')); EAL.save_loaded_asset(g, False)
for p in (f'{BLUE}/BP_NivaController', f'{BLUE}/BP_Atlas', MAPW):
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
unreal.SystemLibrary.collect_garbage()
PASS = unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE; w = Wbp('WBP_Map'); root = w.add('CanvasPanel', 'Root', visibility=PASS); mid = unreal.VerticalAlignment.V_ALIGN_CENTER
def chip(name, text, size=15, pad=(10, 3, 10, 4), var=True, c=(0.006, 0.016, 0.028, 0.84)):
    x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); o = unreal.SlateBrushOutlineSettings(); o.set_editor_property('corner_radii', unreal.Vector4(4, 4, 4, 4)); o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); x.set_editor_property('outline_settings', o); x.set_editor_property('tint_color', slate(c))
    b = w.add('Border', name, root, var, background=x, visibility=SHOWN); b.set_editor_property('padding', unreal.Margin(*pad)); w.text(name + 'Text', b, text, size, var=var); return b
for n, a, turn in (('ShadeTop', (0, 0, 1, 0), 0), ('ShadeLow', (0, 1, 1, 1), 180)):
    i = w.place(w.add('Image', n, root, brush=brush_of('M_Shade', (64, 190)), visibility=SHOWN), a, (0, 0, 0, 190), pivot=(0, 0 if not turn else 1))
    if turn: i.set_render_transform_angle(180)
for n, (s, _, _) in enumerate(SPOTS): w.place(chip(f'Spot{n}', s), (0, 0), (0, 0), pivot=(0.5, 0.5), auto=True)
w.place(w.add('Image', 'Dot', root, True, brush=brush_of('M_Dot', (18, 18)), visibility=COLLAPSED), (0, 0), (0, 0), (18, 18), pivot=(0.5, 0.5))
x = w.place(chip('Far', '0 m', 16), (0, 0), (0, 0), pivot=(0.5, 0.5), auto=True); x.set_editor_property('visibility', COLLAPSED)
w.place(w.add('Image', 'Arrow', root, True, brush=brush_of('M_Arrow', (84, 84)), visibility=SHOWN), (0, 0), (0, 0), (84, 84), pivot=(0.5, 0.5))
soft = dict(visibility=SHOWN, shadow_offset=unreal.Vector2D(0, 2), shadow_color_and_opacity=col((0, 0, 0, 0.5)))
w.place(w.text('Title', root, 'QAR VADİSİ', 44, var=True, **soft), (0, 0), (40, 44), auto=True); w.place(w.text('Sub', root, '', 18, (0.86, 0.91, 0.96, 1), 'Regular', var=True, **soft), (0, 0), (43, 116), auto=True)
def button(name, s, size, anchor, at_, box=None, pad=(18, 9, 18, 10)):
    b = w.button(name, root, s, size, (0.006, 0.016, 0.028, 0.84), align='CENTER', pad=pad); b.set_editor_property('is_focusable', False); b.slot.set_editor_property('size_to_content' if hasattr(b.slot, 'size_to_content') else 'auto_size', box is None); return w.place(b, anchor, at_, box, auto=box is None)
button('Return', 'M   Geri qayıt', 18, (1, 0), (-40, 34)); button('Plus', '+', 26, (1, 0.5), (-40, -29), (52, 52), (0, 0, 0, 4)); button('Minus', '−', 26, (1, 0.5), (-40, 29), (52, 52), (0, 0, 0, 4)); button('Remove', 'Hədəfi sil  ×', 18, (1, 0), (-40, 92))
w.place(w.text('Help', root, '', 16, (0.88, 0.92, 0.97, 1), 'Regular', var=True, **soft), (0, 1), (40, -32), auto=True)
bar = w.place(w.add('SizeBox', 'Ruler', root, True, visibility=SHOWN), (1, 1), (-40, -32), auto=True); bar.set_width_override(100); bar.set_height_override(4); x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.IMAGE); w.add('Border', 'RulerLine', bar, background=x)
w.place(w.text('RulerText', root, '200 m', 16, var=True, **soft), (1, 1), (-40, -40), auto=True)
for n in ('Eye', 'CarAt', 'GoalAt'): bpcall(w, 'AddVariable', variableName=n, typeName='Vector Structure')
for n, kind in dict(K='Float', MidX='Float', MidY='Float', CarYaw='Float', PX='Float', PY='Float', ArrowX='Float', ArrowY='Float', HasGoal='Boolean', Asked='Integer', Spots='Array of Vector Structure').items(): bpcall(w, 'AddVariable', variableName=n, typeName=kind)
for g in ('Where', 'PlaceSpot', 'Draw'): bpcall(w, 'AddFunctionGraph', graphName=g)
text = lambda v: f'(`KismetTextLibrary.Conv_StringToText` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` {v})) " m"))'
vis = lambda c: f'(select `bool` {c} :`false` "Collapsed" :`true` "HitTestInvisible" :!type `ESlateVisibility Enum`)'
w.write(f'''
(fn `Where`
  (params (At :type "Vector Structure"))
  ; the camera looks straight down, so a point in the valley (metres) lands here on the screen
  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` At)) (bind (_ex _ey _ez) (`KismetMathLibrary.BreakVector` (`self.Eye`)))
  (bind _k (/ (`self.K`) (`KismetMathLibrary.FMax` 1.0 (- _ez _z))))
  (set `self.PX` (+ (`self.MidX`) (* _k (- _x _ex)))) (set `self.PY` (+ (`self.MidY`) (* _k (- _y _ey)))))
(fn `PlaceSpot`
  (params (Index :type Integer) (Sign :type "Border Object Reference"))
  (`self.Where` (`KismetArrayLibrary.Array_Get` (`self.Spots`) Index))
  (`Widget.SetRenderTranslation` Sign {vec2('(`self.PX`)', '(`self.PY`)')})
  ; a name gives way to the car
  (`Widget.SetVisibility` Sign {vis('(or (> (`KismetMathLibrary.Abs` (- (`self.PX`) (`self.ArrowX`))) 74.0) (> (`KismetMathLibrary.Abs` (- (`self.PY`) (`self.ArrowY`))) 38.0))')}))
(fn `Draw`
  (params (Ground :type Float))
  (`self.Where` (`self.CarAt`))
  (set `self.ArrowX` {clamp('(`self.PX`)', '26.0', '(- (* 2.0 (`self.MidX`)) 26.0)')}) (set `self.ArrowY` {clamp('(`self.PY`)', '26.0', '(- (* 2.0 (`self.MidY`)) 26.0)')})
  (`Widget.SetRenderTranslation` (`self.Arrow`) {vec2('(`self.ArrowX`)', '(`self.ArrowY`)')}) (`Widget.SetRenderTransformAngle` (`self.Arrow`) (+ 90.0 (`self.CarYaw`)))
  (if (> (`KismetArrayLibrary.Array_Length` (`self.Spots`)) {len(SPOTS) - 1}) {' '.join(f'(`self.PlaceSpot` {i} (`self.Spot{i}`))' for i in range(len(SPOTS)))})
  (`Widget.SetVisibility` (`self.Dot`) {vis('(`self.HasGoal`)')}) (`Widget.SetVisibility` (`self.Far`) {vis('(`self.HasGoal`)')})
  (`Widget.SetVisibility` (`self.Remove`) (select `bool` (`self.HasGoal`) :`false` "Collapsed" :`true` "Visible" :!type `ESlateVisibility Enum`))
  (if (`self.HasGoal`)
    (`self.Where` (`self.GoalAt`))
    (`Widget.SetRenderTranslation` (`self.Dot`) {vec2('(`self.PX`)', '(`self.PY`)')}) (`Widget.SetRenderTranslation` (`self.Far`) {vec2('(`self.PX`)', '(- (`self.PY`) 32.0)')})
    (`TextBlock.SetText` (`self.FarText`) {text('(`KismetMathLibrary.VSize` (* (- (`self.GoalAt`) (`self.CarAt`)) (1.0 1.0 0.0)))')}))
  ; screen units in one metre
  (bind (_ex _ey _ez) (`KismetMathLibrary.BreakVector` (`self.Eye`))) (bind _one (/ (`self.K`) (`KismetMathLibrary.FMax` 1.0 (- _ez Ground))))
  (bind _step {sf(sf('200.0', '100.0', '(< _one 0.95)'), sf('50.0', '20.0', '(< _one 5.0)'), '(< _one 1.9)')})
  (`SizeBox.SetWidthOverride` (`self.Ruler`) (* _one _step)) (`TextBlock.SetText` (`self.RulerText`) {text('_step')}))
''' + ''.join(f'(event `self.{n}.OnClicked` (set `self.Asked` {i + 1}))\n' for i, n in enumerate(('Plus', 'Minus', 'Remove', 'Return')))); w.done()

# ---- the flight
f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', unreal.Actor); tools.create_asset('BP_Atlas', BLUE, unreal.Blueprint, f)
b = Bp('BP_Atlas'); b.var('Boolean', 'Open', 'Dragging', 'Moved', 'HasGoal', 'Linked', 'Plain'); b.var('Float', 'T', 'Zoom', 'ZoomWant', 'CX', 'CY', 'AX', 'AY', 'MX0', 'MY0', 'CX0', 'CY0', 'Ground', 'High', 'Wide', 'Tall', 'Scale', 'S', 'Steep', 'Best', 'Fov'); b.var('Integer', 'Hits', 'Least'); b.var('Rotator Structure', 'Turn'); b.var('Vector Structure', 'Goal', 'From', 'Focus', 'At', 'Last')
b.var(f'{NIVA} Object Reference', 'Niva'); b.var(f'{MAPW} Object Reference', 'Sheet'); b.fn('Soft', 'Toggle', 'Measure', 'FeelGround', 'Constrain', 'Steer', 'Path', 'Choose', 'Fly', 'Start', 'Show', 'Wheel', 'Press', 'Drag', 'Release', 'Clear', 'Pin', 'Speak')
PC = '(`GameplayStatics.GetPlayerController` 0)'; vec = lambda *a: f'(`KismetMathLibrary.MakeVector` {" ".join(str(x) for x in a)})'; N = lambda n: f'(`{NIVA}.{n}` (`self.Niva`))'; setn = lambda n, v: f'(set `{NIVA}.{n}` (`self.Niva`) {v})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'
mpc = lambda n, v: f'(`KismetMaterialLibrary.SetScalarParameterValue` {MPC} "{n}" {v})'; soft_ = lambda name, lo, hi, x: f'(bind {name} (`self.Soft` {lo} {hi} {x}))'
# the way out of the car, from the camera's place in the car's own directions (cm): through the windscreen, or up from the bonnet
BEND = {2: ((75, 0, -10), (135, 0, -5), (145, 15, 150)), 1: ((20, 0, 10), (35, 0, 50), (45, 0, 150))}
way = lambda i: f'(select `int` {N("CamIndex")} :`0` (0.0 0.0 0.0) ' + ' '.join(f':`{c}` ({" ".join(f"{float(v)}" for v in BEND[c][i])})' for c in (1, 2)) + ' :!type `Vector Structure`)'
SAYS = lambda w, v: f'(`TextBlock.SetText` (`{MAPW}.{w}` (`self.Sheet`)) (`KismetTextLibrary.Conv_StringToText` {v}))'
b.write(f'''
(fn `Speak`
  (params (Test :type String) (Valley :type String) (Tip :type String) (BackLine :type String) (ClearLine :type String) (HelpLine :type String))
  ; the words of the sheet, from the controller
  {SAYS('Title', '(select `bool` (`self.Plain`) :`true` Test :`false` Valley)')} {SAYS('Sub', 'Tip')} {SAYS('ReturnText', 'BackLine')} {SAYS('RemoveText', 'ClearLine')} {SAYS('Help', 'HelpLine')})
(fn `Soft`
  (params (Lo :type Float) (Hi :type Float) (X :type Float))
  (returns (Out :type Float))
  ; smooth step from Lo to Hi
  (set `self.S` {clamp('(/ (- X Lo) (- Hi Lo))', '0.0', '1.0')})
  (set `self.S` (* (`self.S`) (`self.S`) (- 3.0 (* 2.0 (`self.S`)))))
  (return (`self.S`)))

(fn `Toggle`
  (if (`KismetSystemLibrary.IsValid` (`self.Niva`))
    (if (not (or (`self.Open`) (> (`self.T`) 0.0)))
      (set `self.Zoom` {sf('3.0', '1.0', '(`self.Plain`)')}) (set `self.ZoomWant` (`self.Zoom`)) (set `self.CX` {sf('-30.0', '0.0', '(`self.Plain`)')}) (set `self.CY` 0.0) (set `self.Linked` false))
    (set `self.Open` (not (`self.Open`))) (set `self.Dragging` false)
    (if (`self.Open`)
      ; nobody drives from up here, and a key held down now must not stay down
      {setn('HandKey', 'false')} {setn('Flash', 'false')} {setn('Rest', 'true')} (`Actor.DisableInput` (`self.Niva`) {PC})
      {setn('MapOn', 'true')} (`{NIVA}.ApplyCamera` (`self.Niva`))
      (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` {PC} null "DoNotLock" false true)
      (set `PlayerController.bShowMouseCursor` {PC} true)
      ; the camera of the map takes over at the place of the old one
      (if (<= (`self.T`) 0.0) (`self.Start`))
      (else
        (if (>= (`self.T`) 1.0) (`self.Choose`))
        (`WidgetBlueprintLibrary.SetInputMode_GameOnly` {PC} false)
        (set `PlayerController.bShowMouseCursor` {PC} false)))))

(fn `Measure`
  ; the screen in the units of the sheet, and how high the camera must be to show the wanted part of the valley
  (bind (_w _h) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetViewportSize`))) (bind _unit (`KismetMathLibrary.FMax` 0.1 (`WidgetLayoutLibrary.GetViewportScale`)))
  (set `self.Wide` (`KismetMathLibrary.FMax` 100.0 (/ _w _unit))) (set `self.Tall` (`KismetMathLibrary.FMax` 60.0 (/ _h _unit)))
  (set `self.High` (/ {HALF / TAN:.3f} (* (`self.Zoom`) (`KismetMathLibrary.FMin` 1.0 (/ (`self.Tall`) (`self.Wide`))))))
  (set `self.Scale` (/ (* {2 * TAN:.6f} (`self.High`)) (`self.Wide`))))

(fn `FeelGround`
  (params (Dt :type Float))
  ; how high the ground is under the middle of the map, so that mountains do not come too close
  (bind (_hit _found) (`KismetSystemLibrary.LineTraceSingle` {vec('(* 100.0 (`self.CX`))', '(* 100.0 (`self.CY`))', '100000.0')} {vec('(* 100.0 (`self.CX`))', '(* 100.0 (`self.CY`))', '-5000.0')} "TraceTypeQuery1" false (`|MakeArray`) "None" true))
  (bind (_b1 _b2 _t _d _l) (`GameplayStatics.BreakHitResult` _hit)) (bind (_lx _ly _lz) (`KismetMathLibrary.BreakVector` _l))
  (set `self.Ground` (select `bool` (`self.Linked`) :`false` {sf('(* 0.01 _lz)', '0.0', '_found')} :`true` (`KismetMathLibrary.FInterpTo` (`self.Ground`) {sf('(* 0.01 _lz)', '0.0', '_found')} Dt 4.0)))
  (set `self.Linked` true))

(fn `Constrain`
  (bind _limit (* {BOUND} (- 1.0 (/ 1.0 (`self.Zoom`)))))
  (set `self.CX` {clamp('(`self.CX`)', '(- 0.0 _limit)', '_limit')}) (set `self.CY` {clamp('(`self.CY`)', '(- 0.0 _limit)', '_limit')}))

(fn `Steer`
  (params (Dt :type Float))
  ; the zoom glides to the wanted value, and the place under the mouse stays under the mouse
  (if (> {ab('(- (`self.ZoomWant`) (`self.Zoom`))')} 0.0005)
    (set `self.S` (`self.Scale`))
    (set `self.Zoom` (`KismetMathLibrary.FInterpTo` (`self.Zoom`) (`self.ZoomWant`) Dt 11.0))
    (`self.Measure`)
    (set `self.CX` (+ (`self.CX`) (* (`self.AX`) (- (`self.S`) (`self.Scale`))))) (set `self.CY` (+ (`self.CY`) (* (`self.AY`) (- (`self.S`) (`self.Scale`)))))
    (`self.Constrain`)))

(fn `Wheel`
  (params (Factor :type Float) (X :type Float) (Y :type Float))
  (if (and (>= (`self.T`) 1.0) (not (`self.Dragging`)))
    (set `self.ZoomWant` {clamp('(* Factor (`self.ZoomWant`))', '1.0', '9.0')})
    (set `self.AX` (- X (* 0.5 (`self.Wide`)))) (set `self.AY` (- Y (* 0.5 (`self.Tall`))))))
(fn `Press`
  (params (X :type Float) (Y :type Float))
  (if (>= (`self.T`) 1.0) (set `self.Dragging` true) (set `self.Moved` false) (set `self.MX0` X) (set `self.MY0` Y) (set `self.CX0` (`self.CX`)) (set `self.CY0` (`self.CY`))))
(fn `Drag`
  (params (X :type Float) (Y :type Float))
  (if (> (+ {ab('(- X (`self.MX0`))')} {ab('(- Y (`self.MY0`))')}) 6.0) (set `self.Moved` true))
  (if (`self.Moved`)
    (set `self.CX` (+ (`self.CX0`) (* (`self.Scale`) (- (`self.MX0`) X)))) (set `self.CY` (+ (`self.CY0`) (* (`self.Scale`) (- (`self.MY0`) Y))))
    (`self.Constrain`)))
(fn `Release`
  (params (X :type Float) (Y :type Float))
  (if (and (`self.Dragging`) (not (`self.Moved`)) (>= (`self.T`) 1.0)) (`self.Pin` X Y))
  (set `self.Dragging` false))
(fn `Clear`
  (set `self.HasGoal` false)
  (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Goal" (`KismetMathLibrary.MakeColor` 0.0 0.0 0.0 0.0)))
(fn `Pin`
  (params (X :type Float) (Y :type Float))
  ; the point of the ground under the mouse, on ice and hills too
  (set `self.From` {vec('(* 100.0 (`self.CX`))', '(* 100.0 (`self.CY`))', '(* 100.0 (+ (`self.Ground`) (`self.High`)))')})
  (bind _k (* {2 * TAN:.6f} (/ 500000.0 (`self.Wide`))))
  (bind (_hit _found) (`KismetSystemLibrary.LineTraceSingle` (`self.From`) (+ (`self.From`) {vec('(* _k (- X (* 0.5 (`self.Wide`))))', '(* _k (- Y (* 0.5 (`self.Tall`))))', '-500000.0')}) "TraceTypeQuery1" true (`|MakeArray`) "None" true))
  (bind (_b1 _b2 _t _d _l) (`GameplayStatics.BreakHitResult` _hit)) (bind (_lx _ly _lz) (`KismetMathLibrary.BreakVector` (* 0.01 _l)))
  (if (and _found (< {ab('_lx')} {BOUND}) (< {ab('_ly')} {BOUND}))
    (set `self.Goal` (* 0.01 _l)) (set `self.HasGoal` true)
    (`KismetMaterialLibrary.SetVectorParameterValue` {MPC} "Goal" (`KismetMathLibrary.MakeColor` _lx _ly _lz 1.0))))
''')
lerpv = lambda a, c, k: f'(`KismetMathLibrary.VLerp` {a} {c} {k})'; ahead = lambda r: f'(`KismetMathLibrary.GetForwardVector` {r})'
# metres first and kilometres later: the height grows by the same factor in every moment, so the first metres and the last kilometre both read clearly
grow = lambda a, z: f'(- (* (+ {a} 900.0) (`KismetMathLibrary.MultiplyMultiply_FloatFloat` (/ (+ {z} 900.0) (+ {a} 900.0)) _rise)) 900.0)'
b.write(f'''
(fn `Path`
  (params (X :type Float))
  ; where the camera is at the moment X of the flight, 0 at the car and 1 over the map
  (bind _view {N('CamIndex')})
  (bind _eye (select `int` _view :`0` {N('BackCamera')} :`1` {N('FrontCamera')} :`2` {N('CabinCamera')}))
  (set `self.From` (`SceneComponent.K2_GetComponentLocation` _eye))
  (bind _look (`SceneComponent.K2_GetComponentRotation` _eye))
  (bind _high (* 100.0 (`self.High`))) (bind _floor (* 100.0 (`self.Ground`)))
  (bind _late {sf('X', clamp('(/ (- X 0.10) 0.90)', '0.0', '1.0'), '(== _view 0)')})
  {soft_('_rise', '0.0', '1.0', '_late')} {soft_('_tilt', '0.0', sf('(`self.Steep`)', '0.73', '(== _view 0)'), '_late')}
  (set `self.Turn` (`KismetMathLibrary.RLerp` _look (`KismetMathLibrary.MakeRotator` 0.0 -90.0 -90.0) _tilt true))
  (set `self.Fov` (`KismetMathLibrary.Lerp` (`CameraComponent.FieldOfView` _eye) {FOV} _rise))
  (if (== _view 0)
    ; from behind the car: back, up and over it, always looking at the car first and then at the middle of the map
    (bind _centre (+ (`Actor.K2_GetActorLocation` (`self.Niva`)) (0.0 0.0 94.0)))
    (bind _near (`KismetMathLibrary.VSize` (- (`self.From`) _centre)))
    (bind _dist {grow('_near', '_high')})
    {soft_('_k1', '0.0', '0.35', 'X')} {soft_('_k2', '0.42', '1.0', '(/ _dist _high)')}
    (set `self.Focus` {lerpv('(+ (`self.From`) (* ' + ahead('_look') + ' _near))', '_centre', '_k1')})
    (set `self.Focus` {lerpv('(`self.Focus`)', vec('(* 100.0 (`self.CX`))', '(* 100.0 (`self.CY`))', '_floor'), '_k2')})
    (set `self.At` (- (`self.Focus`) (* {ahead('(`self.Turn`)')} _dist)))
    (else
      ; from the seat or the bonnet: out through the windscreen, straight up, and only then the view turns down to the car
      {soft_('_s', '0.0', '0.32', 'X')} (bind _r (- 1.0 _s))
      (set `self.From` (+ (`self.From`) (`KismetMathLibrary.GreaterGreater_VectorRotator` (+ (* {way(0)} (* 3.0 _r _r _s)) (* {way(1)} (* 3.0 _r _s _s)) (* {way(2)} (* _s _s _s))) (`Actor.K2_GetActorRotation` (`self.Niva`)))))
      (bind (_fx _fy _fz) (`KismetMathLibrary.BreakVector` (`self.From`))) (bind _low (`KismetMathLibrary.FMax` -800.0 (- _fz _floor)))
      (bind _up {grow('_low', '_high')})
      {soft_('_k3', '0.42', '1.0', '(/ _up _high)')}
      (set `self.At` {vec(*(f'(`KismetMathLibrary.Lerp` {a} (* 100.0 (`self.{c}`)) _k3)' for a, c in (('_fx', 'CX'), ('_fy', 'CY'))), '(+ _floor _up)')}))))

(fn `Choose`
  ; a house, a tree or a hill behind the car: the camera then goes up more steeply. The first way that touches nothing wins, among trees the one that touches the least
  (set `self.Steep` 0.73) (set `self.Best` 0.73) (set `self.Least` 99)
  (if (== {N('CamIndex')} 0)
    (for _try (range 0 5)
      (set `self.Steep` (- 0.73 (* 0.13 (`KismetMathLibrary.Conv_IntToDouble` _try))))
      (set `self.Hits` 0) (`self.Path` 0.0) (set `self.Last` (`self.At`))
      (for _i (range 1 14)
        (`self.Path` (* 0.045 (`KismetMathLibrary.Conv_IntToDouble` _i)))
        (bind (_hit _found) (`KismetSystemLibrary.SphereTraceSingle` (`self.Last`) (`self.At`) 60.0 "TraceTypeQuery1" true (`|MakeArray` (`self.Niva`)) "None" true))
        (if _found (set `self.Hits` (+ 1 (`self.Hits`))))
        (set `self.Last` (`self.At`)))
      (if (< (`self.Hits`) (`self.Least`)) (set `self.Least` (`self.Hits`)) (set `self.Best` (`self.Steep`)))
      (if (== (`self.Least`) 0) (break)))
    (set `self.Steep` (`self.Best`))))

(fn `Fly`
  (params (Dt :type Float))
  (bind _view {N('CamIndex')})
  (set `self.T` {clamp("(+ (`self.T`) (* " + sf('1.0', '-1.0', '(`self.Open`)') + " (/ (`KismetMathLibrary.FMin` Dt 0.05) " + sf('1.5', '1.75', '(== _view 0)') + ")))", '0.0', '1.0')})
  (`self.Path` (`self.T`))
  (bind _cam {N('MapCamera')})
  (`SceneComponent.K2_SetWorldLocationAndRotation` _cam (`self.At`) (`self.Turn`) false true)
  (`CameraComponent.SetFieldOfView` _cam (`self.Fov`))
  {setn('Inside', '(and (== _view 2) (< (`self.T`) 0.13))')} {mpc('Inside', sf('1.0', '0.0', N('Inside')))}
  {soft_('_flight', '0.1', '0.82', '(`self.T`)')} {mpc('Flight', '_flight')}
  {soft_('_chart', '0.84', '1.0', '(`self.T`)')} {mpc('Chart', sf('0.0', '_chart', '(`self.Plain`)'))}
  (`CameraComponent.AddOrUpdateBlendable` _cam "{ROOT}/Materials/M_Atlas.M_Atlas" {sf('1.0', '0.0', '(> _chart 0.0)')})
  (`Widget.SetRenderOpacity` (`self.Sheet`) _chart)
  (`Widget.SetVisibility` (`self.Sheet`) (select `bool` (> _chart 0.0) :`false` "Collapsed" :`true` "SelfHitTestInvisible" :!type `ESlateVisibility Enum`))
  (if (and (not (`self.Open`)) (<= (`self.T`) 0.0))
    {setn('MapOn', 'false')} {setn('Rest', 'false')} (`{NIVA}.ApplyCamera` (`self.Niva`)) (`Actor.EnableInput` (`self.Niva`) {PC})))

(fn `Start`
  (`self.Measure`) (`self.FeelGround` 0.0) (`self.Choose`) (`self.Fly` 0.0))

(fn `Show`
  (bind _sheet (`self.Sheet`)) (bind _car (`Actor.K2_GetActorLocation` (`self.Niva`))) (bind (_roll _pitch _yaw) (`KismetMathLibrary.BreakRotator` (`Actor.K2_GetActorRotation` (`self.Niva`))))
  (set `{MAPW}.Eye` _sheet (* 0.01 (`self.At`))) (set `{MAPW}.CarAt` _sheet (* 0.01 _car)) (set `{MAPW}.CarYaw` _sheet _yaw)
  (set `{MAPW}.GoalAt` _sheet (`self.Goal`)) (set `{MAPW}.HasGoal` _sheet (`self.HasGoal`))
  (set `{MAPW}.MidX` _sheet (* 0.5 (`self.Wide`))) (set `{MAPW}.MidY` _sheet (* 0.5 (`self.Tall`))) (set `{MAPW}.K` _sheet (* {0.5 / TAN:.6f} (`self.Wide`)))
  (`{MAPW}.Draw` _sheet (`self.Ground`)))
''')
mouse = lambda f, *a: f'(bind (_mx _my) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetMousePositionOnViewport`))) (`self.{f}` {" ".join(a)} _mx _my)'
SHOT = '(`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui" null)'
spot = lambda x, z: f'(`KismetArrayLibrary.Array_Add` (`{MAPW}.Spots` (`self.Sheet`)) {vec(float(x), float(z), "0.0")})'
b.write(f'''
(event `self.ReceiveBeginPlay`
  (`self.Clear`) {mpc('Flight', '0.0')} {mpc('Chart', '0.0')}
  (set `self.Sheet` (cast `{MAPW}` (`|CreateWidget` "{MAPW}.WBP_Map_C" {PC})))
  (`UserWidget.AddToPlayerScreen` (`self.Sheet`) 8)
  (`Widget.SetVisibility` (`self.Sheet`) "Collapsed")
  ; the test ground has no roads and no villages: only the camera, the car and the goal
  (set `self.Plain` (`KismetStringLibrary.EqualEqual_StrStr` (`GameplayStatics.GetCurrentLevelName` true) "TestGround"))
  (if (`self.Plain`)
    {' '.join(f'(`Widget.SetVisibility` (`{MAPW}.Spot{i}` (`self.Sheet`)) "Collapsed")' for i in range(len(SPOTS)))}
    (else {' '.join(spot(x, z) for _, x, z in SPOTS)})))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (not (`KismetSystemLibrary.IsValid` (`self.Niva`)))
    (set `self.Niva` (cast `{NIVA}` (`GameplayStatics.GetPlayerPawn` 0)))
    ; the camera follows after the arm behind the car has moved, otherwise the start of the flight would jump by one frame
    (if (`KismetSystemLibrary.IsValid` (`self.Niva`)) (`Actor.AddTickPrerequisiteComponent` self {N('BackSpringArm')}) (`Actor.AddTickPrerequisiteComponent` self {N('FrontSpringArm')}))
    (else
      (if (or (`self.Open`) (> (`self.T`) 0.0))
        (`self.Measure`)
        (if (`self.Open`)
          (switch `int` (`{MAPW}.Asked` (`self.Sheet`))
            (:`1` (`self.Wheel` 1.55 (* 0.5 (`self.Wide`)) (* 0.5 (`self.Tall`))))
            (:`2` (`self.Wheel` 0.645 (* 0.5 (`self.Wide`)) (* 0.5 (`self.Tall`))))
            (:`3` (`self.Clear`))
            (:`4` (`self.Toggle`)) (:`Default` _))
          (set `{MAPW}.Asked` (`self.Sheet`) 0)
          (if (`self.Dragging`) {mouse('Drag')})
          (`self.Steer` DeltaSeconds))
        (`self.FeelGround` DeltaSeconds)
        (`self.Fly` DeltaSeconds)
        (if (> (`self.T`) 0.84) (`self.Show`)))
      ; reached
      (if (and (`self.HasGoal`) (< (`KismetMathLibrary.VSize` (* (- (`self.Goal`) (* 0.01 (`Actor.K2_GetActorLocation` (`self.Niva`)))) (1.0 1.0 0.0))) 9.0)) (`self.Clear`)))))
(event `Key|MouseScrollUp` :consume false (:`Pressed` {mouse('Wheel', '1.2')}))
(event `Key|MouseScrollDown` :consume false (:`Pressed` {mouse('Wheel', '0.8333')}))
(event `Key|LeftMouseButton` :consume false (:`Pressed` {mouse('Press')}) (:`Released` {mouse('Release').replace('_mx', '_nx').replace('_my', '_ny')}))
(event `Key|RightMouseButton` :consume false (:`Pressed` (if (>= (`self.T`) 1.0) (`self.Clear`))))
(event `BenchMap`
  ; for measuring: only the console command 'ke * BenchMap' of test builds reaches it
  (`KismetSystemLibrary.Delay` 7.0) (`self.Toggle`) (`KismetSystemLibrary.Delay` 3.5) (`self.Toggle`) (`KismetSystemLibrary.Delay` 3.0) {setn('CamIndex', '2')} (`{NIVA}.ApplyCamera` (`self.Niva`)) (`KismetSystemLibrary.Delay` 2.0) (`self.Toggle`) (`KismetSystemLibrary.Delay` 3.5) (`self.Toggle`))
(event `ShotMap`
  (params (View :type Integer))
  ; for pictures: 'ke * ShotMap 0', with 'ke * BenchNight' it is dark at the end
  (`KismetSystemLibrary.Delay` 6.0) {setn('CamIndex', 'View')} (`{NIVA}.ApplyCamera` (`self.Niva`)) (`KismetSystemLibrary.Delay` 0.7) {SHOT} (`KismetSystemLibrary.Delay` 0.3) (`self.Toggle`)
  {' '.join('(`KismetSystemLibrary.Delay` 0.22) ' + SHOT for _ in range(6))}
  (`KismetSystemLibrary.Delay` 1.0) (`self.Pin` (* 0.36 (`self.Wide`)) (* 0.42 (`self.Tall`))) (`KismetSystemLibrary.Delay` 0.4) {SHOT}
  (`KismetSystemLibrary.Delay` 2.6) {SHOT} (`self.Wheel` 7.0 (* 0.553 (`self.Wide`)) (* 0.62 (`self.Tall`))) (`KismetSystemLibrary.Delay` 1.4) {SHOT}
  (`KismetSystemLibrary.Delay` 0.3) (`self.Toggle`) (`KismetSystemLibrary.Delay` 2.6) {SHOT})
''')
b.finish(auto_receive_input=unreal.AutoReceiveInput.PLAYER0)
d = unreal.get_default_object(unreal.load_object(None, f'{BLUE}/BP_Atlas.BP_Atlas_C')); f = d.get_editor_property('primary_actor_tick'); f.set_editor_property('tick_group', unreal.TickingGroup.TG_POST_PHYSICS); d.set_editor_property('primary_actor_tick', f); EAL.save_loaded_asset(EAL.load_asset(f'{BLUE}/BP_Atlas'), False)
print('tick', d.get_editor_property('primary_actor_tick').get_editor_property('tick_group'))
