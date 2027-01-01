"""The menu: a list on the left, the living car on the right. Everything it shows and changes comes from DA_Options (options.json). Run after ui.py and before controller.py.
WBP_Row is one line of a page. WBP_Menu holds the pages, moves the camera around the car, catches new keys and puts every setting into the game (Apply)."""
from wbp import *
from optlist import SET, ACT, WORD, KEY, SECT, S, A, SEC
NIVA, DRIVER, SAVE, OPT, WX = (f'{ROOT}/Blueprints/{n}' for n in ('BP_Niva', 'BP_Driver', 'BP_Save', 'BP_Options', 'BP_Weather')); STUDIO = f'{ROOT}/Blueprints/BP_Studio'; ROWW, MENU = f'{UI}/WBP_Row', f'{UI}/WBP_Menu'
INKY, PAPER, RED, GREY, RULE, TAB, PURE = hx('#18212D'), hx('#EDF1F5'), hx('#D9381E'), hx('#5B6B7E'), hx('#C5D0DC'), hx('#A9B7C8'), (1, 1, 1, 1); NONE = (1, 1, 1, 0); PW, BH = 768, 91
FILL = unreal.SlateChildSize(value=1.0, size_rule=unreal.SlateSizeRule.FILL); VA, HA = unreal.VerticalAlignment, unreal.HorizontalAlignment
def slot(w, pad=None, fill=False, v=None, h=None):
    for n, x in (('padding', unreal.Margin(*pad) if pad else None), ('size', FILL if fill else None), ('vertical_alignment', v), ('horizontal_alignment', h)):
        if x is not None: w.slot.set_editor_property(n, x)
    return w
def flat(b, name, parent, s, size, c, face='Bold', hover=RED, pad=(0, 0, 0, 0), brushes=None, align='LEFT'):
    st = unreal.ButtonStyle(); n, h, p = brushes or (round_brush(NONE, 4), round_brush(hover, 4), round_brush(tuple(v * 0.7 for v in hover[:3]) + (1,), 4))
    for a, x in (('normal', n), ('hovered', h), ('pressed', p)): st.set_editor_property(a, x)
    w = b.add('Button', name, parent, True, widget_style=st); w.set_editor_property('is_focusable', False)
    if s is not None: t = b.text(name + 'Text', w, s, size, c, face, var=True, exact=True); slot(t, pad, h=getattr(HA, f'H_ALIGN_{align}'), v=VA.V_ALIGN_CENTER)
    return w
def panel(b, name, parent, brush, var=False, pad=(0, 0, 0, 0)): w = b.add('Border', name, parent, var, background=brush); w.set_editor_property('padding', unreal.Margin(*pad)); return w
for n in ('WBP_Menu', 'WBP_Row'):
    if EAL.does_asset_exist(f'{UI}/{n}'): EAL.delete_asset(f'{UI}/{n}')
unreal.SystemLibrary.collect_garbage()
vis = lambda c, on='SelfHitTestInvisible': f'(select `bool` {c} :`false` "Collapsed" :`true` "{on}" :!type `ESlateVisibility Enum`)'; colour = lambda c: f'(struct :`R` {c[0]:.4f} :`G` {c[1]:.4f} :`B` {c[2]:.4f} :`A` {c[3]:.4f})'; tint = lambda cond, a, c: f'(`KismetMathLibrary.SelectColor` {colour(a)} {colour(c)} {cond})'; words = lambda v: f'(`KismetTextLibrary.Conv_StringToText` {v})'
def glue(*a): return a[0] if len(a) == 1 else f'(`KismetStringLibrary.Concat_StrStr` {a[0]} {glue(*a[1:])})'
num = lambda v: f'(`KismetStringLibrary.Conv_IntToString` {v})'; put = lambda w, v: f'(`TextBlock.SetText` (`self.{w}`) {words(v)})'; see = lambda w, c, on='SelfHitTestInvisible': f'(`Widget.SetVisibility` (`self.{w}`) {vis(c, on)})'; ink = lambda w, c: f'(`TextBlock.SetColorAndOpacity` (`self.{w}`) (`KismetMathLibrary.Conv_ColorToLinearColor` (`KismetMathLibrary.Conv_LinearColorToColor` {c} true)))'

