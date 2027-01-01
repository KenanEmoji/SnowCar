# The graphs of WBP_Menu. menu.py runs this text after it has made the widgets; the short words (W, val, own, setn ...) are explained there.
PAGE = {s: i + 1 for s, i in SECT.items()}; NROW = 'KismetArrayLibrary.Array_Length'; nrows = f'(`{NROW}` {arr("RowRef")})'
hit = lambda k: f'(`PlayerController.WasInputKeyJustPressed` {PC} "{k}")'; held = lambda k: f'(`PlayerController.IsInputKeyDown` {PC} "{k}")'; anyof = lambda f, *k: '(or ' + ' '.join(f(x) for x in k) + ')'
UPK, DNK, LFK, RTK = ('Up', 'Gamepad_DPad_Up'), ('Down', 'Gamepad_DPad_Down'), ('Left', 'Gamepad_DPad_Left'), ('Right', 'Gamepad_DPad_Right')
SHARP = lambda q: f'(`KismetMathLibrary.Min` 75 (+ 50 (* 10 {q})))' # the render scale that belongs to an overall quality: 50, 60, 70, 75
clampi = lambda v, lo, hi: f'(`KismetMathLibrary.Clamp` {v} {lo} {hi})'; rnd = lambda v: f'(`KismetMathLibrary.Round` {v})'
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
(fn `Guess`
  (params (Level :type Integer))
  (returns (Frames :type Integer))
  ; the frame rate this quality would give, from the frame rate of this moment
  (set `self.Ms` (/ 1000.0 (`KismetMathLibrary.FMax` 5.0 (`self.FpsNow`))))
  {' '.join(f'(bind _a{i} (`self.CostOf` {SET[g]} Level)) (set `self.Ms` (+ (`self.Ms`) _a{i})) (bind _b{i} (`self.CostOf` {SET[g]} {val(g)})) (set `self.Ms` (- (`self.Ms`) _b{i}))' for i, g in enumerate(LEVELS))}
  (bind _as (`self.CostOf` {SET['Scale']} {SHARP('Level')})) (set `self.Ms` (+ (`self.Ms`) _as)) (bind _bs (`self.CostOf` {SET['Scale']} {val('Scale')})) (set `self.Ms` (- (`self.Ms`) _bs))
  (return {rnd('(/ 1000.0 (`KismetMathLibrary.FMax` 1.5 (`self.Ms`)))')}))
