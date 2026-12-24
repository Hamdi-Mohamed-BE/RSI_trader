"""Raw stats in R (commission added: USTEC $0.625 / lot, XAUUSD $5.50 / lot round trip), windows + years + weekdays -> RESULTS.json"""
import gzip, json, collections
from datetime import datetime, date
import numpy as np
H = __import__('pathlib').Path(__file__).resolve().parent
COM = {'XAUUSD.dkm1': 5.50, 'USTEC.dkm1': 0.625}
W = dict(all=(date(2020, 1, 1), date(2026, 12, 19)), dev=(date(2020, 1, 1), date(2023, 12, 19)), val=(date(2023, 12, 19), date(2024, 12, 19)), oos=(date(2024, 12, 19), date(2026, 12, 19)),
         last12m=(date(2025, 12, 19), date(2026, 12, 19)))
W.update({str(y): (date(y, 1, 1), date(y + 1, 1, 1) if y < 2026 else date(2026, 12, 19)) for y in range(2020, 2027)})


def st(rows, a, b):
    x = np.array([r for d, r in rows if a <= d < b]); m = (b - a).days / 30.4375
    if not len(x): return dict(trades=0)
    eq = np.cumsum(x); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max())
    return dict(trades=len(x), per_month=round(len(x) / m, 1), per_day=round(len(x) / m / 21.74, 2), R=round(float(x.sum()), 1), PF=round(float(x[x > 0].sum() / -x[x < 0].sum()), 3),
                win=round(100 * float((x > 0).mean()), 1), dd_R=round(dd, 1), avg_R=round(float(x.mean()), 4))


out = {}
for d in sorted((H / 'native').glob('nw-*')):
    k = d.name.split('-', 2)[2].rsplit('-all', 1)[0]; sym = d.name.split('-')[1]
    T = json.loads(gzip.open(d / 'trades.json.gz').read()); rows = []; gross = []; wd = collections.Counter(); com = 0
    unit = 100.0
    for t in T:
        c = COM[sym] * t['volume']; com += c; dt = datetime.fromisoformat(t['open_time'].replace('.', '-', 2))
        rows.append((dt.date(), (t['net_profit'] - c) / unit)); gross.append(t['net_profit'] / unit); wd[dt.strftime('%a')] += 1
    res = {w: st(rows, a, b) for w, (a, b) in W.items()}
    res['before_commission_R'] = round(sum(gross), 1); res['commission_usd'] = round(com, 2); res['weekdays'] = dict(wd)
    res['long_R'] = round(sum(r for (dd, r), t in zip(rows, T) if t['side'] == 'Long'), 1); res['short_R'] = round(sum(r for (dd, r), t in zip(rows, T) if t['side'] == 'Short'), 1)
    res['best5_days_R'] = round(sum(sorted((v for v in collections.Counter({}).values()), reverse=True)[:5]), 1)
    day = collections.defaultdict(float)
    for dd, r in rows: day[dd] += r
    top = sorted(day.values(), reverse=True); res['without_best_5_days_R'] = round(sum(top) - sum(top[:5]), 1); res['without_best_10_days_R'] = round(sum(top) - sum(top[:10]), 1)
    out[k] = res; a = res['all']
    print(k, sym, a, '| before com', res['before_commission_R'], 'com $', res['commission_usd'], '| L/S', res['long_R'], res['short_R'], '| -best5', res['without_best_5_days_R'], '-best10', res['without_best_10_days_R'])
    print('   dev/val/oos/12m', [res[w].get('R') for w in ('dev', 'val', 'oos', 'last12m')], [res[w].get('PF') for w in ('dev', 'val', 'oos', 'last12m')], '| years', [(y[2:], res[y].get('R')) for y in map(str, range(2020, 2027))], '|', res['weekdays'])
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
