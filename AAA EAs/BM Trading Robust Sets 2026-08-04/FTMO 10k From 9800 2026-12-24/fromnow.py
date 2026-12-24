"""2026-12-24 owner: "I have a 10k FTMO account at 9,800 balance now: when do I expect the passed challenge, first payout date and value, and the percentage of getting the payout?"
= Best 1-Step Last Week 2026-12-20/fullpath.py (frozen FTMO 1-Step + installed-guard replay) with three changes:
  1. stream = the CURRENT installed profile (Aggressive Top EAs 2026-12-24/INPUTS-CUR.json: 12 EAs, Nasdaq 5M EMA120 DI ON, Gold Donchian, guard 2.5%), from 2020-01-01;
  2. challenge starts at balance $9,800 with the highest end-of-day balance ASSUMED $10,000 (floor $9,000 -> $800 of room) and no earlier profitable day;
  3. first funded reward at 30 days (owner rule), also reported at FTMO's 14-day minimum.
Start days = every weekday 2020-01-01 -> 2025-12-15 (at least 12 months of data after each start); 'open' after 12 months counts as not passed / not paid.
Dates are counted from Monday 2026-12-28 (first trading day after Christmas). In-sample replay, no fees / news / slippage beyond the backtest; one guard model."""
import bisect, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('fp', B / 'Best 1-Step Last Week 2026-12-20/fullpath.py'); FP = importlib.util.module_from_spec(spec); spec.loader.exec_module(FP)
FP.SRC = B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; FP.SIM_START = date(2020, 1, 1)
src = Path(spec.origin).read_text(encoding='utf-8').split("def one(args):")[0].split("def phase(")[1]
src = "def phase(" + src
for a, b in [("def phase(C, guard, t0, funded, t_end):", "def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None, cycle=14):"),
             ("bal = float(C); hwm = float(C); anchor = float(C);", "bal = float(bal0 if bal0 else C); hwm = float(hwm0 if hwm0 else C); anchor = bal;"),
             ("cycle_ok_from = t0 + 14 * 86400", "cycle_ok_from = t0 + cycle * 86400")]:
    assert src.count(a) == 1, a; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__); phase = FP.phase
YEAR = 365 * 86400


def one(args):
    d, cyc = args
    if FP.EV is None: FP.load()
    t0 = FP.pts(d); ch = phase(10000, True, t0, False, t0 + YEAR, bal0=9800.0, hwm0=10000.0)
    out = dict(start=d.isoformat(), cycle=cyc, challenge=ch['status'], kind=ch.get('kind'))
    if ch['status'] == 'passed':
        pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; fd = pd_ + timedelta(days=FP.HANDOVER_DAYS)
        fu = phase(10000, True, FP.pts(fd), True, FP.pts(fd) + YEAR, cycle=cyc); out.update(funded=fu['status'], fu_kind=fu.get('kind'), payout=fu['payout'])
        if fu['status'] == 'paid': out['payout_days'] = (FP.pday(fu['t']) - d).days + 1
    return out


def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None


if __name__ == '__main__':
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex: res = list(ex.map(one, [(d, c) for c in (30, 14) for d in starts], chunksize=30))
    MON = date(2026, 12, 28); summ = {}
    for cyc in (30, 14):
        for seg, (a, z) in (('all 2020-2025 starts', ('2020', '2026')), ('2020-2023 starts', ('2020', '2024')), ('2024-2025 starts', ('2024', '2026'))):
            r = [x for x in res if x['cycle'] == cyc and a <= x['start'] < z]; n = len(r)
            ps = [x['pass_days'] for x in r if x['challenge'] == 'passed']; pay = [x for x in r if x.get('funded') == 'paid']
            s = dict(starts=n, pass_pct=round(len(ps) / n * 100, 1), challenge_lost_pct=round(sum(x['challenge'] == 'breach' for x in r) / n * 100, 1),
                     not_passed_in_12m_pct=round(sum(x['challenge'] == 'open' for x in r) / n * 100, 1),
                     pass_days_p25_median_p75=[q(ps, .25), q(ps, .5), q(ps, .75)], payout_pct=round(len(pay) / n * 100, 1),
                     funded_lost_before_payout_pct_of_passed=round(sum(x.get('funded') == 'breach' for x in r) / max(1, len(ps)) * 100, 1),
                     payout_days_p25_median_p75=[q([x['payout_days'] for x in pay], p) for p in (.25, .5, .75)],
                     payout_usd_p25_median_p75=[q([x['payout'] for x in pay], p) for p in (.25, .5, .75)])
            if seg.startswith('all'):
                s['expected_pass_date_p25_median_p75'] = [str(MON + timedelta(days=v - 1)) if v else None for v in s['pass_days_p25_median_p75']]
                s['expected_payout_date_p25_median_p75'] = [str(MON + timedelta(days=v - 1)) if v else None for v in s['payout_days_p25_median_p75']]
            summ[f'cycle{cyc} | {seg}'] = s; print(f'cycle{cyc} | {seg}', json.dumps(s), flush=True)
    (H / 'FROMNOW.json').write_text(json.dumps(dict(summary=summ, runs=res), indent=1), encoding='utf-8'); print('saved')
