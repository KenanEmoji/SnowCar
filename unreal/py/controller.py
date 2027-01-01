"""The player's side: reads keys and gamepad by the numbers of options.json, moves pedals and wheel, opens the menu, feeds the display, keeps the settings. Run after menu.py; level.py must have made the game mode."""
from wbp import *
from optlist import SET, ACT, WORD, KEY, S, A
NIVA, DRIVER, SAVE, OPT, WX, ATLAS, TEST = (f'{ROOT}/Blueprints/{n}' for n in ('BP_Niva', 'BP_Driver', 'BP_Save', 'BP_Options', 'BP_Weather', 'BP_Atlas', 'BP_TestGround')); HUD, MENU, MAPW = (f'{UI}/{n}' for n in ('WBP_Hud', 'WBP_Menu', 'WBP_Map'))
OWN = f'{ROOT}/Blueprints/BP_NivaController'; GAME = EAL.load_asset(f'{ROOT}/Blueprints/BP_SnowCarGameMode')
def player(p): d = unreal.get_default_object(unreal.load_object(None, GAME.get_path_name() + '_C')); d.set_editor_property('player_controller_class', unreal.load_object(None, p)); EAL.save_loaded_asset(GAME, False)
if EAL.does_asset_exist(OWN): # made anew every time
    player('/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C'); unreal.SystemLibrary.collect_garbage(); print('old one deleted', EAL.delete_asset(OWN))
