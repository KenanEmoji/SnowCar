import unreal, json
A = json.load(open('D:/SnowCarUE/Import/cam.json'))
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0); m = p.get_editor_property('vehicle_movement_component')
wx = unreal.GameplayStatics.get_actor_of_class(w, unreal.load_object(None, '/Game/SnowCar/Blueprints/BP_Weather.BP_Weather_C'))
for k, v in A.get('car', {}).items(): p.set_editor_property(k, v, unreal.PropertyAccessChangeNotifyMode.NEVER)
for k, v in A.get('weather', {}).items(): wx.set_editor_property(k, v, unreal.PropertyAccessChangeNotifyMode.NEVER)
if 'at' in A:
    x, y, yaw = A['at']; h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, y * 100, 20000), unreal.Vector(x * 100, y * 100, -2000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p], unreal.DrawDebugTrace.NONE, True)
    z = h.to_tuple()[4].z; p.set_actor_location_and_rotation(unreal.Vector(x * 100, y * 100, z + 25), unreal.Rotator(0, 0, yaw), False, True); m.reset_vehicle() if hasattr(m, 'reset_vehicle') else None
if 'throttle' in A: m.set_throttle_input(A['throttle'])
if 'steer' in A: m.set_steering_input(A['steer'])
if 'brake' in A: m.set_brake_input(A['brake'])
if 'arm' in A: a = [c for c in p.get_components_by_class(unreal.SpringArmComponent) if c.get_name() == 'BackSpringArm'][0]; a.set_editor_property('target_arm_length', A['arm'][0]); a.set_relative_rotation(unreal.Rotator(0, A['arm'][1], A['arm'][2]), False, False)
p.call_method('ApplyCamera')
if A.get('shot'): unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1600x900')
print([round(v) for v in p.get_actor_location().to_tuple()], round(m.get_forward_speed() * 0.036, 1))
