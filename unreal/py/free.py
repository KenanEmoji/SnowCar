"""Moves the cabin camera of the running game (not the asset) anywhere around the car and takes a picture. Values are in the car's space, cm."""
import json, unreal
A = json.load(open('D:/SnowCarUE/Import/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0)
wx = unreal.GameplayStatics.get_actor_of_class(w, unreal.load_object(None, '/Game/SnowCar/Blueprints/BP_Weather.BP_Weather_C'))
for k, v in A.get('car', {}).items(): p.set_editor_property(k, v, unreal.PropertyAccessChangeNotifyMode.NEVER)
for k, v in A.get('weather', {}).items(): wx.set_editor_property(k, v, unreal.PropertyAccessChangeNotifyMode.NEVER)
if 'gear' in A: p.get_editor_property('vehicle_movement_component').set_target_gear(A['gear'], True)
for c in A.get('cmd', []): unreal.SystemLibrary.execute_console_command(w, c)
if 'from' in A:
    f, u = unreal.Vector(*A['from']), unreal.Vector(*A['to']); c = [x for x in p.get_components_by_class(unreal.CameraComponent) if x.get_name() == 'CabinCamera'][0]
    c.set_relative_location_and_rotation(f, unreal.MathLibrary.find_look_at_rotation(f, u), False, True); c.set_field_of_view(A.get('fov', 78.0)); p.set_editor_property('CamIndex', 2, unreal.PropertyAccessChangeNotifyMode.NEVER); p.call_method('ApplyCamera')
    if A.get('outside', True): p.set_editor_property('Inside', False, unreal.PropertyAccessChangeNotifyMode.NEVER)
if 'shot' in A: unreal.SystemLibrary.execute_console_command(w, f"HighResShot 1600x900 filename=\"D:/SnowCarUE/Saved/pics/{A['shot']}.png\"")
