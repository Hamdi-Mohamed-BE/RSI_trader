"""Sizes version (fromnow_sizes.py): FRESH FTMO 1-Step accounts of SIZE (balance = high-water = SIZE), argv sizes, new profiles only. Copy (2026-12-26, Best 1-Step Add Range Breakout): streams of this folder, new profiles CUR_SW_EMA3 / STD_SW_EMA3 vs old CUR_BASE / STD_BASE, trail floor only (FTMO rule).
Owner 2026-12-25: the live FTMO 1-Step $10k account is at ~$9,800 (highest EOD balance $10,000 assumed, as in FTMO 10k From 9800 2026-12-24). If it runs CUR (current) or
P3_WD (Steady 12 as built) from now: pass rate, pass date, first payout date / size, chance of a payout before losing. Engine sim.py (corrected guard, NEW_US2), every weekday
start 2020-01-01 -> 2025-12-15, dates shown from Mon 2026-12-28. Funded: fresh $10k 3 days after the pass, payout every 30 days (90%).
FLOOR: FTMO (email 2026-12-25) - the 1-Step 10% max loss trails the highest EOD balance with NO lock. All earlier engines capped it at the start balance (min(hwm-10%, C)),
which only matters in the funded phase (the challenge stops at +10%). 'trail' = FTMO rule, 'lock' = old engine. -> FROMNOW.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / 'Best Profile Search 2026-12-25'))
import sim as RC
RC.S = H
RC.PATCH = RC.PATCH + [("def phase(C, guard, t0, funded, t_end):", "def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None):"),
                       ("i = bisect.bisect_left(T, t0); bal = float(C); hwm = float(C); anchor = float(C);",
                        "i = bisect.bisect_left(T, t0); bal = float(bal0 or C); hwm = float(hwm0 or C); anchor = bal;"),
                       ("e <= min(hwm - 0.10 * C, C) + 1e-8", "e <= ((hwm - 0.10 * C) if TRAIL else min(hwm - 0.10 * C, C)) + 1e-8")]
DAY = 86400; _F = None


def _init(stream):
    global _F; RC.S = H; _F = RC.setup(stream, 0, 0)


def _one(a):
    d, trail, C = a; FP = _F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = _F.VARS['NEW_US2']; FP.TRAIL = trail; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(C, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), trail=trail, ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3))
    FP.PAYS = []; fu = FP.phase(C, True, tf, True, tf + 365 * DAY)
    out.update(fu=fu['status'], fu_lost_day=round((fu['t'] - tf) / DAY) if fu['status'] == 'breach' else None,
               pays=[((FP.pday(t) - d).days + 1, p) for t, p in FP.PAYS])
    return out


def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None


if __name__ == '__main__':
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    MON = date(2026, 12, 28); OUT = {}
    for k, C in [(k, int(c)) for k in ('CUR_SW_EMA3', 'STD_SW_EMA3') for c in sys.argv[1:]]:
        RC.setup(k, 0, 0)
        with ProcessPoolExecutor(10, initializer=_init, initargs=(k,)) as ex: res = list(ex.map(_one, [(d, True, C) for d in starts], chunksize=20))
        for tr in (True,):
            for seg, a, z in (('all', '2020', '2026'), ('2020-2023', '2020', '2024'), ('2024-2025', '2024', '2026')):
                r = [x for x in res if x['trail'] == tr and a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']
                f = [x for x in r if x['ch'] == 'passed']; p1 = [x['pays'][0] for x in f if x['pays']]
                s = dict(starts=n, pass_pct=round(100 * len(ps) / n, 1), lost_pct=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1),
                         pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                         pass_days=[q(ps, p) for p in (.25, .5, .75)],
                         payout_pct=round(100 * len(p1) / n, 1), payout_given_pass=round(100 * len(p1) / max(1, len(f)), 1),
                         funded_lost_before_payout=round(100 * sum(x['fu'] == 'breach' and not x['pays'] for x in f) / max(1, len(f)), 1),
                         payout_day=[q([p[0] for p in p1], p) for p in (.25, .5, .75)], payout_usd=[q([p[1] for p in p1], p) for p in (.25, .5, .75)],
                         payout_mean=round(sum(p[1] for p in p1) / max(1, len(p1))), payouts_12m_median=q([sum(v for _, v in x['pays']) for x in f], .5))
                s['pass_dates'] = [str(MON + timedelta(days=x - 1)) if x else None for x in s['pass_days']]
                s['payout_dates'] = [str(MON + timedelta(days=x - 1)) if x else None for x in s['payout_day']]
                OUT[f"{k} | {C} | {seg}"] = s; print(f"{k} | {C} | {seg}", json.dumps(s), flush=True)
    (H / 'FROMNOW_SIZES.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8'); print('saved')
