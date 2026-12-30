"""Moves the cabin camera of the running game (not the asset) anywhere around the car. Values are in the car's space, cm."""
import json, unreal
A = json.load(open('D:/SnowCarUE/Import/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0)
f, u = unreal.Vector(*A['from']), unreal.Vector(*A['to']); c = [x for x in p.get_components_by_class(unreal.CameraComponent) if x.get_name() == 'CabinCamera'][0]
c.set_relative_location_and_rotation(f, unreal.MathLibrary.find_look_at_rotation(f, u), False, True); p.set_editor_property('CamIndex', 2); p.call_method('ApplyCamera')
unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1600x900')
