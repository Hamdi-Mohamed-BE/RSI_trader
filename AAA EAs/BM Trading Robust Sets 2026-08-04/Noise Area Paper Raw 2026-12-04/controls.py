"""Pipeline random-entry control (robustness.random_entry_control: 200 copies, same side / clock time / holding time on random days,
p <= 0.10) for every non-random version. The strategy has no stop, so every trade is measured in units of 50% of the entry price
(stop = 0.5 x price, never reached; no target): r = side x (exit - entry) / (0.5 x entry) - cost, i.e. 2 x the % move of the notional.
Real trades use their fill prices (spread included) and their commission + swap; copies use M5 bars built from the read-only M1 export
in `Index IBS Frequency Raw 2026-12-03/bars/` and are charged the real average commission + swap (not the spread: conservative for the copies)."""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
RUNS = {'USTEC': ('PAPER', 'DYN', 'EMA20', 'D20'), 'US500': ('PAPER', 'DYN')}
out = {}
for sym, keys in RUNS.items():
    m = np.load(H.parent / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / f'{sym}_m1.npy'); k = (m[:, 0] // 300).astype(np.int64)
    idx = np.flatnonzero(np.r_[True, k[1:] != k[:-1]]); bars = []
    for s, e in zip(idx, list(idx[1:]) + [len(m)]):
        bars.append((int(k[s] * 300), float(m[s, 1]), float(m[s:e, 2].max()), float(m[s:e, 3].min()), float(m[e - 1, 4])))
    out[f'{sym}-bars'] = f'{sym} M5 from M1 {datetime.fromtimestamp(bars[0][0], timezone.utc):%Y-%m-%d} -> {datetime.fromtimestamp(bars[-1][0], timezone.utc):%Y-%m-%d}'
    for v in keys:
        d = H / 'native' / f'nw-{sym}-{v}-all'
        if not (d / 'trades.json.gz').exists(): continue
        T = json.loads(gzip.open(d / 'trades.json.gz').read()); tr = []; costs = []
        for t in T:
            side = 1 if t['side'] == 'Long' else -1; o = t['open_price']; c = t['close_price']
            mv = side * (c - o); ppl = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 and t['volume'] > 0 else None   # $ per point per lot
            unit = (0.5 * o * t['volume'] * ppl) if ppl else None
            r = (t['net_profit'] / unit) if unit else (mv / (0.5 * o))
            tr.append(dict(open_epoch=ep(t['open_time']), side=side, stop=0.5 * o, target=None, hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=r))
            if unit: costs.append(abs(t['total_costs']) / unit)
        rc = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=float(np.mean(costs)) if costs else 0.0)
        out[f'{sym}-{v}'] = {k2: v2 for k2, v2 in rc.items() if k2 not in ('copies_totals', 'totals')}; print(sym, v, json.dumps(out[f'{sym}-{v}'])[-260:], flush=True)
(H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
