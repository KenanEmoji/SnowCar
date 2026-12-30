"""Frame times of the running game over six seconds, written to Import/perf.txt."""
import time, unreal
D = []; T = [time.perf_counter(), None]; T[1] = T[0]
def tick(_):
    n = time.perf_counter(); D.append(n - T[1]); T[1] = n
    if n - T[0] > 6:
        unreal.unregister_slate_post_tick_callback(H); d = sorted(D[5:]); m = sum(d) / len(d)
        open('D:/SnowCarUE/Import/perf.txt', 'w').write(f'{1/m:.0f} fps mean, {1/d[int(len(d)*.99)]:.0f} fps at the slowest 1 %, worst {d[-1]*1000:.0f} ms, {len(d)} frames')
H = unreal.register_slate_post_tick_callback(tick)
