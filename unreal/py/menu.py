"""The menu: a dusky snow field with tyre tracks (menuart.js), no car and no 3D. Three faces: the start screen, the pause with all settings, and the screen that hides the world while it gets ready.
While it is open the world is not drawn at all, so the graphics card rests. Everything it shows and changes comes from DA_Options (options.json). Run after ui.py and before controller.py. Parts: art, widgets.
WBP_Row is one line of a page. WBP_Menu holds the pages, catches new keys and puts every setting into the game (Apply)."""
STEPS = globals().get('STEPS', ('art', 'widgets'))
from wbp import *
from optlist import SET, ACT, WORD, KEY, SECT, S, A, W as WORDS, SEC
NIVA, DRIVER, SAVE, OPT, WX = (f'{ROOT}/Blueprints/{n}' for n in ('BP_Niva', 'BP_Driver', 'BP_Save', 'BP_Options', 'BP_Weather')); ROWW, MENU = f'{UI}/WBP_Row', f'{UI}/WBP_Menu'
NAVY, ICE, MUTE, AMBER, DARK, CLASH, PURE, NONE = hx('#081120'), hx('#E4EDF9'), hx('#9DB1CC'), hx('#FFB55E'), hx('#1B1204'), hx('#FF7A66'), (1, 1, 1, 1), (1, 1, 1, 0); glass = lambda a: hx('#CFE0F7', a)
if 'art' in STEPS:
    t = unreal.AssetImportTask()
    for k, v in dict(filename=f'{IMPORT}/tex/T_Menu.png', destination_path=f'{ROOT}/Textures', destination_name='T_Menu', automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); t = EAL.load_asset(f'{ROOT}/Textures/T_Menu')
    for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_BC7, never_stream=True, virtual_texture_streaming=False, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI).items(): t.set_editor_property(k, v)
    EAL.save_loaded_asset(t, False)
    m = Mat('M_MenuBack', material_domain=unreal.MaterialDomain.MD_UI, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    # the picture fills every shape of screen and comes closer very slowly. Snow falls in four depths; near the lamps it is warm
    k = m.code('''struct H { float r(float2 p){ float3 q = frac(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); } }; H h;
float wide = abs(ddy(UV.y)) / max(1e-7, abs(ddx(UV.x))), have = 16.0 / 9.0; float2 z = wide > have ? float2(1.0, have / wide) : float2(wide / have, 1.0);
float2 u = (UV - 0.5) * z * (0.985 - 0.015 * sin(Time * 0.05)) + 0.5; float3 c = Pic.SampleLevel(PicSampler, u, 0).rgb; float s = 0.0;
for (int i = 0; i < 4; i++) { float n = 5.0 + 5.5 * i, v = 0.50 - 0.045 * i; float2 p = UV * float2(wide, 1.0) * n; p.y -= Time * v * n * 0.20; p.x += 0.22 * sin(Time * (0.35 + 0.1 * i) + p.y * 0.55) + i * 7.3; float2 g = floor(p), f = frac(p) - 0.5; float a = h.r(g + i * 17.0);
  float2 o = (float2(h.r(g + 3.1), h.r(g + 8.7)) - 0.5) * 0.62; float R = 0.020 + 0.030 * h.r(g + 5.5); s += step(0.42, a) * smoothstep(R, R * 0.25, length(f - o)) * (0.62 - 0.11 * i); }
float warm = smoothstep(0.35, 0.85, UV.x) * smoothstep(0.25, 0.8, UV.y); return c + s * lerp(float3(0.34, 0.46, 0.66), float3(0.95, 0.66, 0.38), warm);''', 3, dict(UV=m.uv(0), Time=m.node('Time'), Pic=m.tex('T_Menu')))
    m.set(MP.MP_EMISSIVE_COLOR, k); v = m.node('VertexColor'); m.set(MP.MP_OPACITY, v, 'A'); m.done()
FILL = unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL); VA, HA = unreal.VerticalAlignment, unreal.HorizontalAlignment; mid = VA.V_ALIGN_CENTER
def slot(w, pad=None, fill=False, v=None, h=None):
    for n, x in (('padding', unreal.Margin(*pad) if pad else None), ('size', FILL if fill else None), ('vertical_alignment', v), ('horizontal_alignment', h)):
        if x is not None: w.slot.set_editor_property(n, x)
    return w