(fn `Click`
  (`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/S_Switch.S_Switch" (* 0.5 {pct('Volume')} {pct('VolMenu')})))
''')
m.write(f'''
(fn `FillRow`
  (params (R :type Integer))
  (bind _w (`KismetArrayLibrary.Array_Get` (`self.Row`) R)) (bind _ref {at('RowRef', 'R')})
  (switch `int` {at('RowKind', 'R')}
    (:`0`
      (bind _text (`self.ValueText` _ref)) (bind _cost (`self.CostOf` _ref {own('V', '_ref')}))
      (set `self.Ms` (/ 1000.0 (`KismetMathLibrary.FMax` 5.0 (`self.FpsNow`))))
      (set `self.Unit` (- (/ 1000.0 (`KismetMathLibrary.FMax` 1.5 (- (`self.Ms`) _cost))) (`self.FpsNow`)))
      (`{ROWW}.Show` _w 0 {lng('Set', '_ref')} _text (select `bool` (> (`self.Unit`) 0.6) :`true` {glue('"−"', num(rnd('(`self.Unit`)')), '" FPS"')} :`false` "") "" ""))
    (:`1`
      (bind _a (`self.KeyWord` {own('K', '_ref')})) (bind _b (`self.KeyWord` {own('P', '_ref')}))
      (`{ROWW}.Show` _w 1 {lng('Act', '_ref')} "" "" (select `bool` (== _ref (`self.Busy`)) :`true` {W('press')} :`false` _a) _b))
    (:`2` (`{ROWW}.Show` _w 2 {lng('Word', '_ref')} "" "" "" ""))))
(fn `FillPage`
  (if (> (`self.Page`) 0)
    (for _r (range {nrows}) (if (== {at('RowSec', '_r')} (- (`self.Page`) 1)) (`self.FillRow` _r)))
    (else
      (set `self.Best` 0)
      {' '.join(f"""(bind _g{i} (`self.Guess` {i})) (if (>= _g{i} 90) (set `self.Best` {i})) {put(f'CardFps{i}', glue(num(f'_g{i}'), '" FPS"'))}
      (`Border.SetBrushColor` (`self.CardBack{i}`) {tint(f'(== {val("Preset")} {i})', INKY, PAPER)}) (`TextBlock.SetColorAndOpacity` (links (`self.CardName{i}`) (`self.CardFps{i}`)) (make `SlateColor` :`SpecifiedColor` {tint(f'(== {val("Preset")} {i})', PURE, INKY)})) (`TextBlock.SetColorAndOpacity` (`self.CardNote{i}`) (make `SlateColor` :`SpecifiedColor` {tint(f'(== {val("Preset")} {i})', TAB, GREY)}))""" for i in range(4))}
      {' '.join(put(f'CardNote{i}', f'(select `bool` (== (`self.Best`) {i}) :`true` {W("fits")} :`false` {W(k)})') for i, k in enumerate(('low', 'medium', 'high', 'ultra')))})))
(fn `Speak`
  ; every word that stands still, in the chosen language
  {' '.join(put(f'Tab{i}Text', lng('Sec', i)) for i in range(len(SEC)))} {' '.join(put(f'Sign{i}Text', lng('Sec', SECT[s[0]])) for i, s in enumerate(SPOTS))}
  {put('PlayText', W('play'))} {put('SettingsText', W('settings'))} {put('RestartText', W('restart'))} {put('QuitText', W('quit'))} {put('TestText', f'(select `bool` (`self.OnTest`) :`true` {W("valley")} :`false` {W("test")})')}
  {' '.join(put(f'CardName{i}', lng('Name', f'(+ {i} {at("SetFirst", SET["Preset"])})')) for i in range(4))} {put('MeasureText', W('measure'))} {put('WasText', W('before'))} {put('IsText', W('now'))}
  (if {valid('(`self.Niva`)')} {setn('English', '(`self.English`)')}))
''')
# ---- the eye. Places in the car's own directions (cm): where it stands, what it looks at, the angle of view. The left side of the screen belongs to the page, so the eye looks a little past the car
import math
past = lambda fov: math.degrees(math.atan(0.40 * math.tan(math.radians(fov / 2))))
EYES = {0: ((720, -500, 205), (0, 0, 62), 38), 3: ((470, -430, 95), (66, -40, 62), 38), 4: ((720, -300, 135), (90, 0, 78), 34), 5: ((-660, -500, 200), (-10, 0, 66), 38)}
VIEWS = {-1: 0, 0: 0, PAGE['game']: 0, PAGE['control']: 1, PAGE['camera']: 2, PAGE['graphics']: 0, PAGE['drive']: 3, PAGE['lamps']: 4, PAGE['screen']: 0, PAGE['sound']: 5}
car = '(`Actor.GetTransform` (`self.Niva`))'; place = lambda p, nose=True: f'(`KismetMathLibrary.TransformLocation` {car} {vec(f"(* {float(p[0])} (`self.Nose`))" if nose else float(p[0]), f"(* {float(p[1])} (`self.Way`))", float(p[2]))})'
trace = lambda a, c, r: f'(`KismetSystemLibrary.SphereTraceSingle` {a} {c} {r} "TraceTypeQuery1" true (`|MakeArray` (`self.Niva`)) "None" true)'
bpcall(m, 'AddVariable', variableName='Nose', typeName='Float'); bpcall(m, 'AddVariable', variableName='InStudio', typeName='Boolean'); bpcall(m, 'AddVariable', variableName='LeftAt', typeName='Transform Structure'); bpcall(m, 'AddVariable', variableName='Room', typeName=f'{STUDIO} Object Reference'); bpcall(m, 'AddFunctionGraph', graphName='Studio'); bpcall(m, 'AddFunctionGraph', graphName='PlaceMark'); bpcall(m, 'AddFunctionGraph', graphName='FindSide')
m.write(f'''
(fn `FindSide`
  ; from which corner the car can be seen: front left, front right, rear left, rear right. The first one without a wall or a tree in between
  (set `self.Way` 1.0) (set `self.Nose` 1.0) (set `self.Hub` {place((0, 0, 120))})
  (for _try (range 4)
    (set `self.Way` (select `int` _try :`0` 1.0 :`1` -1.0 :`2` 1.0 :`3` -1.0)) (set `self.Nose` (select `int` _try :`0` 1.0 :`1` 1.0 :`2` -1.0 :`3` -1.0))
    (bind (_hit _found) {trace('(`self.Hub`)', place(EYES[0][0]), '45.0')})
    (if (not _found) (break))))
(fn `Studio`
  (params (On :type Boolean))
  ; the menu's own place: a closed, evenly lit room high above the valley. Neither night nor storm nor a tree gets into it, and the valley need not be drawn. The game is paused, so the car comes back exactly as it left
  (if (and {valid('(`self.Niva`)')} (!= On (`self.InStudio`)))
    (set `self.InStudio` On) (bind (_sky _issky) (cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C") :!pure true))
    (if On (set `self.LeftAt` (`Actor.GetTransform` (`self.Niva`)))
      (bind (_hx _hy _hz) (`KismetMathLibrary.BreakVector` (`Actor.K2_GetActorLocation` (`self.Niva`)))) (bind (_hr _hp _hw) (`KismetMathLibrary.BreakRotator` (`Actor.K2_GetActorRotation` (`self.Niva`))))
      (`Actor.K2_SetActorLocationAndRotation` (`self.Niva`) {vec('_hx', '_hy', '(+ _hz 90000.0)')} {rotm('0.0', '0.0', '_hw')} false true)
      (if (not {valid('(`self.Room`)')}) (set `self.Room` (`|SpawnActorFromClass` :`Class` "{STUDIO}.BP_Studio_C" :`SpawnTransform` (`Actor.GetTransform` (`self.Niva`)))))
      ; the values bound above are read anew here and already are the car's new place
      ; the floor is where the drawn wheels end, however the springs stand at that moment
      (bind _sink (- (* 0.25 (+ (`KismetMathLibrary.Dot_VectorVector` (`SceneComponent.RelativeLocation` {N('WheelFL')}) (0.0 0.0 1.0)) (`KismetMathLibrary.Dot_VectorVector` (`SceneComponent.RelativeLocation` {N('WheelFR')}) (0.0 0.0 1.0)) (`KismetMathLibrary.Dot_VectorVector` (`SceneComponent.RelativeLocation` {N('WheelRL')}) (0.0 0.0 1.0)) (`KismetMathLibrary.Dot_VectorVector` (`SceneComponent.RelativeLocation` {N('WheelRR')}) (0.0 0.0 1.0)))) 38.5))
      (`Actor.K2_SetActorLocationAndRotation` (`self.Room`) (+ (`Actor.K2_GetActorLocation` (`self.Niva`)) {vec('0.0', '0.0', '_sink')}) (`Actor.K2_GetActorRotation` (`self.Niva`)) false true)
      (else (`Actor.K2_SetActorTransform` (`self.Niva`) (`self.LeftAt`) false true)))
    (if {valid('(`self.Room`)')} (`Actor.SetActorHiddenInGame` (`self.Room`) (not On)))
    (if _issky (`Actor.SetActorHiddenInGame` _sky On))))
(fn `Aim`
  (params (Which :type Integer))
  (if {valid('(`self.Niva`)')}
    (bind _new (or (== (`self.View`) -1) (== (`self.View`) 1) (== (`self.View`) 2)))
    (set `self.View` Which)
    (if (or (== Which 1) (== Which 2))
      ; in the seat: the wheel from close by, or the driver's own eyes. The driver has not moved while the car was seen from outside, so some moments pass at once
      {setn('MapOn', 'false')} {setn('CamIndex', '2')} (`{NIVA}.ApplyCamera` (`self.Niva`)) {setd('Posed', 'false')}
      (for _i (range 24) (`{NIVA}.MoveDriver` (`self.Niva`) 0.033))
      (if (== Which 1) (`{NIVA}.Pose` (`self.Niva`) (-60.0 -33.0 139.0) (10.0 -52.0 107.0) 62.0) (else (`CameraComponent.SetFieldOfView` {N('CabinCamera')} {I(val('FovIn'))}) {setd('LookYaw', '0.0')} {setd('LookPitch', '0.0')} (`{NIVA}.MoveDriver` (`self.Niva`) 0.01)))
      (else
        {setn('CamIndex', '0')} {setn('MapOn', 'true')} (`{NIVA}.ApplyCamera` (`self.Niva`))
        (set `self.At0` (`SceneComponent.K2_GetComponentLocation` {cam})) (set `self.Turn0` (`SceneComponent.K2_GetComponentRotation` {cam})) (set `self.Fov0` (`CameraComponent.FieldOfView` {cam}))
        (set `self.Hub` (select `int` Which :`0` {place(EYES[0][1])} :`1` {place(EYES[0][1])} :`2` {place(EYES[0][1])} :`3` {place(EYES[3][1])} :`4` {place(EYES[4][1])} :`5` {place(EYES[5][1])}))
        (set `self.At1` (select `int` Which :`0` {place(EYES[0][0])} :`1` {place(EYES[0][0])} :`2` {place(EYES[0][0])} :`3` {place(EYES[3][0])} :`4` {place(EYES[4][0])} :`5` {place(EYES[5][0])}))
        ; not through a wall and not under the snow
        (bind (_hit _found) {trace('(`self.Hub`)', '(`self.At1`)', '22.0')}) (bind (_b1 _b2 _t _d _l) (`GameplayStatics.BreakHitResult` _hit)) (if _found (set `self.At1` _l))
        (set `self.Fov1` (select `int` Which :`0` {EYES[0][2]}.0 :`1` {EYES[0][2]}.0 :`2` {EYES[0][2]}.0 :`3` {EYES[3][2]}.0 :`4` {EYES[4][2]}.0 :`5` {EYES[5][2]}.0))
        (set `self.Turn1` (`KismetMathLibrary.ComposeRotators` {rotm('0.0', '0.0', f'-{past(40):.2f}')} (`KismetMathLibrary.FindLookAtRotation` (`self.At1`) (`self.Hub`))))
        (set `self.ViewT` {sf('1.0', '0.0', '_new')}) (`self.MoveEye` 0.0)))))
(fn `MoveEye`
  (params (Dt :type Float))
  (set `self.ViewT` (`KismetMathLibrary.FMin` 1.0 (+ (`self.ViewT`) (/ Dt 0.6)))) (bind _k (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.ViewT`) 2.4))
  (`SceneComponent.K2_SetWorldLocationAndRotation` {cam} (`KismetMathLibrary.VLerp` (`self.At0`) (`self.At1`) _k) (`KismetMathLibrary.RLerp` (`self.Turn0`) (`self.Turn1`) _k true) false true)
  (`CameraComponent.SetFieldOfView` {cam} (`KismetMathLibrary.Lerp` (`self.Fov0`) (`self.Fov1`) _k)))
