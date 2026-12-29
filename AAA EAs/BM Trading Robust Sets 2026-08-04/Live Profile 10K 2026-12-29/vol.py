"""Owner 2026-12-29: "volatility based risk management, base risk 1% with up to 3%, instead of" the drawdown ladder. 13-EA Live profile, same engine / rules / MC seeds as study2.py.
Per trade: d = |entry - initial stop| / entry; m = median d of the SAME EA's previous 60 trades (expanding before 60; first trade f = 1); no look-ahead.
  VOLH: risk = 1% x clip(d / m, 1, 3)   (wider stop than usual = more volatile = more risk)
  VOLL: risk = 1% x clip(m / d, 1, 3)   (tighter stop than usual = calmer = more risk; classic volatility targeting)
Compared with FIX1 and DDL. History from 2020 / 2024 / 2026, MC 156 weeks BASE + STRESS. -> VOL.json"""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sim, study as S, study2 as S2  # noqa: E402
T26 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
L = json.loads(gzip.open(H / 'lanes.json.gz', 'rt', encoding='utf-8').read()); SEL = json.loads((H / 'SELECTION.json').read_text())
roster = SEL['chosen'] + ['nasdaq-5m-candle-momentum']
cands = sorted([c for k in roster for c in L[k] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op'])
hist = defaultdict(list); fh = []; fl = []
for c in cands:
    d = abs(c['open_price'] - c['sl']) / c['open_price']; h = hist[c['ea']][-60:]
    m = float(np.median(h)) if h else d; fh.append(min(max(d / m, 1.0), 3.0)); fl.append(min(max(m / d, 1.0), 3.0)); hist[c['ea']].append(d)
for c, a, b in zip(cands, fh, fl): c['_volh'] = 0.01 * a; c['_voll'] = 0.01 * b
print('VOLH mean risk %.2f%%, share at 1%% %.0f%%, at 3%% %.0f%%' % (np.mean(fh), 100 * np.mean(np.array(fh) == 1), 100 * np.mean(np.array(fh) == 3)))
print('VOLL mean risk %.2f%%, share at 1%% %.0f%%, at 3%% %.0f%%' % (np.mean(fl), 100 * np.mean(np.array(fl) == 1), 100 * np.mean(np.array(fl) == 3)))
SYM = S2.SYMS


def arrays(cs, mode):
    ur = np.array([c['unit_risk'] for c in cs]); net = np.array([c['unit_gross'] + c['unit_commission'] + c['unit_swap'] for c in cs])
    tr = np.array([c['_volh'] if mode == 'VOLH' else c['_voll'] if mode == 'VOLL' else 0.01 for c in cs]); return ur, net, tr


SC = {'FIX1': 0, 'DDL': 3, 'VOLH': 4, 'VOLL': 4}   # VOL* use the TIER slot = per-trade risk array


def hist_run(t0, mode, record=False):
    cs = [c for c in cands if c['op'] >= t0]; ur, net, tr = arrays(cs, mode); ev = sim.sort_events(*sim.base_events(cs)[:4])
    return cs, sim.run(*ev, ur, net, tr, np.zeros(len(cs)), np.zeros(len(cs), np.bool_), SC[mode], 10000.0, S.CAP, S.DAYSTOP, record, S.MAXRISK)


out = dict(history={}, mc={}); modes = ['FIX1', 'DDL', 'VOLH', 'VOLL']
for t0, tag in ((S.T0, 'from_2020'), (S.T24, 'from_2024'), (T26, 'from_2026')):
    for md in modes:
        cs, o = hist_run(t0, md); w = [p for p in o[10] if p != 0]
        out['history'][f'{tag} {md}'] = dict(final=round(o[0]), max_eq_dd=round(o[1], 4), low_equity=round(o[2]), max_bal_dd=round(o[3], 4), trades=o[4],
                                              win=round(float(np.mean([p > 0 for p in w])), 3), PF=round(sum(p for p in w if p > 0) / -sum(p for p in w if p < 0), 3))
        print(tag, md, out['history'][f'{tag} {md}'], flush=True)
base = sim.base_events(cands, mark_step=3); wk = np.array([(c['op'] - S.MON0) // S.WK for c in cands]); nw = int((S.T1 - S.MON0) // S.WK); by = [np.nonzero(wk == w)[0] for w in range(nw)]
AR = {md: arrays(cands, md) for md in modes}
for stress in (False, True):
    rng = np.random.default_rng(S.SEED + 156 + stress); res = {md: [] for md in modes}
    for p in range(S.NPATH):
        src = rng.integers(0, nw, 156); idx = np.concatenate([by[w] for w in src]); sh = np.concatenate([np.full(len(by[w]), (j - w) * S.WK, np.int64) for j, w in enumerate(src)])
        ev = sim.gather(base, idx, sh); n = len(idx); drop = (rng.random(n) < 0.10) if stress else np.zeros(n, np.bool_); cost = rng.uniform(0, 0.10, n) if stress else np.zeros(n)
        for md in modes:
            ur, net, tr = AR[md]; o = sim.run(*ev, ur[idx], net[idx], tr[idx], cost, drop, SC[md], 10000.0, S.CAP, S.DAYSTOP, False, S.MAXRISK); res[md].append((o[0], o[1], o[2]))
    key = 'w156 STRESS' if stress else 'w156 BASE'; out['mc'][key] = {}
    for md, v in res.items():
        a = np.array(v); fin, dd, mn = a[:, 0], a[:, 1], a[:, 2]
        out['mc'][key][md] = dict(final_median=round(float(np.median(fin))), final_p5=round(float(np.percentile(fin, 5))), final_worst=round(float(fin.min())), p_below_start=round(float((fin < 1e4).mean()), 4),
                                  dd_median=round(float(np.median(dd)), 4), dd_p95=round(float(np.percentile(dd, 95)), 4), dd_worst=round(float(dd.max()), 4), low_equity_worst=round(float(mn.min())))
        print(key, md, out['mc'][key][md], flush=True)
(H / 'VOL.json').write_text(json.dumps(out, indent=1, default=lambda o: o.item()))
