# The graphs of WBP_Menu. menu.py runs this text after it has made the widgets; the short words (W, val, own, setn ...) are explained there.
# Mode: 0 the pause, 1 the start screen, 2 the preparing screen, 3 leaving: the world is drawn again behind the menu, then the menu fades. Page: -1 the front, 0 the overall quality, 1 and more the sections.
PAGE = {s: i + 1 for s, i in SECT.items()}; NROW = 'KismetArrayLibrary.Array_Length'; nrows = f'(`{NROW}` {arr("RowRef")})'; PICKS = ('Place', 'Time', 'Sky'); NIX = '""'; CALM_FPS = 120 # the menu itself needs no more
hit = lambda k: f'(`PlayerController.WasInputKeyJustPressed` {PC} "{k}")'; held = lambda k: f'(`PlayerController.IsInputKeyDown` {PC} "{k}")'; anyof = lambda f, *k: '(or ' + ' '.join(f(x) for x in k) + ')'
UPK, DNK, LFK, RTK = ('Up', 'Gamepad_DPad_Up'), ('Down', 'Gamepad_DPad_Down'), ('Left', 'Gamepad_DPad_Left'), ('Right', 'Gamepad_DPad_Right'); GOK = ('Enter', 'Gamepad_FaceButton_Bottom')
SHARP = lambda q: f'(`KismetMathLibrary.Min` 75 (+ 50 (* 10 {q})))' # the render scale that belongs to an overall quality: 50, 60, 70, 75
clampi = lambda v, lo, hi: f'(`KismetMathLibrary.Clamp` {v} {lo} {hi})'; rnd = lambda v: f'(`KismetMathLibrary.Round` {v})'; sky = lambda: f'(cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C") :!pure true)'; cam_to = lambda i: setn('CamIndex', str(i)) + f' (`{NIVA}.ApplyCamera` (`self.Niva`))'
S_ = GUS
m.write(f'''
(fn `ValueText`
  (params (Which :type Integer))
  (returns (Text :type String))
  ; what a setting says now
  (if (== Which {SET['Size']}) (set `self.Out` {glue(num('(`self.SizeX`)'), '" × "', num('(`self.SizeY`)'))})
    (elif (>= {at('SetCount', 'Which')} 0) (set `self.Out` {lng('Name', f"(+ {at('SetFirst', 'Which')} {own('V', 'Which')})")})
      (else (set `self.Out` {glue(num(own('V', 'Which')), at('SetSuffix', 'Which'))}))))
  (return (`self.Out`)))
(fn `KeyWord`
  (params (Key :type Integer))
  (returns (Text :type String))
  (set `self.Out` {lng('Key', 'Key')})
  (return (`self.Out`)))
(fn `CostOf`
  (params (Which :type Integer) (Value :type Integer))
  (returns (Milliseconds :type Float))
  ; how much longer a frame takes than with the lowest step of this setting, as cost.mjs measured it
  (set `self.Money` 0.0)
  (if (>= {at('SetCost', 'Which')} 0) (set `self.Money` {at('Costs', f"(+ {at('SetCost', 'Which')} (`KismetMathLibrary.Divide_IntInt` (- Value {at('SetLo', 'Which')}) {at('SetStep', 'Which')}))")}))
  (return (`self.Money`)))
(fn `Total`
  (returns (Milliseconds :type Float))
  ; what all settings together cost now
  (set `self.Sum` 0.0) (for _i (range {len(S)}) (bind _c (`self.CostOf` _i {own('V', '_i')})) (set `self.Sum` (+ (`self.Sum`) _c)))
  (return (`self.Sum`)))
(fn `Know`
  (params (Fps :type Float))
  ; how fast the game itself ran just before the menu opened. The menu's own speed says nothing about it. Bare: a frame without what the settings cost
  (set `self.Known` (> Fps 5.0)) (bind _all (`self.Total`)) (if (`self.Known`) (set `self.Bare` (`KismetMathLibrary.FMax` 0.5 (- (/ 1000.0 Fps) _all))) {setown('V', SET['Fps'], rnd('Fps'))}))
(fn `Guess`
  (params (Level :type Integer))
  (returns (Frames :type Integer))
  ; the frame rate this quality would give, from the frame rate of the game with the settings of now
  (set `self.Ms` (/ 1000.0 (`KismetMathLibrary.FMax` 5.0 (`self.FpsNow`))))
  {' '.join(f'(bind _a{i} (`self.CostOf` {SET[g]} Level)) (set `self.Ms` (+ (`self.Ms`) _a{i})) (bind _b{i} (`self.CostOf` {SET[g]} {val(g)})) (set `self.Ms` (- (`self.Ms`) _b{i}))' for i, g in enumerate(LEVELS))}
  (bind _as (`self.CostOf` {SET['Scale']} {SHARP('Level')})) (set `self.Ms` (+ (`self.Ms`) _as)) (bind _bs (`self.CostOf` {SET['Scale']} {val('Scale')})) (set `self.Ms` (- (`self.Ms`) _bs))
  (return {rnd('(/ 1000.0 (`KismetMathLibrary.FMax` 1.5 (`self.Ms`)))')}))
(fn `Click`
  (`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/S_Switch.S_Switch" (* 0.5 {pct('Volume')} {pct('VolMenu')})))
(fn `Keep`
  (`GameplayStatics.SaveGameToSlot` (`self.Save`) "SnowCar" 0))
(fn `Rest`
  (params (On :type Boolean))
  ; while the menu covers everything the world is not drawn and the graphics card rests
  (set `self.Resting` On) (`GameplayStatics.SetEnableWorldRendering` (not On))
  {run(glue('"t.MaxFPS "', f'(select `bool` On :`true` "{CALM_FPS}" :`false` ' + num(f'(select `int` {val("Limit")} ' + ' '.join(f':`{i}` {v}' for i, v in enumerate(LIMITS)) + ')') + ')'))})
(fn `Hand`
  (params (On :type Boolean))
  ; the mouse belongs to the menu or to the game
  (if On (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` {PC} self "DoNotLock" false false) (else (`WidgetBlueprintLibrary.SetInputMode_GameOnly` {PC} false))) (set `PlayerController.bShowMouseCursor` {PC} (and On (< (`self.Mode`) 2))))
''')
m.write(f'''
(fn `FillRow`
  (params (R :type Integer))
  (bind _w (`KismetArrayLibrary.Array_Get` (`self.Row`) R)) (bind _ref {at('RowRef', 'R')})
  (switch `int` {at('RowKind', 'R')}
    (:`0`
      (bind _text (`self.ValueText` _ref)) (bind _cost (`self.CostOf` _ref {own('V', '_ref')}))
      (set `self.Ms` (/ 1000.0 (`KismetMathLibrary.FMax` 5.0 (`self.FpsNow`))))
      (set `self.Gain` (- (/ 1000.0 (`KismetMathLibrary.FMax` 1.5 (- (`self.Ms`) _cost))) (`self.FpsNow`)))
      (`{ROWW}.Show` _w 0 {lng('Set', '_ref')} _text (select `bool` (and (`self.Known`) (> (`self.Gain`) 0.6)) :`true` {glue('"−"', num(rnd('(`self.Gain`)')), '" FPS"')} :`false` "") "" ""))
    (:`1`
      (bind _a (`self.KeyWord` {own('K', '_ref')})) (bind _b (`self.KeyWord` {own('P', '_ref')}))
      (`{ROWW}.Show` _w 1 {lng('Act', '_ref')} "" "" (select `bool` (== _ref (`self.Busy`)) :`true` {W('press')} :`false` _a) _b))
    (:`2` (`{ROWW}.Show` _w 2 {lng('Word', '_ref')} "" "" "" ""))))
(fn `FillPicks`
  {' '.join(f"(bind _t{i} (`self.ValueText` {SET[k]})) (`{ROWW}.Show` (`KismetArrayLibrary.Array_Get` (`self.Pick`) {i}) 3 {lng('Set', SET[k])} _t{i} {NIX} {NIX} {NIX})" for i, k in enumerate(PICKS))})
(fn `FillPage`
  (bind _all (`self.Total`)) (set `self.FpsNow` {sf('(/ 1000.0 (`KismetMathLibrary.FMax` 1.5 (+ (`self.Bare`) _all)))', '0.0', '(`self.Known`)')})
  (if (> (`self.Page`) 0)
    (for _r (range {nrows}) (if (== {at('RowSec', '_r')} (- (`self.Page`) 1)) (`self.FillRow` _r)))
    (elif (< (`self.Page`) 0) (if (== (`self.Mode`) 1) (`self.FillPicks`))
      (else
      (set `self.Best` -1)
      {' '.join(f"""(bind _g{i} (`self.Guess` {i})) (if (and (`self.Known`) (>= _g{i} 90)) (set `self.Best` {i})) {put(f'CardFps{i}', f'(select `bool` (`self.Known`) :`true` {glue(num(f"_g{i}"), chr(34) + " FPS" + chr(34))} :`false` "")')}
      (`Border.SetBrushColor` (`self.CardBack{i}`) {tint(f'(== {val("Preset")} {i})', AMBER, glass(0.08))}) {paint(f'CardName{i}', tint(f'(== {val("Preset")} {i})', DARK, ICE))} {paint(f'CardFps{i}', tint(f'(== {val("Preset")} {i})', DARK, ICE))} {paint(f'CardNote{i}', tint(f'(== {val("Preset")} {i})', DARK, MUTE))}""" for i in range(4))}
      {' '.join(put(f'CardNote{i}', f'(select `bool` (== (`self.Best`) {i}) :`true` {W("fits")} :`false` {W(k)})') for i, k in enumerate(('low', 'medium', 'high', 'ultra')))}))))
(fn `Speak`
  ; every word that stands still, in the chosen language
  {put('Tab0Text', W('quality'))} {' '.join(put(f'Tab{i + 1}Text', lng('Sec', i)) for i in range(len(SEC)))} {put('Settled', W('settings'))} {put('Intro', W('intro'))}
  {put('PlayText', f'(select `bool` (== (`self.Mode`) 1) :`true` {W("start")} :`false` {W("play")})')} {put('SettingsText', W('settings'))} {put('RestartText', W('restart'))} {put('QuitText', W('quit'))} {put('TestText', f'(select `bool` (`self.OnTest`) :`true` {W("valley")} :`false` {W("test")})')}
  {' '.join(put(f'CardName{i}', lng('Name', f'(+ {i} {at("SetFirst", SET["Preset"])})')) for i in range(4))} {put('MeasureText', W('measure'))} {put('PrepTitle', W('preparing'))} {put('TipName', W('tip'))}
  (if {valid('(`self.Niva`)')} {setn('English', '(`self.English`)')}))
''')
# ---- what every setting does
per = lambda k: f'(* 0.01 {I(val(k))})'; HEADK = {'HeadUp': (0.0, 0.5, 1.0, 2.1), 'HeadSide': (0.0, 0.5, 1.0, 3.0), 'HeadLean': (0.0, 0.5, 1.0, 1.8), 'HeadHit': (0.0, 0.5, 1.0, 1.6)}
head = lambda k: setd(k, f'(* {per(k)} (select `int` {val("Head")} ' + ' '.join(f':`{i}` {v}' for i, v in enumerate(HEADK[k])) + '))'); weigh = lambda n, v: f'(set `PostProcessComponent.BlendWeight` (`{WX}.{n}` (cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C") :!pure true)) {v})'
DO = {'Lang': f'(set `self.English` {yes("Lang")}) (`self.Speak`)', 'Mouse': setd('MouseSpeed', per('Mouse')), 'MouseFlip': setd('MouseWay', sf('-1.0', '1.0', yes('MouseFlip'))),
  'FovIn': f'(`CameraComponent.SetFieldOfView` {N("CabinCamera")} {I(val("FovIn"))})', 'FovOut': f'(`CameraComponent.SetFieldOfView` (links {N("BackCamera")} {N("FrontCamera")}) {I(val("FovOut"))})',
  'Arm': f'(if (< (`self.ArmBase`) 1.0) (set `self.ArmBase` (`SpringArmComponent.TargetArmLength` {N("BackSpringArm")}))) (set `SpringArmComponent.TargetArmLength` {N("BackSpringArm")} (* (`self.ArmBase`) {per("Arm")}))', 'Seat': setd('SeatUp', I(val('Seat'))),
  'Head': ' '.join(head(k) for k in HEADK), **{k: head(k) for k in HEADK}, 'Scale': f'(`GameUserSettings.SetResolutionScaleValueEx` {S_} {I(val("Scale"))})', **{k: f'(`GameUserSettings.Set{p}` {S_} {val(k)})' for k, p in GROUPS.items()},
  'Mirrors': setn('MirrorMode', f'(- 2 {val("Mirrors")})'), 'Snow': setn('SimpleSnow', f'(== {val("Snow")} 0)'), 'Blur': weigh('PostStill', sf('1.0', '0.0', f'(== {val("Blur")} 0)')) + weigh('PostSwift', sf('1.0', '0.0', f'(== {val("Blur")} 2)')), 'Bloom': weigh('PostDull', sf('1.0', '0.0', f'(== {val("Bloom")} 0)')) + weigh('PostGlow', sf('1.0', '0.0', f'(== {val("Bloom")} 2)')),
  'Gearbox': setn('ManualGears', yes('Gearbox')) + setn('ManualTime', '99.0'), 'Power': setn('EnginePower', sf('265.0', '150.0', yes('Power'))), 'Stick': setn('NoHole', f'(== {val("Stick")} 0)'), 'Grip': setd('GripStyle', val('Grip')), 'Glove': setd('GloveColor', val('Glove')) + f'(`{DRIVER}.ApplyGlove` {D_})',
  'Wiper': setn('WipeMode', f'(select `bool` {yes("Wiper")} :`true` 0 :`false` 2)'), 'LookBack': setd('LookBack', yes('LookBack')), 'Abs': setn('Abs', yes('Abs')), 'Belt': setn('BeltBell', yes('Belt')), 'SideLamps': setn('SideLamps', yes('SideLamps')), 'AutoLamps': setn('AutoLamps', yes('AutoLamps')) + setn('AutoDark', '(!= ' + N('Beam') + ' 0)'), 'LampTone': f'(`{NIVA}.ToneLamps` (`self.Niva`) {yes("LampTone")})', 'LampPower': setn('LampScale', per('LampPower')) + f'(`{NIVA}.MoveLamps` (`self.Niva`) 0.0)',
  'Limit': f'(`GameUserSettings.SetFrameRateLimit` {S_} (select `int` {val("Limit")} ' + ' '.join(f':`{i}` {float(v)}' for i, v in enumerate(LIMITS)) + '))', 'Sync': f'(`GameUserSettings.SetVSyncEnabled` {S_} {yes("Sync")})', 'Bright': weigh('PostLight', clamp(f'(* 0.025 (- {I(val("Bright"))} 100.0))', '0.0', '1.0')) + weigh('PostDark', clamp(f'(* 0.025 (- 100.0 {I(val("Bright"))}))', '0.0', '1.0')),
  'Volume': setn('Volume', per('Volume')), 'VolEngine': setn('VolE', per('VolEngine')), 'VolTyre': setn('VolT', per('VolTyre')), 'VolWind': setn('VolW', per('VolWind')), 'VolSignal': setn('VolS', per('VolSignal')), 'VolRadio': setn('VolR', per('VolRadio'))}
