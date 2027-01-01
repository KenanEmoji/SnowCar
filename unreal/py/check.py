"""Without the editor, in a second: builds the graph text of a step and looks whether its brackets close. usage: D:/UE_5.9/Engine/Binaries/ThirdParty/Python3/3.13/Win64/python.exe py/check.py menu.py controller.py"""
import os, re, sys
from unittest.mock import MagicMock
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.dont_write_bytecode = True; sys.modules['unreal'] = MagicMock(); import bp, wbp
def look(who, text):
    depth, quoted, start, line, name = 0, None, 0, 1, '?'; bad = 0
    for raw in text.split('\n'):
        m = re.match(r'\((fn|event) `([^`]+)`', raw)
        if m:
            if depth: print(f'{who}: {name} (line {start}) lacks {depth} closing'); bad += 1
            depth, name, start = 0, m[2], line
        q = None
        for c in raw:
            if q: q = None if c == q else q
            elif c in '"`': q = c
            elif c == ';': break
            elif c == '(': depth += 1
            elif c == ')':
                depth -= 1
                if depth < 0: print(f'{who}: {name}, line {line - start} of it: one closing too many: ...{raw[-90:]}'); bad += 1; depth = 0
        line += 1
    if depth: print(f'{who}: {name} lacks {depth} closing'); bad += 1
    return bad
total = 0
def write(self, text): global total; total += look(getattr(self, 'path', '?').split('.')[-1], text)
bp.tool = wbp.tool = MagicMock(); bp.Bp.write = wbp.Wbp.write = write; wbp.Bp = bp.Bp
for f in sys.argv[1:]: exec(compile(open(f'{here}/{f}', encoding='utf8').read(), f, 'exec'), {'__name__': '__main__'})
print('brackets:', total or 'all close')
