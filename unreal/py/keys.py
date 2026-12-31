"""Plays a list of timed actions in the running game and writes what happened: keys as a player presses them, speed, camera."""
from common import *
S = 'SlateInspectorToolset.SlateInspectorToolset'; A = json.load(open(f'{IMPORT}/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); pc = unreal.GameplayStatics.get_player_controller(w, 0); p = unreal.GameplayStatics.get_player_pawn(w, 0); a = pc.get_editor_property('Atlas'); m = p.get_editor_property('vehicle_movement_component'); menu = pc.get_editor_property('Menu')
if menu.is_visible(): menu.call_method('CloseMenu')
unreal.WidgetLibrary.set_focus_to_game_viewport(); out = []; st = {'t': unreal.GameplayStatics.get_real_time_seconds(w), 'i': 0, 'n': -1, 'last': None, 'jump': 0.0}
def say(why): r = p.get_actor_location(); out.append(f"{why}: map {a.get_editor_property('Open')} {a.get_editor_property('T'):.2f}, {m.get_forward_speed() * 0.036:.0f} km/h, camera {p.get_editor_property('CamIndex')}, menu {menu.is_visible()}, mouse {pc.get_editor_property('show_mouse_cursor')}, brake lamp {p.get_editor_property('Braking')}, goal {str(pc.get_editor_property('Hud').get_editor_property('Goal').get_text())}")
def tick(_):
    t = unreal.GameplayStatics.get_real_time_seconds(w) - st['t']
    c = pc.get_editor_property('player_camera_manager'); q = c.get_camera_location(); r = c.get_camera_rotation().get_forward_vector()
    if A.get('trace'): l = p.get_actor_location(); out.append(f"# {t:.4f} {a.get_editor_property('T'):.4f} {q.x-l.x:.2f} {q.y-l.y:.2f} {q.z-l.z:.2f} {r.x:.4f} {r.y:.4f} {r.z:.4f} {c.get_fov_angle():.3f}")
    while st['i'] < len(A['run']) and t >= A['run'][st['i']][0]:
        e = A['run'][st['i']]; st['i'] += 1
        if e[1] == 'key': tool(S, 'PressKey', key=e[2], userIndex=0, repeatCount=1)
        elif e[1] == 'down': tool(S, 'KeyDown', key=e[2], userIndex=0)
        elif e[1] == 'up': tool(S, 'KeyUp', key=e[2], userIndex=0)
        elif e[1] == 'cam': p.set_editor_property('CamIndex', e[2], unreal.PropertyAccessChangeNotifyMode.NEVER); p.call_method('ApplyCamera')
        say(f"{t:.1f} s {' '.join(map(str, e[1:]))}")
    if st['i'] >= len(A['run']): unreal.unregister_slate_post_tick_callback(H); open('D:/SnowCarUE/Import/fly.txt', 'w').write('\n'.join(out))
import os
if os.path.exists('D:/SnowCarUE/Import/fly.txt'): os.remove('D:/SnowCarUE/Import/fly.txt')
H = unreal.register_slate_post_tick_callback(tick)
