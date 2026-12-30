"""Starts or stops recording the running game. cam.json: start and stop as below, writes Saved/BouncedWavFiles/<name>.wav (start: true, stop: name). Also prints the levels."""
import json, unreal
A = json.load(open('D:/SnowCarUE/Import/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0); m = p.get_editor_property('vehicle_movement_component')
L = unreal.AudioMixerLibrary if hasattr(unreal, 'AudioMixerLibrary') else unreal.AudioMixerBlueprintLibrary
unreal.SystemLibrary.execute_console_command(w, 'au.DisableAppVolume 1')
print({c.get_name(): (round(c.get_editor_property('volume_multiplier'), 3), round(c.get_editor_property('pitch_multiplier'), 2), c.is_playing()) for c in p.get_components_by_class(unreal.AudioComponent)}, 'rpm', round(m.get_engine_rotation_speed()), 'gear', m.get_current_gear(), 'km/h', round(m.get_forward_speed() * .036), 'ground', round(p.get_editor_property('Ground'), 2), 'load', round(p.get_editor_property('LoadNow'), 2))
if A.get('start'): L.start_recording_output(w, 60.0)
if A.get('stop'): L.stop_recording_output(w, unreal.AudioRecordingExportType.WAV_FILE, A['stop'], '')
