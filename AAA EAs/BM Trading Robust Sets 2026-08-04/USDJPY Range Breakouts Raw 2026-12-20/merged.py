"""G7 + G8 merged as one EA (ledger overlay of the two native MAIN runs; each trade keeps its own R, 1R = 1% of that run's balance at entry).
NOT a native combined run: both can be open together (same or opposite side), so planned risk is up to 2% at once; no combined floating equity DD."""
import importlib.util, json, math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
import robustness  # noqa: E402  (path set by study.py)
rows = {g: st.rows_of(f'{g}_MAIN') for g in ('G7', 'G8')}; rows['MERGED'] = sorted(rows['G7'] + rows['G8'], key=lambda r: r['c'])
out = {}
for k, x in rows.items():
    w = {n: st.stats(x, *v) for n, v in st.WINDOWS.items()}; rv = [r['r'] for r in x]; t = robustness.three_monte_carlo(rv, runs=1000, seed=20261104)
    day = defaultdict(float); mon = defaultdict(float)
    for r in x: day[r['c'][:10]] += r['r']; mon[r['c'][:7]] += r['r']
    d = list(day.values()); nd = 2080; mu = sum(d) / nd; sd = math.sqrt(sum(v * v for v in d) / nd - mu * mu)
    out[k] = dict(windows=w, years={y: st.stats(x, *v).get('total_r') for y, v in st.YEARS}, sharpe=round(mu / sd * math.sqrt(252), 2),
                  profitable_months=round(100 * sum(v > 0 for v in mon.values()) / len(mon), 1), mc_resample_red=t['resample']['red_pct'], mc_randomize_red=t['randomize']['both']['red_pct'],
                  cost2x=robustness.cost_stress(rv, [r['cost_r'] for r in x])['multiples']['2x']['total'])
# overlap of open positions
ep = lambda z: datetime.fromisoformat(z[:19])  # noqa: E731
both = same = opp = 0
for a in rows['G7']:
    for b in rows['G8']:
        if ep(b['o']) < ep(a['c']) and ep(a['o']) < ep(b['c']):
            both += 1; same += a['side'] == b['side']; opp += a['side'] != b['side']
out['overlap'] = dict(g7_trades_overlapping_a_g8_trade=both, same_side=same, opposite_side=opp)
(H / 'MERGED.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k in ('G7', 'G8', 'MERGED'):
    v = out[k]; a = v['windows']; print(k, a['all'], {n: (a[n]['total_r'], a[n]['pf']) for n in ('dev', 'val', 'oos', 'last12m')}, v['years'], v['sharpe'], v['profitable_months'], v['mc_resample_red'], v['mc_randomize_red'], round(v['cost2x'], 1))
print(out['overlap'])
