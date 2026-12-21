"""Per-EA breakdown of the 12-EA since-2019 stream (1R per trade, no guard), plus what the raw profile looks like without each EA. Writes BREAKDOWN.json."""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
d = json.loads((H / 'INPUTS-B00.json').read_text(encoding='utf-8'))
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()
A, DEV, VAL, END = ep('2019-07-16'), ep('2023-12-15'), ep('2024-12-15'), ep('2026-12-15')
WIN = {'all': (A, END), 'dev': (A, DEV), 'val': (DEV, VAL), 'oos': (VAL, END), 'last12m': (END - 365 * 86400, END)}
T = [dict(ea=c['ea'], op=c['op'], cl=c['cl'] or c['op'], R=(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'],
          day=datetime.fromtimestamp(c['op'], timezone.utc).strftime('%Y-%m-%d')) for c in d['candidates']]
EAS = sorted({t['ea'] for t in T})


def st(t, a, b):
    t = sorted([x for x in t if a <= x['op'] < b], key=lambda x: x['cl']); r = np.array([x['R'] for x in t])
    if not len(r): return dict(n=0)
    m = (b - a) / 86400 / 30.4375; wd = np.busday_count(datetime.fromtimestamp(a, timezone.utc).date(), datetime.fromtimestamp(b, timezone.utc).date())
    cum = np.concatenate([[0], np.cumsum(r)]); dd = float(np.max(np.maximum.accumulate(cum) - cum))
    days = {}
    for x in t: days[x['day']] = days.get(x['day'], 0) + x['R']
    w, l = r[r > 0], r[r <= 0]
    return dict(n=len(r), pm=len(r) / m, pd=len(r) / wd, R=float(r.sum()), PF=float(w.sum() / -l.sum()) if l.sum() < 0 else None, win=100 * len(w) / len(r),
                dd=dd, wd=min(days.values()), avg=float(r.mean()))


def daily(t):
    out = {}
    for x in t: out[x['day']] = out.get(x['day'], 0) + x['R']
    return out


alld = sorted({x['day'] for x in T}); prof = daily(T)
worst = sorted(prof, key=prof.get)[:20]
res = {'profile': {k: st(T, *v) for k, v in WIN.items()}, 'eas': {}}
for ea in EAS:
    mine = [x for x in T if x['ea'] == ea]; rest = [x for x in T if x['ea'] != ea]
    dm, dr = daily(mine), daily(rest)
    v1 = np.array([dm.get(k, 0) for k in alld]); v2 = np.array([dr.get(k, 0) for k in alld])
    res['eas'][ea] = dict(windows={k: st(mine, *v) for k, v in WIN.items()}, corr_rest=float(np.corrcoef(v1, v2)[0, 1]),
                          worst20_R=float(sum(dm.get(k, 0) for k in worst)), worst20_days_losing=sum(1 for k in worst if dm.get(k, 0) < 0),
                          without={k: st(rest, *v) for k, v in WIN.items()})
(H / 'BREAKDOWN.json').write_text(json.dumps(res, indent=1))
p = res['profile']['all']; print(f"PROFILE n {p['n']} {p['pm']:.1f}/m {p['pd']:.2f}/d R {p['R']:+.1f} PF {p['PF']:.2f} DD {p['dd']:.1f} worst day {p['wd']:.2f}")
print(f"{'EA':38s} {'n':>5} {'/m':>5} {'/d':>5} {'R all':>7} {'PF':>5} {'win':>5} {'avgR':>6} {'DD':>5} {'dev':>7} {'val':>6} {'oos':>6} {'12m':>6} {'corr':>5} {'w20R':>6} {'w20#':>4} | without: R  PF  DD  worst")
for ea, e in sorted(res['eas'].items(), key=lambda kv: -kv[1]['windows']['all']['R']):
    a = e['windows']['all']; w = e['without']['all']
    print(f"{ea:38s} {a['n']:5d} {a['pm']:5.1f} {a['pd']:5.2f} {a['R']:+7.1f} {a['PF']:5.2f} {a['win']:5.1f} {a['avg']:+6.3f} {a['dd']:5.1f} "
          f"{e['windows']['dev']['R']:+7.1f} {e['windows']['val']['R']:+6.1f} {e['windows']['oos']['R']:+6.1f} {e['windows']['last12m']['R']:+6.1f} {e['corr_rest']:5.2f} "
          f"{e['worst20_R']:+6.1f} {e['worst20_days_losing']:4d} | {w['R']:+7.1f} {w['PF']:.2f} {w['dd']:5.1f} {w['wd']:.2f}")
