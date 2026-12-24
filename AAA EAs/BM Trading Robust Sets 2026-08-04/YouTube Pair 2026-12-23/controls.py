"""LW / LW_REV controls: 1,000 coin-flip side versions (same entry / exit minute, Dukascopy M1 bid + median spread + commission), random-entry control (200 copies, robustness),
three-way Monte Carlo, cost stress. 1R = 1% of entry price (1x notional on $10k). -> CONTROLS.json"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / 'Calyx Research Pipeline')); import robustness as RB  # noqa: E402
m = np.load(H.parent / 'Reels Batch 2026-12-23/bars/USTEC_m1.npy'); t = m[:, 0].astype(np.int64); bo = m[:, 1]; spread = m[:, 5] - m[:, 1]
bars = [(int(a), float(b), float(c), float(d), float(e)) for a, b, c, d, e in m[:, :5]]
ep = lambda s: int(datetime.fromisoformat(s.replace('.', '-', 2)).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
out = {}
for k in ('LW', 'LW_REV'):
    T = json.loads(gzip.open(H / f'native/nw-USTEC.dkm1-{k}-all/trades.json.gz').read())
    rows = []
    for x in T:
        o, c = ep(x['open_time']), ep(x['close_time']); unit = 0.01 * x['open_price'] * x['volume']; com = 0.625 * x['volume']
        rows.append(dict(open_epoch=o, close=c, side=1 if x['side'] == 'Long' else -1, stop=0.01 * x['open_price'], target=None, hold_seconds=c - o,
                         r=(x['net_profit'] - com) / unit, cost=(com + x['volume'] * 0) / unit, px=x['open_price']))
    real = np.array([r['r'] for r in rows])
    i0 = np.searchsorted(t, [r['open_epoch'] - r['open_epoch'] % 60 for r in rows]); i1 = np.searchsorted(t, [r['close'] - r['close'] % 60 for r in rows])
    move = (bo[np.minimum(i1, len(t) - 1)] - bo[np.minimum(i0, len(t) - 1)]) / (0.01 * np.array([r['px'] for r in rows]))
    sc = (spread[np.minimum(i0, len(t) - 1)] / (0.01 * np.array([r['px'] for r in rows]))) + np.array([r['cost'] for r in rows])
    rng = np.random.default_rng(20261223); flips = []
    for _ in range(1000):
        s = rng.choice([-1, 1], len(rows)); flips.append(float((s * move - sc).sum()))
    flips = np.array(flips)
    rec = RB.random_entry_control(rows, bars, copies=200, cost_r=float(np.mean(sc)))
    mc = RB.three_monte_carlo(list(real)); cs = RB.cost_stress(list(real), [float(v) for v in sc])
    out[k] = dict(real_R=round(float(real.sum()), 1), coin_flip=dict(mean=round(float(flips.mean()), 1), p95=round(float(np.percentile(flips, 95)), 1), best=round(float(flips.max()), 1),
                  p_value=round(float((flips >= real.sum()).mean()), 4)), random_entry={kk: rec[kk] for kk in rec if kk not in ('copies_r',)},
                  monte_carlo={kk: mc[kk] for kk in mc if not isinstance(mc[kk], list)}, cost_stress=cs)
    print(k, json.dumps(out[k], default=str)[:1500])
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
