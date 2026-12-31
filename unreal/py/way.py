"""Puts the car in many places with houses and trees around, asks for the flight path and reports how often it is free."""
from common import *
import math, random
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); pc = unreal.GameplayStatics.get_player_controller(w, 0); p = unreal.GameplayStatics.get_player_pawn(w, 0); a = pc.get_editor_property('Atlas'); m = pc.get_editor_property('Menu'); mv = p.get_editor_property('vehicle_movement_component'); NV = unreal.PropertyAccessChangeNotifyMode.NEVER
if m.is_visible(): m.call_method('CloseMenu')
W = layout('world')['world']; random.seed(3); spots = [('start', W['spawn']['x'], W['spawn']['z'], -90)]
for i, h in enumerate(W['houses'][:10]):
    x, _, z = h['p']; k = random.uniform(0, 360); spots.append((f'house {i}', x + 13 * math.cos(math.radians(k)), z + 13 * math.sin(math.radians(k)), k)) # the house is behind the car
for i in range(8): t = random.choice(W['trees']); spots.append((f'tree {i}', t[0] + 4, t[2] + 4, 45))
for i in (10, 40, 70, 100, 130): q, r = W['track'][i], W['track'][i + 1]; spots.append((f'road {i}', q[0], q[2], math.degrees(math.atan2(r[2] - q[2], r[0] - q[0]))))
G = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1; out = []; S = {'i': 0, 'n': 0}
def tick(_):
    i, n = S['i'], S['n']; S['n'] += 1
    if i >= len(spots): unreal.unregister_slate_post_tick_callback(H); open('D:/SnowCarUE/Import/fly.txt', 'w').write('\n'.join(out)); return
    name, x, y, yaw = spots[i]
    if n == 0:
        h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, y * 100, 30000), unreal.Vector(x * 100, y * 100, -2000), G, True, [p], unreal.DrawDebugTrace.NONE, True); p.set_actor_location_and_rotation(unreal.Vector(x * 100, y * 100, h.to_tuple()[4].z + 25), unreal.Rotator(0, 0, yaw), False, True)
    if n == 45:
        a.call_method('Measure'); a.call_method('FeelGround', (0.0,)); a.call_method('Choose'); steep, blocked = a.get_editor_property('Steep'), a.get_editor_property('Least')
        a.set_editor_property('Steep', 0.73, NV); a.call_method('Path', (0.0,)); last = a.get_editor_property('At'); old = []
        for k in range(1, 14):
            a.call_method('Path', (0.045 * k,)); at = a.get_editor_property('At'); h = unreal.SystemLibrary.sphere_trace_single(w, last, at, 80.0, G, True, [p], unreal.DrawDebugTrace.NONE, True); last = at
            if h: old.append(f"{0.045 * k:.2f} {h.to_tuple()[9].get_name() if h.to_tuple()[9] else ''}")
        out.append(f"{name}: steepness {steep:.2f} touches {blocked}; the plain path hits {len(old)}"); S['i'] += 1; S['n'] = 0
import os
if os.path.exists('D:/SnowCarUE/Import/fly.txt'): os.remove('D:/SnowCarUE/Import/fly.txt')
H = unreal.register_slate_post_tick_callback(tick)