# ---- one line of a page
r = Wbp('WBP_Row'); size = r.add('SizeBox', 'Root'); size.set_height_override(53); stack = r.add('VerticalBox', 'Stack', size)
back = slot(panel(r, 'Back', stack, round_brush(PURE, 0), True), fill=True); back.set_editor_property('brush_color', col(NONE)); line = r.add('HorizontalBox', 'Line', back); mid = VA.V_ALIGN_CENTER
b = r.add('SizeBox', 'MarkBox', line); b.set_width_override(10); slot(b, v=VA.V_ALIGN_FILL); mark = panel(r, 'Mark', b, round_brush(RED, 0), True); mark.set_editor_property('visibility', unreal.SlateVisibility.HIDDEN)
slot(r.text('Label', line, '', 19, INKY, 'Regular', True, exact=True), (43, 0, 8, 2), True, mid)
slot(flat(r, 'Less', line, '‹', 24, RED, hover=hx('#F6D7D0'), pad=(16, 0, 16, 4)), v=mid); b = slot(r.add('SizeBox', 'ValueBox', line, True), v=mid); b.set_width_override(178); r.text('Value', b, '', 19, INKY, 'Regular', True, exact=True, justification=unreal.TextJustify.CENTER); slot(flat(r, 'More', line, '›', 24, RED, hover=hx('#F6D7D0'), pad=(16, 0, 16, 4)), v=mid)
b = slot(r.add('SizeBox', 'CostBox', line, True), v=mid); b.set_width_override(112); r.text('Cost', b, '', 15, GREY, 'Regular', True, exact=True, justification=unreal.TextJustify.RIGHT)
CAP = (round_brush(PURE, 5, INKY, 2.4), round_brush(hx('#FBE4DF'), 5, RED, 2.4), round_brush(hx('#F6D7D0'), 5, RED, 2.4))
for n, w in (('KeyA', 150), ('KeyB', 116)): b = slot(r.add('SizeBox', n + 'Box', line, True), (10, 0, 0, 0), v=mid); b.set_min_desired_width(w); b.set_height_override(39); flat(r, n, b, '', 16, INKY, brushes=CAP, pad=(12, 0, 12, 2), align='CENTER')
b = r.add('SizeBox', 'End', line); b.set_width_override(38); b = r.add('SizeBox', 'RuleBox', stack); b.set_height_override(1); slot(b, (53, 0, 38, 0)); panel(r, 'Rule', b, round_brush(RULE, 0))
bpcall(r, 'AddVariable', variableName='Asked', typeName='Integer')
for g in ('Show', 'Light'): bpcall(r, 'AddFunctionGraph', graphName=g)
r.write(f'''
(fn `Show`
  (params (Kind :type Integer) (Name :type String) (Now :type String) (Price :type String) (A :type String) (B :type String))
  ; 0: a setting with two arrows, 1: an action with its key and its gamepad button, 2: a heading
  {put('Label', 'Name')} {put('Value', 'Now')} {put('Cost', 'Price')} {put('KeyAText', 'A')} {put('KeyBText', 'B')}
  {see('Less', '(== Kind 0)', 'Visible')} {see('More', '(== Kind 0)', 'Visible')} {see('ValueBox', '(== Kind 0)')} {see('CostBox', '(== Kind 0)')} {see('KeyABox', '(== Kind 1)')} {see('KeyBBox', '(== Kind 1)')})
(fn `Light`
  (params (On :type Boolean) (Busy :type Boolean) (Clash :type Boolean))
  ; the line under the mouse is white with a red mark. Busy: it waits for a new key. Clash: two actions share its key
  (`Border.SetBrushColor` (`self.Back`) {tint('On', PURE, NONE)}) (`Widget.SetVisibility` (`self.Mark`) (select `bool` On :`false` "Hidden" :`true` "HitTestInvisible" :!type `ESlateVisibility Enum`))
  (`Button.SetBackgroundColor` (`self.KeyA`) {tint('Busy', hx('#FF8A75'), PURE)}) (`TextBlock.SetColorAndOpacity` (`self.KeyAText`) (make `SlateColor` :`SpecifiedColor` {tint('Clash', RED, INKY)})))
'''); r.write('(event `self.Less.OnClicked` (set `self.Asked` 1))\n(event `self.More.OnClicked` (set `self.Asked` 2))\n(event `self.KeyA.OnClicked` (set `self.Asked` 3))\n(event `self.KeyB.OnClicked` (set `self.Asked` 4))'); r.done()

