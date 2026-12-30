"""Keeps one hidden editor alive and runs the steps that ue.sh drops into Saved/steps. Local files only."""
import contextlib, io, os, traceback, unreal
BOX = 'D:/SnowCarUE/Saved/steps'
os.makedirs(BOX, exist_ok=True)
state = {'busy': False}
def tick(_dt):
    if state['busy']: return
    for f in sorted(os.listdir(BOX)):
        if not f.endswith('.py'): continue
        state['busy'] = True; path = f'{BOX}/{f}'; text = open(path, encoding='utf8').read(); os.remove(path); out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out): exec(compile(text, f, 'exec'), {'__name__': '__main__', '__file__': f})
            end = 'OK'
        except SystemExit: end = 'OK'
        except BaseException: end = 'FAILED\n' + traceback.format_exc()
        with open(path[:-3] + '.tmp', 'w', encoding='utf8') as o: o.write(out.getvalue() + end + '\n')
        os.replace(path[:-3] + '.tmp', path[:-3] + '.out'); state['busy'] = False
        return
handle = unreal.register_slate_post_tick_callback(tick)
open(BOX + '/ready', 'w').close()
unreal.log('SC server ready')
