"""BTC Day Trade Search step 1 analysis. R per trade = (gross + swap - FTMO commission) / (|fill - initial order SL| x $ per point per lot x lots), FTMO commission = 0.032% of
notional per side (measured on the owner's FTMO 2-Step account 2026-12-31; the custom symbol charges none). Windows (pipeline 2026-10-06): OOS = last two years to the end,
validation = the 12 months before, development before that. Baseline BASE = installed BTC lane (FTMO vs Exness All EAs 2026-12-26/native-swap/btc-gold-breakout, copied).
Raw screen: PF >= 1.15, dev R > 0, validation R > 0, positive without the 5 best days. -> RESULTS.json"""
import importlib.util, json, shutil, statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
COM = 0.00032; END = '2026-12-27'
W = dict(dev=('2020-01-01', '2023-12-27'), val=('2023-12-27', '2024-12-27'), oos=('2024-12-27', END), last12m=('2025-12-27', END), all=('2020-01-01', END))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731
base = H / 'native' / 'BASE-btc-gold-breakout'
if not base.exists(): shutil.copytree(B / 'FTMO vs Exness All EAs 2026-12-26/native-swap/btc-gold-breakout', base)


def rows(key):
    P = BD.positions(key); v = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v if x and x > 0]); out = []
    for p, x in zip(P, v):
        if p['sl'] <= 0 or not p['exits']: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        com = COM * sum(e[2] * (p['fill'] + e[1]) for e in p['exits']) * x
        out.append((p['op'], max(e[0] for e in p['exits']), (p['gross'] + p['swap'] - com) / (abs(p['fill'] - p['sl']) * x * p['vol']), com / (abs(p['fill'] - p['sl']) * x * p['vol'])))
    return out


def stats(r, a, b):
    x = [q for q in r if ep(a) <= q[0] < ep(b)]
    if not x: return dict(trades=0)
    v = np.array([q[2] for q in x]); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (ep(b) - ep(a)) / 86400 / 30.4375
    days = defaultdict(float)
    for q in x: days[q[1] // 86400] += q[2]
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 30.44, 2), R=round(float(v.sum()), 1),
                PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2) if (v < 0).any() else None, win=round(100 * float((v > 0).mean()), 1), dd=round(dd, 1),
                commission_R=round(float(sum(q[3] for q in x)), 1), without_best5=round(float(v.sum()) - sum(sorted(days.values(), reverse=True)[:5]), 1))


out = {}
for d in sorted((H / 'native').iterdir()):
    if not (d / 'trades.json.gz').exists(): continue
    r = rows(d.name); a = out[d.name] = dict(windows={w: stats(r, *v) for w, v in W.items()},
                                            years={str(y): stats(r, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END).get('R') for y in range(2020, 2027)})
    x = a['windows']; wd = [0] * 7
    for q in r: wd[datetime.fromtimestamp(q[0], timezone.utc).weekday()] += 1
    a['weekday_trades_mon_sun'] = wd
    a['raw_screen'] = bool((x['all'].get('PF') or 0) >= 1.15 and x['dev'].get('R', 0) > 0 and x['val'].get('R', 0) > 0 and x['all'].get('without_best5', 0) > 0)
    print(f"{d.name:42s}", {w: (x[w].get('trades'), x[w].get('R'), x[w].get('PF')) for w in ('all', 'dev', 'val', 'oos', 'last12m')}, 'DD', x['all'].get('dd'),
          'com', x['all'].get('commission_R'), 'w/o5', x['all'].get('without_best5'), 'PASS' if a['raw_screen'] else 'fail', flush=True)
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
