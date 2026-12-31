import json, unreal
A = json.load(open('D:/SnowCarUE/Import/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); pc = unreal.GameplayStatics.get_player_controller(w, 0)
hud, menu = pc.get_editor_property('Hud'), pc.get_editor_property('Menu')
for n in A.get('menu', []): menu.call_method(n)
if 'panel' in A: menu.get_editor_property('Panel').set_visibility(unreal.SlateVisibility.VISIBLE if A['panel'] else unreal.SlateVisibility.COLLAPSED)
if A.get('map'): pc.get_editor_property('Atlas').call_method('Toggle')
for k, d in A.get('step', []): menu.call_method('Step', (k, d))
print({k: str(menu.get_editor_property(f'Value{k}').get_text()) for k in ('Preset', 'Scale', 'Shadow', 'Light', 'Window', 'Size', 'Limit', 'Sync', 'Gearbox', 'SideLamps', 'Fps', 'Volume')}, 'visible', menu.is_visible())
unreal.SystemLibrary.execute_console_command(w, 'Shot showui')
