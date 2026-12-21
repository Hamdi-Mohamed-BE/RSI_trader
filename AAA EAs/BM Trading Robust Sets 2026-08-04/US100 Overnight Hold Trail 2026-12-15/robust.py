"""Pipeline stage 5 / 6 checks for the ONB overnight pick (PLAN.md; Calyx Research Pipeline/robustness.py).
walk  : rolling walk-forward over the full ONB exit grid (opt.configs), pre-OOS history 2019-07-16 -> 2024-12-15, 3 y train / 1 y test, plateau pick by t-stat,
        2,000 blind runs, p <= 0.10 required (replay ledgers).
mc    : three-way Monte Carlo + cost stress on the NATIVE MT5 ledger of the pick (native/NEW, stream lane from build_native.py, R per trade), full sample and 1 year.
Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" walk|mc"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import robustness as RB


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def walk():
    import engine as E, opt as O
    Bz = E.Bars(); a15, ah1 = O.atr(Bz, 900), O.atr(Bz, 3600); ea = 'overnight-bias-orb'; flat = E.EAS[ea][1]; T = E.trades(ea)
    J0 = np.searchsorted(Bz.t, [x['op'] for x in T], 'right').astype(np.int64); SIDE = np.array([1 if x['side'] == 'Long' else -1 for x in T], np.int64)
    ENT = np.array([x['open_price'] for x in T]); SL = np.array([x['sl'] for x in T]); R1 = np.abs(ENT - SL); V = np.array([x['unit_risk'] for x in T]) / R1
    COMM = np.array([x['unit_commission'] for x in T]) / V; PTP = np.array([float(x['tp'] or 0.0) for x in T]); OP = np.array([x['op'] for x in T], np.int64)
    end = ep('2024-12-15'); C = O.configs(ea); led = {}; idx = {}
    for i, cf in enumerate(C):
        R, CL = O.run_ea(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, a15, ah1, OP, J0, SIDE, ENT, SL, PTP, R1, COMM,
                         flat, cf['h'], cf['carry'], cf['cap'], cf['tgt_mode'], cf['tgt_r'], cf['be'], cf['tr_type'], float(cf['k']), cf['start'], E.SWAP_LONG)
        k = (~np.isnan(R)) & (OP < end); led[i] = [(int(a), float(b)) for a, b in zip(OP[k], R[k])]; idx[O.key(cf)] = i
    nb = {i: [idx[O.key(n)] for n in O.neighbours(cf, {O.key(c): c for c in C})] for i, cf in enumerate(C)}
    folds = RB.rolling_folds(ep('2019-07-16'), end)
    res = RB.walk_forward(led, nb, folds, blind_runs=2000)
    pick = next(i for i, cf in enumerate(C) if (cf['hold'], cf['tgt_mode'], cf['be'], cf['trail'], cf['k'], cf['start']) == ('ON1S', 0, 1, 'R', 2, 0.0))
    prod = next(i for i, cf in enumerate(C) if (cf['hold'], cf['tgt_mode'], cf['be'], cf['tr_type']) == ('DAY', 0, 0, 0))
    res['folds_utc'] = [[datetime.fromtimestamp(x, timezone.utc).date().isoformat() for x in f] for f in folds]
    res['chosen_desc'] = [None if c is None else {k: C[c][k] for k in ('hold', 'tgt', 'be', 'trail', 'k', 'start')} for c in res.get('chosen', [])]
    res['pick_index'], res['production_index'] = pick, prod
    (H / 'WALK_FORWARD.json').write_text(json.dumps(res, indent=1, default=str)); print(json.dumps({k: v for k, v in res.items() if k != 'blind'}, indent=1, default=str)[:3000])


def mc():
    lane = json.loads((H / 'LANE_NATIVE.json').read_text())
    r = [c['R'] for c in sorted(lane['trades'], key=lambda c: c['cl'])]; cost = [c['cost_R'] for c in sorted(lane['trades'], key=lambda c: c['cl'])]
    per_year = len(r) / ((lane['last_op'] - lane['first_op']) / 86400 / 365.25)
    out = dict(trades=len(r), per_year=round(per_year, 1), full=RB.three_monte_carlo(r), one_year=RB.three_monte_carlo(r, horizon=int(round(per_year))),
               cost_stress=RB.cost_stress(r, cost))
    (H / 'MC_NATIVE.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:4000])


if __name__ == '__main__': walk() if sys.argv[1] == 'walk' else mc()
