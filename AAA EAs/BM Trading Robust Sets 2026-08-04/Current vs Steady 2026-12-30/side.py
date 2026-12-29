"""Owner 2026-12-30: Current 12 vs Steady side by side. Streams = Profiles Swap NightFollow 2026-12-29 INPUTS-CUR_NEW (Current as built 12-29, 11 EAs) and INPUTS-STD_OLD_NAS
(Steady as built, 14 charts): FTMO prices + FTMO swaps, 2022-01-03 -> 2026-12-15. Engine = that folder's hardstop.py (Best Profile Search sim.py, installed guard NEW_US2 +
pending reservations, trailing floor never locks) with each profile's INSTALLED rules: Current = 7 entries / 3 losers a day ON; Steady one-click = OFF. FTMO 1-Step $100k 0.5%,
every weekday start 2022-01-03 -> 2025-12-15, funded 3 y, payout every 30 d at 90%. -> SIDE.json, SIDE.png"""
import importlib.util, json, statistics as st
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; UTC = timezone.utc
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
PROF = {'Current 12': ('CUR_NEW', 'A installed'), 'Steady': ('STD_OLD_NAS', 'B no 7/3')}
def init(k):
    HS.K = PROF[k][0]; HS.H = SRC; HS.init(PROF[k][1])
def one(d): return HS.one((d, 100000, 0))
def paths(_): return {n: HS.path(x) for n, x in (('from2022', date(2022, 1, 3)), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))}
def stream(k):
    c = json.loads((SRC / f'INPUTS-{PROF[k][0]}.json').read_text())['candidates']
    R = np.array([(x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk'] for x in c]); cl = [x['cl'] or x['op'] for x in c]
    o = np.argsort(cl); e = np.cumsum(R[o]); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e))
    day = defaultdict(float); mon = defaultdict(float)
    for t, r in zip(cl, R): day[datetime.fromtimestamp(t, UTC).date()] += r; mon[datetime.fromtimestamp(t, UTC).strftime('%Y-%m')] += r
    months = (date(2026, 12, 15) - date(2022, 1, 3)).days / 30.4375
    return dict(eas=len({x['ea'] for x in c}), trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / months / 21.74, 2), R=round(float(R.sum()), 1),
                win=round(100 * float((R > 0).mean()), 1), PF=round(float(R[R > 0].sum() / -R[R < 0].sum()), 2), avg_win=round(float(R[R > 0].mean()), 2), avg_loss=round(float(R[R < 0].mean()), 2),
                maxDD_R=round(dd, 1), worst_day_R=round(min(day.values()), 2), best_day_R=round(max(day.values()), 2), green_months=f"{sum(v > 0 for v in mon.values())}/{len(mon)}",
                worst_month_R=round(min(mon.values()), 1))
if __name__ == '__main__':
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]; out = {}
    for k in PROF:
        with ProcessPoolExecutor(8, initializer=init, initargs=(k,)) as ex:
            res = list(ex.map(one, starts, chunksize=20)); pth = ex.submit(paths, 0).result()
        n = len(res); ps = [x for x in res if x['ch'] == 'passed']; pdays = [x['pass_days'] for x in ps]
        f3 = [x for x in ps if x.get('full3y')]; fp = [x['pays'][0] for x in ps if x.get('pays')]
        tot3 = [sum(p for _, p in x['pays']) for x in f3]; pm = [sum(p for _, p in x['pays']) / (x['alive_days'] / 30.4375) for x in ps if x.get('alive_days', 0) >= 30]
        lost12 = [x for x in ps if x['fu_end'] == 'breach' and x['alive_days'] <= 365]
        out[k] = dict(stream=stream(k), challenge=dict(starts=n, pass_30=round(100 * sum(d <= 30 for d in pdays) / n, 1), pass_60=round(100 * sum(d <= 60 for d in pdays) / n, 1),
                      pass_90=round(100 * sum(d <= 90 for d in pdays) / n, 1), pass_total=round(100 * len(ps) / n, 1), failed=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1),
                      days_mean=round(st.mean(pdays), 1), days_median=st.median(pdays)),
                      funded=dict(first_payout_mean=round(st.mean(p for _, p in fp)), first_payout_median=round(st.median(p for _, p in fp)), first_payout_day_mean=round(st.mean(d for d, _ in fp), 1),
                                  per_month_mean=round(st.mean(pm)), per_month_median=round(st.median(pm)), lost_12m_pct=round(100 * len(lost12) / len(ps), 1),
                                  lost_3y_pct=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / max(1, len(f3)), 1), total_3y_mean=round(st.mean(tot3)) if tot3 else None,
                                  total_3y_median=round(st.median(tot3)) if tot3 else None, funded_3y_starts=len(f3)), paths=pth)
        print(k, json.dumps({a: b for a, b in out[k].items() if a != 'paths'}), out[k]['paths'], flush=True)
    (H / 'SIDE.json').write_text(json.dumps(out, indent=1))
