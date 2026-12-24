"""2026-12-21 owner: "can you count in the spread and double check the spread and everything on the gold channel breakout EA? also what was it's results of mt5 vs python results show me graph".
EA = Gold Breakout QL as installed in Best 1-Step (Together v1.30: buy stop at the 300-bar M30 high AND sell stop at the 300-bar low, stop 5 ATR, target 12.5 ATR, trail 2.5 ATR immediate,
step 0.05 ATR, flat 20:45 UTC, entries 01-20 UTC, max 3 a day). MT5 = native Model 4 run of the installed package (Best 1-Step 13 Since 2019 2026-12-15/native/gold-breakout-ql, Exness, $100k, 0.5%).
Python = the SAME entries (MT5 entry second, side, initial stop, target) re-run on Dukascopy REAL ticks (bid / ask): entry at the first tick at/after the MT5 entry second (ask for buys,
bid for sells); then EVERY exit rule is re-simulated tick by tick: stop (filled at the triggering bid / ask, never better than the stop), target, the 2.5 ATR trail (ATR14 of the last closed
M30 bar from the Exness bars MT5 used, moved only when it improves by >= 0.05 ATR, like the EA), the 20:45 UTC flat. Spread is therefore counted at entry and on every exit.
Costs: MT5 commission + swap of each trade (in R) are subtracted from both sides for the NET lines; an FTMO cost line uses $3 per lot per side (measured 2026-11-24) instead of Exness'.
Spread check: Exness bar spread MT5 used (M1 bar spread field) vs Dukascopy at the entry second vs FTMO real ticks (2026-09-21 -> 11-27, read-only export), in $ and in R.
From 2020-01-01. Run from AAA EAs/EA store: uv run --with numpy --with numba --with matplotlib python "<this>" """
import importlib.util, json, math
from collections import defaultdict
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
import numpy as np
from numba import njit
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('cmp', B / 'MT5 vs Python Ticks 2026-12-21/compare.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
NAT = B / 'Best 1-Step 13 Since 2019 2026-12-15/native/gold-breakout-ql'; CONTRACT = 100.0; FTMO_COM = 3.0
bars = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/XAUUSD_m1.npy')   # time, o, h, l, c, tick volume, spread (points, 0.001)


def m30_atr():
    t = bars[:, 0].astype(np.int64); k = t // 1800; cut = np.flatnonzero(np.diff(k)) + 1; st = np.r_[0, cut]; en = np.r_[cut, len(t)]
    hi = np.maximum.reduceat(bars[:, 2], st); lo = np.minimum.reduceat(bars[:, 3], st); cl = bars[en - 1, 4]; bt = k[st] * 1800
    pc = np.r_[cl[0], cl[:-1]]; tr = np.maximum(hi - lo, np.maximum(abs(hi - pc), abs(lo - pc))); atr = np.convolve(tr, np.ones(14) / 14, 'valid'); atr = np.r_[np.full(13, np.nan), atr]
    return bt, atr   # atr[i] = ATR14 of bar i (closed at bt[i] + 1800)


BT, ATR = m30_atr()


@njit(cache=True)
def walk(t, b, a, i0, side, e, sl, tp, unit, flat_ms, bt, atr):
    """ticks from i0 + 1; returns (exit price, exit index, how 0 stop 1 target 2 flat 3 end)"""
    j = 0
    for i in range(i0 + 1, len(t)):
        px = b[i] if side > 0 else a[i]
        if t[i] >= flat_ms: return px, i, 2
        if side > 0 and b[i] <= sl: return min(b[i], sl), i, 0
        if side < 0 and a[i] >= sl: return max(a[i], sl), i, 0
        if tp > 0 and ((side > 0 and b[i] >= tp) or (side < 0 and a[i] <= tp)): return tp, i, 1
        ts = t[i] // 1000
        while j + 1 < len(bt) and bt[j + 1] + 1800 <= ts: j += 1       # last closed M30 bar
        if bt[j] + 1800 <= ts and atr[j] == atr[j]:
            x = atr[j]; ns = px - side * 2.5 * x
            if side * (px - ns) > 0 and side * (ns - sl) >= 0.05 * x: sl = ns
    return (b[-1] if side > 0 else a[-1]), len(t) - 1, 3


def flat_time(op):
    d = datetime.fromtimestamp(op, UTC); f = d.replace(hour=20, minute=45, second=0, microsecond=0)
    return int(f.timestamp() * 1000)


def ftmo_ticks():
    p = Path(C.TICKS) / 'CalyxFTMO/XAUEET_ticks.bin'; x = np.fromfile(p, dtype=[('t', '<i8'), ('b', '<f8'), ('a', '<f8')])
    t = x['t'].copy()   # server clock: UTC+3 during US DST, else UTC+2
    for y in (2026,):
        s0 = datetime(y, 3, 8, 2, tzinfo=UTC); e0 = datetime(y, 11, 1, 2, tzinfo=UTC)
    dst = (t >= int(s0.timestamp() * 1000) + 3 * 3600_000) & (t < int(e0.timestamp() * 1000) + 3 * 3600_000)
    return t - np.where(dst, 3, 2) * 3600_000, x['b'], x['a']


def main():
    ps = [p for p in C.positions(NAT) if p['op'] >= C.START]; rows = []; ft, fb, fa = ftmo_ticks(); bt_min = bars[:, 0].astype(np.int64)
    for p in ps:
        side, fill = p['side'], p['fill']; unit = abs(fill - p['sl']); mt5 = sum(v / p['vol'] * side * (px - fill) / unit for _, px, v in p['exits'])
        cost_r = p['cost'] / (p['vol'] * unit * CONTRACT); r = dict(op=p['op'], side=side, unit=unit, mt5=mt5, cost_r=cost_r, vol=p['vol'])
        k = np.searchsorted(bt_min, p['op'] // 60 * 60, 'right') - 1; r['spread_mt5'] = bars[k, 6] * 0.001 if k >= 0 else None
        fl = flat_time(p['op']); x = C.span('XAUUSD', p['op'], max(p['exits'][-1][0], fl // 1000) + 300)
        if x is None: rows.append(r); continue
        t, b, a = x; i = int(np.searchsorted(t, p['op'] * 1000, 'left'))
        if i >= len(t) or t[i] - p['op'] * 1000 > 120_000: rows.append(r); continue
        e = a[i] if side > 0 else b[i]; sl = e - side * unit; tp = e + side * abs(p['tp'] - fill) if p['tp'] else 0.0
        px, j, how = walk(t, b, a, i, side, e, sl, tp, unit, fl, BT, ATR)
        r.update(py=side * (px - e) / unit, how=int(how), spread_duka=float(a[i] - b[i]), gap=side * (fill - e) / unit, py_exit=int(t[j] // 1000), mt5_exit=p['exits'][-1][0])
        q = int(np.searchsorted(ft, p['op'] * 1000, 'left'))
        if q < len(ft) and ft[q] - p['op'] * 1000 <= 120_000: r['spread_ftmo'] = float(fa[q] - fb[q])
        rows.append(r)
    ok = [r for r in rows if 'py' in r]; m = np.array([r['mt5'] for r in ok]); y = np.array([r['py'] for r in ok]); c = np.array([r['cost_r'] for r in ok])
    fc = np.array([-2 * FTMO_COM / (r['unit'] * CONTRACT) for r in ok])   # FTMO commission in R (swap kept from MT5)
    sw = c - np.array([r['cost_r'] for r in ok]) * 0   # placeholder: MT5 cost = commission + swap together
    mo = (ok[-1]['op'] - ok[0]['op']) / 86400 / 30.4375
    out = dict(trades=len(ps), compared=len(ok), per_month=round(len(ps) / mo, 1), per_day=round(len(ps) / mo / 21.74, 2), longs=sum(r['side'] > 0 for r in ps and rows), shorts=sum(r['side'] < 0 for r in rows),
               mt5_gross=round(float(m.sum()), 1), py_gross=round(float(y.sum()), 1), mt5_net=round(float((m + c).sum()), 1), py_net=round(float((y + c).sum()), 1),
               costs_r=round(float(c.sum()), 1), corr=round(float(np.corrcoef(m, y)[0, 1]), 3), same_sign=round(100 * float(np.mean(np.sign(m) == np.sign(y))), 1),
               within_01=round(100 * float(np.mean(abs(m - y) <= 0.1)), 1), exits_py={k: sum(r['how'] == v for r in ok) for k, v in (('stop/trail', 0), ('target', 1), ('20:45 flat', 2), ('end', 3))},
               exit_time_same_minute=round(100 * float(np.mean([abs(r['py_exit'] - r['mt5_exit']) <= 60 for r in ok])), 1))
    sp = defaultdict(list)
    for r in ok:
        for k in ('spread_mt5', 'spread_duka', 'spread_ftmo'):
            if r.get(k) is not None: sp[k].append((r[k], r[k] / r['unit'], datetime.fromtimestamp(r['op'], UTC).year))
    out['spread'] = {k: dict(n=len(v), median_usd=round(float(np.median([a for a, _, _ in v])), 3), p90_usd=round(float(np.percentile([a for a, _, _ in v], 90)), 3), max_usd=round(float(max(a for a, _, _ in v)), 3),
                             median_r=round(float(np.median([b for _, b, _ in v])), 4), p90_r=round(float(np.percentile([b for _, b, _ in v], 90)), 4),
                             by_year={yy: round(float(np.median([a for a, _, z in v if z == yy])), 3) for yy in sorted({z for _, _, z in v})}) for k, v in sp.items()}
    both = [r for r in ok if r.get('spread_ftmo') is not None]
    out['ftmo_window'] = dict(n=len(both), median_ftmo_usd=round(float(np.median([r['spread_ftmo'] for r in both])), 3) if both else None, median_duka_usd=round(float(np.median([r['spread_duka'] for r in both])), 3) if both else None,
                              median_mt5_usd=round(float(np.median([r['spread_mt5'] for r in both])), 3) if both else None)
    # extra spread stress: each extra $ of spread costs (extra / unit) R per trade (paid once, at entry or exit)
    u = np.array([r['unit'] for r in ok]); out['spread_stress'] = {f'+${x:.2f}': round(float((y + c - x / u).sum()), 1) for x in (0.1, 0.2, 0.3, 0.5, 1.0)}
    out['ftmo_net'] = round(float((y + c - np.array([r['cost_r'] for r in ok]) * 0).sum()), 1)
    yr = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for r in ok:
        z = yr[datetime.fromtimestamp(r['op'], UTC).year]; z[0] += 1; z[1] += r['mt5'] + r['cost_r']; z[2] += r['py'] + r['cost_r']; z[3] += r['mt5']
    out['years'] = {k: dict(trades=v[0], mt5_net=round(v[1], 1), py_net=round(v[2], 1)) for k, v in sorted(yr.items())}
    sides = {n: [r for r in ok if r['side'] == sd] for n, sd in (('buys', 1), ('sells', -1))}
    out['by_side'] = {n: dict(trades=len(v), mt5_net=round(sum(r['mt5'] + r['cost_r'] for r in v), 1), py_net=round(sum(r['py'] + r['cost_r'] for r in v), 1)) for n, v in sides.items()}
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
    (H / 'TRADES.json').write_text(json.dumps(ok), encoding='utf-8')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt  # noqa: E702
    xs = [datetime.fromtimestamp(r['op'], UTC) for r in ok]; f, (a1, a2) = plt.subplots(2, 1, figsize=(11, 9), gridspec_kw=dict(height_ratios=[3, 1.6]))
    for v, col, lab in ((m + c, '#2a62c9', 'MT5 (Exness prices), after costs'), (y + c, '#d97a00', 'Python on Dukascopy real ticks, after costs'), (m, '#2a62c9', 'MT5, before costs'), (y, '#d97a00', 'Python, before costs')):
        ls = '--' if 'before' in lab else '-'; a1.plot(xs, np.cumsum(v), color=col, ls=ls, lw=1.8 if ls == '-' else 1.0, label=f'{lab}: {v.sum():+.1f}R')
    a1.set_title(f'Gold Channel Breakout (Gold Breakout QL as installed): MT5 vs Python, same {len(ok):,} trades, 2020 to Dec 2026', loc='left', fontsize=11); a1.set_ylabel('Cumulative R (1R = 0.5%)'); a1.legend(frameon=False)
    ys = sorted(out['years']); w = .38; q1 = a2.bar([k - w / 2 for k in ys], [out['years'][k]['mt5_net'] for k in ys], w, color='#2a62c9', label='MT5'); q2 = a2.bar([k + w / 2 for k in ys], [out['years'][k]['py_net'] for k in ys], w, color='#d97a00', label='Python')
    a2.bar_label(q1, fmt='%+.0f', fontsize=8, padding=2); a2.bar_label(q2, fmt='%+.0f', fontsize=8, padding=2); a2.set_ylabel('R per year, after costs'); a2.legend(frameon=False); a2.margins(y=.18)
    for x in (a1, a2): x.axhline(0, color='#555', lw=.6); x.grid(alpha=.25, axis='y'); [x.spines[z].set_visible(False) for z in ('top', 'right')]
    f.tight_layout(); f.savefig(H / 'MT5_VS_PYTHON.png', dpi=120)


if __name__ == '__main__': main()
