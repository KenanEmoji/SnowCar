"""Presses keys as a player would and prints what changed."""
from common import *
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); pc = unreal.GameplayStatics.get_player_controller(w, 0); p = unreal.GameplayStatics.get_player_pawn(w, 0); m = pc.get_editor_property('Menu'); h = pc.get_editor_property('Hud'); mv = p.get_editor_property('vehicle_movement_component')
A = json.load(open(f'{IMPORT}/cam.json'))
if A.get('focus'): unreal.WidgetLibrary.set_input_mode_game_only(pc); unreal.WidgetLibrary.set_focus_to_game_viewport()
for k in A.get('press', []): tool('SlateInspectorToolset.SlateInspectorToolset', 'PressKey', key=k, userIndex=0, repeatCount=1)
print('menu', m.is_visible(), 'paused', unreal.GameplayStatics.is_game_paused(w), 'map', h.get_editor_property('MapOpen'), 'camera', p.get_editor_property('CamIndex'), 'muted', p.get_editor_property('Muted'), 'hidden', pc.get_editor_property('Hidden'), 'windows', p.get_editor_property('WantLeft'), p.get_editor_property('WantRight'), 'auto gears', mv.get_use_auto_gears(), 'gear', mv.get_target_gear(), 'manual', p.get_editor_property('ManualGears'), 'signal', p.get_editor_property('Signal'), 'hazard', p.get_editor_property('Hazard'), 'side', p.get_editor_property('SideLamps'))
