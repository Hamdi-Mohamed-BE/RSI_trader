"""Raw screen (RULES.md): parity S_L USTEC vs native raw MAIN, then every design per index + 3-index basket. uv run --with numba python screen.py"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import engine as E
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'Calyx Research Pipeline'))
import data_split, robustness  # noqa: E402
H = Path(__file__).resolve().parent; SY = ['USTEC', 'US500', 'US30']; DS = ['S_L', 'S_LS', 'D_FADE', 'D_FOLLOW']
START, END = '2019-07-16', '2026-11-28'; SPL = data_split.research_split(START, END)
W = {k: (SPL[n]['start'], SPL[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}; W['all'] = (START, END)
YEARS = {str(y): (f'{y}-01-01' if y > 2019 else START, f'{y + 1}-01-01' if y < 2026 else END) for y in range(2019, 2027)}
Dd = {s: E.Data(s) for s in SY}; out = dict(windows=W)
# parity
T = sorted(json.loads(gzip.open(H.parent / 'Nasdaq IBS Riptide Raw 2026-12-03/native/nw-USTEC-MAIN-all/trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e5; nr = 0
for t in T: nr += t['net_profit'] / (0.01 * bal); bal += t['net_profit']
p = E.run(Dd['USTEC'], 'S_L'); ed = {datetime.fromtimestamp(int(x), timezone.utc).strftime('%Y-%m-%d') for x in p['op']}
out['parity'] = dict(native=len(T), engine=len(p['r']), same_day_pct=round(100 * sum(t['open_time'][:10] in ed for t in T) / len(T), 1), native_r=round(nr, 1), engine_r=round(float(p['r'].sum()), 1))
print('PARITY', out['parity'], flush=True)
res = {}
for d in DS:
    legs = {}
    for s in SY:
        tr = E.run(Dd[s], d); legs[s] = tr
        res[f'{d}:{s}'] = dict(windows={w: E.stats(tr['op'], tr['r'], *v, cl=tr['cl']) for w, v in W.items()}, years={y: E.stats(tr['op'], tr['r'], *v)['total_r'] for y, v in YEARS.items()},
                               longs=int((tr['side'] > 0).sum()), shorts=int((tr['side'] < 0).sum()))
    op = np.concatenate([legs[s]['op'] for s in SY]); cl = np.concatenate([legs[s]['cl'] for s in SY]); r = np.concatenate([legs[s]['r'] for s in SY]) / 3; o = np.argsort(cl)
    op, cl, r = op[o], cl[o], r[o]
    res[f'{d}:BASKET'] = dict(windows={w: E.stats(op, r, *v, cl=cl) for w, v in W.items()}, years={y: E.stats(op, r, *v)['total_r'] for y, v in YEARS.items()})
    for k in [f'{d}:{s}' for s in SY] + [f'{d}:BASKET']:
        a = res[k]['windows']; tm = robustness.three_monte_carlo(list((r if k.endswith('BASKET') else legs[k.split(':')[1]]['r'][np.argsort(legs[k.split(':')[1]]['cl'])])), runs=1000, seed=20261104)
        res[k]['mc'] = dict(resample=tm['resample']['red_pct'], randomize=tm['randomize']['both']['red_pct'])
        res[k]['freq_target'] = 8.7 <= a['all']['per_month'] <= 17.4
        res[k]['gate_partial'] = dict(pf=(a['all']['pf'] or 0) >= 1.15, dev_val=a['dev']['total_r'] > 0 and a['val']['total_r'] > 0, best5=(a['all'].get('without_best5') or -1) > 0,
                                      mc=res[k]['mc']['resample'] <= 5 and res[k]['mc']['randomize'] <= 10)
        print(k, {x: a['all'].get(x) for x in ('trades', 'per_month', 'per_week', 'total_r', 'pf', 'win', 'closed_dd_r', 'without_best5')},
              'dev/val/oos', [(a[w]['total_r'], a[w]['pf']) for w in ('dev', 'val', 'oos')], res[k]['mc'], 'FREQ' if res[k]['freq_target'] else '', res[k]['gate_partial'], flush=True)
out['results'] = res
(H / 'SCREEN.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