(fn `PlaceMark`
  (params (At :type "Vector Structure") (Aside :type Float) (Above :type Float) (Line :type "Image Object Reference") (Point :type "Image Object Reference") (Sign :type "Button Object Reference"))
  ; a point on the car, its sign beside it and the line between them
  (bind (_p _seen) (`WidgetLayoutLibrary.ProjectWorldLocationToWidgetPosition` {PC} At false)) (bind (_x _y) (`KismetMathLibrary.BreakVector2D` _p))
  (bind _sx {clamp('(+ _x (* Aside (`self.Way`) (`self.Nose`)))', f'{PW + 95}.0', '(- (`self.Wide`) 110.0)')}) (bind _sy {clamp('(+ _y Above)', f'{BH + 40}.0', '(- (`self.Tall`) 60.0)')})
  (bind _dx (- _sx _x)) (bind _dy (- _sy _y))
  (`Widget.SetRenderTranslation` Point _p) (`Widget.SetRenderTranslation` Sign {v2('_sx', '_sy')}) (`Widget.SetRenderTranslation` Line _p) (`Widget.SetRenderTransformAngle` Line (`KismetMathLibrary.DegAtan2` _dy _dx))
  (`CanvasPanelSlot.SetSize` (`WidgetLayoutLibrary.SlotAsCanvasSlot` Line) {v2('(`KismetMathLibrary.Sqrt` (+ (* _dx _dx) (* _dy _dy)))', '4.0')}))
