"""Level ranking of the short as a FILTER on our 3 DMC EAs (native runs in native-dmc/, run_dmc.py). Same level definitions as RULES.md (daily body pivots, 2 each side, last 250
completed UTC days; untested = never reached by a later day or today's range so far; trend = last completed close vs D1 EMA50; ATR = SMA14 of the daily true range).
Variants, fixed before looking at filtered results: ALL (unfiltered) | TREND (trade side = trend) | DEST (an untested daily level lies ahead of the entry in the trade direction,
0.5-3 x ATR away = a 'destination') | BOTH (TREND and DEST). Post-filter of the EA's own trades (a skipped trade cannot free the EA for another entry: approximation).
R = (gross + commission + swap - Exness commission per lot) / initial stop risk. -> FILTER.json"""
import importlib.util, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
CF = Path.home() / 'AppData/Roaming/MetaQuotes/Terminal/Common/Files/CalyxDuka'; DT = np.dtype([('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8')])
COM = {'XAUUSD.exm1': 5.5, 'USTEC.exm1': 0.625}
W = dict(all=('2020-01-01', '2026-12-19'), dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', '2026-12-19'), last12m=('2025-12-19', '2026-12-19'))
ep = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()  # noqa: E731


def daily(sym):
    a = np.fromfile(CF / f'{sym}_ohlc.bin', dtype=DT); day = a['t'] // 86400; u, i0 = np.unique(day, return_index=True); i1 = np.r_[i0[1:], len(a)]
    D = dict(day=u, o=a['o'][i0], h=np.maximum.reduceat(a['h'], i0), l=np.minimum.reduceat(a['l'], i0), c=a['c'][i1 - 1])
    tr = np.maximum(D['h'] - D['l'], np.maximum(abs(D['h'] - np.r_[D['c'][0], D['c'][:-1]]), abs(D['l'] - np.r_[D['c'][0], D['c'][:-1]])))
    D['atr'] = np.convolve(tr, np.ones(14) / 14, 'full')[:len(tr)]; ema = np.zeros(len(tr)); k = 2 / 51; ema[0] = D['c'][0]
    for j in range(1, len(tr)): ema[j] = D['c'][j] * k + ema[j - 1] * (1 - k)
    D['ema'] = ema; return a, D


def flags(a, D, op, side, px):
    di = int(op // 86400); j = int(np.searchsorted(D['day'], di)) - 1          # last completed day index
    if j < 260: return None
    lo_t = np.searchsorted(a['t'], di * 86400); hi_t = np.searchsorted(a['t'], op)   # today's bars before entry
    th = float(a['h'][lo_t:hi_t].max()) if hi_t > lo_t else -np.inf; tl = float(a['l'][lo_t:hi_t].min()) if hi_t > lo_t else np.inf
    trend = 1 if D['c'][j] > D['ema'][j] else -1; atr = float(D['atr'][j]); s0 = j - 249
    o, c, h, l = D['o'][s0:j + 1], D['c'][s0:j + 1], D['h'][s0:j + 1], D['l'][s0:j + 1]; bh, bl = np.maximum(o, c), np.minimum(o, c); n = len(o)
    sufH = np.r_[np.maximum.accumulate(h[::-1])[::-1], -np.inf]; sufL = np.r_[np.minimum.accumulate(l[::-1])[::-1], np.inf]
    best = None
    for i in range(2, n - 2):
        if side > 0 and bh[i] > max(bh[i - 2], bh[i - 1], bh[i + 1], bh[i + 2]):
            L = bh[i]
            if L > px and sufH[i + 1] < L and th < L: d = L - px; best = d if best is None or d < best else best
        if side < 0 and bl[i] < min(bl[i - 2], bl[i - 1], bl[i + 1], bl[i + 2]):
            L = bl[i]
            if L < px and sufL[i + 1] > L and tl > L: d = px - L; best = d if best is None or d < best else best
    dest = best is not None and 0.5 * atr <= best <= 3 * atr
    return dict(trend=trend == side, dest=bool(dest))


def stats(rows, a, b):
    x = [r for r in rows if ep(a) <= r[0] < ep(b)]
    if not x: return dict(trades=0)
    v = np.array([r[1] for r in x]); eq = np.cumsum(v); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (ep(b) - ep(a)) / 86400 / 30.4375
    return dict(trades=len(v), per_month=round(len(v) / mo, 2), per_day=round(len(v) / mo / 21.74, 3), total_r=round(float(v.sum()), 1), pf=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2) if (v < 0).any() else None,
                win=round(100 * float((v > 0).mean()), 1), closed_dd_r=round(dd, 1))


out = {}
bars = {}
for p in json.loads((H / 'DMC_PLAN.json').read_text(encoding='utf-8')):
    sym = p['symbol']
    if sym not in bars: bars[sym] = daily(sym)
    a, D = bars[sym]; P = BD.positions(f"../native-dmc/nw-{sym}-{p['slug']}-all"); v0 = [BD.ppl(q) for q in P]; med = float(np.median([x for x in v0 if x and x > 0])); rows = defaultdict(list)
    for q, v in zip(P, v0):
        if q['sl'] <= 0: continue
        v = v if v and v > 0 and abs(v / med - 1) < 0.5 else med; r = (q['gross'] + q['com'] + q['swap'] - COM[sym] * q['vol']) / (abs(q['fill'] - q['sl']) * v * q['vol'])
        f = flags(a, D, q['op'], q['side'], q['fill'])
        if f is None: continue
        rows['ALL'].append((q['op'], r))
        if f['trend']: rows['TREND'].append((q['op'], r))
        if f['dest']: rows['DEST'].append((q['op'], r))
        if f['trend'] and f['dest']: rows['BOTH'].append((q['op'], r))
    out[p['label']] = {k: dict(windows={w: stats(rows[k], *x) for w, x in W.items()}, years={str(y): stats(rows[k], f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else '2026-12-19').get('total_r') for y in range(2020, 2027)}) for k in ('ALL', 'TREND', 'DEST', 'BOTH')}
    for k, x in out[p['label']].items():
        w = x['windows']; print(f"{p['label']:26s} {k:5s}", {z: (w[z].get('trades'), w[z].get('total_r'), w[z].get('pf')) for z in ('all', 'dev', 'val', 'oos', 'last12m')}, 'DD', w['all'].get('closed_dd_r'), 'win', w['all'].get('win'))
(H / 'FILTER.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
