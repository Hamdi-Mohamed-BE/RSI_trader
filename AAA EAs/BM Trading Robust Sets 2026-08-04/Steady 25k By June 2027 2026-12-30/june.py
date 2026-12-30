"""Owner 2026-12-30: "what is the likelihood of getting a payout by June next year if I run it on 25k? expected payout(s) for 1-Step and 2-Step".
Current Steady (STD_OLD_NAS, one-click guard), $25k, challenge bought now, trading from Mon 2027-01-04, horizon to 2027-06-30 = 178 days. Payout every 30 days from the
funded start (owner rule), FTMO processing time not added. First account only (no re-buy). 1-Step: Steady Worst Case mc.py engine with SIZE 25,000 (real lot rounding),
whole-week bootstrap of the 258 FTMO weeks 2022-26, levels L0 base / F1 live slippage / F2 FTMO measured costs / L1 +0.05R / R1 weak 2022-23 weeks, 2 seeds x ~517 starts.
2-Step: Best 1-Step FTMO 2-Step engine (Steady 2-Step BAT presets, 80% split, fee refund in first payout), history starts 2022-01-03 -> 2025-12-15, base and F2 costs
(subtracted per closed trade by symbol); no 2-Step bootstrap. 1-Step history = Steady 1-Step vs 2-Step per_start. % results scale to $25k (x0.25). -> JUNE.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; HZ = 178; SZ = 25000
sys.path.insert(0, str(B / 'Steady Worst Case 2026-12-29')); import mc as M  # noqa: E402
M.SIZE = SZ; M.H = H; M.RC.S = H


def one(d):
    FP = M.F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = M.F.VARS['NEW_US2']; FP.PAYS = []; FP.TR = []; END = FP.pts(FP.END); t0 = FP.pts(d); tz = t0 + HZ * M.DAY
    ch = FP.phase(SZ, True, t0, False, min(tz, END)); out = dict(ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3))
    if tf >= tz: out['pays'] = []; return out
    FP.PAYS = []; fu = FP.phase(SZ, True, tf, True, tz)
    out.update(fu=fu['status'], pays=[(round((t - t0) / M.DAY), round(p)) for t, p in FP.PAYS if t <= tz]); return out


def summ(res, scale=1.0):
    n = len(res); pays = [r.get('pays', []) for r in res]; tot = [scale * sum(p for _, p in x) for x in pays]; cnt = [len(x) for x in pays]
    fp = [x[0] for x in pays if x]
    return dict(accounts=n, pass_by_june=round(100 * sum(r['ch'] == 'passed' for r in res) / n, 1), challenge_lost=round(100 * sum(r['ch'] == 'breach' for r in res) / n, 1),
                funded_lost_by_june=round(100 * sum(r.get('fu') == 'breach' for r in res) / n, 1),
                payout_by_june=round(100 * sum(c > 0 for c in cnt) / n, 1), two_plus=round(100 * sum(c >= 2 for c in cnt) / n, 1), three_plus=round(100 * sum(c >= 3 for c in cnt) / n, 1),
                payouts_mean=round(float(np.mean(cnt)), 2), paid_mean=round(float(np.mean(tot))), paid_p10_p25_p50_p75_p90=[round(float(np.percentile(tot, q))) for q in (10, 25, 50, 75, 90)],
                paid_if_any_median=round(float(np.median([t for t in tot if t > 0]))) if any(tot) else 0,
                first_payout_day_median=float(np.median([x[0] for x in fp])) if fp else None,
                first_payout_date_median=str(date(2027, 1, 4) + timedelta(days=int(np.median([x[0] for x in fp])))) if fp else None,
                first_payout_usd_median=round(scale * float(np.median([x[1] for x in fp]))) if fp else None)


def two_step(cost):
    sys.path.insert(0, str(B / 'Best 1-Step FTMO 2-Step 2026-12-23')); import engine as E2
    E2.SRC = B / 'Profiles Swap NightFollow 2026-12-29/INPUTS-STD_OLD_NAS.json'; E2.REFUND = 509 / 1e5; E = E2.load()
    if cost:
        sym = np.array([cost.get(c['symbol'], 0.05) for c in E['cands']]); m = E['kind'] == 2; E['val'] = E['val'].copy(); E['val'][m] -= sym[E['occ'][m]]
    CH = np.array([0.005, 0, 0, 0.025, 0, 0, 0, 1, 0], float); FU = np.array([0.004, 0, 0.03, 0, 0, 0, 0, 0, 0], float); D0 = date(2022, 1, 3)
    first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); res = []
    for s in range((date(2025, 12, 15) - D0).days):
        if (D0 + timedelta(days=s)).weekday() >= 5: continue
        st, dd = E2.run(*A, first[s], s, HZ, 0, CH, np.zeros((E2.MAXP, 2))); st, dd = int(st), int(dd); r = dict(ch='passed' if st == 1 else ('breach' if st == 2 else 'open'))
        if st == 1:
            r['pass_days'] = dd; f0 = s + dd + 4; left = HZ - (dd + 4)
            if left > 0:
                op = np.zeros((E2.MAXP, 2)); u, v = E2.run(*A, first[f0], f0, left, 1, FU, op); u, v = int(u), int(v)
                r['fu'] = 'breach' if u < -1 else 'open'; r['pays'] = [(dd + 4 + int(op[q, 0]), float(op[q, 1]) * 1e5) for q in range(v)]
        res.append(r)
    return res


def one_hist():
    R = json.loads((B / 'Steady 1-Step vs 2-Step 2026-12-29/RESULTS.json').read_text())['1-Step per_start']; out = []
    for r in R:
        if r['ch'] != 'passed' or r['pass_days'] > HZ: out.append(dict(ch='breach' if r['ch'] == 'breach' and r.get('pass_days', 0) <= HZ else ('open' if r['ch'] != 'breach' else 'breach'))); continue
        off = r['pass_days'] + 2; out.append(dict(ch='passed', pass_days=r['pass_days'], pays=[(off + d, p) for d, p in r['pays'] if off + d <= HZ]))
    return out


if __name__ == '__main__':
    OUT = json.loads((H / 'JUNE.json').read_text()) if (H / 'JUNE.json').exists() else {}
    OUT['1-Step history 2022-25 starts'] = summ(one_hist(), 0.25); print('1h', OUT['1-Step history 2022-25 starts'], flush=True)
    F2C = {'USTEC': 0.04, 'XAUUSD': 0.04, 'USDJPY': 0.07, 'BTCUSD': 0.05}
    OUT['2-Step history 2022-25 starts'] = summ(two_step(None), 0.25); print('2h', OUT['2-Step history 2022-25 starts'], flush=True)
    OUT['2-Step history, FTMO measured costs'] = summ(two_step(F2C), 0.25); print('2f', OUT['2-Step history, FTMO measured costs'], flush=True)
    starts = [d for d in (date(2020, 1, 6) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 6)).days)) if d.weekday() < 5][::3]
    for lvl in ('L0 base', 'F1 FTMO live slippage only: +0.01R', 'F2 FTMO measured: slippage + FTMO price gap per symbol', 'L1 +0.05R cost', 'R1 weak regime: weeks only from 2022-2023'):
        key = f'1-Step MC | {lvl}'
        if key in OUT: continue
        allr = []
        for si in range(2):
            k, _ = M.synth('STD_OLD_NAS', lvl, si)
            with ProcessPoolExecutor(12, initializer=M.init, initargs=(k,)) as ex: allr += list(ex.map(one, starts, chunksize=10))
            (H / f'INPUTS-{k}.json').unlink()
        OUT[key] = summ(allr); print(key, OUT[key], flush=True); (H / 'JUNE.json').write_text(json.dumps(OUT, indent=1))
    (H / 'JUNE.json').write_text(json.dumps(OUT, indent=1)); print('done')