(fn `MoveMarks`
  {' '.join(f'(`self.PlaceMark` {place(p)} {float(o[0])} {float(o[1])} (`self.Way{i}`) (`self.Dot{i}`) (`self.Sign{i}`))' for i, (_, p, o) in enumerate(SPOTS))})
''')
# ---- what every setting does
S_ = GUS; per = lambda k: f'(* 0.01 {I(val(k))})'; HEADK = {'HeadUp': (0.0, 0.5, 1.0, 2.1), 'HeadSide': (0.0, 0.5, 1.0, 3.0), 'HeadLean': (0.0, 0.5, 1.0, 1.8), 'HeadHit': (0.0, 0.5, 1.0, 1.6)}
head = lambda k: setd(k, f'(* {per(k)} (select `int` {val("Head")} ' + ' '.join(f':`{i}` {v}' for i, v in enumerate(HEADK[k])) + '))'); sky = lambda n, v: f'(`{WX}.{n}` _sky)'; weigh = lambda n, v: f'(set `PostProcessComponent.BlendWeight` (`{WX}.{n}` (cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C") :!pure true)) {v})'
DO = {'Lang': f'(set `self.English` {yes("Lang")}) (`self.Speak`)', 'Mouse': setd('MouseSpeed', per('Mouse')), 'MouseFlip': setd('MouseWay', sf('-1.0', '1.0', yes('MouseFlip'))),
  'FovIn': f'(if (!= (`self.View`) 1) (`CameraComponent.SetFieldOfView` {N("CabinCamera")} {I(val("FovIn"))}))', 'FovOut': f'(`CameraComponent.SetFieldOfView` (links {N("BackCamera")} {N("FrontCamera")}) {I(val("FovOut"))})',
  'Arm': f'(if (< (`self.ArmBase`) 1.0) (set `self.ArmBase` (`SpringArmComponent.TargetArmLength` {N("BackSpringArm")}))) (set `SpringArmComponent.TargetArmLength` {N("BackSpringArm")} (* (`self.ArmBase`) {per("Arm")}))', 'Seat': setd('SeatUp', I(val('Seat'))),
  'Head': ' '.join(head(k) for k in HEADK), **{k: head(k) for k in HEADK}, 'Scale': f'(`GameUserSettings.SetResolutionScaleValueEx` {S_} {I(val("Scale"))})', **{k: f'(`GameUserSettings.Set{p}` {S_} {val(k)})' for k, p in GROUPS.items()},
  'Mirrors': setn('MirrorMode', f'(- 2 {val("Mirrors")})'), 'Snow': setn('SimpleSnow', f'(== {val("Snow")} 0)'), 'Blur': weigh('PostStill', sf('1.0', '0.0', f'(== {val("Blur")} 0)')) + weigh('PostSwift', sf('1.0', '0.0', f'(== {val("Blur")} 2)')), 'Bloom': weigh('PostDull', sf('1.0', '0.0', f'(== {val("Bloom")} 0)')) + weigh('PostGlow', sf('1.0', '0.0', f'(== {val("Bloom")} 2)')),
  'Gearbox': setn('ManualGears', yes('Gearbox')) + setn('ManualTime', '99.0'), 'Power': setn('EnginePower', sf('265.0', '150.0', yes('Power'))), 'Stick': setn('NoHole', f'(== {val("Stick")} 0)'), 'Grip': setd('GripStyle', val('Grip')), 'Glove': setd('GloveColor', val('Glove')) + f'(`{DRIVER}.ApplyGlove` {D_})',
  'Wiper': setn('WipeMode', f'(select `bool` {yes("Wiper")} :`true` 0 :`false` 2)'), 'LookBack': setd('LookBack', yes('LookBack')), 'Abs': setn('Abs', yes('Abs')), 'Belt': setn('BeltBell', yes('Belt')), 'SideLamps': setn('SideLamps', yes('SideLamps')), 'AutoLamps': setn('AutoLamps', yes('AutoLamps')) + setn('AutoDark', '(!= ' + N('Beam') + ' 0)'), 'LampTone': f'(`{NIVA}.ToneLamps` (`self.Niva`) {yes("LampTone")})', 'LampPower': setn('LampScale', per('LampPower')) + f'(`{NIVA}.MoveLamps` (`self.Niva`) 0.0)',
  'Limit': f'(`GameUserSettings.SetFrameRateLimit` {S_} (select `int` {val("Limit")} ' + ' '.join(f':`{i}` {float(v)}' for i, v in enumerate(LIMITS)) + '))', 'Sync': f'(`GameUserSettings.SetVSyncEnabled` {S_} {yes("Sync")})', 'Bright': weigh('PostLight', clamp(f'(* 0.025 (- {I(val("Bright"))} 100.0))', '0.0', '1.0')) + weigh('PostDark', clamp(f'(* 0.025 (- 100.0 {I(val("Bright"))}))', '0.0', '1.0')),
  'Volume': setn('Volume', per('Volume')), 'VolEngine': setn('VolE', per('VolEngine')), 'VolTyre': setn('VolT', per('VolTyre')), 'VolWind': setn('VolW', per('VolWind')), 'VolSignal': setn('VolS', per('VolSignal')), 'VolRadio': setn('VolR', per('VolRadio'))}
unknown = set(DO) - set(SET); assert not unknown, unknown
HERE = {'Units', 'Hud', 'MiniMap', 'Hints', 'SteerSpeed', 'SteerBack', 'Pedals', 'Pad', 'PadZone', 'Preset', 'Window', 'Size', 'ShowFps', 'VolMenu', 'Near'} # read by the controller itself, or done by StepSet
silent = set(SET) - set(DO) - HERE; assert not silent, f'settings that do nothing: {silent}'
m.write(f'''
(fn `Apply`
  (params (Which :type Integer))
  ; puts one setting into the game
  (if (and {valid('(`self.Niva`)')} {valid(D_)}) (switch `int` Which {' '.join(f'(:`{i}` {DO.get(s["id"], "_")})' for i, s in enumerate(S))} (:`Default` _))))
