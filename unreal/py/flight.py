"""Freezes the flight at given moments and photographs each: {"cam":0,"ts":[..],"name":"f"}"""
import json, unreal
A = json.load(open('D:/SnowCarUE/Import/cam.json')); w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); pc = unreal.GameplayStatics.get_player_controller(w, 0); p = unreal.GameplayStatics.get_player_pawn(w, 0); a = pc.get_editor_property('Atlas'); NV = unreal.PropertyAccessChangeNotifyMode.NEVER; m = pc.get_editor_property('Menu')
cmd = lambda c: unreal.SystemLibrary.execute_console_command(w, c)
if m.is_visible(): m.call_method('CloseMenu')
cmd('DisableAllScreenMessages'); unreal.GameplayStatics.set_global_time_dilation(w, 0.0001)
if a.get_editor_property('Open') and a.get_editor_property('T') <= 0: pass
if 'cam' in A: p.set_editor_property('CamIndex', A['cam'], NV)
if not a.get_editor_property('Open'): a.call_method('Toggle')
p.call_method('ApplyCamera')
S = {'i': 0, 'n': 0}
def tick(_):
    i, n = S['i'], S['n']; S['n'] += 1
    if i >= len(A['ts']): unreal.unregister_slate_post_tick_callback(H); unreal.GameplayStatics.set_global_time_dilation(w, 1.0); open('D:/SnowCarUE/Import/fly.txt', 'w').write('done'); return
    if n == 0: a.set_editor_property('T', A['ts'][i], NV)
    if n == 22: cmd(f'HighResShot 1600x900 filename="D:/SnowCarUE/Saved/pics/{A["name"]}{i}.png"')
    if n == 26: S['i'] += 1; S['n'] = 0
import os
if os.path.exists('D:/SnowCarUE/Import/fly.txt'): os.remove('D:/SnowCarUE/Import/fly.txt')
H = unreal.register_slate_post_tick_callback(tick)
