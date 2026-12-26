"""2026-12-25 owner: worth adding a BTC lane to the profile? Daily R correlation of each BTC raw survivor with the current Best 1-Step stream (Aggressive Top EAs/INPUTS-CUR.json, 12 EAs)
and with the same EA on its own asset; same-day same-direction overlap. -> CORR.json"""
import json, statistics
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
src = (H / 'analyze.py').read_text(encoding='utf-8'); src = src[:src.index('out = {}')]
g = {'__file__': str(H / 'analyze.py')}; exec(compile(src, 'analyze', 'exec'), g); BD = g['BD']
C = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json').read_text(encoding='utf-8'))['candidates']
prof = defaultdict(float); lane = defaultdict(lambda: defaultdict(float)); dirs = defaultdict(dict)
for c in C:
    d = c['op'] // 86400; r = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']; prof[d] += r; lane[c['ea']][d] += r; dirs[c['ea']].setdefault(d, 1 if c['side'] == 'Long' else -1)
SAME = {'nasdaq-efficiency-breakout': 'viewer-ndq-nx', 'overnight-bias-orb': 'overnight-bias-orb', 'gold-breakout-ql': 'gold-breakout-ql-a', 'noise-band-nasdaq': None}
out = {}
for k, same in SAME.items():
    Pp = BD.positions(f'BTCUSD-{k}'); vals = [BD.ppl(x) for x in Pp]; med = statistics.median([x for x in vals if x and x > 0]); bt = defaultdict(float); bd = {}
    for p, x in zip(Pp, vals):
        if p['sl'] <= 0: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med; d = p['op'] // 86400
        bt[d] += (p['gross'] + p['com'] + p['swap']) / (abs(p['fill'] - p['sl']) * x * p['vol']); bd.setdefault(d, p['side'])
    days = sorted(set(bt) | set(prof)); a = np.array([bt.get(d, 0) for d in days]); b = np.array([prof.get(d, 0) for d in days])
    res = dict(corr_profile=round(float(np.corrcoef(a, b)[0, 1]), 3), btc_R=round(sum(bt.values()), 1), btc_days=len(bt))
    # profile + lane (full 0.5% risk): total R, closed DD in R, worst day
    tot = a + b; eq = np.cumsum(tot); res['profile_R'] = round(float(b.sum()), 1); res['with_R'] = round(float(tot.sum()), 1)
    res['profile_dd'] = round(float((np.maximum.accumulate(np.r_[0, np.cumsum(b)])[1:] - np.cumsum(b)).max()), 1); res['with_dd'] = round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 1)
    res['profile_worst_day'] = round(float(b.min()), 2); res['with_worst_day'] = round(float(tot.min()), 2)
    if same:
        s = lane[same]; dd = sorted(set(bt) | set(s)); x = np.array([bt.get(d, 0) for d in dd]); y = np.array([s.get(d, 0) for d in dd])
        both = [d for d in bd if d in dirs[same]]; res.update(same_ea=same, corr_same_ea=round(float(np.corrcoef(x, y)[0, 1]), 3), shared_days=len(both),
                                                         same_direction_pct=round(100 * sum(bd[d] == dirs[same][d] for d in both) / len(both), 1) if both else None)
    out[k] = res; print(k, res)
(H / 'CORR.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