(fn `ApplyAll`
  (for _i (range {len(S)}) (`self.Apply` _i))
  (`GameUserSettings.ApplyNonResolutionSettings` {S_}))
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
    ; the last calm picture becomes the left side of the white line
    (if {valid('(`self.Ready`)')} (set `self.Before` (`self.Ready`))) (set `self.Settle` 0.0) (set `self.ShotAge` -1.0)
    (`GameUserSettings.ApplyNonResolutionSettings` {S_}) (`GameUserSettings.SaveSettings` {S_}))
  (`GameplayStatics.SaveGameToSlot` (`self.Save`) "SnowCar" 0))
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
  ; -1: the list of the pause, 0: the first page of the settings, 1 and more: the sections
  (set `self.Page` To) (set `self.Sel` -1) (set `self.Busy` -1) (set `self.Settle` 0.0) (set `self.ShotAge` -1.0) (set `self.Before` null)
  {' '.join(f"(`Border.SetBrushColor` (`self.TabBack{i}`) {tint(f'(== To {i + 1})', RED, NONE)}) (`TextBlock.SetColorAndOpacity` (`self.Tab{i}Text`) (make `SlateColor` :`SpecifiedColor` {tint(f'(== To {i + 1})', PURE, TAB)}))" for i in range(len(SEC)))}
  {put('Title', f'(select `bool` (> To 0) :`true` {lng("Sec", clampi("(- To 1)", 0, len(SEC) - 1))} :`false` (select `bool` (== To 0) :`true` {W("settings")} :`false` "SnowCar"))')} {see('Intro', '(<= To 0)')} {put('Intro', f'(select `bool` (== To 0) :`true` {W("intro")} :`false` "Lada Niva Bronto   77-CU-234")')}
  {see('List', '(== To -1)')} {see('Cards', '(== To 0)')} {see('Scroll', '(> To 0)', 'Visible')} {' '.join(see(f'Page{i}', f'(== To {i + 1})') for i in range(len(SEC)))} {see('Marks', '(<= To 0)')} {see('Info', '(> To 0)', 'HitTestInvisible')} (`ScrollBox.ScrollToStart` (`self.Scroll`))
  {put('CapText0', f'(select `bool` (> To 0) :`true` "‹ ›" :`false` {W("click")})')} {put('CapWord0', f'(select `bool` (== To {PAGE["control"]}) :`true` {W("pickkey")} :`false` (select `bool` (> To 0) :`true` {W("change")} :`false` {W("part")}))')} {see('Gap', '(<= To 0)')}
  {put('CapText1', '(select `bool` (> To 0) :`true` "R" :`false` "Q  E")')} {put('CapWord1', f'(select `bool` (> To 0) :`true` {W("reset")} :`false` {W("section")})')} {put('CapText2', '"Esc"')} {put('CapWord2', f'(select `bool` (== To -1) :`true` {W("togame")} :`false` {W("back")})')}
  {put('InfoName', '""')} {put('InfoText', f'(select `bool` (== To {PAGE["control"]}) :`true` {W("keyhelp")} :`false` "")')}
  (bind _stay (`self.InStudio`)) (`self.Studio` (!= To {PAGE['graphics']})) (if (!= _stay (`self.InStudio`)) (set `self.View` -1) (`self.FindSide`))
  (bind _eye (select `int` (+ 1 To) {' '.join(f':`{p + 1}` {v}' for p, v in sorted(VIEWS.items()))})) (if (!= _eye (`self.View`)) (`self.Aim` _eye))
  (`self.FillPage`))
