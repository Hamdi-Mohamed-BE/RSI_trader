"""Owner 2026-12-26: "this is bad, find the best approach for Topstep and show its data". Search for the best Topstep 50K setup (EAs + risk per trade + payout path).
Rule (frozen before running): pool = every EA stream we have on USTEC / XAUUSD / USDJPY (-> MNQ / MGC / 6J; UK100 and BTC excluded) from the frozen FTMO-sim candidate files.
Engine = Topstep Futures Best 1-Step 2026-12-07/sim.py (rules re-read 2026-12-26; flat 15:10 CT forced, sizing floor(budget / stop), 1 contract if <= 1.5 x budget).
One path per start: Combine (fee $49 / month started) -> if passed, XFA from the next trading day ($149 activation) for 250 trading days -> payouts (90%).
Score = mean net $ per Combine bought = payouts - fees. DEV = starts 2020-01-02 -> 2023-12-31 (every 2nd weekday), greedy add / remove one EA per step (start from
the best single EA), each step tries budgets $150 / $200 / $300 / $400 and payout paths standard-keep / consistency-keep (keep = never pay below a $2,000 cushion);
a move needs +$50 dev score. VALIDATION = starts 2024-01-01 -> 2025-06-30 (looked at once, after the dev search); ALL = 2020 -> 2025-06 reported. In-sample streams."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('ts', B / 'Topstep Futures Best 1-Step 2026-12-07/sim.py'); TS = importlib.util.module_from_spec(s); s.loader.exec_module(TS)
TS.ALL = TS.tdays('2020-01-02', '2026-12-14')
FILES = ['Aggressive Top EAs 2026-12-24/INPUTS-CUR.json', 'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json', 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json',
         'Best 1-Step Add Larry Williams 2026-12-23/INPUTS-ADD_LW.json', 'Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_A.json', 'Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_B.json']
BUDGETS = (150, 200, 300, 400); PATHS = ('standard', 'consistency'); P = TS.SIZES['50K']
DEV = (date(2020, 1, 2), date(2024, 1, 1)); VAL = (date(2024, 1, 1), date(2025, 7, 1)); ALLW = (date(2020, 1, 2), date(2025, 7, 1))
_T = None


def pool():
    out = {}
    for f in FILES:
        d = json.loads((B / f).read_text(encoding='utf-8')); got = {}
        for c in d['candidates']:
            if c['symbol'] not in ('USTEC', 'XAUUSD', 'USDJPY') or c['ea'] in out: continue
            got.setdefault(c['ea'], []).append(c)
        out.update(got)
    T = {}
    for ea, C in out.items():
        p = H / f'_pool-{ea}.json'; p.write_text(json.dumps(dict(candidates=C))); TS.SRC = p; t, info = TS.trades(); p.unlink()
        if len(t) >= 50: T[ea] = t
    return T


def _init():
    import pickle; global _T; _T = pickle.loads((H / '_pool.pkl').read_bytes())


def path_run(rows, xrows, i, path):
    st, k = TS.combine(rows, i, P, False, horizon=250); fee = 49 * (1 + (k - 1) // 21)
    if st != 'pass': return dict(st=st, k=k, fee=fee, paid=0.0, npay=0, xend=None, first=None)
    x = TS.xfa(xrows, i + k, P, path, False, keep=P['mll']); return dict(st=st, k=k, fee=fee + 149, paid=x['paid'], npay=x['npay'], xend=x['end'], first=x['first'])


def evaluate(a):
    eas, budget, path, window, step = a; T = sorted([t for e in eas for t in _T[e]], key=lambda r: r['op'])
    rows, _ = TS.day_rows(T, budget, P['cap'], P['dll'], False); xr, _ = TS.day_rows(T, budget, P['xcap'], P['dll'], False)
    idx = [i for i, d in enumerate(TS.ALL) if window[0] <= d < window[1]][::step]; R = [path_run(rows, xr, i, path) for i in idx]; n = len(R)
    ps = sorted(r['k'] for r in R if r['st'] == 'pass'); paid = [r['paid'] for r in R]; net = [r['paid'] - r['fee'] for r in R]
    q = lambda v, p: v[min(len(v) - 1, int(p * len(v)))] if v else None  # noqa: E731
    return dict(eas=list(eas), budget=budget, path=path, starts=n, score=round(sum(net) / n), pass_60=round(100 * sum(k <= 60 for k in ps) / n, 1),
                pass_120=round(100 * sum(k <= 120 for k in ps) / n, 1), pass_250=round(100 * len(ps) / n, 1), fail=round(100 * sum(r['st'] == 'fail' for r in R) / n, 1),
                days_median=q(ps, .5), fee_mean=round(sum(r['fee'] for r in R) / n), paid_mean=round(sum(paid) / n),
                payout_pct=round(100 * sum(r['npay'] > 0 for r in R) / n, 1), paid_if_funded_median=q(sorted(r['paid'] for r in R if r['st'] == 'pass'), .5),
                first_payout_day_median=q(sorted(r['first'] for r in R if r['first']), .5), xfa_breach_pct=round(100 * sum(r['xend'] == 'breach' for r in R) / max(1, len(ps)), 1),
                trades=sum(len(_T[e]) for e in eas))


def grid(ex, sets, window, step):
    jobs = [(tuple(e), b, p, window, step) for e in sets for b in BUDGETS for p in PATHS]; return list(ex.map(evaluate, jobs, chunksize=2))


if __name__ == '__main__':
    import pickle; T = pool(); (H / '_pool.pkl').write_bytes(pickle.dumps(T)); names = sorted(T); log = open(H / 'search.log', 'a', encoding='utf-8'); print('pool', len(names), names, file=log, flush=True)
    with ProcessPoolExecutor(8, initializer=_init) as ex:
        single = grid(ex, [[e] for e in names], DEV, 2); best = max(single, key=lambda r: r['score'])
        (H / 'SEARCH_SINGLE.json').write_text(json.dumps(single, indent=1), encoding='utf-8'); cur = best; print('start', json.dumps(best), file=log, flush=True)
        for step in range(10):
            sets = [sorted(set(cur['eas']) | {e}) for e in names if e not in cur['eas']] + ([sorted(set(cur['eas']) - {e}) for e in cur['eas']] if len(cur['eas']) > 1 else [])
            res = grid(ex, sets, DEV, 2); top = max(res, key=lambda r: r['score'])
            print('step', step, 'best', top['score'], top['eas'], top['budget'], top['path'], file=log, flush=True)
            if top['score'] < cur['score'] + 50: break
            cur = top
        pick = cur; print('PICK', json.dumps(pick), file=log, flush=True)
        out = dict(pick=pick, val=evaluate.__wrapped__ if False else None)
        jobs = [(tuple(pick['eas']), pick['budget'], pick['path'], w, 1) for w in (DEV, VAL, ALLW)]
        jobs += [(tuple(best['eas']), best['budget'], best['path'], w, 1) for w in (DEV, VAL, ALLW)]
        r = list(ex.map(evaluate, jobs))
        out = dict(rule=__doc__, pick=dict(dev=r[0], val=r[1], all=r[2]), best_single=dict(dev=r[3], val=r[4], all=r[5]))
    (H / 'SEARCH.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print('saved', file=log, flush=True)
