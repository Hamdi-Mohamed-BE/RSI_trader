"""Owner 2026-12-06: "find more options and maybe more better profile with different EAs too". Greedy forward selection, chosen on DEVELOPMENT starts only
(2021-10-07 -> 2023-10-06), then shown on validation (-> 2024-10-06), last two years (-> 2026-10-06), last year and MC (2,000 shared 28-day blocks).
Every lane keeps max 1 new trade per FTMO day per EA; basket rows are rebuilt from the combined trades (exact floating marks). FTMO 1-Step, no guard model.
Mode 'B'  : second account next to A (Best 1-Step 0.5%), pool = lanes NOT in Best 1-Step; score = dev P(A or B passes <= 60 d), tie -> lower B fail.
Mode 'one': single account from ALL lanes; score = dev P(pass <= 60 d) with dev fail <= 60 d below 10% (else rank last).
Risk per EA (same for every EA in a basket): 0.5 / 0.75 / 1 / 1.5 / 2 %. Up to 6 EAs; stop when the score no longer improves by >= 1 point.
Run: uv run --with numpy python search2.py B | one"""
import importlib.util, json, random, sys, time
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
sp = importlib.util.spec_from_file_location('two', H / 'twoacct.py'); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T); S = T.S
PROFILE = {'nasdaq-5m-candle-momentum|USTEC', 'overnight-bias-orb|USTEC', 'us100-selective-orb-v3|USTEC', 'twin-mom|USTEC', 'gold-breakout-ql-a|XAUUSD', 'asia-breakout|XAUUSD',
           'ema3|XAUUSD', '3-way-gold#930930101|XAUUSD', 'orb-volume-profile-volume-confirmed|XAUUSD', 'xau-rsi-vwap|XAUUSD', 'usdjpy-london-open-momentum|USDJPY', 'uk100-monday-dip|UK100'}
RISKS = (0.005, 0.0075, 0.01, 0.015, 0.02)
DEV = ('2021-10-07', '2023-10-06'); WINS = dict(dev=DEV, val=('2023-10-06', '2024-10-06'), oos=('2024-10-06', '2026-10-06'), last_year=('2025-10-06', '2026-10-06'), all=('2021-10-07', '2026-10-06'))


def one_per_day(cs, mids):
    kept = []; used = set()
    for c in sorted(cs, key=lambda c: c['op']):
        d = int(np.searchsorted(mids, c['op'], 'right') - 1)
        if d in used: continue
        used.add(d); kept.append(c)
    return kept


def main(mode):
    meta, L = S.lanes(); d0 = date.fromisoformat(meta['window'][0]); nd = (date.fromisoformat(meta['window'][1]) - d0).days
    mids = np.array([S.prague_midnight(d0 + timedelta(days=i)) for i in range(nd + 1)]); dates = [(d0 + timedelta(days=i)).isoformat() for i in range(nd)]
    starts = [i for i in range(nd) if (d0 + timedelta(days=i)).weekday() < 5]
    win = {w: [s0 for s0 in starts if a <= dates[s0] < b] for w, (a, b) in WINS.items()}
    K = {k: one_per_day(v[1], mids) for k, v in L.items() if sum((c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in v[1]) > 0}
    pool = sorted(k for k in K if mode == 'one' or k not in PROFILE)
    prof = json.loads((B / 'Best 1-Step Add Relative Strength 2026-12-05/INPUTS-NEWNF.json').read_text(encoding='utf-8'))
    RA = T._rows(prof['candidates'], meta, mids); A = {s0: S.attempt(RA, s0, '1S', T.RA) for s0 in starts}
    rnd = random.Random(20261206); nb = nd // 28; blocks = [[rnd.randrange(nb) for _ in range(14)] for _ in range(2000)]
    path = lambda rows, bl: [r for q in bl for r in rows[q * 28:(q + 1) * 28]][:365]  # noqa: E731
    ok = lambda r, N: r[0] == 'pass' and r[1] <= N  # noqa: E731
    bad = lambda r, N: r[0] == 'breach' and r[1] <= N  # noqa: E731
    cache = {}

    def rows_of(basket):
        k = tuple(sorted(basket))
        if k not in cache: cache[k] = T._rows([c for b in k for c in K[b]], meta, mids)
        return cache[k]

    def evalw(basket, f, ws):
        rows = rows_of(basket); res = {}
        for w in ws:
            ss = [s0 for s0 in win[w] if nd - s0 >= 60]; Bv = {s0: S.attempt(rows, s0, '1S', f, horizon=60) for s0 in ss}
            r = dict(B_60=round(100 * sum(ok(Bv[s], 60) for s in ss) / len(ss), 1), B_fail_60=round(100 * sum(bad(Bv[s], 60) for s in ss) / len(ss), 1))
            if mode == 'B': r['any_60'] = round(100 * sum(ok(A[s], 60) or ok(Bv[s], 60) for s in ss) / len(ss), 1); r['A_60'] = round(100 * sum(ok(A[s], 60) for s in ss) / len(ss), 1)
            res[w] = r
        return res

    def score(e):
        d = e['dev']
        if mode == 'B': return (d['any_60'], -d['B_fail_60'])
        return (d['B_60'] if d['B_fail_60'] < 10 else -100 + d['B_60'], -d['B_fail_60'])

    t0 = time.time(); best = None; basket = []; log = []; tried = 0
    while len(basket) < 6:
        cand = []
        for k in pool:
            if k in basket: continue
            for f in RISKS:
                e = evalw(basket + [k], f, ['dev']); tried += 1; cand.append((score(e), k, f, e))
        cand.sort(key=lambda x: x[0], reverse=True); sc, k, f, e = cand[0]
        if best is not None and sc[0] < best[0][0] + 1.0: break
        basket = basket + [k]; best = (sc, list(basket), f); log.append(dict(step=len(basket), add=k, risk=f, dev=e['dev'], runners_up=[(c[1], c[2], c[3]['dev']) for c in cand[1:4]]))
        print(f'step {len(basket)} +{k} @{f * 100:g}% dev {e["dev"]} ({time.time() - t0:.0f}s, {tried} evals)', flush=True)
    sc, bk, f = best; full = evalw(bk, f, list(WINS)); rows = rows_of(bk)
    mc = [(S.attempt(path(RA, bl), 0, '1S', T.RA), S.attempt(path(rows, bl), 0, '1S', f)) for bl in blocks]
    mcs = {f'{x}_{N}': round(100 * sum((ok(a, N) or ok(b, N)) if x == 'any' else (ok(b, N) if x == 'B' else bad(b, N)) for a, b in mc) / len(mc), 1) for x in ('any', 'B', 'Bfail') for N in (30, 60, 90, 180)}
    n = len([c for b in bk for c in K[b]])
    out = dict(mode=mode, basket=bk, risk=f, trades=n, per_month=round(n / 60, 1), per_day=round(n / (60 * 21.74), 2), windows=full, mc=mcs, steps=log, evals=tried)
    (H / f'SEARCH2_{mode}.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if k != 'steps'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