(fn `Back`
  ; Esc: one step back, at the end into the game
  (if (>= (`self.Busy`) 0) (set `self.Busy` -1) (`self.FillPage`)
    (elif (> (`self.Page`) 0) (`self.Open` 0) (elif (== (`self.Page`) 0) (`self.Open` -1) (else (`self.CloseMenu`))))))
(fn `CloseMenu`
  (`self.Studio` false)
  (if (and {valid('(`self.Niva`)')} (!= (`self.View`) -1))
    (set `self.View` -1) {setn('MapOn', 'false')} {setn('CamIndex', '(`self.WasCam`)')} {setd('Posed', 'false')} (`{NIVA}.ApplyCamera` (`self.Niva`)) (`CameraComponent.SetFieldOfView` {N('CabinCamera')} {I(val('FovIn'))}) (`SpringArmComponent.K2_SetRelativeRotation` {N('BackSpringArm')} (`SceneComponent.RelativeRotation` {N('BackSpringArm')}) false false))
  (`Widget.SetVisibility` self "Collapsed") (`GameplayStatics.SetGamePaused` false) (`WidgetBlueprintLibrary.SetInputMode_GameOnly` {PC} false) (set `PlayerController.bShowMouseCursor` {PC} false))
(fn `OtherPlace`
  ; from the valley to the test ground and back, straight behind the wheel
  (`GameplayStatics.SetGamePaused` false) (if (`self.OnTest`) (`GameplayStatics.OpenLevel` "SnowValley" true "go") (else (`GameplayStatics.OpenLevel` "TestGround" true "go"))))
''')
file = '(`KismetStringLibrary.Concat_StrStr` (`KismetSystemLibrary.GetProjectSavedDirectory`) (select `bool` (== (mod (`self.Shots`) 2) 0) :`true` "Compare0.png" :`false` "Compare1.png"))'
m.write(f'''
(fn `Compare`
  (params (Dt :type Float))
  ; when nothing has changed for a second the screen is kept as a picture. After the next change it lies on the left of the white line
  (bind _here (== (`self.Page`) {PAGE['graphics']}))
  (if (and _here (>= (`self.ViewT`) 1.0))
    (set `self.Settle` (+ Dt (`self.Settle`)))
    (if (and (< (`self.ShotAge`) 0.0) (> (`self.Settle`) 1.1)) (set `self.ShotAge` 0.0) (set `self.Shots` (+ 1 (`self.Shots`))) {run(glue('"Shot -nosuffix filename="', file))})
    (if (and (>= (`self.ShotAge`) 0.0) (< (`self.ShotAge`) 50.0)) (set `self.ShotAge` (+ Dt (`self.ShotAge`)))
      (if (> (`self.ShotAge`) 0.9) (set `self.Ready` (`KismetRenderingLibrary.ImportFileAsTexture2D` {file})) (set `self.ShotAge` 99.0))))
  (bind _show (and _here {valid('(`self.Before`)')}))
  {see('Cut', '_show', 'HitTestInvisible')} {see('Split', '_show', 'HitTestInvisible')}
  (if _show
    (`Image.SetBrushFromTexture` (`self.Old`) (`self.Before`) false)
    (if {hit('LeftMouseButton')} (set `self.Dragging` (< {ab('(- (`self.MX`) (`self.LineAt`))')} 45.0))) (if (not {held('LeftMouseButton')}) (set `self.Dragging` false))
    (if (`self.Dragging`) (set `self.LineAt` (`self.MX`))) (set `self.LineAt` {clamp('(`self.LineAt`)', f'{PW + 40}.0', '(- (`self.Wide`) 40.0)')})
    (`CanvasPanelSlot.SetPosition` (`WidgetLayoutLibrary.SlotAsCanvasSlot` (`self.Split`)) {v2('(`self.LineAt`)', f'{BH}.0')})
    (`CanvasPanelSlot.SetSize` (`WidgetLayoutLibrary.SlotAsCanvasSlot` (`self.Cut`)) {v2(f'(- (`self.LineAt`) {PW}.0)', f'(- (`self.Tall`) {BH}.0)')}) (`CanvasPanelSlot.SetSize` (`WidgetLayoutLibrary.SlotAsCanvasSlot` (`self.Old`)) {v2('(`self.Wide`)', '(`self.Tall`)')})))
(fn `Catch`
  (params (Dt :type Float))
  ; waits for the new key of an action. Keyboard and mouse go to the first place, the gamepad to the second
  (set `self.Hold` (+ Dt (`self.Hold`)))
  (if (> (`self.Hold`) 0.03)
    (set `self.BusyPad` -1) (if {hit('Delete')} (set `self.BusyPad` 0))
    (for _i (range 1 {len(__import__("optlist").K)}) (if (`PlayerController.WasInputKeyJustPressed` {PC} {at('KeyIs', '_i')}) (set `self.BusyPad` _i)))
    (if (>= (`self.BusyPad`) 0)
      (if {at('KeyPad', '(`self.BusyPad`)')} {setown('P', '(`self.Busy`)', '(`self.BusyPad`)')} (else {setown('K', '(`self.Busy`)', '(`self.BusyPad`)')}))
      (`GameplayStatics.SaveGameToSlot` (`self.Save`) "SnowCar" 0) (`self.Click`)
      ; the same key in another action: say which
      (set `self.Out` "") (for _a (range {len(A)}) (if (and (!= _a (`self.Busy`)) (> (`self.BusyPad`) 0) (or (== {own('K', '_a')} (`self.BusyPad`)) (== {own('P', '_a')} (`self.BusyPad`)))) (set `self.Out` {lng('Act', '_a')})))
      {put('InfoText', f'(select `bool` (== (`self.Out`) "") :`true` {W("keyhelp")} :`false` {glue(W("taken"), "(`self.Out`)")})')}
      (set `self.Busy` -1) (`self.FillPage`))))
