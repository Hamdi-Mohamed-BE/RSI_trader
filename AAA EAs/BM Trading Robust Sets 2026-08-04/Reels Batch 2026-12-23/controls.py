"""Raw-gate controls for the Nasdaq box (NQBOX, NQBOX_TR): random entry (200 copies: each trade moved to a random other trading day, same NY entry minute, side,
stop distance in points, 3R target, same close time; p = share of copies with total R >= real), random sides (2 seeds: same entry minute and stop distance, coin-flip
side), three-way Monte Carlo (robustness.three_monte_carlo), 2x costs. python controls.py NQBOX NQBOX_TR"""
import json, random, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import replay as RP
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Calyx Research Pipeline')); import robustness  # noqa: E402
H = RP.H; m = RP.bars('USTEC'); t = m[:, 0]
days = []; d = datetime(2020, 1, 2).date()
while d < datetime(2026, 12, 19).date():
    if d.weekday() < 5 and d not in RP.HOL: days.append(d)
    d += timedelta(days=1)


def copy_trade(tr, day, side):
    o = datetime.fromtimestamp(tr['o'], RP.NY); i = np.searchsorted(t, RP.ny_ts(day, o.hour, o.minute))
    cl = RP.ny_ts(day, 13, 0) if RP.early_close(day) else RP.ny_ts(day, 16, 0)
    if i >= len(m) or t[i] >= cl or t[i] - RP.ny_ts(day, o.hour, o.minute) > 300: return None
    entry = m[i, 5] if side > 0 else m[i, 1]; sl = entry - side * tr['pts']; tp = entry + side * 3 * tr['pts']
    ex, tx, why = RP.manage(m, i, side, entry, sl, tp, cl); return RP.trade('USTEC', side, entry, ex, t[i], tx, tr['pts'], why)['r']


def main(name):
    T = json.load(open(H / f'trades-{name}.json')); real = sum(x['r'] for x in T)
    for x in T:   # stop distance in points = risk; recover from gross R and prices is not stored -> recompute from the bar at entry
        i = np.searchsorted(t, x['o']); x['pts'] = None
    # rebuild the box risk from the trade itself: risk = |entry - stop|; stored implicitly as gross / R ratio is lost -> re-run the rule keeping risk
    rows = rebuild(name); assert len(rows) == len(T)
    rng = random.Random(20261111); tots = []
    for c in range(200):
        tots.append(sum(v for v in (copy_trade(x, rng.choice(days), x['side']) for x in rows) if v is not None))
    sides = []
    for seed in (1, 2):
        r2 = random.Random(seed); sides.append(round(sum(v for v in (copy_trade(x, datetime.fromtimestamp(x['o'], RP.NY).date(), r2.choice((1, -1))) for x in rows) if v is not None), 1))
    R = [x['r'] for x in sorted(T, key=lambda z: z['c'])]; mc = robustness.three_monte_carlo(R)
    out = dict(real_R=round(real, 1), random_entry=dict(copies=200, mean=round(float(np.mean(tots)), 1), p95=round(float(np.percentile(tots, 95)), 1),
               p=round((1 + sum(x >= real for x in tots)) / 201, 3)), random_sides_R=sides,
               mc=dict(resample_red=mc['resample']['red_pct'], randomize_red=mc['randomize']['both']['red_pct'], reshuffle_dd_worse_than_pct=mc['reshuffle']['real_drawdown_worse_than_pct']),
               cost_2x_R=round(sum(x['gross_r'] - 2 * x['cost_r'] for x in T), 1))
    print(name, json.dumps(out), flush=True); return out


def rebuild(name):
    """same rule as replay.nqbox but keeps the stop distance (points) per trade"""
    orig = RP.trade
    def keep(sym, side, entry, ex, o, c, risk, why):
        r = orig(sym, side, entry, ex, o, c, risk, why); r['pts'] = risk; return r
    RP.trade = keep
    try: return RP.nqbox(name == 'NQBOX_TR')
    finally: RP.trade = orig


if __name__ == '__main__':
    out = json.loads((H / 'CONTROLS.json').read_text()) if (H / 'CONTROLS.json').exists() else {}
    for n in sys.argv[1:]: out[n] = main(n); (H / 'CONTROLS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
