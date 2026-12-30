"""Stage 6 + OOS once (PLAN.md): per track raw / pick (and NQ B2 reference) on every window, years, walk-forward over the top-500 dev family,
three-way MC, 2x cost, deflated Sharpe (configuration count). -> GATES_<track>.json, ledgers in LEDGERS_<track>.npz"""
import json, math, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import engine as E, search as S
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Calyx Research Pipeline')); import robustness as RB  # noqa: E402
H = Path(__file__).resolve().parent; UTC = timezone.utc
ep = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp()  # noqa: E731


def ledger(K, c):
    R, Ei, Sd, X = E.run_many(*K.a, S.vec(K.tr, c)[None, :]); g = K.g; out = []
    sp = g['G'][:, :, 4] - g['G'][:, :, 0]
    for i in range(R.shape[1]):
        for q in range(2):
            if not np.isnan(R[0, i, q]):
                e = int(Ei[0, i, q]); out.append((float(g['t0'][i] + e * 60), float(R[0, i, q]), int(Sd[0, i, q]), float(g['t0'][i] + X[0, i, q] * 60), float(sp[i, e])))
    return out


def window(L, a, b): return [x for x in L if ep(a) <= x[0] < ep(b)]


def st(L, months):
    r = [x[1] for x in L]
    if not r: return dict(trades=0, per_month=0, per_day=0, R=0, PF=None, win=None, DD=0)
    eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq])); gw = sum(v for v in r if v > 0); gl = -sum(v for v in r if v < 0)
    return dict(trades=len(r), per_month=round(len(r) / months, 1), per_day=round(len(r) / (months * 21.74), 2), R=round(sum(r), 1), PF=round(gw / gl, 3) if gl else None,
                win=round(100 * sum(v > 0 for v in r) / len(r), 1), DD=round(dd, 1), RDD=round(sum(r) / dd, 2) if dd else None)


def dsr(r, n_trials):
    r = np.asarray(r); T = len(r)
    if T < 30 or r.std() == 0: return None
    sr = r.mean() / r.std(); g3 = ((r - r.mean()) ** 3).mean() / r.std() ** 3; g4 = ((r - r.mean()) ** 4).mean() / r.std() ** 4
    from statistics import NormalDist
    N = NormalDist(); em = 0.5772156649; v = 1.0 / T   # variance of SR estimates across trials ~ 1/T
    sr0 = math.sqrt(v) * ((1 - em) * N.inv_cdf(1 - 1 / n_trials) + em * N.inv_cdf(1 - 1 / (n_trials * math.e)))
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2); return round(N.cdf(z) * 100, 1)


def run(tr):
    K = S.Track(tr); res = json.loads((H / f'SEARCH_{tr}.json').read_text()); vers = {'raw': res['raw']['cfg']}
    if res['pick']: vers['pick'] = res['pick']
    for i, f in enumerate(res['finalists']): vers.setdefault(f'finalist{i + 1}', f['cfg'])
    out = dict(track=tr, verdict=res['verdict'], configs_tested=res['configs_tested'], versions={}); L = {}
    for nm, c in vers.items():
        L[nm] = ledger(K, c); w = {k: st(window(L[nm], a, b), K.months[k]) for k, (a, b) in S.SPLIT.items()}
        yrs = {y: round(sum(x[1] for x in L[nm] if datetime.fromtimestamp(x[0], UTC).year == y), 1) for y in range(2020, 2027)}
        out['versions'][nm] = dict(cfg=c, windows=w, years=yrs)
    if tr == 'NQ_B':
        b2 = np.array(E.NQ_B2); R, Ei, Sd, X = E.run_many(*K.a, b2[None, :]); LB = []
        for i in range(R.shape[1]):
            for q in range(2):
                if not np.isnan(R[0, i, q]): LB.append((float(K.g['t0'][i] + Ei[0, i, q] * 60), float(R[0, i, q]), 0, 0, 0))
        L['B2 deployed'] = LB; out['versions']['B2 deployed'] = dict(cfg='2026-12-23 finalist B2 (Steady lane)', windows={k: st(window(LB, a, b), K.months[k]) for k, (a, b) in S.SPLIT.items()},
                                                                       years={y: round(sum(x[1] for x in LB if datetime.fromtimestamp(x[0], UTC).year == y), 1) for y in range(2020, 2027)})
    main = 'pick' if 'pick' in vers else 'raw'; r = [x[1] for x in L[main]]
    out['stage6_on'] = main; out['mc'] = RB.three_monte_carlo(r, runs=1000, seed=20261229)
    v = S.vec(tr, vers[main]); extra = float(np.median([x[4] for x in L[main]])) + v[19]; v2 = v.copy(); v2[19] += extra
    R2, *_ = E.run_many(*K.a, v2[None, :]); r2 = R2[0][~np.isnan(R2[0])]
    out['cost_2x'] = dict(rule='commission + median entry spread charged a second time per trade (price units %.3f)' % extra, R=round(float(r2.sum()), 1), base_R=round(sum(r), 1),
                          passed=bool(r2.sum() > 0))
    out['dsr_pct'] = dsr(r, res['configs_tested'])
    # walk-forward over the top-500 dev family (pre-OOS)
    fam = res['wf_family']; keys = [S.key(c) for c in fam]; kset = set(keys); led = {}
    for c, k in zip(fam, keys): led[k] = [(x[0], x[1]) for x in window(ledger(K, c), '2020-01-01', '2024-12-19')]
    nb = {k: [S.key(d) for d in K.neighbours(c) if S.key(d) in kset] for c, k in zip(fam, keys)}
    folds = RB.rolling_folds(int(ep('2020-01-01')), int(ep('2024-12-19')))
    out['walk_forward'] = RB.walk_forward(led, nb, folds, min_trades=30, blind_runs=2000, seed=20261229)
    np.savez_compressed(H / f'LEDGERS_{tr}.npz', **{k: np.array([(x[0], x[1]) for x in v]) for k, v in L.items()})
    (H / f'GATES_{tr}.json').write_text(json.dumps(out, indent=1, default=float)); print(tr, json.dumps({k: v['windows'] for k, v in out['versions'].items()})[:3000], out['walk_forward']['verdict'], flush=True)


if __name__ == '__main__':
    for tr in sys.argv[1:]: run(tr)
