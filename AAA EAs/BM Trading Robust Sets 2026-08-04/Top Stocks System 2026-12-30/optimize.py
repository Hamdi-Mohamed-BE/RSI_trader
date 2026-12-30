"""Stage 5 per PLAN.md (frozen before any grid result). python optimize.py [tag]  -> OPT{tag}.json. Engine = engine.py (parity with raw.py exact).
Walk-forward implementation detail (declared here before the run): every grid config is simulated ONCE continuously 2015-01-02 -> 2025-01-01; fold train MAR / test-year return are read
from that curve (positions carry across fold edges). WF pick per fold = best train MAR (>= 12 trades in train); score = mean test-year return; p = share of 2,000 random configs-per-fold
sequences scoring >= the WF score."""
import itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
import engine as E
H = Path(__file__).resolve().parent; TAG = sys.argv[1] if len(sys.argv) > 1 else ''
DEV = ('2015-01-02', '2024-01-01'); VAL = ('2024-01-01', '2025-01-01'); OOS = ('2025-01-01', '2026-12-31'); FULL = ('2015-01-02', '2026-12-31')
EXITS = ['hold'] + [('atr', k) for k in (2, 3, 4, 6)] + [('chand', k) for k in (3, 4, 6, 8)] + [('trail', p) for p in (0.10, 0.15, 0.20, 0.25, 0.30)] + [('sma', n) for n in (50, 100, 200)]
NS = [1, 2, 3, 4, 5]; UPD = ['W', 'M', 'Q', 'Y']; RANKS = ['mcap', 'mom63', 'mom126', 'mom252']; FILTS = ['none', 'spy200', 'stock200']
RAWCFG = lambda uni: dict(uni=uni, N=3, upd='M', rank='mcap', exit='hold', filt='none')  # noqa: E731


def key(c): return json.dumps(c, sort_keys=True)


def run_one(args):
    c, w = args; e, t = E.simulate(c, *w); return key(c), w, E.stats(e, t)


def run_full(c):
    e, t = E.simulate(c, '2015-01-02', '2025-01-01'); return key(c), e.values.tolist(), [str(d.date()) for d in e.index], [E.load()['days'][i] .strftime('%Y-%m-%d') for i, _, _ in t]


def pmap(fn, items, ex):
    return list(ex.map(fn, items, chunksize=4))