# ---- the menu
m = Wbp('WBP_Menu'); root = m.add('CanvasPanel', 'Root')
# the picture from before the last change, cut at the white line
cut = m.place(m.add('CanvasPanel', 'Cut', root, True, clipping=unreal.WidgetClipping.CLIP_TO_BOUNDS, visibility=COLLAPSED), (0, 0), (PW, BH), (600, 989)); m.place(m.add('Image', 'Old', cut, True, visibility=SHOWN), (0, 0), (-PW, -BH), (1920, 1080))
SPOTS = (('lamps', (166, -57.8, 82.3), (-120, -190)), ('graphics', (112, -22, 116), (-150, -240)), ('camera', (28, -20, 142), (-30, -250)), ('control', (33, -88, 124), (40, -260)), ('sound', (-160, -74, 100), (70, -200)), ('drive', (110, -84, 38.5), (-120, 190))) # part of the car, where it is (cm), where its sign stands from there
marks = m.place(m.add('CanvasPanel', 'Marks', root, True), (0, 0, 1, 1), (0, 0, 0, 0))
for i in range(len(SPOTS)): m.place(m.add('Image', f'Way{i}', marks, True, brush=round_brush(PURE, 0), visibility=SHOWN), (0, 0), (0, 0), (100, 4), pivot=(0, 0.5)).set_render_transform_pivot(unreal.Vector2D(0, 0.5))
for i, (sec, _, _) in enumerate(SPOTS):
    m.place(m.add('Image', f'Dot{i}', marks, True, brush=round_brush(PURE, 11, INKY, 4), visibility=SHOWN), (0, 0), (0, 0), (22, 22), pivot=(0.5, 0.5))
    w = flat(m, f'Sign{i}', marks, '', 20, INKY, brushes=(round_brush(PURE, 3), round_brush(hx('#FBD9D2'), 3), round_brush(hx('#F2B9AE'), 3)), pad=(16, 7, 16, 9)); m.place(w, (0, 0), (0, 0), pivot=(0.5, 0.5), auto=True)
