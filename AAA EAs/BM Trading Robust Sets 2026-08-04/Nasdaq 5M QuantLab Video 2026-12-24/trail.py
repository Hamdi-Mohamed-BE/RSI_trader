"""ADDENDUM 2 native runs + table. python trail.py run | table"""
import importlib.util, json, sys, statistics
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('r', H / 'run.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
BASE = dict(InpRequireDIAgreement='true')
V = {'NOTRAIL': dict(BASE, InpUseATRTrailing='false')}
for d in (2, 3, 4, 5, 6, 8):
    for st in (0, 0.5, 1, 1.5, 2):
        if (d, st) != (6, 1): V[f'ATR{d}_S{st}'] = dict(BASE, InpTrailingATR=f'{d}.0', InpTrailStartR=str(st))
for p in (20, 50, 120, 200):
    for st in (0.5, 1):
        V[f'EMA{p}_S{st}'] = dict(BASE, InpUseATRTrailing='false', InpUseMATrailing='true', InpTrailMAPeriod=str(p), InpTrailMAMethod='1', InpTrailMAStartR=str(st))
V['EMA120_S0.5_DIOFF'] = dict(V['EMA120_S0.5'], InpRequireDIAgreement='false')   # 2026-12-24 owner: EMA120 from +0.5R with DI ON vs OFF


def table():
    a = importlib.util.spec_from_file_location('ad', H / 'adaptive.py'); src = (H / 'adaptive.py').read_text(encoding='utf-8').split('out = {}')[0]; G = {'__file__': str(H / 'adaptive.py'), '__name__': 'x'}; exec(src, G)
    out = {}
    for k in ['CUR'] + list(V):
        if not (H / 'native' / k).exists(): continue
        L = G['ledger'](k); f = np.ones(len(L)); out[k] = {w: G['st'](L, f, *ab) for w, ab in G['W'].items()}
        v = np.array([q[2] for q in L]); out[k]['win'] = round(float((v > 0).mean() * 100), 1); out[k]['avg_hold_h'] = round(float(np.mean([(q[1] - q[0]) / 3600 for q in L])), 1)
    (H / 'TRAIL.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, x in sorted(out.items(), key=lambda kv: -(kv[1]['dev']['r_dd'] or -9)):
        a = x['all']; print(f"{k:12s} n {a['trades']} R {a['R']:6.1f} PF {a['PF']} win {x['win']} DD {a['dd']} R/DD {a['r_dd']} hold {x['avg_hold_h']}h | dev {x['dev']['R']} ({x['dev']['r_dd']}) val {x['val']['R']} ({x['val']['r_dd']}) oos {x['oos']['R']} ({x['oos']['r_dd']}) 12m {x['last12m']['R']} 2023 {x['y2023']['R']}")


if __name__ == '__main__':
    if sys.argv[1] == 'run': R.V.clear(); R.V.update(V); R.main([])
    else: table()