def main():
    out = dict(plan='PLAN.md', windows=dict(dev=DEV, val=VAL, oos=OOS)); E.load()
    with ProcessPoolExecutor(8) as ex:
        res = {}
        def need(cfgs, w):
            todo = [(c, w) for c in cfgs if (key(c), w) not in res]
            for k, ww, s in pmap(run_one, todo, ex): res[(k, ww)] = s
        for uni in ('US100', 'SP500'):
            raw = RAWCFG(uni); need([raw], DEV); need([raw], VAL); rd = res[(key(raw), DEV)]; rv = res[(key(raw), VAL)]
            A = [dict(uni=uni, N=n, upd=u, rank=r, exit='hold', filt=f) for n, u, r, f in itertools.product(NS, UPD, RANKS, FILTS)]
            need(A, DEV)
            ok = lambda c: res[(key(c), DEV)]['trades'] >= 12 and res[(key(c), DEV)]['cagr_pct'] > rd['cagr_pct'] - 2  # noqa: E731
            topA = sorted([c for c in A if ok(c)], key=lambda c: res[(key(c), DEV)]['mar'], reverse=True)[:30]
            B = [dict(c, exit=x) for c in topA for x in EXITS[1:]]; need(B, DEV)
            pool = [c for c in A + B if ok(c)]; pool.sort(key=lambda c: res[(key(c), DEV)]['mar'], reverse=True)
            def neigh(c):
                ns = []
                i = NS.index(c['N']); ns += [dict(c, N=NS[j]) for j in (i - 1, i + 1) if 0 <= j < len(NS)]
                i = UPD.index(c['upd']); ns += [dict(c, upd=UPD[j]) for j in (i - 1, i + 1) if 0 <= j < len(UPD)]
                if c['exit'] != 'hold':
                    fam = [x for x in EXITS[1:] if x[0] == c['exit'][0]]; i = fam.index(tuple(c['exit']) if isinstance(c['exit'], list) else c['exit'])
                    ns += [dict(c, exit=fam[j]) for j in (i - 1, i + 1) if 0 <= j < len(fam)]
                return ns
            fin = []
            for c in pool:
                if len(fin) >= 5: break
                nb = neigh(c); need(nb, DEV); m = res[(key(c), DEV)]['mar']; med = float(np.median([res[(key(x), DEV)]['mar'] for x in nb]))
                if med >= 0.7 * m: fin.append(dict(cfg=c, dev=res[(key(c), DEV)], plateau=round(med / m, 3)))
            need([f['cfg'] for f in fin], VAL)
            for f in fin: f['val'] = res[(key(f['cfg']), VAL)]
            pick = max(fin, key=lambda f: f['val']['mar']) if fin else None
            accepted = bool(pick and pick['val']['mar'] > rv['mar'])
            # walk-forward over the whole searched grid
            grid = A + B; full = {k: (np.array(v), pd.DatetimeIndex(d), tr) for k, v, d, tr in pmap(run_full, grid, ex)}
            folds = [(y - 3, y) for y in range(2018, 2025)]; per = {}
            for k, (v, d, tr) in full.items():
                s = pd.Series(v, index=d); trd = pd.DatetimeIndex(tr); row = []
                for a, y in folds:
                    tr_ = s[(s.index >= f'{a}-01-01') & (s.index < f'{y}-01-01')]; te = s[(s.index >= f'{y}-01-01') & (s.index < f'{y + 1}-01-01')]
                    if len(tr_) < 50 or len(te) < 50: row.append((np.nan, np.nan)); continue
                    yrs = (tr_.index[-1] - tr_.index[0]).days / 365.25; dd = float((1 - tr_ / tr_.cummax()).max()); cg = (tr_.iloc[-1] / tr_.iloc[0]) ** (1 / yrs) - 1
                    ntr = int(((trd >= f'{a}-01-01') & (trd < f'{y}-01-01')).sum())
                    row.append((cg / dd if dd > 0 and ntr >= 12 else -9, float(te.iloc[-1] / te.iloc[0] - 1)))
                per[k] = row
            ks = list(per); M = np.array([[per[k][i][0] for i in range(len(folds))] for k in ks]); T = np.array([[per[k][i][1] for i in range(len(folds))] for k in ks])
            wf_idx = np.nanargmax(np.where(np.isnan(M), -99, M), 0); wf = float(np.nanmean(T[wf_idx, range(len(folds))]))
            rng = np.random.default_rng(20261230); rnd = T[rng.integers(0, len(ks), (2000, len(folds))), np.arange(len(folds))]; rs = np.nanmean(rnd, 1)
            wfp = float((rs >= wf).mean())
            out[uni] = dict(raw_dev=rd, raw_val=rv, passA=len(A), passB=len(B), finalists=fin, pick=pick, accepted_at_validation=accepted,
                            walk_forward=dict(score_mean_test_return=round(100 * wf, 2), random_mean=round(100 * float(np.nanmean(rs)), 2), p=round(wfp, 3), passed=wfp <= 0.10,
                                              picks=[dict(test=y, cfg=json.loads(ks[i])) for (a, y), i in zip(folds, wf_idx)]),
                            top10_dev=[dict(cfg=c, dev=res[(key(c), DEV)]) for c in pool[:10]])
            print(uni, 'raw dev', rd['mar'], 'val', rv['mar'], '| pick', pick and pick['cfg'], pick and pick['dev']['mar'], pick and pick['val']['mar'], 'accepted', accepted, '| WF p', round(wfp, 3), flush=True)
        (H / f'OPT{TAG}.json').write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__': main()