unknown = set(DO) - set(SET); assert not unknown, unknown
HERE = {'Units', 'Hud', 'MiniMap', 'Hints', 'SteerSpeed', 'SteerBack', 'Pedals', 'Pad', 'PadZone', 'Preset', 'Window', 'Size', 'ShowFps', 'VolMenu', 'Near', 'Place', 'Time', 'Sky', 'Fps'} # read by the controller itself, or done by StepSet
silent = set(SET) - set(DO) - HERE; assert not silent, f'settings that do nothing: {silent}'
m.write(f'''
(fn `Apply`
  (params (Which :type Integer))
  ; puts one setting into the game
  (if (and {valid('(`self.Niva`)')} {valid(D_)}) (switch `int` Which {' '.join(f'(:`{i}` {DO.get(s["id"], "_")})' for i, s in enumerate(S))} (:`Default` _))))
(fn `ApplyAll`
  (for _i (range {len(S)}) (`self.Apply` _i))
  (`GameUserSettings.ApplyNonResolutionSettings` {S_})
  ; the player's frame limit has just been set, the resting menu needs its own
  (if (`self.Resting`) (`self.Rest` true)))
(fn `SetTo`
  (params (Which :type Integer) (Value :type Integer))
  {setown('V', 'Which', 'Value')}
  ; the overall quality moves the rows below it, and a row moved alone makes it a mixture of one's own
  (if (and (== Which {SET['Preset']}) (< Value 4))
    {' '.join(setown('V', SET[g], 'Value') + f' (`self.Apply` {SET[g]})' for g in LEVELS)}
    {setown('V', SET['Mirrors'], '(select `bool` (== Value 0) :`true` 1 :`false` 2)')} {setown('V', SET['Snow'], '(select `bool` (== Value 0) :`true` 0 :`false` 1)')} (`self.Apply` {SET['Mirrors']}) (`self.Apply` {SET['Snow']}) {setown('V', SET['Scale'], SHARP('Value'))} (`self.Apply` {SET['Scale']}))
  (if (or (== Which {SET['Scale']}) {' '.join(f'(== Which {SET[g]})' for g in LEVELS)}) {setown('V', SET['Preset'], f"(select `bool` (and (== {val('Scale')} {SHARP(val(LEVELS[0]))}) {' '.join(f'(== {val(g)} {val(LEVELS[0])})' for g in LEVELS[1:])}) :`true` {val(LEVELS[0])} :`false` 4)")})
  (`self.Apply` Which)
  (if (or (== {at('SetSec', 'Which')} {SECT['graphics']}) (== {at('SetSec', 'Which')} {SECT['screen']}))
    (`GameUserSettings.ApplyNonResolutionSettings` {S_}) (`GameUserSettings.SaveSettings` {S_}) (if (`self.Resting`) (`self.Rest` true)))
  (`self.Keep`))
(fn `StepWindow`
  (`GameUserSettings.SetFullscreenMode` {S_} (select `EWindowMode` (`GameUserSettings.GetFullscreenMode` {S_}) :`Fullscreen` "WindowedFullscreen" :`WindowedFullscreen` "Windowed" :`Windowed` "Fullscreen" :!type `EWindowMode Enum`))
  {setown('V', SET['Window'], f"(select `EWindowMode` (`GameUserSettings.GetFullscreenMode` {S_}) :`Fullscreen` 0 :`WindowedFullscreen` 1 :`Windowed` 2)")} (`GameUserSettings.ApplyResolutionSettings` {S_} false) (`GameUserSettings.SaveSettings` {S_}))
(fn `StepSize`
  (params (Dir :type Integer))
  (bind (_list _ok) (`KismetSystemLibrary.GetSupportedFullscreenResolutions`)) (bind _last (- (`{NROW}` _list) 1)) (set `self.SizeIndex` _last)
  (for (_r _i) _list (bind (_rx _ry) (break `IntPoint` _r)) (if (and (== _rx (`self.SizeX`)) (== _ry (`self.SizeY`))) (set `self.SizeIndex` _i)))
  (set `self.SizeIndex` {clampi('(+ Dir (`self.SizeIndex`))', '0', '_last')}) (bind _pick (`KismetArrayLibrary.Array_Get` _list (`self.SizeIndex`))) (bind (_nx _ny) (break `IntPoint` _pick))
  (`GameUserSettings.SetScreenResolution` {S_} _pick) (`GameUserSettings.ApplyResolutionSettings` {S_} false) (`GameUserSettings.SaveSettings` {S_}) (set `self.SizeX` _nx) (set `self.SizeY` _ny))
(fn `StepSet`
  (params (Which :type Integer) (Dir :type Integer))
  (`self.Click`)
  (if (== Which {SET['Window']}) (`self.StepWindow`)
    (elif (== Which {SET['Size']}) (`self.StepSize` Dir)
      (else (bind _most (select `bool` (== Which {SET['Preset']}) :`true` 3 :`false` {at('SetHi', 'Which')}))
        ; two choices take turns, longer lists end at their ends
        (`self.SetTo` Which (select `bool` (== {at('SetCount', 'Which')} 2) :`true` (- 1 {own('V', 'Which')}) :`false` {clampi(f"(+ {own('V', 'Which')} (* Dir {at('SetStep', 'Which')}))", at('SetLo', 'Which'), '_most')})))))
  (`self.FillPage`))
(fn `Reset`
  ; the first values of the open section, for the keys too
  (if (> (`self.Page`) 0) (`self.Click`)
    (for _i (range {len(S)}) (if (and (== {at('SetSec', '_i')} (- (`self.Page`) 1)) (!= _i {SET['Window']}) (!= _i {SET['Size']})) (`self.SetTo` _i {at('SetDef', '_i')})))
    (if (== (`self.Page`) {PAGE['control']}) (for _a (range {len(A)}) {setown('K', '_a', at('ActKey', '_a'))} {setown('P', '_a', at('ActPad', '_a'))}) (`GameplayStatics.SaveGameToSlot` (`self.Save`) "SnowCar" 0))
    (`self.FillPage`)))
(fn `Choose`
  ; measures the computer and takes what fits
  (`self.Click`) (`GameUserSettings.RunHardwareBenchmark` {S_} 10 1.0 1.0) (`GameUserSettings.ApplyHardwareBenchmarkResults` {S_})
  (`self.SetTo` {SET['Preset']} {clampi(f'(`GameUserSettings.GetShadowQuality` {S_})', '0', '3')}) (`self.FillPage`))
''')
m.write(f'''
(fn `Open`
  (params (To :type Integer))
  (set `self.Page` To) (set `self.Sel` (select `bool` (and (< To 0) (== (`self.Mode`) 1)) :`true` 0 :`false` -1)) (set `self.Busy` -1) (set `self.Hold` 0.0)
  {see('Front', '(and (< To 0) (< (`self.Mode`) 2))')} {see('Sheet', '(and (>= To 0) (< (`self.Mode`) 2))')} {see('Shade', '(and (>= To 0) (< (`self.Mode`) 2))', 'Visible')} {see('Prep', '(== (`self.Mode`) 2)', 'HitTestInvisible')} {see('Foot', '(< (`self.Mode`) 2)', 'HitTestInvisible')}
  {see('Picks', '(== (`self.Mode`) 1)')} {see('TestBack', '(== (`self.Mode`) 0)')} {see('RestartBack', '(== (`self.Mode`) 0)')}
  {' '.join(f"(`Border.SetBrushColor` (`self.TabBack{i}`) {tint(f'(== To {i})', AMBER, NONE)}) {paint(f'Tab{i}Text', tint(f'(== To {i})', DARK, ICE))}" for i in range(len(SEC) + 1))}
  {put('Title', f'(select `bool` (> To 0) :`true` {lng("Sec", clampi("(- To 1)", 0, len(SEC) - 1))} :`false` {W("quality")})')}
  {see('Cards', '(== To 0)')} {see('Scroll', '(> To 0)', 'Visible')} {' '.join(see(f'Page{i}', f'(== To {i + 1})') for i in range(len(SEC)))} (`ScrollBox.ScrollToStart` (`self.Scroll`))
  ; the line of keys at the bottom
  {put('CapText0', '(select `bool` (> To 0) :`true` "‹ ›" :`false` "Enter")')} {put('CapWord0', f'(select `bool` (== To {PAGE["control"]}) :`true` {W("pickkey")} :`false` (select `bool` (> To 0) :`true` {W("change")} :`false` {W("choose")}))')}
  {put('CapText1', '"Q  E"')} {put('CapWord1', W('section'))} {put('CapText2', '"R"')} {put('CapWord2', W('reset'))} {put('CapText3', '"Esc"')} {put('CapWord3', f'(select `bool` (< To 0) :`true` {W("togame")} :`false` {W("back")})')}
  {see('Cap1', '(>= To 0)')} {see('CapWord1', '(>= To 0)')} {see('Cap2', '(> To 0)')} {see('CapWord2', '(> To 0)')} {see('Cap3', '(or (>= To 0) (== (`self.Mode`) 0))')} {see('CapWord3', '(or (>= To 0) (== (`self.Mode`) 0))')}
  {put('InfoName', '""')} {put('InfoText', f'(select `bool` (== To {PAGE["control"]}) :`true` {W("keyhelp")} :`false` "")')}
  (`self.FillPage`))
(fn `Back`
  ; Esc: one step back, at the end into the game. The start screen has nothing behind it
  (if (< (`self.Mode`) 2)
    (if (>= (`self.Busy`) 0) (set `self.Busy` -1) (`self.FillPage`)
      (elif (>= (`self.Page`) 0) (`self.Open` -1) (elif (== (`self.Mode`) 0) (`self.CloseMenu`))))))
(fn `CloseMenu`
  ; the world is drawn again behind the menu first: its first frames are slow and nobody sees them. MoveSeen does the rest
  (if (and (`Widget.IsVisible` self) (!= (`self.Mode`) 3)) (set `self.Mode` 3) (set `self.Frames` 0) (set `self.StepAge` 0.0) (`self.Rest` false) (`self.Hand` false)))
(fn `ShowMenu`
  (params (Fps :type Float))
  ; the pause, opened by the controller. It fades in over the standing picture, then the world is no longer drawn
  (set `self.Mode` 0) (set `self.Seen` 0.0) (set `self.SeenTo` 1.0) (`Widget.SetRenderOpacity` self 0.0) (`Widget.SetVisibility` self "SelfHitTestInvisible") (`self.Hand` true) (`self.Know` Fps)
  (bind _size (`GameUserSettings.GetScreenResolution` {S_})) (bind (_sx _sy) (break `IntPoint` _size)) (set `self.SizeX` _sx) (set `self.SizeY` _sy)
  (`self.Speak`) (`self.Open` -1))
(fn `Home`
  ; the start screen, there from the first frame on
  (set `self.Mode` 1) (set `self.Seen` 1.0) (set `self.SeenTo` 1.0) (`Widget.SetRenderOpacity` self 1.0) (`Widget.SetVisibility` self "SelfHitTestInvisible") (`self.Hand` true) (`self.Rest` true) (`self.Know` {I(val('Fps'))})
  {setown('V', SET['Place'], '(select `bool` (`self.OnTest`) :`true` 1 :`false` 0)')}
  (bind _size (`GameUserSettings.GetScreenResolution` {S_})) (bind (_sx _sy) (break `IntPoint` _size)) (set `self.SizeX` _sx) (set `self.SizeY` _sy)
  (`self.Speak`) (`self.Open` -1))
(fn `Prepare`
  (params (From :type Float))
  ; covers the world until it runs smoothly. From: how full the bar already is
  (set `self.Mode` 2) (set `self.Seen` 1.0) (set `self.SeenTo` 1.0) (`Widget.SetRenderOpacity` self 1.0) (`Widget.SetVisibility` self "SelfHitTestInvisible") (`self.Hand` false)
  (set `self.Step` 0) (set `self.Frames` 0) (set `self.StepAge` 0.0) (set `self.Age` 0.0) (set `self.Calm` 0.0) (set `self.Usual` 0.016) (set `self.Bar` From) (set `self.BarTo` From) (set `self.GoTo` "") (set `self.TipAge` 0.0) (set `self.Tip` (`KismetMathLibrary.RandomIntegerInRange` 0 7))
  (bind _p (`self.ValueText` {SET['Place']})) (set `self.GoHow` _p) (bind _t (`self.ValueText` {SET['Time']})) (set `self.GoHow` {glue('(`self.GoHow`)', '"   ·   "', '_t')}) (bind _s (`self.ValueText` {SET['Sky']})) {put('PrepWhat', glue('(`self.GoHow`)', '"   ·   "', '_s'))}
  (`self.Speak`) {put('TipText', lng('Word', f'(+ {WORD["tip0"]} (`self.Tip`))'))} (`self.Open` -1))
(fn `Travel`
  (params (To :type String) (How :type String))
  ; to another map. The preparing screen is drawn first, because the picture stands still while the map loads
  (`self.Prepare` 0.0) (set `self.BarTo` 0.3) (set `self.GoTo` To) (set `self.GoHow` How) (`self.Keep`))
(fn `Start`
  (`self.Click`)
  (if (== (== {val('Place')} 1) (`self.OnTest`)) (`self.Keep`) (`self.Prepare` 0.0) (else (`self.Travel` (select `bool` (== {val('Place')} 1) :`true` "TestGround" :`false` "SnowValley") "prep"))))
(fn `OtherPlace`
  ; from the valley to the test ground and back, with the hour and the weather of now
  (bind (_s _iss) {sky()}) (if _iss {setown('V', SET['Time'], f'(select `bool` (`{WX}.WantNight` _s) :`true` 1 :`false` 0)')} {setown('V', SET['Sky'], f'(select `bool` (`{WX}.WantStorm` _s) :`true` 1 :`false` 0)')})
  {setown('V', SET['Place'], '(select `bool` (`self.OnTest`) :`true` 0 :`false` 1)')} (`self.Travel` (select `bool` (`self.OnTest`) :`true` "SnowValley" :`false` "TestGround") "prep"))
(fn `Does`
  (params (Which :type Integer))
  ; the lines of the front, by their number in ITEMS
  (switch `int` Which (:`0` (if (== (`self.Mode`) 1) (`self.Start`) (else (`self.CloseMenu`)))) (:`1` (`self.StepSet` {SET['Place']} 1)) (:`2` (`self.StepSet` {SET['Time']} 1)) (:`3` (`self.StepSet` {SET['Sky']} 1))
    (:`4` (`self.Click`) (`self.Open` 0)) (:`5` (`self.Click`) (`self.OtherPlace`)) (:`6` (`self.Click`) (`self.Travel` (select `bool` (`self.OnTest`) :`true` "TestGround" :`false` "SnowValley") "")) (:`7` (`self.Keep`) (`KismetSystemLibrary.QuitGame` {PC} "Quit" false)) (:`Default` _)))
(fn `Has`
  (params (Which :type Integer))
  (returns (Shown :type Boolean))
  (return (or (== Which 0) (== Which 4) (== Which 7) (and (== (`self.Mode`) 1) (< Which 4)) (and (== (`self.Mode`) 0) (> Which 4)))))
''')
m.write(f'''
(fn `MoveSeen`
  (params (Dt :type Float))
  ; fading in and out
  (if (== (`self.Mode`) 3)
    (set `self.Frames` (+ 1 (`self.Frames`))) (set `self.StepAge` (+ Dt (`self.StepAge`)))
    (if (and (>= (`self.Frames`) 6) (> (`self.StepAge`) 0.12) (> (`self.SeenTo`) 0.5)) (set `self.SeenTo` 0.0) (`GameplayStatics.SetGamePaused` false)))
  (if (!= (`self.Seen`) (`self.SeenTo`))
    (set `self.Seen` (`KismetMathLibrary.FInterpTo_Constant` (`self.Seen`) (`self.SeenTo`) Dt {sf('3.2', '7.0', '(== (`self.Step`) 9)')})) (`Widget.SetRenderOpacity` self (`self.Seen`))
    (if (and (== (`self.Mode`) 3) (<= (`self.Seen`) 0.0)) (set `self.Step` 0) (`Widget.SetVisibility` self "Collapsed"))
    (else (if (and (not (`self.Resting`)) (< (`self.Mode`) 2)) (`self.Rest` true)))))
(fn `MovePrep`
  (params (Dt :type Float))
  ; every view and every light is shown once behind the picture, because the graphics card stops for a moment when it sees something for the first time. Then it waits until the frames come evenly for a second
  (set `self.Frames` (+ 1 (`self.Frames`))) (set `self.StepAge` (+ Dt (`self.StepAge`))) (set `self.Age` (+ Dt (`self.Age`))) (set `self.TipAge` (+ Dt (`self.TipAge`)))
  (if (> (`self.TipAge`) 5.0) (set `self.TipAge` 0.0) (set `self.Tip` (mod (+ 1 (`self.Tip`)) 8)) {put('TipText', lng('Word', f'(+ {WORD["tip0"]} (`self.Tip`))'))})
  (if (!= (`self.GoTo`) "")
    (if (and (>= (`self.Frames`) 4) (> (`self.StepAge`) 0.2)) (`GameplayStatics.SetGamePaused` false) (bind _to (`KismetStringLibrary.Conv_StringToName` (`self.GoTo`))) (`GameplayStatics.OpenLevel` _to true (`self.GoHow`)))
    (elif {valid('(`self.Niva`)')}
      (bind _next (and (>= (`self.Frames`) 10) (> (`self.StepAge`) 0.45)))
      (bind (_s _iss) {sky()})
      (if (== (`self.Step`) 0)
        (if (>= (`self.Frames`) 3)
          ; in the first steps it storms at night with all lamps on
          (set `self.Step` 1) (set `self.Frames` 0) (set `self.StepAge` 0.0) (set `self.Age` 0.0) (set `self.BarTo` 0.45) (`self.Rest` false) (`GameplayStatics.SetGamePaused` false) {cam_to(0)} {setn('WarmLeft', '0.6')}
          (if _iss (set `{WX}.WarmLeft` _s 0.6) (set `{WX}.WantStorm` _s true) (set `{WX}.StormNow` _s 1.0) (set `{WX}.WantNight` _s true) (set `{WX}.NightNow` _s 1.0) (set `{WX}.SkyAge` _s 0.0)))
        (elif (and _next (== (`self.Step`) 1)) (set `self.Step` 2) (set `self.Frames` 0) (set `self.StepAge` 0.0) (set `self.BarTo` 0.55) {cam_to(1)}
        (elif (and _next (== (`self.Step`) 2)) (set `self.Step` 3) (set `self.Frames` 0) (set `self.StepAge` 0.0) (set `self.BarTo` 0.65) {cam_to(2)}
        (elif (and _next (== (`self.Step`) 3)) (set `self.Step` 4) (set `self.Frames` 0) (set `self.StepAge` 0.0) (set `self.Calm` 0.0) (set `self.BarTo` 0.75) {cam_to(0)}
          ; now the hour and the weather that were chosen, at once and not slowly as in the game
          (if _iss (set `{WX}.WantStorm` _s {yes('Sky')}) (set `{WX}.StormNow` _s {sf('1.0', '0.0', yes('Sky'))}) (set `{WX}.WantNight` _s {yes('Time')}) (set `{WX}.NightNow` _s {sf('1.0', '0.0', yes('Time'))}) (set `{WX}.Depth` _s 0.0) (set `{WX}.SkyAge` _s 0.0))
        (elif (== (`self.Step`) 4)
          (set `self.Calm` {sf('(+ Dt (`self.Calm`))', '0.0', '(< Dt (`KismetMathLibrary.FMax` 0.024 (* 1.6 (`self.Usual`))))')}) (set `self.BarTo` (`KismetMathLibrary.FMax` (`self.BarTo`) (+ 0.75 (* 0.25 {clamp('(`self.Calm`)', '0.0', '1.0')}))))
          (if (or (and (> (`self.Calm`) 1.0) (> (`self.StepAge`) 1.5)) (> (`self.Age`) 12.0))
            (set `self.Mode` 3) (set `self.Step` 9) (set `self.Frames` 9) (set `self.StepAge` 1.0) (`self.Apply` {SET['Volume']})))))))
      (set `self.Usual` (`KismetMathLibrary.Lerp` (`self.Usual`) Dt 0.06))))
  (set `self.Bar` (`KismetMathLibrary.FInterpTo` (`self.Bar`) (`self.BarTo`) Dt 5.0)) (`CanvasPanelSlot.SetSize` (`WidgetLayoutLibrary.SlotAsCanvasSlot` (`self.Done`)) {v2(f'(* (`self.Bar`) (- (`self.Wide`) {2 * LEFT}.0))', '5.0')}))
''')
m.write(f'''
(fn `Catch`
  (params (Dt :type Float))
  ; waits for the new key of an action. Keyboard and mouse go to the first place, the gamepad to the second
  (set `self.Hold` (+ Dt (`self.Hold`)))
  (if (> (`self.Hold`) 0.03)
    (set `self.BusyPad` -1) (if {hit('Delete')} (set `self.BusyPad` 0))
    (for _i (range 1 {len(__import__("optlist").K)}) (if (`PlayerController.WasInputKeyJustPressed` {PC} {at('KeyIs', '_i')}) (set `self.BusyPad` _i)))
    (if (>= (`self.BusyPad`) 0)
      (if {at('KeyPad', '(`self.BusyPad`)')} {setown('P', '(`self.Busy`)', '(`self.BusyPad`)')} (else {setown('K', '(`self.Busy`)', '(`self.BusyPad`)')}))
      (`self.Keep`) (`self.Click`)
      ; the same key in another action: say which
      (set `self.Out` "") (for _a (range {len(A)}) (if (and (!= _a (`self.Busy`)) (> (`self.BusyPad`) 0) (or (== {own('K', '_a')} (`self.BusyPad`)) (== {own('P', '_a')} (`self.BusyPad`)))) (set `self.Out` {lng('Act', '_a')})))
      {put('InfoText', f'(select `bool` (== (`self.Out`) "") :`true` {W("keyhelp")} :`false` {glue(W("taken"), "(`self.Out`)")})')}
      (set `self.Busy` -1) (`self.FillPage`))))
(fn `Touch`
  ; the line under the moving mouse is the chosen one: a mouse that lies still does not disturb the arrow keys. Its arrows and keys are asked here
  (if (> (`self.Page`) 0)
    (for (_w _r) (`self.Row`)
      (if (== {at('RowSec', '_r')} (- (`self.Page`) 1))
        (if (and (`self.Moved`) (< (`self.Busy`) 0) (`Widget.IsHovered` _w) (!= {at('RowKind', '_r')} 2)) (set `self.Sel` _r))
        ; kept aside, because a value that is only read is read again at every use
        (set `self.Ask` (`{ROWW}.Asked` _w))
        (if (> (`self.Ask`) 0) (set `{ROWW}.Asked` _w 0)
          (if (< (`self.Ask`) 3) (`self.StepSet` {at('RowRef', '_r')} (- (* 2 (`self.Ask`)) 3))
            (else (set `self.Sel` _r) (set `self.Busy` {at('RowRef', '_r')}) (set `self.Hold` 0.0) (`self.Click`) (`self.FillPage`))))
        (set `self.Clash` false) (if (== {at('RowKind', '_r')} 1) (for _a (range {len(A)}) (if (and (!= _a {at('RowRef', '_r')}) (> {own('K', at('RowRef', '_r'))} 0) (== {own('K', '_a')} {own('K', at('RowRef', '_r'))})) (set `self.Clash` true))))
        (`{ROWW}.Light` _w (== _r (`self.Sel`)) (and (== {at('RowKind', '_r')} 1) (== {at('RowRef', '_r')} (`self.Busy`))) (`self.Clash`))))
    (if (>= (`self.Sel`) 0)
      (if (== {at('RowKind', '(`self.Sel`)')} 0) {put('InfoName', lng('Set', at('RowRef', '(`self.Sel`)')))} {put('InfoText', lng('SetText', at('RowRef', '(`self.Sel`)')))}
        (else {put('InfoName', lng('Act', clampi(at('RowRef', '(`self.Sel`)'), 0, len(A) - 1)))} (if (>= (`self.Busy`) 0) {put('InfoText', W('presshelp'))}))))
    (elif (< (`self.Page`) 0)
      {' '.join(f'(if (and (`self.Moved`) (`Widget.IsHovered` (`self.{n}`))) (set `self.Sel` {i})) (`Border.SetBrushColor` (`self.{n}Back`) {tint(f"(== (`self.Sel`) {i})", AMBER, NONE)}) {paint(n + "Text", tint(f"(== (`self.Sel`) {i})", DARK, ICE))}' for i, n in enumerate(ITEMS) if not n.startswith('Pick'))}
      (if (== (`self.Mode`) 1) (for (_p _q) (`self.Pick`)
        (if (and (`self.Moved`) (`Widget.IsHovered` _p)) (set `self.Sel` (+ 1 _q)))
        (set `self.Ask` (`{ROWW}.Asked` _p)) (if (> (`self.Ask`) 0) (set `{ROWW}.Asked` _p 0) (`self.StepSet` (+ {SET['Place']} _q) (- (* 2 (`self.Ask`)) 3)))
        (`{ROWW}.Light` _p (== (`self.Sel`) (+ 1 _q)) false false)))
      (else (if (and (`self.Moved`) {' '.join(f'(not (`Widget.IsHovered` (`self.CardHit{i}`)))' for i in range(4))}) (set `self.Sel` -1))
        {' '.join(f'(if (and (`self.Moved`) (`Widget.IsHovered` (`self.CardHit{i}`))) (set `self.Sel` {i}))' for i in range(4))}
        {' '.join(f'(`Border.SetBrushColor` (`self.CardBack{i}`) (`KismetMathLibrary.SelectColor` {colour(AMBER)} {tint(f"(== (`self.Sel`) {i})", glass(0.22), glass(0.08))} (== {val("Preset")} {i})))' for i in range(4))}))))
(fn `PressSheet`
  (params (Down :type Integer) (Side :type Integer) (Dt :type Float))
  ; the settings by keyboard or gamepad
  (if {anyof(hit, 'Q', 'Gamepad_LeftShoulder')} (`self.Click`) (`self.Open` (select `bool` (== (`self.Page`) 0) :`true` {len(SEC)} :`false` (- (`self.Page`) 1))))
  (if {anyof(hit, 'E', 'Gamepad_RightShoulder')} (`self.Click`) (`self.Open` (select `bool` (>= (`self.Page`) {len(SEC)}) :`true` 0 :`false` (+ (`self.Page`) 1))))
  (if (> (`self.Page`) 0)
    (if {anyof(hit, 'R', 'Gamepad_FaceButton_Left')} (`self.Reset`))
    (if (!= Down 0)
      (for _i (range {nrows}) (set `self.Sel` (mod (+ (`self.Sel`) Down {nrows}) {nrows})) (if (and (== {at('RowSec', '(`self.Sel`)')} (- (`self.Page`) 1)) (!= {at('RowKind', '(`self.Sel`)')} 2)) (break)))
      (bind _found (`KismetArrayLibrary.Array_Get` (`self.Row`) (`self.Sel`))) (`ScrollBox.ScrollWidgetIntoView` :`self` (`self.Scroll`) :`WidgetToFind` _found :`AnimateScroll` true))
    (if (== Side 0) (set `self.Hold` 0.0)
      (elif (>= (`self.Sel`) 0)
        ; held down it goes on by itself
        (if (or (== (`self.Hold`) 0.0) (> (`self.Hold`) 0.45)) (if (== {at('RowKind', '(`self.Sel`)')} 0) (`self.StepSet` {at('RowRef', '(`self.Sel`)')} Side)) (if (> (`self.Hold`) 0.45) (set `self.Hold` 0.36)))
        (set `self.Hold` (+ (`self.Hold`) (`KismetMathLibrary.FMax` 0.001 Dt)))))
    (if (and {anyof(hit, *GOK)} (>= (`self.Sel`) 0)) (set `{ROWW}.Asked` (`KismetArrayLibrary.Array_Get` (`self.Row`) (`self.Sel`)) (select `bool` (== {at('RowKind', '(`self.Sel`)')} 1) :`true` 3 :`false` 2)))
    (else
      (if (!= Down 0) (set `self.Sel` (mod (+ 4 Down (`KismetMathLibrary.Max` (`self.Sel`) (select `bool` (> Down 0) :`true` -1 :`false` 0))) 4)))
      (if (and {anyof(hit, *GOK)} (>= (`self.Sel`) 0)) (`self.Click`) (`self.SetTo` {SET['Preset']} (`self.Sel`)) (`self.FillPage`)))))
(fn `PressFront`
  (params (Down :type Integer) (Side :type Integer))
  (if (!= Down 0) (for _i (range {len(ITEMS)}) (set `self.Sel` (mod (+ {len(ITEMS)} Down (`KismetMathLibrary.Max` (`self.Sel`) (select `bool` (> Down 0) :`true` -1 :`false` 0))) {len(ITEMS)})) (bind _here (`self.Has` (`self.Sel`))) (if _here (break))))
  (if (== Side 0) (set `self.Hold` 0.0) (else (if (and (== (`self.Hold`) 0.0) (>= (`self.Sel`) 1) (<= (`self.Sel`) 3)) (`self.StepSet` (+ {SET['Place'] - 1} (`self.Sel`)) Side)) (set `self.Hold` 1.0)))
  (if (and {anyof(hit, *GOK)} (>= (`self.Sel`) 0)) (`self.Does` (`self.Sel`))))
(fn `PressKeys`
  (params (Dt :type Float))
  (bind _down (- (select `bool` {anyof(hit, *DNK)} :`true` 1 :`false` 0) (select `bool` {anyof(hit, *UPK)} :`true` 1 :`false` 0)))
  (bind _side (- (select `bool` (or {anyof(held, *RTK)} {anyof(hit, *RTK)}) :`true` 1 :`false` 0) (select `bool` (or {anyof(held, *LFK)} {anyof(hit, *LFK)}) :`true` 1 :`false` 0)))
  (if (< (`self.Page`) 0) (`self.PressFront` _down _side) (else (`self.PressSheet` _down _side Dt))))
''')
assert [SET[k] - SET['Place'] for k in PICKS] == [0, 1, 2]
m.write('(event `UserWidget.Construct`\n  (set `self.Page` -1) (set `self.Busy` -1)\n' + f'''  (for _q (range 3) (bind _p (cast `{ROWW}` (`|CreateWidget` "{ROWW}.WBP_Row_C" {PC}))) (`KismetArrayLibrary.Array_Add` (`self.Pick`) _p) (`PanelWidget.AddChild` (`self.Picks`) _p))
  (for _r (range {nrows})
    (bind _w (cast `{ROWW}` (`|CreateWidget` "{ROWW}.WBP_Row_C" {PC}))) (`KismetArrayLibrary.Array_Add` (`self.Row`) _w)
    (`PanelWidget.AddChild` (select `int` {at('RowSec', '_r')} {' '.join(f':`{i}` (`self.Page{i}`)' for i in range(len(SEC)))}) _w)))
(event `UserWidget.Tick`
  (params (MyGeometry) (InDeltaTime))
  ; runs only while the menu is open, also in the pause
  (if (and (`Widget.IsVisible` self) {valid('(`self.Save`)')})
    (bind (_w _h) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetViewportSize`))) (bind _unit (`KismetMathLibrary.FMax` 0.1 (`WidgetLayoutLibrary.GetViewportScale`))) (set `self.Wide` (/ _w _unit)) (set `self.Tall` (/ _h _unit))
    (bind (_mx _my) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetMousePositionOnViewport`))) (set `self.Moved` (> (+ {ab('(- _mx (`self.MX`))')} {ab('(- _my (`self.MY`))')}) 0.5)) (set `self.MX` _mx) (set `self.MY` _my)
    (`self.MoveSeen` InDeltaTime)
    (if (== (`self.Mode`) 2) (`self.MovePrep` InDeltaTime)
      (elif (< (`self.Mode`) 2) (if (>= (`self.Busy`) 0) (`self.Catch` InDeltaTime) (else (`self.PressKeys` InDeltaTime))) (if (< (`self.Mode`) 2) (`self.Touch`))))))
''' + ''.join(f'(event `self.Tab{i}.OnClicked` (`self.Click`) (`self.Open` {i}))\n' for i in range(len(SEC) + 1)) + ''.join(f'(event `self.CardHit{i}.OnClicked` (`self.Click`) (`self.SetTo` {SET["Preset"]} {i}) (`self.FillPage`))\n' for i in range(4)) + ''.join(f'(event `self.{n}.OnClicked` (`self.Does` {i}))\n' for i, n in enumerate(ITEMS) if not n.startswith('Pick')) + '(event `self.Measure.OnClicked` (`self.Choose`))\n')