split = m.place(m.add('CanvasPanel', 'Split', root, True, visibility=COLLAPSED), (0, 0, 0, 1), (PW + 580, BH, 120, 0), pivot=(0.5, 0)); m.place(panel(m, 'SplitLine', split, round_brush(PURE, 0)), (0.5, 0, 0.5, 1), (0, 0, 6, 0), pivot=(0.5, 0)); w = m.place(panel(m, 'Knob', split, round_brush(PURE, 29), pad=(0, 0, 0, 4)), (0.5, 0.45), (0, 0), (58, 58), pivot=(0.5, 0.5)); slot(m.text('KnobText', w, '‹ ›', 24, INKY, 'Black', exact=True), h=HA.H_ALIGN_CENTER, v=mid)
for n, fill, c, x, p in (('Was', RED, PURE, -34, 1), ('Is', PURE, INKY, 34, 0)): w = m.place(panel(m, n + 'Tag', split, round_brush(fill, 3), pad=(16, 7, 16, 9)), (0.5, 0), (x, 26), pivot=(p, 0), auto=True); m.text(n + 'Text', w, '', 20, c, 'Bold', True, exact=True)
info = m.place(panel(m, 'Info', root, round_brush(hx('#18212D', 0.93), 4), True, (30, 18, 30, 22)), (0, 1, 1, 1), (PW + 43, -36, 53, 0), pivot=(0, 1), auto=True); info.set_editor_property('visibility', COLLAPSED); ib = m.add('VerticalBox', 'InfoBox', info); m.text('InfoName', ib, '', 23, PURE, 'Black', True, exact=True); m.text('InfoText', ib, '', 18, hx('#DCE4EC'), 'Regular', True, exact=True, auto_wrap_text=True)
# left: the page
side = m.place(panel(m, 'Side', root, round_brush(PAPER, 0), True), (0, 0, 0, 1), (0, BH, PW, 0), pivot=(0, 0)); side.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE); body = m.add('VerticalBox', 'Body', side)
slot(m.text('Title', body, '', 40, INKY, 'Black', True, exact=True), (53, 26, 38, 0)); slot(m.text('Intro', body, '', 18, GREY, 'Regular', True, exact=True, auto_wrap_text=True), (53, 0, 90, 8))
lst = slot(m.add('VerticalBox', 'List', body, True), (31, 14, 38, 0))
for n in ('Play', 'Settings', 'Test', 'Restart', 'Quit'): slot(flat(m, n, lst, '', 27, INKY, pad=(22, 9, 22, 12)), (0, 2, 0, 2))
cards = slot(m.add('VerticalBox', 'Cards', body, True), (53, 12, 38, 6))
for i in range(4):
    q = slot(panel(m, f'CardBack{i}', cards, round_brush(PURE, 4, RULE, 2.4), True), (0, 0, 0, 12)); w = flat(m, f'CardHit{i}', q, None, 0, None, brushes=(round_brush(NONE, 4), round_brush(hx('#D9381E', 0.16), 4), round_brush(hx('#D9381E', 0.3), 4))); q = m.add('HorizontalBox', f'CardLine{i}', w); slot(q, (24, 12, 24, 15), h=HA.H_ALIGN_FILL, v=mid)
    b = m.add('SizeBox', f'CardWide{i}', q); b.set_width_override(172); slot(b, v=mid); m.text(f'CardName{i}', b, '', 28, INKY, 'Black', True, exact=True); slot(m.text(f'CardNote{i}', q, '', 17, GREY, 'Regular', True, exact=True), (0, 0, 8, 0), True, mid); slot(m.text(f'CardFps{i}', q, '', 28, INKY, 'Black', True, exact=True), v=mid)
slot(flat(m, 'Measure', cards, '', 18, RED, hover=hx('#F6D7D0'), pad=(12, 5, 12, 7)), (-12, 0, 0, 0), h=HA.H_ALIGN_LEFT)
scroll = slot(m.add('ScrollBox', 'Scroll', body, True), (0, 8, 0, 0), True)
for i in range(len(SEC)): m.add('VerticalBox', f'Page{i}', scroll, True)
slot(m.add('Spacer', 'Gap', body, True), None, True); foot = slot(m.add('HorizontalBox', 'Foot', body), (53, 12, 38, 22))
for i in range(3):
    q = slot(panel(m, f'Cap{i}', foot, round_brush(INKY, 4), True, (10, 3, 10, 5)), (0 if not i else 24, 0, 8, 0), v=mid); m.text(f'CapText{i}', q, '', 15, PURE, 'Bold', True, exact=True); slot(m.text(f'CapWord{i}', foot, '', 16, GREY, 'Regular', True, exact=True), v=mid)
# top: the sections
bar = m.place(panel(m, 'Bar', root, round_brush(INKY, 0)), (0, 0, 1, 0), (0, 0, 0, BH), pivot=(0, 0)); bar.set_editor_property('visibility', unreal.SlateVisibility.VISIBLE); tabs = m.add('HorizontalBox', 'Tabs', bar); slot(tabs, (47, 0, 53, 0))
for i in range(len(SEC)): q = slot(panel(m, f'TabBack{i}', tabs, round_brush(PURE, 0), True), v=VA.V_ALIGN_FILL); q.set_editor_property('brush_color', col(NONE)); flat(m, f'Tab{i}', q, '', 24, TAB, brushes=(round_brush(NONE, 0), round_brush(hx('#FFFFFF', 0.10), 0), round_brush(hx('#FFFFFF', 0.2), 0)), pad=(24, 0, 24, 3))
slot(m.text('Rate', tabs, '', 28, PURE, 'Black', True, exact=True, justification=unreal.TextJustify.RIGHT), None, True, mid)