blueprint('BP_NivaController', unreal.load_object(None, '/Game/VehicleTemplate/Blueprints/BP_VehicleAdvPlayerController.BP_VehicleAdvPlayerController_C')); c = Bp('BP_NivaController')
for k, l in {f'{HUD} Object Reference': ['Hud'], f'{MENU} Object Reference': ['Menu'], f'{ATLAS} Object Reference': ['Atlas'], f'{TEST} Object Reference': ['Test'], f'{SAVE} Object Reference': ['Save'], f'{OPT} Object Reference': ['O'], 'Boolean': ['Ready', 'Hidden', 'Applied', 'English', 'Known', 'ZoomIn'], 'Float': ['GasNow', 'BrakeNow', 'SteerNow', 'Want', 'Unit', 'SpeakWait', 'Zoom', 'ZoomTo', 'BonnetYaw', 'BonnetWait'], 'Integer': ['UnitWas']}.items(): c.var(k, *l)
c.fn('ToggleMenu', 'LoadSave', 'Held', 'Slide', 'Pedals', 'DoAction', 'ReadKeys', 'SpeakHud', 'MoveZoom')
arr = lambda n: f'(`{OPT}.{n}` (`self.O`))'; at = lambda n, i: f'(`KismetArrayLibrary.Array_Get` {arr(n)} {i})'; own = lambda n, i: f'(`KismetArrayLibrary.Array_Get` (`{SAVE}.{n}` (`self.Save`)) {i})'; val = lambda k: own('V', SET[k]); pct = lambda k: f'(* 0.01 {I(val(k))})'; yes = lambda k: f'(== {val(k)} 1)'
lng = lambda n, i: f'(select `bool` (`self.English`) :`true` {at(n + "En", i)} :`false` {at(n + "Az", i)})'; W = lambda k: lng('Word', WORD[k]); keyof = lambda a: lng('Key', own('K', ACT[a]))
def glue(*a): return a[0] if len(a) == 1 else f'(`KismetStringLibrary.Concat_StrStr` {a[0]} {glue(*a[1:])})'
down = lambda a: f'(`self.IsInputKeyDown` {a})'; mv = f'(`{NIVA}.Chaos Wheeled Vehicle Movement Component` Car)'; S_ = '(`GameUserSettings.GetGameUserSettings`)'
arrow = lambda k: f'(and (`self.IsInputKeyDown` "{k}") (not (`self.Known`)))'
c.write(f'''
(fn `LoadSave`
  ; the settings of last time. What is new since then gets its first value
  (set `self.Save` null)
  (if (`GameplayStatics.DoesSaveGameExist` "SnowCar" 0) (bind (_old _isold) (cast `{SAVE}` (`GameplayStatics.LoadGameFromSlot` "SnowCar" 0) :!pure true)) (if _isold (set `self.Save` _old)))
  (if (not (`KismetSystemLibrary.IsValid` (`self.Save`))) (set `self.Save` (cast `{SAVE}` (`GameplayStatics.CreateSaveGameObject` "{SAVE}.BP_Save_C"))))
  (for _i (range {len(S)}) (if (>= _i (`KismetArrayLibrary.Array_Length` (`{SAVE}.V` (`self.Save`)))) (`KismetArrayLibrary.Array_Add` (`{SAVE}.V` (`self.Save`)) {at('SetDef', '_i')})))
  (for _a (range {len(A)}) (if (>= _a (`KismetArrayLibrary.Array_Length` (`{SAVE}.K` (`self.Save`)))) (`KismetArrayLibrary.Array_Add` (`{SAVE}.K` (`self.Save`)) {at('ActKey', '_a')})) (if (>= _a (`KismetArrayLibrary.Array_Length` (`{SAVE}.P` (`self.Save`)))) (`KismetArrayLibrary.Array_Add` (`{SAVE}.P` (`self.Save`)) {at('ActPad', '_a')}))))
(fn `Held`
  (params (Which :type Integer))
  (returns (Down :type Boolean))
  (return (or {down(at('KeyIs', own('K', 'Which')))} (and {yes('Pad')} {down(at('KeyIs', own('P', 'Which')))}))))
(fn `Slide`
  (params (Now :type Float) (To :type Float) (Rise :type Float) (Fall :type Float) (Dt :type Float))
  (returns (Next :type Float))
  ; as the engine itself does it: one speed away from the middle, another one back
  (return (`KismetMathLibrary.FInterpTo_Constant` Now To Dt {sf('Rise', 'Fall', '(or (== Now 0.0) (> (* Now (- To Now)) 0.0))')})))
(fn `Pedals`
  (params (Car :type "{NIVA} Object Reference") (Dt :type Float))
  ; an arrow key drives too, unless it was given another task
  (set `self.Known` false) (for _a (range {len(A)}) (if (or {' '.join(f'(== {own("K", "_a")} {KEY[k]})' for k in ('Up', 'Down', 'Left', 'Right'))}) (set `self.Known` true)))
  (bind _pad {yes('Pad')}) (bind _soft {pct('Pedals')})
  (bind _g (`self.Held` {ACT['Gas']})) (bind _gas (`KismetMathLibrary.FMax` {sf('1.0', '0.0', f'(or _g {arrow("Up")})')} {sf('(`self.GetInputAnalogKeyState` "Gamepad_RightTriggerAxis")', '0.0', f'(and _pad (== {own("P", ACT["Gas"])} {KEY["Gamepad_RightTrigger"]}) (> (`self.GetInputAnalogKeyState` "Gamepad_RightTriggerAxis") 0.02))')}))
  (bind _b (`self.Held` {ACT['Brake']})) (bind _brake (`KismetMathLibrary.FMax` {sf('1.0', '0.0', f'(or _b {arrow("Down")})')} {sf('(`self.GetInputAnalogKeyState` "Gamepad_LeftTriggerAxis")', '0.0', f'(and _pad (== {own("P", ACT["Brake"])} {KEY["Gamepad_LeftTrigger"]}) (> (`self.GetInputAnalogKeyState` "Gamepad_LeftTriggerAxis") 0.02))')}))
  (bind _l (`self.Held` {ACT['Left']})) (bind _r (`self.Held` {ACT['Right']})) (bind _turn (- {sf('1.0', '0.0', f'(or _r {arrow("Right")})')} {sf('1.0', '0.0', f'(or _l {arrow("Left")})')}))
  ; the stick: nothing in its middle, finer near it
  (bind _x (`self.GetInputAnalogKeyState` "Gamepad_LeftX")) (bind _zone (* 0.01 {I(val('PadZone'))})) (bind _far {clamp(f'(/ (- {ab("_x")} _zone) (- 1.0 _zone))', '0.0', '1.0')})
  (set `self.Want` {sf('(* _far _far (`KismetMathLibrary.SignOfFloat` _x))', '_turn', f'(and _pad (> _far 0.0) (> (* _far _far) {ab("_turn")}))')})
  (bind _gasn (`self.Slide` (`self.GasNow`) _gas (* 6.0 _soft) (* 10.0 _soft) Dt)) (bind _braken (`self.Slide` (`self.BrakeNow`) _brake (* 2.8 _soft) (* 10.0 _soft) Dt)) (bind _steern (`self.Slide` (`self.SteerNow`) (`self.Want`) (* 2.5 {pct('SteerSpeed')}) (* 5.0 {pct('SteerBack')}) Dt))
  ; nothing is sent while nothing is pressed: the console commands of the tests drive the car the same way
  (if (or (!= _gas 0.0) (!= _gasn (`self.GasNow`))) (`ChaosVehicleMovementComponent.SetThrottleInput` {mv} _gasn)) (set `self.GasNow` _gasn)
  (if (or (!= _brake 0.0) (!= _braken (`self.BrakeNow`))) (`ChaosVehicleMovementComponent.SetBrakeInput` {mv} _braken)) (set `self.BrakeNow` _braken)
  (if (or (!= (`self.Want`) 0.0) (!= _steern (`self.SteerNow`))) (`ChaosVehicleMovementComponent.SetSteeringInput` {mv} _steern)) (set `self.SteerNow` _steern)
  ; looking around: the right stick in the cabin and outside, the mouse outside (the driver reads it himself inside)
  (bind _lx (`self.GetInputAnalogKeyState` "Gamepad_RightX")) (bind _ly (`self.GetInputAnalogKeyState` "Gamepad_RightY")) (bind _look {sf('_lx', '0.0', f'(and _pad (> {ab("_lx")} _zone))')}) (bind _lift {sf('_ly', '0.0', f'(and _pad (> {ab("_ly")} _zone))')})
  (bind _driver (`{NIVA}.Driver` Car)) (if (`KismetSystemLibrary.IsValid` _driver) (set `{DRIVER}.StickX` _driver _look) (set `{DRIVER}.StickY` _driver _lift))
  (bind (_mx _my) (`self.GetInputMouseDelta`))
  (if (not (`{NIVA}.Inside` Car)) (`SceneComponent.K2_AddLocalRotation` (`{NIVA}.BackSpringArm` Car) {rotm('0.0', '0.0', f'(+ (* 1.6 {pct("Mouse")} _mx) (* 130.0 Dt _look))')} false false))
  ; over the bonnet the head turns too, and comes back to the road like the driver's
  (if (== (`{NIVA}.CamIndex` Car) 1)
    (set `self.BonnetWait` {sf('0.0', '(+ Dt (`self.BonnetWait`))', f'(> (+ {ab("_mx")} {ab("_look")}) 0.02)')})
    (set `self.BonnetYaw` {clamp(f'(+ (`self.BonnetYaw`) (* 2.0 {pct("Mouse")} _mx) (* 130.0 Dt _look))', '-150.0', '150.0')})
    (if (and {yes('LookBack')} (> (`self.BonnetWait`) 3.0) (> (`KismetMathLibrary.VSize` (`Actor.GetVelocity` Car)) 250.0)) (set `self.BonnetYaw` (`KismetMathLibrary.FInterpTo` (`self.BonnetYaw`) 0.0 Dt 2.2)))
    (`SceneComponent.K2_SetRelativeRotation` (`{NIVA}.FrontSpringArm` Car) {rotm('0.0', '0.0', '(`self.BonnetYaw`)')} false false)))
''')
sky = f'(cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C") :!pure true)'
c.write(f'''
(fn `ToggleMenu`
  (if (`Widget.IsVisible` (`self.Menu`)) (`{MENU}.Back` (`self.Menu`)) ; while the world gets ready or the menu leaves, Back does nothing
    ; over the map Esc only flies back to the car, and the menu waits until the camera has landed
    (elif (> (`{ATLAS}.T` (`self.Atlas`)) 0.0) (if (`{ATLAS}.Open` (`self.Atlas`)) (`{ATLAS}.Toggle` (`self.Atlas`)))
      (else (`GameplayStatics.SetGamePaused` true) (`{MENU}.ShowMenu` (`self.Menu`) (`{HUD}.FpsNow` (`self.Hud`)))))))
(fn `DoAction`
  (params (Car :type "{NIVA} Object Reference") (Which :type Integer) (On :type Boolean))
  (switch `int` (- Which {ACT['Hand']}) {' '.join(f'(:`{i - ACT["Hand"]}` ' + {'Map': '(if On (`' + ATLAS + '.Toggle` (`self.Atlas`)))', 'Storm': f'(if On (bind (_s _iss) {sky}) (if _iss (set `{WX}.WantStorm` _s (not (`{WX}.WantStorm` _s)))))', 'Night': f'(if On (bind (_n _isn) {sky}) (if _isn (set `{WX}.WantNight` _n (not (`{WX}.WantNight` _n)))))', 'Hide': '(if On (set `self.Hidden` (not (`self.Hidden`))))', 'Zoom': f'(if On (set `self.ZoomTo` {sf("0.0", "1.0", "(> (`self.ZoomTo`) 0.05)")}))', 'Home': f'(if (and On (`KismetSystemLibrary.IsValid` (`self.Test`))) (`{TEST}.Home` (`self.Test`)))'}.get(a['id'], f'(`{NIVA}.Act` Car Which On)') + ')' for i, a in enumerate(A) if i >= ACT['Hand'])} (:`Default` _)))
(fn `MoveZoom`
  (params (Car :type "{NIVA} Object Reference") (Dt :type Float))
  ; the wheel brings closer what the eyes rest on, in the cabin by a narrower view, behind the car by a shorter arm. Outside it also goes further away
  (bind _in (`{NIVA}.Inside` Car)) (bind _step (- {sf('0.25', '0.0', '(`self.WasInputKeyJustPressed` "MouseScrollUp")')} {sf('0.25', '0.0', '(`self.WasInputKeyJustPressed` "MouseScrollDown")')}))
  (if (!= _in (`self.ZoomIn`)) (set `self.ZoomIn` _in) (set `self.ZoomTo` 0.0))
  (set `self.ZoomTo` {clamp('(+ (`self.ZoomTo`) _step)', sf('0.0', '-1.0', '_in'), '1.0')})
  (if (> {ab('(- (`self.ZoomTo`) (`self.Zoom`))')} 0.0005)
    (set `self.Zoom` (`KismetMathLibrary.FInterpTo` (`self.Zoom`) (`self.ZoomTo`) Dt 8.0)) (if (< {ab('(- (`self.ZoomTo`) (`self.Zoom`))')} 0.003) (set `self.Zoom` (`self.ZoomTo`)))
    (bind _near (`KismetMathLibrary.FMax` 0.0 (`self.Zoom`))) (bind _d (`{NIVA}.Driver` Car)) (if (`KismetSystemLibrary.IsValid` _d) (set `{DRIVER}.Closer` _d (* _near {pct('Near')})))
    (`CameraComponent.SetFieldOfView` (`{NIVA}.CabinCamera` Car) (* {I(val('FovIn'))} (- 1.0 (* 0.75 {pct('Near')} {sf('_near', '0.0', '_in')}))))
    (if (> (`{MENU}.ArmBase` (`self.Menu`)) 1.0) (set `SpringArmComponent.TargetArmLength` (`{NIVA}.BackSpringArm` Car) (* (`{MENU}.ArmBase` (`self.Menu`)) {pct('Arm')} (- 1.0 (* 0.9 {pct('Near')} {sf('0.0', '(`self.Zoom`)', '_in')})))))))
(fn `ReadKeys`
  (params (Car :type "{NIVA} Object Reference"))
  (for _a (range {ACT['Hand']} {len(A)})
    ; over the map only the map's own key counts
    (if (or (not (`{NIVA}.MapOn` Car)) (== _a {ACT['Map']}))
      (bind _k {at('KeyIs', own('K', '_a'))}) (bind _p {at('KeyIs', own('P', '_a'))})
      (if (or (`self.WasInputKeyJustPressed` _k) (and {yes('Pad')} (`self.WasInputKeyJustPressed` _p))) (`self.DoAction` Car _a true))
      (if (or (`self.WasInputKeyJustReleased` _k) (and {yes('Pad')} (`self.WasInputKeyJustReleased` _p))) (`self.DoAction` Car _a false)))))
(fn `SpeakHud`
  ; words of the display with the keys as they are now
  (set `self.English` {yes('Lang')}) (set `self.Unit` {sf('0.621371', '1.0', yes('Units'))})
  (`{HUD}.Speak` (`self.Hud`) (select `bool` {yes('Units')} :`false` (select `bool` (`self.English`) :`true` "km/h" :`false` "km/saat") :`true` (select `bool` (`self.English`) :`true` "mph" :`false` "mil/saat")) {W('speed')} {W('slope')} {W('spin')} {W('stop')} {W('sprint')} {glue(keyof('Home'), '"   "', W('home'))}
    {glue('"Esc  "', W('hint'), *[x for a in ('Map', 'Camera', 'Cabin', 'Belt', 'Storm', 'Night', 'Hide') for x in ('"      "', keyof(a), '"  "', lng('Act', ACT[a]))])} {glue(W('stuck'), '" ("', keyof('Gas'), '", "', keyof('Brake'), '")"')})
  (`{ATLAS}.Speak` (`self.Atlas`) {W('test')} {W('valley')} {W('maptip')} {glue(keyof('Map'), '"   "', W('mapback'))} {W('mapclear')} {W('maphelp')}))
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  ; the first moments are black: lights and lamps are prepared behind it
  (`PlayerCameraManager.StartCameraFade` (`GameplayStatics.GetPlayerCameraManager` 0) 1.0 0.0 1.8 (struct :`R` 0 :`G` 0 :`B` 0 :`A` 1) false false)
  (`self.LoadSave`)
  (set `self.Hud` (cast `{HUD}` (`|CreateWidget` "{HUD}.WBP_Hud_C" self))) (`UserWidget.AddToPlayerScreen` (`self.Hud`) 5)
  (set `self.Menu` (cast `{MENU}` (`|CreateWidget` "{MENU}.WBP_Menu_C" self))) (set `{MENU}.Save` (`self.Menu`) (`self.Save`)) (`UserWidget.AddToPlayerScreen` (`self.Menu`) 20) (`Widget.SetVisibility` (`self.Menu`) "Collapsed")
  (set `self.Atlas` (`|SpawnActorFromClass` :`Class` "{ATLAS}.BP_Atlas_C" :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (0.0 0.0 0.0) (struct :`Yaw` 0) (1.0 1.0 1.0))))
  ; on the test ground: its own small map, its readings, and the way back to the valley in the menu. The cast is pure: in the valley it finds nothing and the rest must still run
  (bind (_ground _there) (cast `{TEST}` (`GameplayStatics.GetActorOfClass` "{TEST}.BP_TestGround_C") :!pure true))
  (if _there (set `self.Test` _ground) (`Image.SetBrushFromMaterial` (`{HUD}.MiniMap` (`self.Hud`)) "{ROOT}/Materials/M_MiniMapTest.M_MiniMapTest") (set `{MENU}.OnTest` (`self.Menu`) true))
  ; how the map was opened. go: straight behind the wheel (the tests), prep: behind the preparing screen, otherwise: the start screen. The world is not drawn before the menu says so
  (bind _way (`GameModeBase.OptionsString` (`GameplayStatics.GetGameMode`))) (set `{MENU}.English` (`self.Menu`) {yes('Lang')})
  (if (`GameplayStatics.HasOption` _way "go") (`GameplayStatics.SetEnableWorldRendering` true)
    (elif (`GameplayStatics.HasOption` _way "prep") (`{MENU}.Rest` (`self.Menu`) true) (`{MENU}.Prepare` (`self.Menu`) 0.3)
      (else (`{MENU}.Home` (`self.Menu`)))))
  (`self.SpeakHud`) (set `self.Ready` true))
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`parent.ReceiveTick` DeltaSeconds)
  (if (`self.Ready`)
    (if (`KismetSystemLibrary.IsValid` (`self.VehicleHud`)) (`UserWidget.RemoveFromParent` (`self.VehicleHud`)))
    (bind (_niva _isniva) (cast `{NIVA}` (`self.K2_GetPawn`) :!pure true))
    (if _isniva
      ; the car, its driver and the sky must be there before the settings can reach them
      (if (and (not (`self.Applied`)) (`KismetSystemLibrary.IsValid` (`{NIVA}.Driver` _niva)) (> (`GameplayStatics.GetTimeSeconds`) 0.9))
        (set `self.Applied` true) (set `{MENU}.Niva` (`self.Menu`) _niva) (set `{MENU}.English` (`self.Menu`) {yes('Lang')}) (`GameUserSettings.LoadSettings` {S_} true) (`{MENU}.ApplyAll` (`self.Menu`)) (`{MENU}.Speak` (`self.Menu`))
        ; the template's own keys must be silent: every key is read below
        (`EnhancedInputSubsystemInterface.ClearAllMappings` (subsystem `EnhancedInputLocalPlayerSubsystem`))
        (if (and (`Widget.IsVisible` (`self.Menu`)) (== (`{MENU}.Mode` (`self.Menu`)) 1)) (`GameplayStatics.SetGamePaused` true) (`{MENU}.Hand` (`self.Menu`) true) (else (`{MENU}.Hand` (`self.Menu`) false))))
      ; behind the start screen and the preparing screen the car makes no sound and hears no key
      (bind _behind (and (`Widget.IsVisible` (`self.Menu`)) (or (== (`{MENU}.Mode` (`self.Menu`)) 1) (== (`{MENU}.Mode` (`self.Menu`)) 2)))) (if _behind (set `{NIVA}.Volume` _niva 0.0))
      ; the display makes room for the menu
      (`Widget.SetVisibility` (`self.Hud`) (select `bool` (or (`self.Hidden`) (and (`Widget.IsVisible` (`self.Menu`)) (!= (`{MENU}.Mode` (`self.Menu`)) 3))) :`true` "Collapsed" :`false` "HitTestInvisible" :!type `ESlateVisibility Enum`))
      (if (and (not (`GameplayStatics.IsGamePaused`)) (not _behind))
        (if (not (`{NIVA}.MapOn` _niva)) (`self.Pedals` _niva DeltaSeconds) (`self.MoveZoom` _niva DeltaSeconds)) (`self.ReadKeys` _niva)
        (bind _move (`{NIVA}.Chaos Wheeled Vehicle Movement Component` _niva)) (bind _speed (* 0.036 (`self.Unit`) (`ChaosVehicleMovementComponent.GetForwardSpeed` _move)))
        (`{HUD}.Refresh` (`self.Hud`) _speed (`ChaosVehicleMovementComponent.GetCurrentGear` _move) {yes('ShowFps')} DeltaSeconds (`ChaosVehicleMovementComponent.GetUseAutoGears` _move)) (`{HUD}.Layout` (`self.Hud`) {val('Hud')} {yes('MiniMap')} {yes('Hints')})
        (set `self.SpeakWait` (- (`self.SpeakWait`) DeltaSeconds)) (if (<= (`self.SpeakWait`) 0.0) (set `self.SpeakWait` 1.0) (`self.SpeakHud`))
        (bind _atlas (`self.Atlas`)) (`{HUD}.ShowGoal` (`self.Hud`) (`{ATLAS}.HasGoal` _atlas) (`KismetMathLibrary.VSize` (* (- (`{ATLAS}.Goal` _atlas) (* 0.01 (`Actor.K2_GetActorLocation` _niva))) (1.0 1.0 0.0))) (`KismetMathLibrary.FMax` 0.0 (- 1.0 (* 4.0 (`{ATLAS}.T` _atlas)))))
        ; the gearbox can also be changed by its key: the setting follows
        (`KismetArrayLibrary.Array_Set` (`{SAVE}.V` (`self.Save`)) {SET['Gearbox']} (select `bool` (`{NIVA}.ManualGears` _niva) :`true` 1 :`false` 0) true)
        (`{HUD}.ShowStuck` (`self.Hud`) (and {yes('Hints')} (> (`{NIVA}.StuckTime` _niva) 2.5)))
        ; what the eyes rest on, in words; and the telephone opens the map
        (bind _driver (`{NIVA}.Driver` _niva))
        (if (`KismetSystemLibrary.IsValid` _driver) (if (>= (`{DRIVER}.Spot` _driver) 0) (bind _words (`{NIVA}.NameOf` _niva (`KismetArrayLibrary.Array_Get` (`{DRIVER}.SpotDo` _driver) (`{DRIVER}.Spot` _driver)))) (`{HUD}.ShowDot` (`self.Hud`) true _words) (else (`{HUD}.ShowDot` (`self.Hud`) false ""))))
        (if (`KismetSystemLibrary.IsValid` (`self.Test`)) (bind _t (`self.Test`)) (`{HUD}.ShowTest` (`self.Hud`) (* (`self.Unit`) (`{TEST}.Kmh` _t)) {' '.join(f'(`{TEST}.{k}` _t)' for k in ('Slope', 'Slip', 'BrakeFrom', 'BrakeTo', 'BrakeWay', 'Sprint', 'RunTime', 'Running'))} (select `bool` {yes('Units')} :`false` "km/s" :`true` "mph") {W('sec')}))
        (if (`{NIVA}.AskMap` _niva) (set `{NIVA}.AskMap` _niva false) (`{ATLAS}.Toggle` (`self.Atlas`)))))))
; the heaviest case for measuring: a full storm at full throttle. Only the console command 'ke * Bench' of test builds reaches it
(event `Bench`
  (`{MENU}.CloseMenu` (`self.Menu`)) (bind _wx (cast `{WX}` (`GameplayStatics.GetActorOfClass` "{WX}.BP_Weather_C"))) (set `{WX}.WantStorm` _wx true) (set `{WX}.StormNow` _wx 1.0) (set `{WX}.Depth` _wx 0.2)
  (bind _car (cast `{NIVA}` (`self.K2_GetPawn`))) (`KismetSystemLibrary.Delay` 1.0)
  (`ChaosVehicleMovementComponent.SetThrottleInput` (`{NIVA}.Chaos Wheeled Vehicle Movement Component` _car) 0.75) (`ChaosVehicleMovementComponent.SetSteeringInput` (`{NIVA}.Chaos Wheeled Vehicle Movement Component` _car) 0.32)
  (`KismetSystemLibrary.Delay` 6.0) (`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui" self))
(event `Key|Escape` :paused true (:`Pressed` (`self.ToggleMenu`)))
(event `Key|Gamepad_Special_Right` :paused true (:`Pressed` (`self.ToggleMenu`)))
(event `Key|Gamepad_FaceButton_Right` :paused true :consume false (:`Pressed` (if (`Widget.IsVisible` (`self.Menu`)) (`{MENU}.Back` (`self.Menu`)))))
''')
c.finish(O=EAL.load_asset(f'{UI}/DA_Options'), should_perform_full_tick_when_paused=True, Unit=1.0)
player(f'{OWN}.BP_NivaController_C')
print('OK')