(fn `Touch`
  ; the line under the moving mouse is the chosen one: a mouse that lies still does not disturb the arrow keys. Its arrows and keys are asked here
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
  (if (and (> (`self.Page`) 0) (>= (`self.Sel`) 0))
    (if (== {at('RowKind', '(`self.Sel`)')} 0) {put('InfoName', lng('Set', at('RowRef', '(`self.Sel`)')))} (`TextBlock.SetText` (`self.InfoText`) {words(glue(lng('SetText', at('RowRef', '(`self.Sel`)')), f'(select `bool` {valid("(`self.Before`)")} :`true` {glue(chr(34) + "  " + chr(34), W("line"))} :`false` "")'))})
      (else {put('InfoName', lng('Act', clampi(at('RowRef', '(`self.Sel`)'), 0, len(A) - 1)))} (if (>= (`self.Busy`) 0) {put('InfoText', W('presshelp'))})))))
(fn `PressKeys`
  (params (Dt :type Float))
  ; the whole menu by keyboard or gamepad
  (if {anyof(hit, 'Q', 'Gamepad_LeftShoulder')} (`self.Click`) (`self.Open` (select `bool` (<= (`self.Page`) 1) :`true` {len(SEC)} :`false` (- (`self.Page`) 1))))
  (if {anyof(hit, 'E', 'Gamepad_RightShoulder')} (`self.Click`) (`self.Open` (select `bool` (or (< (`self.Page`) 1) (>= (`self.Page`) {len(SEC)})) :`true` 1 :`false` (+ (`self.Page`) 1))))
  (bind _down (- (select `bool` {anyof(hit, *DNK)} :`true` 1 :`false` 0) (select `bool` {anyof(hit, *UPK)} :`true` 1 :`false` 0)))
  (if (> (`self.Page`) 0)
    (if {anyof(hit, 'R', 'Gamepad_FaceButton_Left')} (`self.Reset`))
    (if (!= _down 0)
      (for _i (range {nrows}) (set `self.Sel` (mod (+ (`self.Sel`) _down {nrows}) {nrows})) (if (and (== {at('RowSec', '(`self.Sel`)')} (- (`self.Page`) 1)) (!= {at('RowKind', '(`self.Sel`)')} 2)) (break)))
      (bind _found (`KismetArrayLibrary.Array_Get` (`self.Row`) (`self.Sel`))) (`ScrollBox.ScrollWidgetIntoView` :`self` (`self.Scroll`) :`WidgetToFind` _found :`AnimateScroll` true))
    (bind _side (- (select `bool` (or {anyof(held, *RTK)} {anyof(hit, *RTK)}) :`true` 1 :`false` 0) (select `bool` (or {anyof(held, *LFK)} {anyof(hit, *LFK)}) :`true` 1 :`false` 0)))
    (if (== _side 0) (set `self.Hold` 0.0)
      (elif (>= (`self.Sel`) 0)
        ; held down it goes on by itself
        (if (or (== (`self.Hold`) 0.0) (> (`self.Hold`) 0.45)) (if (== {at('RowKind', '(`self.Sel`)')} 0) (`self.StepSet` {at('RowRef', '(`self.Sel`)')} _side)) (if (> (`self.Hold`) 0.45) (set `self.Hold` 0.36)))
        (set `self.Hold` (+ (`self.Hold`) (`KismetMathLibrary.FMax` 0.001 Dt)))))
    (if (and {anyof(hit, 'Enter', 'Gamepad_FaceButton_Bottom')} (>= (`self.Sel`) 0)) (set `{ROWW}.Asked` (`KismetArrayLibrary.Array_Get` (`self.Row`) (`self.Sel`)) (select `bool` (== {at('RowKind', '(`self.Sel`)')} 1) :`true` 3 :`false` 2)))
    (else
      (bind _many (select `bool` (== (`self.Page`) 0) :`true` 4 :`false` 5))
      (if (!= _down 0) (set `self.Sel` (mod (+ _many _down (`KismetMathLibrary.Max` (`self.Sel`) (select `bool` (> _down 0) :`true` -1 :`false` 0))) _many)))
      {' '.join(f'(if (== (`self.Page`) -1) (`TextBlock.SetColorAndOpacity` (`self.{n}Text`) (make `SlateColor` :`SpecifiedColor` {tint(f"(and (== (`self.Sel`) {i}) (not (`Widget.IsHovered` (`self.{n}`))))", RED, INKY)})))' for i, n in enumerate(('Play', 'Settings', 'Test', 'Restart', 'Quit')))}
      (if (and {anyof(hit, 'Enter', 'Gamepad_FaceButton_Bottom')} (>= (`self.Sel`) 0))
        (if (== (`self.Page`) 0) (`self.Click`) (`self.SetTo` {SET['Preset']} (`self.Sel`)) (`self.FillPage`)
          (else (switch `int` (`self.Sel`) (:`0` (`self.CloseMenu`)) (:`1` (`self.Open` 0)) (:`2` (`self.OtherPlace`)) (:`3` (if (`self.OnTest`) (`GameplayStatics.OpenLevel` "TestGround" true "") (else (`GameplayStatics.OpenLevel` "SnowValley" true "")))) (:`4` (`KismetSystemLibrary.QuitGame` {PC} "Quit" false)) (:`Default` _))))))))
