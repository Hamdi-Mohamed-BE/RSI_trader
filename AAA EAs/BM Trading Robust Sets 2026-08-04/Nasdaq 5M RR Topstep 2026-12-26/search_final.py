"""Final evaluation of the frozen search pick (search.log PICK) + comparisons, on DEV / VALIDATION (first look) / ALL starts, and the pick with +1 tick slippage per side. -> SEARCH.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import topstep_search as S
PICK = ['gold-breakout-ql-a', 'nq-box-b2', 'twin-mom', 'usdjpy-gotobi', 'usdjpy-london-open-momentum']
CUR = ['nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'twin-mom', 'viewer-ndq-nx', 'us100-selective-orb-v3', 'gold-breakout-ql-a', 'ema3', 'xau-rsi-vwap',
       '3-way-gold#930930101', 'orb-volume-profile-volume-confirmed', 'donchian-scalper-xau', 'usdjpy-london-open-momentum', 'usdjpy-gotobi']
SETS = {'PICK $300': (PICK, 300), 'PICK $200': (PICK, 200), 'PICK $400': (PICK, 400), 'NQ Box B2 alone $300': (['nq-box-b2'], 300),
        'Nasdaq 5M alone $400': (['nasdaq-5m-candle-momentum'], 400), 'Current Best 1-Step (no UK100) $200': (CUR, 200), 'Current Best 1-Step (no UK100) $300': (CUR, 300)}


def stress_eval(a):
    eas, budget, window = a; TS = S.TS; T = sorted([t for e in eas for t in S._T[e]], key=lambda r: r['op'])
    rows, _ = TS.day_rows(T, budget, S.P['cap'], S.P['dll'], True); xr, _ = TS.day_rows(T, budget, S.P['xcap'], S.P['dll'], True)
    idx = [i for i, d in enumerate(TS.ALL) if window[0] <= d < window[1]]; R = [S.path_run(rows, xr, i, 'standard') for i in idx]; n = len(R)
    return dict(score=round(sum(r['paid'] - r['fee'] for r in R) / n), pass_250=round(100 * sum(r['st'] == 'pass' for r in R) / n, 1), fail=round(100 * sum(r['st'] == 'fail' for r in R) / n, 1))


if __name__ == '__main__':
    out = {}; W = {'dev 2020-23': S.DEV, 'validation 2024-25H1': S.VAL, 'all 2020-25H1': S.ALLW}
    with ProcessPoolExecutor(8, initializer=S._init) as ex:
        jobs = [(tuple(e), b, 'standard', w, 1) for k, (e, b) in SETS.items() for w in W.values()]
        res = list(ex.map(S.evaluate, jobs)); i = 0
        for k in SETS:
            out[k] = {}
            for wn in W: out[k][wn] = res[i]; i += 1
        st = list(ex.map(stress_eval, [(tuple(PICK), 300, w) for w in W.values()]))
        out['PICK $300 +1 tick slippage'] = dict(zip(W, st))
    (H / 'SEARCH.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out.items():
        for wn, r in v.items(): print(f"{k:38s} {wn:22s}", {a: r.get(a) for a in ('score', 'pass_60', 'pass_120', 'pass_250', 'fail', 'days_median', 'fee_mean', 'payout_pct', 'paid_if_funded_median', 'first_payout_day_median', 'xfa_breach_pct', 'trades')})
