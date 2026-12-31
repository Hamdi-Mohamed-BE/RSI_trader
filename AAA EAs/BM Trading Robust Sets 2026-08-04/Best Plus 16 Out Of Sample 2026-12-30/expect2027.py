"""Owner 2026-12-30 "expected run for the 2-Step I bought, 2027, best and worst cases": installed 2-Step pick ($25k, challenge 0.25% + close at target, funded 0.25%),
first attempt, every weekday start, 12 months from the purchase day (paid = rewards inside 365 days of buying, fee $290 not subtracted). Windows: 2017-01 -> 2019-12 starts
(never used to choose anything), 2020-21 (OOS), 2022-25 (search years). -> EXPECT2027.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2
C, F = (.0025, 0, 0, 1), (.0025, 0, 0, 0)
def sm(res):
    paid = np.array([sum(p for d, p in r.get('pays', []) if d <= 365) for r in res]); pd_ = [r['pass_days'] for r in res if r['ch'] == 'passed']
    fp = [r['pays'][0][0] for r in res if r.get('pays')]
    pc = lambda a, q: int(np.percentile(a, q)) if len(a) else None  # noqa: E731
    return dict(starts=len(res), passed=round(100 * np.mean([r['ch'] == 'passed' for r in res]), 1), failed=round(100 * np.mean([r['ch'] == 'breach' for r in res]), 1),
                still_running=round(100 * np.mean([r['ch'] == 'open' for r in res]), 1), pass_days_p10_50_90=[pc(pd_, q) for q in (10, 50, 90)],
                first_payout_day_p10_50_90=[pc(fp, q) for q in (10, 50, 90)], funded_lost=round(100 * np.mean([r.get('fu') == 'breach' for r in res]), 1),
                paid_12m_p10_25_50_75_90=[pc(paid, q) for q in (10, 25, 50, 75, 90)], paid_12m_mean=int(paid.mean()), zero_paid=round(100 * np.mean(paid == 0), 1),
                worst=int(paid.min()), best=int(paid.max()))
if __name__ == '__main__':
    out = {}
    for lab, w, a, b in (('2017-19 (never used)', 'OOS', date(2017, 1, 2), date(2019, 12, 31)), ('2020-21 (OOS)', 'OOS', date(2020, 1, 2), date(2021, 6, 30)), ('2022-25 (search years)', 'IN', date(2022, 1, 3), date(2025, 12, 15))):
        with ProcessPoolExecutor(11, initializer=F2.init, initargs=(w,)) as ex:
            out[lab] = s = sm(list(ex.map(F2.one, [(x, C, F) for x in F2.starts(a, b)], chunksize=24))); print(lab, s, flush=True)
    (H / 'EXPECT2027.json').write_text(json.dumps(out, indent=1))
