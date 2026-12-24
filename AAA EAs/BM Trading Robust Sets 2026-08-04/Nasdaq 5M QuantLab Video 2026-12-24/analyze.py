"""R per trade from the native report (Nasdaq EAs On Other Indices 2026-12-23 analyze.rows: 1R = initial order stop, $0.625 / lot commission added). -> RESULTS.json"""
import importlib.util, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
src = (B / 'Nasdaq EAs On Other Indices 2026-12-23/analyze.py').read_text(encoding='utf-8').split('out = {}')[0]
G = dict(__name__='an', __file__=str(H / 'analyze.py')); exec(compile(src, 'an', 'exec'), G); G['BD'] = BD; G['H'] = H
W = dict(G['W']); W['2026'] = ('2026-01-01', '2026-12-19')
out = {}
for k in ('CUR', 'CUR_DIOFF', 'VT', 'VC', 'VT_DION', 'VC_DION', 'CUR@dkm1', 'VT@dkm1', 'VC@dkm1'):
    if not (H / 'native' / k).exists(): continue
    P = BD.positions(k)
    import statistics
    v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); rr = []; hold_over = 0
    for p, x in zip(P, v):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; cl = max(e[0] for e in p['exits'])
        rr.append((p['op'], cl, (p['gross'] + p['com'] + p['swap'] - 0.625 * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
        hold_over += (cl - p['op']) > 8 * 3600
    out[k] = dict(windows={w: G['stats'](rr, *ab) for w, ab in W.items()}, years={str(y): G['stats'](rr, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else '2026-12-19').get('R') for y in range(2020, 2027)},
                  held_over_8h=hold_over)
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, v in out.items():
    a = v['windows']['all']; print(f"{k:10s} n {a['trades']} ({a['per_month']}/m {a['per_day']}/d) R {a['R']} PF {a['PF']} win {a['win']} DD {a['dd']} R/DD {round(a['R'] / a['dd'], 2)} wo5 {a['without_best5']} | dev {v['windows']['dev'].get('R')} val {v['windows']['val'].get('R')} oos {v['windows']['oos'].get('R')} 12m {v['windows']['last12m'].get('R')} | held>8h {v['held_over_8h']} | years {v['years']}")
