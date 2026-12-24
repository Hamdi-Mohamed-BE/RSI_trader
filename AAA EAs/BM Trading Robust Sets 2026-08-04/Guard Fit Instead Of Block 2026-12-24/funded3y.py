"""Full details for CUR vs FITNS (shrink-to-fit + no 3 s refusal) [+ FITNS5 = best-day stop at +5%]: FTMO 1-Step $100k, current profile, installed-guard replay (fit.py engine).
Challenge: every weekday start 2020-01-01 -> 2025-12-15 (12-month horizon) -> pass within 30/60/90/180 d, lost, median days.
Funded: every weekday funded start 2020-01-01 -> 2023-12-15, 36 months: reward every 30 days when flat, in profit and best day <= 50% of the cycle profit (Consistency);
reward = 90% of the profit, balance back to $100k, trailing max-loss base re-set (installed guard accepts withdrawals); runs until the 10% / 3% breach or 36 months.
History starts only (no Monte Carlo); in-sample; pending orders not in the open-risk sum; no fees, news closes or extra slippage."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fit', H / 'fit.py'); F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F); FP = F.FP
F.VARS['FITNS5'] = (True, False, True, True, True)
import inspect
src = inspect.getsource(FP.phase) if False else None
# funded multi-reward version of the patched phase: rebuild from fit.py's patched source
fsrc = Path(F.spec.origin).read_text(encoding='utf-8') if False else None
base = "def phase(" + Path(FP.__file__).read_text(encoding='utf-8').split("def one(args):")[0].split("def phase(")[1]
ftxt = Path(H / 'fit.py').read_text(encoding='utf-8'); OLD = ftxt.split('OLD = """')[1].split('"""')[0]; NEW = ftxt.split('NEW = """')[1].split('"""')[0]
base = base.replace(OLD, NEW)
for a, b in [("def phase(C, guard, t0, funded, t_end):", "def phase3(C, guard, t0, funded, t_end, cycle=30):"), ("cycle_ok_from = t0 + 14 * 86400", "cycle_ok_from = t0 + cycle * 86400; PAYS = []"),
             ("            if funded and t >= cycle_ok_from and not live and best_ok(): return dict(status='paid', t=t, payout=round(0.9 * (bal - C), 2), trades=n)",
              "            if funded and t >= cycle_ok_from and not live and best_ok(): PAYS.append((t, round(0.9 * (bal - C), 2))); bal = float(C); hwm = float(C); anchor = bal; day_pnl = {}; cycle_ok_from = t + cycle * 86400"),
             ("return dict(status='breach', t=t, payout=0.0, trades=n,", "return dict(status='breach', t=t, pays=PAYS, trades=n,"),
             ("    return dict(status='open', t=None, payout=0.0, trades=n)", "    return dict(status='open', t=None, pays=PAYS, trades=n)"),
             ("            live[c['id']] = dict(lots=lot,", "            STATS['taken'] += 1; live[c['id']] = dict(lots=lot,")]:
    assert base.count(a) == 1, a[:60]; base = base.replace(a, b)
# BESTCAP threshold as a variable
base = base.replace("if BESTCAP and e - anchor >= 0.045 * C - 1e-8", "if BESTCAP and e - anchor >= BDCAP * C - 1e-8")
exec(compile(base, 'phase3', 'exec'), FP.__dict__)
F.FP.__dict__['BDCAP'] = 0.045


def setv(v): F.setv('FITNS' if v == 'FITNS5' else v); FP.BDCAP = 0.05 if v == 'FITNS5' else 0.045


def ch(args):
    v, d = args
    if FP.EV is None: FP.load()
    setv(v); FP.phase.__globals__['BESTCAP'] = FP.BESTCAP
    t0 = FP.pts(d); r = FP.phase3(100000, True, t0, False, t0 + 365 * 86400)
    return dict(v=v, d=d.isoformat(), st=r['status'], days=(FP.pday(r['t']) - d).days + 1 if r['status'] == 'passed' else None)


def fu(args):
    v, d = args
    if FP.EV is None: FP.load()
    setv(v); t0 = FP.pts(d); te = t0 + 3 * 365 * 86400; r = FP.phase3(100000, True, t0, True, te)
    end = r['t'] if r['status'] == 'breach' else te
    return dict(v=v, d=d.isoformat(), st=r['status'], days_alive=round((end - t0) / 86400, 1), pays=[(round((t - t0) / 86400), p) for t, p in r['pays']])


def q(x, p): x = sorted(x); return x[min(len(x) - 1, int(p * len(x)))] if x else None


if __name__ == '__main__':
    V = ['CUR', 'FITNS', 'FITNS5']; W = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    cs = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    fs = [d for d in cs if d < date(2023, 12, 15)]
    with ProcessPoolExecutor(W) as ex:
        C = list(ex.map(ch, [(v, d) for v in V for d in cs], chunksize=25)); Fr = list(ex.map(fu, [(v, d) for v in V for d in fs], chunksize=10))
    out = {}
    for v in V:
        c = [x for x in C if x['v'] == v]; n = len(c); dd = [x['days'] for x in c if x['st'] == 'passed']
        f = [x for x in Fr if x['v'] == v]; m = len(f)
        tot = [sum(p for _, p in x['pays']) for x in f]; npay = [len(x['pays']) for x in f]
        permonth = [sum(p for _, p in x['pays']) / (x['days_alive'] / 30.4375) for x in f if x['days_alive'] > 30]
        y1 = [sum(p for t, p in x['pays'] if t <= 365) for x in f]
        first = [x['pays'][0] for x in f if x['pays']]
        cyc = [p for x in f for _, p in x['pays']]
        out[v] = dict(challenge=dict(starts=n, pass_30=round(100 * sum(d <= 30 for d in dd) / n, 1), pass_60=round(100 * sum(d <= 60 for d in dd) / n, 1), pass_90=round(100 * sum(d <= 90 for d in dd) / n, 1),
                                     pass_180=round(100 * sum(d <= 180 for d in dd) / n, 1), pass_12m=round(100 * len(dd) / n, 1), lost=round(100 * sum(x['st'] == 'breach' for x in c) / n, 1),
                                     median_days=q(dd, .5), p25_days=q(dd, .25), p75_days=q(dd, .75)),
                      funded=dict(starts=m, lost_12m=round(100 * sum(x['st'] == 'breach' and x['days_alive'] <= 365 for x in f) / m, 1), lost_36m=round(100 * sum(x['st'] == 'breach' for x in f) / m, 1),
                                  median_days_alive=q([x['days_alive'] for x in f], .5), income_per_month_median=round(q(permonth, .5)), income_per_month_mean=round(sum(permonth) / len(permonth)),
                                  first_year_median=round(q(y1, .5)), total_3y_p25=round(q(tot, .25)), total_3y_median=round(q(tot, .5)), total_3y_mean=round(sum(tot) / m), total_3y_p75=round(q(tot, .75)),
                                  payouts_median=q(npay, .5), first_payout_day_median=q([t for t, _ in first], .5), first_payout_median=round(q([p for _, p in first], .5)),
                                  payout_per_30d_cycle_median=round(q(cyc, .5)), payout_per_30d_cycle_mean=round(sum(cyc) / len(cyc)), no_payout_pct=round(100 * sum(not x['pays'] for x in f) / m, 1)))
        print(v, json.dumps(out[v]), flush=True)
    (H / 'FUNDED3Y.json').write_text(json.dumps(dict(summary=out, challenge=C, funded=Fr), indent=1), encoding='utf-8'); print('saved')
