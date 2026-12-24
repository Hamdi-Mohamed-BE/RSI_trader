"""Results table (Best 1-Step Add NQ Box 2026-12-23; CUR = Donchian study S_3WG): challenge F1P + funded REINSTALL F1F + stream stats per profile, window 2020-01-01 -> 2026-12-15."""
import json, math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; DON = H.parent / 'Best 1-Step Add Donchian 2026-12-21'
P = [(p, '0.50') for p in ('CUR', 'ADD_A1B2', 'ADD_A1', 'ADD_B2', 'ADD_A', 'ADD_B', 'SW_B', 'SW_B2')]; out = {}
SRC = lambda p: (DON, 'S_3WG') if p == 'CUR' else (H, p)  # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
for p, rk in P:
    D, q = SRC(p)
    if not (D / f'F1P-{q}-{rk}.json').exists(): print('missing', p, rk); continue
    cs = json.loads((D / f'INPUTS-{q}.json').read_text())['candidates']; r = [R(c) for c in cs]; day = defaultdict(float); yr = defaultdict(float); cum = pk = dd = 0.0
    for c in sorted(cs, key=lambda c: c['cl'] or 9e9):
        v = R(c); cum += v; pk = max(pk, cum); dd = max(dd, pk - cum); d = datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc); day[d.date()] += v; yr[d.year] += v
    mo = (datetime(2026, 12, 15) - datetime(2020, 1, 1)).days / 30.4375
    s = dict(eas=len({c['ea'] for c in cs}), trades=len(cs), per_month=round(len(cs) / mo, 1), per_day=round(len(cs) / mo / 21.74, 2), total_r=round(sum(r), 1),
             pf=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), closed_dd_r=round(dd, 1), worst_day_r=round(min(day.values()), 2), years={k: round(v, 1) for k, v in sorted(yr.items())})
    ch = json.loads((D / f'F1P-{q}-{rk}.json').read_text()); fu_p = D / f'F1F-{q}-{rk}-REINSTALL.json'; fu = json.loads(fu_p.read_text()) if fu_p.exists() else None
    m = ch['mc']; h = ch['hist']
    s['challenge'] = dict(mc_pass_30=m['pass_30'], mc_pass_60=m['pass_60'], mc_pass_90=m['pass_90'], mc_pass_180=m['pass_180'], mc_lost=m['breach'], mc_median_days=m['median_days'],
                          hist_pass_180={k: h[k]['pass_180'] for k in ('dev', 'val', 'oos', 'all')}, hist_lost={k: h[k]['breach'] for k in ('dev', 'val', 'oos', 'all')})
    if fu:
        f = fu['mc']; s['funded'] = dict(month_median=f['monthly_income_while_alive_median'], total_3y_median=f['income_total_median'], total_3y_mean=f['income_total_mean'],
                                         lost_12m=f['ended_by_12m'], lost_36m=f['ended_by_36m'], first_payout_day=f['first_payout_day_median'], first_payout=f['first_payout_median'],
                                         hist_month_median=fu['hist']['monthly_income_while_alive_median'], hist_lost_12m=fu['hist']['ended_by_12m'])
    out[f'{p}@{rk}'] = s; print(p, rk, json.dumps({k: v for k, v in s.items() if k != 'years'})[:700])
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
