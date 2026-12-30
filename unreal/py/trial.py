"""Drives the running game through a few tests and writes Import/trial.txt: acceleration, braking, coasting, turning, holding on a slope."""
import json, math, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0); m = p.get_editor_property('vehicle_movement_component')
now = lambda: unreal.GameplayStatics.get_time_seconds(w); kmh = lambda: m.get_forward_speed() * 0.036; out = []
def ground(x, y): return unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, y * 100, 20000), unreal.Vector(x * 100, y * 100, -2000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p], unreal.DrawDebugTrace.NONE, True).to_tuple()[4].z
def put(x, y, yaw): p.set_actor_location_and_rotation(unreal.Vector(x * 100, y * 100, ground(x, y) + 20), unreal.Rotator(0, 0, yaw), False, True); m.reset_vehicle() if hasattr(m, 'reset_vehicle') else None; go(0, 0, 0)
def go(gas, brake, steer, hand=False): m.set_throttle_input(gas); m.set_brake_input(brake); m.set_steering_input(steer); m.set_handbrake_input(hand)
P = json.load(open('D:/SnowCarUE/Import/world_places.json')); road = P['road']; T = track = P['track']
def flat(a, b): return math.dist(a, b) / 100
def run():
    for name, (x, y, yaw), top in (('snow', P['snow'], 60), ('road', road, 70)):
        put(x, y, yaw); yield 1.5
        t0 = now(); go(1, 0, 0)
        while kmh() < top and now() - t0 < 14: yield 0
        a = p.get_actor_location().to_tuple()[:2]; v0 = kmh(); out.append(f'{name}: 0-{v0:.0f} km/h in {now() - t0:.1f} s'); t1 = now(); go(0, 1, 0); yaw0 = p.get_actor_rotation().yaw
        while kmh() > 1.0 and now() - t1 < 9: yield 0
        out.append(f'{name}: brakes from {v0:.0f} stop in {now() - t1:.1f} s, {flat(a, p.get_actor_location().to_tuple()[:2]):.1f} m, turned {p.get_actor_rotation().yaw - yaw0:.0f} deg'); go(0, 0, 0); yield 0.6
        out.append(f'{name}: after stop {kmh():.1f} km/h')
    x, y, yaw = P['snow']; put(x, y, yaw); yield 1.2; go(1, 0, 0); t0 = now()
    while kmh() < 50 and now() - t0 < 12: yield 0
    a = p.get_actor_location().to_tuple()[:2]; t1 = now(); go(0, 0, 0)
    while kmh() > 3 and now() - t1 < 14: yield 0
    out.append(f'snow: rolls from 50 to {kmh():.0f} km/h in {now() - t1:.1f} s, {flat(a, p.get_actor_location().to_tuple()[:2]):.0f} m')
    for v, hand in ((30, False), (55, False), (45, True)):
        put(x, y, yaw); yield 1.2; go(1, 0, 0); t0 = now()
        while kmh() < v and now() - t0 < 12: yield 0
        go(0.45, 0, 1, hand); yield 0.7; y0 = p.get_actor_rotation().yaw; t1 = now(); roll = side = 0
        while now() - t1 < 1.2: roll = max(roll, abs(p.get_actor_rotation().roll)); side = max(side, abs(p.get_velocity().dot(p.get_actor_right_vector())) / 100); yield 0
        d = (p.get_actor_rotation().yaw - y0 + 540) % 360 - 180; out.append(f'turn at {v}{" handbrake" if hand else ""}: {d / 1.2:.0f} deg/s, speed now {kmh():.0f}, sideways up to {side:.1f} m/s, roll {roll:.0f} deg')
    for s in P['slopes']:
        put(*s); yield 2.0; a = p.get_actor_location().to_tuple()[:2]; r = p.get_actor_rotation(); yield 3.0; out.append(f'left alone on a {math.hypot(r.pitch, r.roll):.0f} deg slope: moved {flat(a, p.get_actor_location().to_tuple()[:2]):.2f} m in 3 s')
for k, v in json.load(open('D:/SnowCarUE/Import/cam.json')).get('car', {}).items(): p.set_editor_property(k, v)
G = run(); S = {'until': 0}
def tick(_):
    try:
        if now() < S['until']: return
        S['until'] = now() + (next(G) or 0)
    except StopIteration: end('done')
    except Exception as e: end(f'failed: {e!r}')
def end(why): unreal.unregister_slate_post_tick_callback(H); go(0, 0, 0); open('D:/SnowCarUE/Import/trial.txt', 'w').write('\n'.join(out + [why]))
H = unreal.register_slate_post_tick_callback(tick)
