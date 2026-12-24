import importlib.util, json, sys, datetime
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); S = importlib.util.module_from_spec(s); sys.argv = ['x', 'none']; s.loader.exec_module(S)
D = json.load(open(H / 'DERIVED.json')); rowsA = S.rows_of('E13_ALL'); byday = {r['o'][:10]: r for r in rowsA}
out = {}
for k in ('E13_MAIN', 'E13_ALL', 'E13_NOTWIDE', 'E13_W10', 'E13_W15'):
    rows = S.rows_of(k) if k in ('E13_MAIN', 'E13_ALL') else sorted((byday[t['open_time'][:10]] for t in D[k]), key=lambda r: r['c'])
    rv = [r['r'] for r in rows]; t3 = S.robustness.three_monte_carlo(rv, runs=1000, seed=20261104)
    out[k] = dict(windows={w: S.stats(rows, *v) for w, v in S.WINDOWS.items()}, from2020=S.stats(rows, '2020-01-01', S.END), years={y: S.stats(rows, *v).get('total_r') for y, v in S.YEARS},
                  mc=dict(resample=t3['resample']['red_pct'], randomize=t3['randomize']['both']['red_pct'], randomize_drop_only=t3['randomize']['drop_only']['red_pct']),
                  cost2x=S.robustness.cost_stress(rv, [r['cost_r'] for r in rows])['multiples']['2x']['total'])
    o = out[k]; print(k, {w: (o['windows'][w]['trades'], o['windows'][w]['per_month'], o['windows'][w]['per_day'], o['windows'][w]['total_r'], o['windows'][w]['pf'], o['windows'][w]['win'], o['windows'][w]['closed_dd_r']) for w in o['windows']},
                      '\n  2020+', {i: o['from2020'][i] for i in ('trades', 'per_month', 'total_r', 'pf', 'win', 'closed_dd_r', 'without_best5')}, '\n  years', o['years'], o['mc'], '2x', round(o['cost2x'], 1))
(H / 'RESULTS_FINAL.json').write_text(json.dumps(out, indent=1, default=str))