for k, v in {'Boolean': ('OnTest', 'English', 'Dragging', 'Clash', 'Moved'), 'Integer': ('Page', 'Sel', 'Busy', 'BusyPad', 'View', 'WasCam', 'SizeX', 'SizeY', 'SizeIndex', 'Shots', 'Best', 'Ask'), 'Float': ('FpsNow', 'Hold', 'ViewT', 'LineAt', 'Settle', 'ShotAge', 'Fov0', 'Fov1', 'Way', 'ArmBase', 'Ms', 'Wide', 'Tall', 'Unit', 'MX', 'MY', 'Money', 'Wait'), 'Vector Structure': ('At0', 'At1', 'Hub'), 'Rotator Structure': ('Turn0', 'Turn1'), 'String': ('Out',), 'Texture2D Object Reference': ('Ready', 'Before'), f'{NIVA} Object Reference': ('Niva',), f'{SAVE} Object Reference': ('Save',), f'{OPT} Object Reference': ('O',), f'Array of {ROWW} Object Reference': ('Row',), 'Array of String': ('Files',)}.items():
    for n in v: bpcall(m, 'AddVariable', variableName=n, typeName=k)
for g in ('ValueText', 'CostOf', 'KeyWord', 'Speak', 'FillRow', 'FillPage', 'Guess', 'Open', 'Close', 'CloseMenu', 'Back', 'StepWindow', 'StepSize', 'StepSet', 'SetTo', 'Apply', 'ApplyAll', 'Reset', 'Choose', 'Aim', 'MoveEye', 'MoveMarks', 'Compare', 'Catch', 'PressKeys', 'Touch', 'OtherPlace', 'Click'): bpcall(m, 'AddFunctionGraph', graphName=g)
arr = lambda n: f'(`{OPT}.{n}` (`self.O`))'; at = lambda n, i: f'(`KismetArrayLibrary.Array_Get` {arr(n)} {i})'; own = lambda n, i: f'(`KismetArrayLibrary.Array_Get` (`{SAVE}.{n}` (`self.Save`)) {i})'; setown = lambda n, i, v: f'(`KismetArrayLibrary.Array_Set` (`{SAVE}.{n}` (`self.Save`)) {i} {v} true)'
lng = lambda n, i: f'(select `bool` (`self.English`) :`true` {at(n + "En", i)} :`false` {at(n + "Az", i)})'; W = lambda k: lng('Word', WORD[k]); val = lambda k: own('V', SET[k]); N = lambda n: f'(`{NIVA}.{n}` (`self.Niva`))'; setn = lambda n, v: f'(set `{NIVA}.{n}` (`self.Niva`) {v})'; D_ = N('Driver'); setd = lambda n, v: f'(set `{DRIVER}.{n}` {D_} {v})'
GUS = '(`GameUserSettings.GetGameUserSettings`)'; PC = '(`GameplayStatics.GetPlayerController` 0)'; cam = N('MapCamera'); valid = lambda x: f'(`KismetSystemLibrary.IsValid` {x})'; run = lambda t: f'(`KismetSystemLibrary.ExecuteConsoleCommand` {t} null)'; pct = lambda k: f'(* 0.01 {I(val(k))})'; yes = lambda k: f'(== {val(k)} 1)'; v2 = lambda x, y: f'(`KismetMathLibrary.MakeVector2D` {x} {y})'
GROUPS = dict(Shadow='ShadowQuality', Light='GlobalIlluminationQuality', Reflect='ReflectionQuality', Effect='VisualEffectQuality', Post='PostProcessingQuality', Smooth='AntiAliasingQuality', Texture='TextureQuality', Trees='FoliageQuality'); LEVELS = [*GROUPS]; LIMITS = [30, 60, 75, 90, 120, 144, 165, 240, 0]
exec(open('D:/SnowCar/unreal/py/menu_logic.py', encoding='utf8').read())
m.done(); c = unreal.get_default_object(unreal.load_object(None, f'{MENU}.WBP_Menu_C')); c.set_editor_property('O', EAL.load_asset(f'{UI}/DA_Options')); EAL.save_loaded_asset(EAL.load_asset(MENU), False); print('menu', c.get_editor_property('O'))
print('OK')
