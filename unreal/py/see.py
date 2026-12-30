"""State of the running game and a picture of it."""
from common import *
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); print('world', w)
if w:
    p = unreal.GameplayStatics.get_player_pawn(w, 0); print(p.get_name() if p else 'no pawn')
    if p:
        m = p.get_editor_property('vehicle_movement_component'); l = p.get_actor_location(); r = p.get_actor_rotation()
        print('at', [round(v) for v in l.to_tuple()], 'roll/pitch/yaw', round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1), 'km/h', round(m.get_forward_speed() * 0.036, 1), 'gear', m.get_current_gear(), 'rpm', round(m.get_engine_rotation_speed()))
    unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1600x900')
