"""options.json as numbers and lists for the graphs: SET['Seat'] is the number of a setting, ACT['Hand'] of an action, WORD['quit'] of a word."""
import json, os
D = json.load(open('D:/SnowCar/unreal/options.json', encoding='utf8')); S, A, K, W, SEC = D['settings'], D['actions'], D['keys'], D['words'], D['sections']
SET, ACT, WORD, KEY, SECT = {s['id']: i for i, s in enumerate(S)}, {a['id']: i for i, a in enumerate(A)}, {w: i for i, w in enumerate(W)}, {k['key']: i for i, k in enumerate(K)}, {s['id']: i for i, s in enumerate(SEC)}
def costs():
    """Milliseconds of every step of a setting, measured by cost.mjs. Without the file nothing is shown."""
    p = 'D:/SnowCar/unreal/costs.json'; return json.load(open(p)) if os.path.exists(p) else {}
def table():
    names, cost, C = [], [], costs(); T = {k: [] for k in ('SetAz', 'SetEn', 'SetTextAz', 'SetTextEn', 'SetSuffix', 'SetSec', 'SetLo', 'SetHi', 'SetStep', 'SetDef', 'SetFirst', 'SetCount', 'SetCost', 'RowSec', 'RowKind', 'RowRef')}
    for s in S:
        n = s.get('names'); T['SetAz'].append(s['az']); T['SetEn'].append(s['en']); T['SetTextAz'].append(s['taz']); T['SetTextEn'].append(s['ten']); T['SetSuffix'].append(s.get('suffix', '')); T['SetSec'].append(SECT.get(s['sec'], -1)); T['SetDef'].append(s['def'])
        T['SetLo'].append(0 if n is not None else s['lo']); T['SetHi'].append(max(0, len(n) - 1) if n is not None else s['hi']); T['SetStep'].append(1 if n is not None else s['step']); T['SetFirst'].append(len(names)); T['SetCount'].append(len(n) if n is not None else -1); names += n or []
        c = C.get(s['id']); T['SetCost'].append(len(cost) if c else -1); cost += [float(v) for v in c] if c else []
    # what stands under what: the keys come first in their section, then the wheel and the mouse
    for i, sec in enumerate(SEC):
        def row(kind, ref): T['RowSec'].append(i); T['RowKind'].append(kind); T['RowRef'].append(ref)
        if sec['id'] == 'control':
            for a in range(len(A)): row(1, a)
            row(2, WORD['wheel'])
        for j, s in enumerate(S):
            if s['sec'] == sec['id']: row(0, j)
    T.update(NameAz=[n[0] for n in names], NameEn=[n[1] for n in names], SecAz=[s['az'] for s in SEC], SecEn=[s['en'] for s in SEC], ActAz=[a['az'] for a in A], ActEn=[a['en'] for a in A], ActKey=[KEY[a['key']] for a in A], ActPad=[KEY[a['pad']] for a in A], KeyAz=[k['az'] for k in K], KeyEn=[k['en'] for k in K], KeyIs=[k['key'] for k in K], KeyPad=[k['pad'] for k in K], WordAz=[w[0] for w in W.values()], WordEn=[w[1] for w in W.values()], Costs=cost or [0.0])
    return T