def flat(b, name, parent, s, size, c, face='Bold', pad=(0, 0, 0, 0), brushes=None, align='LEFT'):
    st = unreal.ButtonStyle(); n, h, p = brushes or (round_brush(NONE, 4),) * 3
    for a, x in (('normal', n), ('hovered', h), ('pressed', p)): st.set_editor_property(a, x)
    w = b.add('Button', name, parent, True, widget_style=st); w.set_editor_property('is_focusable', False)
    if s is not None: t = b.text(name + 'Text', w, s, size, c, face, var=True, exact=True); slot(t, pad, h=getattr(HA, f'H_ALIGN_{align}'), v=mid)
    return w
def panel(b, name, parent, brush, var=False, pad=(0, 0, 0, 0)): w = b.add('Border', name, parent, var, background=brush); w.set_editor_property('padding', unreal.Margin(*pad)); return w
def high(b, w, parent, h, name, wide=None):
    q = b.add('SizeBox', name, parent); q.set_height_override(h)
    if wide: q.set_width_override(wide)
    return q
if 'widgets' in STEPS:
    for n in ('WBP_Menu', 'WBP_Row'):
        if EAL.does_asset_exist(f'{UI}/{n}'): EAL.delete_asset(f'{UI}/{n}')
    unreal.SystemLibrary.collect_garbage()
    vis = lambda c, on='SelfHitTestInvisible': f'(select `bool` {c} :`false` "Collapsed" :`true` "{on}" :!type `ESlateVisibility Enum`)'; colour = lambda c: f'(struct :`R` {c[0]:.4f} :`G` {c[1]:.4f} :`B` {c[2]:.4f} :`A` {c[3]:.4f})'; tint = lambda cond, a, c: f'(`KismetMathLibrary.SelectColor` {colour(a)} {colour(c)} {cond})'; words = lambda v: f'(`KismetTextLibrary.Conv_StringToText` {v})'
    def glue(*a): return a[0] if len(a) == 1 else f'(`KismetStringLibrary.Concat_StrStr` {a[0]} {glue(*a[1:])})'
    num = lambda v: f'(`KismetStringLibrary.Conv_IntToString` {v})'; put = lambda w, v: f'(`TextBlock.SetText` (`self.{w}`) {words(v)})'; see = lambda w, c, on='SelfHitTestInvisible': f'(`Widget.SetVisibility` (`self.{w}`) {vis(c, on)})'; paint = lambda w, c: f'(`TextBlock.SetColorAndOpacity` (`self.{w}`) (make `SlateColor` :`SpecifiedColor` {c}))'

    # ---- one line of a page
    r = Wbp('WBP_Row'); size = r.add('SizeBox', 'Root'); size.set_height_override(54); stack = r.add('VerticalBox', 'Stack', size)
    back = slot(panel(r, 'Back', stack, round_brush(PURE, 3), True), fill=True); back.set_editor_property('brush_color', col(NONE)); line = r.add('HorizontalBox', 'Line', back); SOFT = (round_brush(NONE, 4), round_brush(glass(0.20), 4), round_brush(glass(0.32), 4))
    b = r.add('SizeBox', 'MarkBox', line); b.set_width_override(5); slot(b, v=VA.V_ALIGN_FILL); mark = panel(r, 'Mark', b, round_brush(AMBER, 0), True); mark.set_editor_property('visibility', unreal.SlateVisibility.HIDDEN)
    slot(r.text('Label', line, '', 21, ICE, 'Regular', True, exact=True), (21, 0, 8, 2), True, mid)
    slot(flat(r, 'Less', line, '‹', 26, AMBER, brushes=SOFT, pad=(16, 0, 16, 4)), v=mid); b = slot(r.add('SizeBox', 'ValueBox', line, True), v=mid); b.set_width_override(190); r.text('Value', b, '', 21, PURE, 'Bold', True, exact=True, justification=unreal.TextJustify.CENTER); slot(flat(r, 'More', line, '›', 26, AMBER, brushes=SOFT, pad=(16, 0, 16, 4)), v=mid)
    b = slot(r.add('SizeBox', 'CostBox', line, True), v=mid); b.set_width_override(104); r.text('Cost', b, '', 16, MUTE, 'Regular', True, exact=True, justification=unreal.TextJustify.RIGHT)
    CAP = (round_brush(glass(0.10), 5, glass(0.45), 1.6), round_brush(glass(0.24), 5, AMBER, 1.6), round_brush(glass(0.32), 5, AMBER, 1.6))
    for n, w in (('KeyA', 168), ('KeyB', 130)): b = slot(r.add('SizeBox', n + 'Box', line, True), (10, 0, 0, 0), v=mid); b.set_min_desired_width(w); b.set_height_override(38); flat(r, n, b, '', 17, ICE, brushes=CAP, pad=(12, 0, 12, 2), align='CENTER')
    b = r.add('SizeBox', 'End', line); b.set_width_override(18); b = r.add('SizeBox', 'RuleBox', stack); b.set_height_override(1); slot(b, (26, 0, 18, 0)); panel(r, 'Rule', b, round_brush(glass(0.13), 0), True)
    bpcall(r, 'AddVariable', variableName='Asked', typeName='Integer')
    for g in ('Show', 'Light'): bpcall(r, 'AddFunctionGraph', graphName=g)
    r.write(f'''
(fn `Show`
  (params (Kind :type Integer) (Name :type String) (Now :type String) (Price :type String) (A :type String) (B :type String))
  ; 0: a setting with two arrows, 1: an action with its key and its gamepad button, 2: a heading, 3: a choice of the start screen
  {put('Label', 'Name')} {put('Value', 'Now')} {put('Cost', 'Price')} {put('KeyAText', 'A')} {put('KeyBText', 'B')}
  {see('Less', '(or (== Kind 0) (== Kind 3))', 'Visible')} {see('More', '(or (== Kind 0) (== Kind 3))', 'Visible')} {see('ValueBox', '(or (== Kind 0) (== Kind 3))')} {see('CostBox', '(== Kind 0)')} {see('KeyABox', '(== Kind 1)')} {see('KeyBBox', '(== Kind 1)')} {see('Rule', '(!= Kind 3)')}
  {paint('Label', tint('(== Kind 2)', AMBER, ICE))})
(fn `Light`
  (params (On :type Boolean) (Busy :type Boolean) (Clash :type Boolean))
  ; the line under the mouse is brighter, with an amber mark. Busy: it waits for a new key. Clash: two actions share its key
  (`Border.SetBrushColor` (`self.Back`) {tint('On', glass(0.13), NONE)}) (`Widget.SetVisibility` (`self.Mark`) (select `bool` On :`false` "Hidden" :`true` "HitTestInvisible" :!type `ESlateVisibility Enum`))
  (`Button.SetBackgroundColor` (`self.KeyA`) {tint('Busy', AMBER, PURE)}) {paint('KeyAText', tint('Clash', CLASH, ICE))})
'''); r.write('(event `self.Less.OnClicked` (set `self.Asked` 1))\n(event `self.More.OnClicked` (set `self.Asked` 2))\n(event `self.KeyA.OnClicked` (set `self.Asked` 3))\n(event `self.KeyB.OnClicked` (set `self.Asked` 4))'); r.done()

    # ---- the menu
    m = Wbp('WBP_Menu'); root = m.add('CanvasPanel', 'Root'); ALL = (0, 0, 1, 1); LEFT = 116
    m.place(m.add('Image', 'Picture', root, True, brush=brush_of('M_MenuBack', (1920, 1080)), visibility=SHOWN), ALL, (0, 0, 0, 0))
    wall = m.place(panel(m, 'Shade', root, round_brush(NAVY[:3] + (0.80,), 0), True), ALL, (0, 0, 0, 0)); wall.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE)
    # the front: the name, the number plate, the list
    front = m.place(m.add('CanvasPanel', 'Front', root, True), ALL, (0, 0, 0, 0)); m.place(m.text('Name', front, 'SnowCar', 128, PURE, 'Black', exact=True), (0, 0), (LEFT - 6, 76), auto=True)
    plate = m.place(panel(m, 'Plate', front, round_brush(hx('#F3F5F7'), 5, hx('#10151D'), 2.5), pad=(4, 4, 4, 4)), (0, 0), (LEFT, 264), auto=True); q = m.add('HorizontalBox', 'PlateLine', plate)
    f = slot(panel(m, 'PlateFlag', q, round_brush(hx('#1F57B8'), 3), pad=(7, 2, 7, 3)), v=VA.V_ALIGN_FILL); slot(m.text('PlateAz', f, 'AZ', 14, PURE, exact=True), v=VA.V_ALIGN_BOTTOM, h=HA.H_ALIGN_CENTER); slot(m.text('PlateNo', q, '77-CU-234', 27, hx('#10151D'), exact=True), (12, 0, 12, 2), v=mid)
    lst = m.place(m.add('VerticalBox', 'List', front, True), (0, 0), (LEFT - 26, 366), (600, 640), pivot=(0, 0))
    ITEMS = ('Play', 'Pick0', 'Pick1', 'Pick2', 'Settings', 'Test', 'Restart', 'Quit') # the lines of the list in their order. Pick: place, time and weather, only on the start screen
    for n in ITEMS:
        if n == 'Pick0': slot(m.add('VerticalBox', 'Picks', lst, True), (0, 6, 0, 10))
        if n.startswith('Pick'): continue
        slot(flat(m, n, slot(panel(m, n + 'Back', lst, round_brush(PURE, 4), True), (0, 1, 0, 1), h=HA.H_ALIGN_LEFT), '', 46 if n == 'Play' else 33, ICE, 'Black' if n == 'Play' else 'Bold', pad=(26, 7, 30, 11)))
    # the settings: sections on the left, lines in the middle, what they mean on the right
    page = m.place(m.add('CanvasPanel', 'Sheet', root, True), ALL, (0, 0, 0, 0)); tabs = m.place(m.add('VerticalBox', 'Tabs', page), (0, 0, 0, 1), (LEFT - 20, 84, 330, 120)); slot(m.text('Settled', tabs, '', 27, MUTE, 'Bold', True, exact=True), (20, 0, 0, 20))
    for i in range(len(SEC) + 1): q = slot(panel(m, f'TabBack{i}', tabs, round_brush(PURE, 4), True), (0, 1, 0, 1)); q.set_editor_property('brush_color', col(NONE)); flat(m, f'Tab{i}', q, '', 25, ICE, brushes=(round_brush(NONE, 4), round_brush(glass(0.14), 4), round_brush(glass(0.24), 4)), pad=(20, 9, 20, 12)); q.get_child_at(0).slot.set_editor_property('horizontal_alignment', HA.H_ALIGN_FILL)
    body = m.place(m.add('VerticalBox', 'Body', page, True), (0, 0, 0, 1), (486, 70, 880, 110)); slot(m.text('Title', body, '', 50, PURE, 'Black', True, exact=True), (26, 0, 0, 14))
    cards = slot(m.add('VerticalBox', 'Cards', body, True), (26, 0, 18, 6)); slot(m.text('Intro', cards, '', 19, MUTE, 'Regular', True, exact=True, auto_wrap_text=True), (0, 0, 0, 20))
    for i in range(4):
        q = slot(panel(m, f'CardBack{i}', cards, round_brush(PURE, 6), True), (0, 0, 0, 12)); w = flat(m, f'CardHit{i}', q, None, 0, None, brushes=(round_brush(NONE, 6), round_brush(glass(0.12), 6), round_brush(glass(0.22), 6))); q = m.add('HorizontalBox', f'CardLine{i}', w); slot(q, (26, 17, 26, 21), h=HA.H_ALIGN_FILL, v=mid)
        b = m.add('SizeBox', f'CardWide{i}', q); b.set_width_override(190); slot(b, v=mid); m.text(f'CardName{i}', b, '', 32, ICE, 'Black', True, exact=True); slot(m.text(f'CardNote{i}', q, '', 19, MUTE, 'Regular', True, exact=True), (0, 2, 8, 0), True, mid); slot(m.text(f'CardFps{i}', q, '', 30, ICE, 'Bold', True, exact=True), v=mid)
    slot(flat(m, 'Measure', cards, '', 21, AMBER, brushes=SOFT, pad=(14, 7, 14, 10)), (-14, 8, 0, 0), h=HA.H_ALIGN_LEFT)
    scroll = slot(m.add('ScrollBox', 'Scroll', body, True), (0, 0, 0, 0), True)
    for i in range(len(SEC)): m.add('VerticalBox', f'Page{i}', scroll, True)
    info = m.place(m.add('VerticalBox', 'Info', page, True, visibility=SHOWN), (0, 0, 1, 0), (1430, 148, 90, 500), pivot=(0, 0)); m.text('InfoName', info, '', 29, PURE, 'Bold', True, exact=True, auto_wrap_text=True); slot(m.text('InfoText', info, '', 21, hx('#C4D3E8'), 'Regular', True, exact=True, auto_wrap_text=True), (0, 8, 0, 0))
    foot = m.place(m.add('HorizontalBox', 'Foot', root, True, visibility=SHOWN), (0, 1), (LEFT, -40), pivot=(0, 1), auto=True)
    for i in range(4): q = slot(panel(m, f'Cap{i}', foot, round_brush(glass(0.12), 4, glass(0.45), 1.4), True, (10, 2, 10, 5)), (0, 0, 9, 0), v=mid); m.text(f'CapText{i}', q, '', 16, ICE, 'Bold', True, exact=True); slot(m.text(f'CapWord{i}', foot, '', 18, MUTE, 'Regular', True, exact=True), (0, 0, 30, 1), v=mid)
    # the preparing screen
    prep = m.place(m.add('CanvasPanel', 'Prep', root, True, visibility=COLLAPSED), ALL, (0, 0, 0, 0)); m.place(m.text('PrepTitle', prep, '', 72, PURE, 'Black', True, exact=True), (0, 1), (LEFT - 3, -214), pivot=(0, 1), auto=True); m.place(m.text('PrepWhat', prep, '', 25, ICE, 'Bold', True, exact=True), (0, 1), (LEFT, -178), pivot=(0, 1), auto=True)
    m.place(m.add('Image', 'Track', prep, brush=round_brush(glass(0.22), 2), visibility=SHOWN), (0, 1, 1, 1), (LEFT, -138, LEFT, 5), pivot=(0, 1)); m.place(m.add('Image', 'Done', prep, True, brush=round_brush(AMBER, 2), visibility=SHOWN), (0, 1), (LEFT, -138), (1, 5), pivot=(0, 1))
    q = m.place(m.add('HorizontalBox', 'TipLine', prep), (0, 1), (LEFT, -78), pivot=(0, 1), auto=True); slot(m.text('TipName', q, '', 21, AMBER, 'Bold', True, exact=True), (0, 0, 14, 0)); m.text('TipText', q, '', 21, ICE, 'Regular', True, exact=True)

    for k, v in {'Boolean': ('OnTest', 'English', 'Clash', 'Moved', 'Resting', 'Known'), 'Integer': ('Mode', 'Page', 'Sel', 'Busy', 'BusyPad', 'SizeX', 'SizeY', 'SizeIndex', 'Best', 'Ask', 'Step', 'Frames', 'Tip'), 'Float': ('FpsNow', 'Bare', 'Hold', 'Seen', 'SeenTo', 'Ms', 'Gain', 'Sum', 'Wide', 'Tall', 'MX', 'MY', 'Money', 'StepAge', 'Age', 'Calm', 'Usual', 'Bar', 'BarTo', 'TipAge', 'ArmBase'), 'String': ('Out', 'GoTo', 'GoHow'), f'{NIVA} Object Reference': ('Niva',), f'{SAVE} Object Reference': ('Save',), f'{OPT} Object Reference': ('O',), f'Array of {ROWW} Object Reference': ('Row', 'Pick')}.items():
        for n in v: bpcall(m, 'AddVariable', variableName=n, typeName=k)
    for g in ('ValueText', 'CostOf', 'Total', 'KeyWord', 'Speak', 'FillRow', 'FillPage', 'FillPicks', 'Guess', 'Click', 'Keep', 'Rest', 'Hand', 'Know', 'Open', 'CloseMenu', 'Back', 'StepWindow', 'StepSize', 'StepSet', 'SetTo', 'Apply', 'ApplyAll', 'Reset', 'Choose', 'Catch', 'PressKeys', 'PressFront', 'PressSheet', 'Touch', 'OtherPlace', 'Travel', 'Start', 'Prepare', 'MovePrep', 'MoveSeen', 'Does', 'Has', 'ShowMenu', 'Home'): bpcall(m, 'AddFunctionGraph', graphName=g)
    arr = lambda n: f'(`{OPT}.{n}` (`self.O`))'; at = lambda n, i: f'(`KismetArrayLibrary.Array_Get` {arr(n)} {i})'; own = lambda n, i: f'(`KismetArrayLibrary.Array_Get` (`{SAVE}.{n}` (`self.Save`)) {i})'; setown = lambda n, i, v: f'(`KismetArrayLibrary.Array_Set` (`{SAVE}.{n}` (`self.Save`)) {i} {v} true)'
    lng = lambda n, i: f'(select `bool` (`self.English`) :`true` {at(n + "En", i)} :`false` {at(n + "Az", i)})'; W = lambda k: lng('Word', WORD[k]); val = lambda k: own('V', SET[k]); N = lambda n: f'(`{NIVA}.{n}` (`self.Niva`))'; setn = lambda n, v: f'(set `{NIVA}.{n}` (`self.Niva`) {v})'; D_ = N('Driver'); setd = lambda n, v: f'(set `{DRIVER}.{n}` {D_} {v})'
    GUS = '(`GameUserSettings.GetGameUserSettings`)'; PC = '(`GameplayStatics.GetPlayerController` 0)'; valid = lambda x: f'(`KismetSystemLibrary.IsValid` {x})'; run = lambda t: f'(`KismetSystemLibrary.ExecuteConsoleCommand` {t} null)'; pct = lambda k: f'(* 0.01 {I(val(k))})'; yes = lambda k: f'(== {val(k)} 1)'; v2 = lambda x, y: f'(`KismetMathLibrary.MakeVector2D` {x} {y})'
    GROUPS = dict(Shadow='ShadowQuality', Light='GlobalIlluminationQuality', Reflect='ReflectionQuality', Effect='VisualEffectQuality', Post='PostProcessingQuality', Smooth='AntiAliasingQuality', Texture='TextureQuality', Trees='FoliageQuality'); LEVELS = [*GROUPS]; LIMITS = [30, 60, 75, 90, 120, 144, 165, 240, 0]
    exec(open('D:/SnowCar/unreal/py/menu_logic.py', encoding='utf8').read())
    m.done(); c = unreal.get_default_object(unreal.load_object(None, f'{MENU}.WBP_Menu_C')); c.set_editor_property('O', EAL.load_asset(f'{UI}/DA_Options')); EAL.save_loaded_asset(EAL.load_asset(MENU), False); print('menu', c.get_editor_property('O'))
print('OK')
