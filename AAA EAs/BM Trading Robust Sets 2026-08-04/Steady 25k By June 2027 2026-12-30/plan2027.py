"""Owner 2026-12-30: "show me steady 2027 payout plan on 25k 1 step". Current Steady one-click build, FTMO 1-Step $25k, 0.5%, trading from Mon 2027-01-04 to 2027-12-31
(361 days); payout every 30 days from the funded start (90% split); if the challenge or the funded account is lost, a NEW challenge is bought the next day (fees counted, not
subtracted: FTMO's $25k price to be checked). Scenarios: A = real FTMO history (every 3rd weekday start 2022-01-03 -> 2025-12-15, uses the real stream STD_OLD_NAS);
B = stress MC F2 (FTMO measured slippage + price gap per symbol, whole-week bootstrap, 2 seeds); C = 2017-20 out-of-sample stream (O17_STD_S8, starts 2017-01-02 -> 2019-12-31).
Engines as june.py / june_oos.py. -> PLAN2027.json, PLAN2027.png"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; HZ = 361; SZ = 25000; D0 = date(2027, 1, 4)
sys.path.insert(0, str(B / 'Steady Worst Case 2026-12-29')); import mc as M  # noqa: E402
M.SIZE = SZ; M.H = H; M.RC.S = H
import june_oos as JO  # noqa: E402


def year(FP, d):
    t = FP.pts(d); tz = t + HZ * M.DAY; pays = []; bought = 0; lost = []; passed = []
    while t < tz:
        bought += 1; FP.PAYS = []; FP.TR = []; ch = FP.phase(SZ, True, t, False, tz)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            lost.append(('challenge', round((ch['t'] - FP.pts(d)) / M.DAY))); t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        pd_ = FP.pday(ch['t']); passed.append((pd_ - d).days + 1); tf = FP.pts(pd_ + timedelta(days=3))
        if tf >= tz: break
        FP.PAYS = []; FP.TR = []; fu = FP.phase(SZ, True, tf, True, tz); pays += [(round((x - FP.pts(d)) / M.DAY), round(p)) for x, p in FP.PAYS if x <= tz]
        if fu['status'] != 'breach': break
        lost.append(('funded', round((fu['t'] - FP.pts(d)) / M.DAY))); t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(pays=pays, bought=bought, lost=lost, first_pass=passed[0] if passed else None)


def one_mc(d):
    FP = M.F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = M.F.VARS['NEW_US2']; return year(FP, d)


def one_oos(d): return year(JO.FP, d)


MONTHS = [date(2027, m, 1) for m in range(2, 13)] + [date(2028, 1, 1)]


def summ(res):
    n = len(res); out = dict(accounts=n, months={})
    for me in MONTHS:
        k = (me - D0).days; lab = (me - timedelta(days=1)).strftime('%b'); cum = [sum(p for dd, p in r['pays'] if dd < k) for r in res]
        out['months'][lab] = dict(any_payout=round(100 * sum(c > 0 for c in cum) / n, 1), paid_mean=round(float(np.mean(cum))), paid_p25=round(float(np.percentile(cum, 25))),
                                  paid_p50=round(float(np.percentile(cum, 50))), paid_p75=round(float(np.percentile(cum, 75))),
                                  month_paid_mean=round(float(np.mean([sum(p for dd, p in r['pays'] if (me - D0).days - 31 <= dd < k and (dd >= (MONTHS[MONTHS.index(me) - 1] - D0).days if MONTHS.index(me) else True)) for r in res]))))
    tot = [sum(p for _, p in r['pays']) for r in res]; fp = [r['first_pass'] for r in res if r['first_pass']]; fpay = [r['pays'][0] for r in res if r['pays']]
    out.update(year_paid_mean=round(float(np.mean(tot))), year_paid_p10_p25_p50_p75_p90=[round(float(np.percentile(tot, q))) for q in (10, 25, 50, 75, 90)],
               zero_paid=round(100 * sum(t == 0 for t in tot) / n, 1), payouts_mean=round(float(np.mean([len(r['pays']) for r in res])), 2),
               challenges_bought_mean=round(float(np.mean([r['bought'] for r in res])), 2), any_account_lost=round(100 * sum(bool(r['lost']) for r in res) / n, 1),
               first_pass_date_median=str(D0 + timedelta(days=int(np.median(fp)) - 1)) if fp else None,
               first_payout_date_median=str(D0 + timedelta(days=int(np.median([x[0] for x in fpay])))) if fpay else None,
               first_payout_usd_median=round(float(np.median([x[1] for x in fpay]))) if fpay else None,
               payout_size_median=round(float(np.median([p for r in res for _, p in r['pays']]))) if fpay else None)
    return out


if __name__ == '__main__':
    OUT = json.loads((H / 'PLAN2027.json').read_text()) if (H / 'PLAN2027.json').exists() else {}
    if 'A real FTMO history 2022-25' not in OUT:
        st = [d for d in (date(2022, 1, 3) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2022, 1, 3)).days)) if d.weekday() < 5][::3]
        st = [d for d in st if d + timedelta(days=HZ) <= date(2026, 12, 15)]
        with ProcessPoolExecutor(12, initializer=M.init, initargs=('STD_OLD_NAS',)) as ex: res = list(ex.map(one_mc, st, chunksize=8))
        OUT['A real FTMO history 2022-25'] = summ(res); print('A', {k: v for k, v in OUT['A real FTMO history 2022-25'].items() if k != 'months'}, flush=True)
        (H / 'PLAN2027.json').write_text(json.dumps(OUT, indent=1))
    if 'B stress MC, FTMO measured costs' not in OUT:
        st = [d for d in (date(2020, 1, 6) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 6)).days)) if d.weekday() < 5][::3]; allr = []
        for si in range(2):
            k, _ = M.synth('STD_OLD_NAS', 'F2 FTMO measured: slippage + FTMO price gap per symbol', si)
            with ProcessPoolExecutor(12, initializer=M.init, initargs=(k,)) as ex: allr += list(ex.map(one_mc, st, chunksize=8))
            (H / f'INPUTS-{k}.json').unlink()
        OUT['B stress MC, FTMO measured costs'] = summ(allr); print('B', {k: v for k, v in OUT['B stress MC, FTMO measured costs'].items() if k != 'months'}, flush=True)
        (H / 'PLAN2027.json').write_text(json.dumps(OUT, indent=1))
    if 'C out-of-sample 2017-20' not in OUT:
        st = [d for d in (date(2017, 1, 2) + timedelta(days=i) for i in range((date(2019, 12, 31) - date(2017, 1, 2)).days)) if d.weekday() < 5][::2]
        with ProcessPoolExecutor(10, initializer=JO.init, initargs=('O17_STD_S8',)) as ex: res = list(ex.map(one_oos, st, chunksize=8))
        OUT['C out-of-sample 2017-20'] = summ(res); print('C', {k: v for k, v in OUT['C out-of-sample 2017-20'].items() if k != 'months'}, flush=True)
        (H / 'PLAN2027.json').write_text(json.dumps(OUT, indent=1))
    print('done')
