"""Real mouse events on the game view: {"do":[["scroll",3,0.7,0.4],["click",0.3,0.3,"left"],["press"],["move",dx,dy],["up"],["button","+"]]}"""
from common import *
import re
S = 'SlateInspectorToolset.SlateInspectorToolset'; A = json.load(open(f'{IMPORT}/cam.json')); s = tool(S, 'Snapshot', ref='', maxDepth=60); s = str(s['returnValue'] if isinstance(s, dict) else s)
m = re.search(r'viewport.*?\[pos=(-?\d+),(-?\d+) size=(\d+),(\d+)\] \[ref=(\w+)\]', s); X, Y, Wd, H = map(int, m.groups()[:4]); vp = m.group(5)
for a in A['do']:
    if a[0] == 'scroll': r = tool(S, 'Scroll', ref=vp, params=dict(ticks=a[1], position=dict(x=a[2], y=a[3])))
    elif a[0] == 'click': r = tool(S, 'Click', ref=vp, params=dict(button=a[3] if len(a) > 3 else 'left', position=dict(x=a[1], y=a[2])))
    elif a[0] == 'press': r = tool(S, 'MouseDown', ref=vp)
    elif a[0] == 'move': r = tool(S, 'MouseMove', x=X + Wd * a[1], y=Y + H * a[2])
    elif a[0] == 'up': r = tool(S, 'MouseUp')
    elif a[0] == 'button': k = re.search(r'button "[^"]*' + re.escape(a[1]) + r'[^"]*".*?\[umg=WBP.*?\[ref=(\w+)\]', s); r = tool(S, 'Click', ref=k.group(1)) if k else 'not found'
    print(a, r, '' if 'True' in str(r) else tool(S, 'LastRefusal'))
