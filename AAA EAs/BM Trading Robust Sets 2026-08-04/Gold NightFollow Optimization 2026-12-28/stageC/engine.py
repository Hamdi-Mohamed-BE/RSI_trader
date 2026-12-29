"""Stage C engine wrapper (PLAN Addendum 2, pipeline 5.2a grid): structure x SL / TP / BE x trailing type / activation, on the parent engine."""
import importlib.util, itertools, json
from pathlib import Path
P = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('nf_engine', P.parent / 'engine.py'); _E = importlib.util.module_from_spec(_s); _s.loader.exec_module(_E)
Data, stats = _E.Data, _E.stats
STRUCTS = json.loads((P / 'STRUCTURES.json').read_text())['structures']
FAM = {'R': ('R0.5', 'R1', 'R1.5'), 'DA': ('DA0.25', 'DA0.5', 'DA1'), 'MA': ('MA1', 'MA2', 'MA3'), 'E': ('E5_20', 'E5_50', 'E5_120', 'E15_20', 'E15_50', 'E60_20', 'E60_50')}
SPACE = dict(ST=tuple(range(len(STRUCTS))), SL=('P0.25', 'P0.5', 'P1.0', 'P1.5', 'P2.0', 'A0.5', 'A1.0', 'A1.5', 'A2.0', 'A3.0'), TP=(0, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6), BE=(0, 0.5, 1), TT=('none',) + sum(FAM.values(), ()), TA=(0, 0.5, 1))
KEYS = list(SPACE); RAW = dict(ST=0, SL='P1.0', TP=0, BE=0, TT='none', TA=0)
def full(c):
    d = {}
    for kv in STRUCTS[c['ST']].split('|'):
        a, b = kv.split('='); d[a] = next(v for v in _E.SPACE[a] if str(v) == b)
    return dict(d, SL=c['SL'], TP=c['TP'], BE=c['BE'], TRAIL=0, TT=c['TT'], TA=c['TA'])
def run(D, c, a='2020-01-01', z='2026-12-29'): return _E.run(D, full(c), a, z)
def valid(c): return not (c['TT'] == 'none' and c['TA'] != 0)
def configs():
    for v in itertools.product(*SPACE.values()):
        c = dict(zip(KEYS, v))
        if valid(c): yield c
def key(c): return '|'.join(f'{k}={c[k]}' for k in KEYS)
def _sd(a, b): return sum(x != y for x, y in zip(a.split('|'), b.split('|')))
SNB = {i: [j for j in range(len(STRUCTS)) if j != i and _sd(STRUCTS[i], STRUCTS[j]) == 1] for i in range(len(STRUCTS))}
def neighbours(c):
    out = [dict(c, ST=j) for j in SNB[c['ST']]]
    for k in ('SL', 'TP', 'BE', 'TA'):
        vals = SPACE[k]; i = vals.index(c[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals) and (k != 'SL' or vals[j][0] == c['SL'][0]): out.append(dict(c, **{k: vals[j]}))
    for fam in FAM.values():
        if c['TT'] in fam:
            i = fam.index(c['TT'])
            for j in (i - 1, i + 1):
                if 0 <= j < len(fam): out.append(dict(c, TT=fam[j]))
    return [d for d in out if valid(d)]