''')
bpcall(m, 'AddFunctionGraph', graphName='ShowMenu')
m.write(f'''
(fn `ShowMenu`
  ; opened by the controller
  (`Widget.SetVisibility` self "SelfHitTestInvisible") (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` {PC} self "DoNotLock" false false) (set `PlayerController.bShowMouseCursor` {PC} true)
  (bind _size (`GameUserSettings.GetScreenResolution` {S_})) (bind (_sx _sy) (break `IntPoint` _size)) (set `self.SizeX` _sx) (set `self.SizeY` _sy)
  (set `self.View` -1) (set `self.LineAt` 1344.0) (if {valid('(`self.Niva`)')} (set `self.WasCam` {N('CamIndex')}) (`self.FindSide`)) (`self.Speak`) (`self.Open` -1))
''')
m.write('(event `UserWidget.Construct`\n  (set `self.FpsNow` 60.0) (set `self.View` -1) (set `self.Page` -1) (set `self.Busy` -1)\n' + f'''  (for _r (range {nrows})
    (bind _w (cast `{ROWW}` (`|CreateWidget` "{ROWW}.WBP_Row_C" {PC}))) (`KismetArrayLibrary.Array_Add` (`self.Row`) _w)
    (`PanelWidget.AddChild` (select `int` {at('RowSec', '_r')} {' '.join(f':`{i}` (`self.Page{i}`)' for i in range(len(SEC)))}) _w)))
(event `UserWidget.Tick`
  (params (MyGeometry) (InDeltaTime))
  ; runs only while the menu is open, also in the pause
  (if (and (`Widget.IsVisible` self) {valid('(`self.Save`)')})
    (set `self.FpsNow` (`KismetMathLibrary.FInterpTo` (`self.FpsNow`) (/ 1.0 (`KismetMathLibrary.FMax` 0.001 InDeltaTime)) InDeltaTime 2.5)) {put('Rate', glue(num(rnd('(`self.FpsNow`)')), '" FPS"'))}
    (bind (_w _h) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetViewportSize`))) (bind _unit (`KismetMathLibrary.FMax` 0.1 (`WidgetLayoutLibrary.GetViewportScale`))) (set `self.Wide` (/ _w _unit)) (set `self.Tall` (/ _h _unit))
    (bind (_mx _my) (`KismetMathLibrary.BreakVector2D` (`WidgetLayoutLibrary.GetMousePositionOnViewport`))) (set `self.Moved` (> (+ {ab('(- _mx (`self.MX`))')} {ab('(- _my (`self.MY`))')}) 0.5)) (set `self.MX` _mx) (set `self.MY` _my)
    ; the frame rate settles after the menu has opened, and the guesses with it
    (set `self.Wait` (+ (`self.Wait`) InDeltaTime)) (if (> (`self.Wait`) 1.0) (set `self.Wait` 0.0) (if (< (`self.Busy`) 0) (`self.FillPage`)))
    (if (or (== (`self.View`) 0) (> (`self.View`) 2)) (`self.MoveEye` InDeltaTime)) (if (<= (`self.Page`) 0) (`self.MoveMarks`))
    (if (>= (`self.Busy`) 0) (`self.Catch` InDeltaTime) (else (`self.PressKeys` InDeltaTime)))
    (`self.Touch`) (`self.Compare` InDeltaTime)))
''' + ''.join(f'(event `self.Tab{i}.OnClicked` (`self.Click`) (`self.Open` {i + 1}))\n' for i in range(len(SEC))) + ''.join(f'(event `self.Sign{i}.OnClicked` (`self.Click`) (`self.Open` {PAGE[s[0]]}))\n' for i, s in enumerate(SPOTS)) + ''.join(f'(event `self.CardHit{i}.OnClicked` (`self.Click`) (`self.SetTo` {SET["Preset"]} {i}) (`self.FillPage`))\n' for i in range(4)) + f'''
(event `self.Measure.OnClicked` (`self.Choose`))
(event `self.Play.OnClicked` (`self.CloseMenu`))
(event `self.Settings.OnClicked` (`self.Click`) (`self.Open` 0))
(event `self.Test.OnClicked` (`self.OtherPlace`))
(event `self.Restart.OnClicked` (`GameplayStatics.SetGamePaused` false) (if (`self.OnTest`) (`GameplayStatics.OpenLevel` "TestGround" true "") (else (`GameplayStatics.OpenLevel` "SnowValley" true ""))))
(event `self.Quit.OnClicked` (`KismetSystemLibrary.QuitGame` {PC} "Quit" false))
''')
