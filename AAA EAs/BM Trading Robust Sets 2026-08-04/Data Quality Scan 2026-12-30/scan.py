"""Owner 2026-12-30: "redo the same data fix on all EAs ... live, current, steady and best 16". Every M1 bar series the native runs of those profiles used:
spread per month (price units) + flags, and price cross-checks FTMO vs Exness vs Dukascopy (same UTC minute). -> SCAN.json"""
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; C = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files'
D60 = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]; D44 = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('s', '<i4')]
T0, T1 = datetime(2020, 1, 1, tzinfo=UTC).timestamp(), datetime(2026, 12, 20, tzinfo=UTC).timestamp()
def b60(f): a = np.fromfile(C / f, dtype=D60); return a['t'], a['o'], a['h'], a['l'], a['c'], a['s'].astype(float)
def b44(f): a = np.fromfile(C / f, dtype=D44); return a['t'], a['o'], a['h'], a['l'], a['c'], a['s'].astype(float)
def npy(f, col=6):
    a = np.load(f); return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, col]
SERIES = {   # name: (loader, point, used by)
    'FTMO US100.h20 (stitch: Dukascopy to 2021-09-20, FTMO after)': (lambda: b60('CalyxOOS/US100_hyb2020_m1.bin'), 0.01, 'FTMO runs of the US100 EAs (Steady / Best 1-Step optimisation, Event Stack)'),
    'FTMO US100.ftm2 (FTMO export)': (lambda: b60('CalyxFTMO2/US100_m1.bin'), 0.01, 'FTMO vs Exness per-EA runs (US100 EAs from 2021-02) + FTMO profile sims (from 2022)'),
    'FTMO XAUUSD.ftm2': (lambda: b60('CalyxFTMO2/XAUUSD_m1.bin'), 0.001, 'FTMO gold runs (2021-01-04..10-01 replaced by Dukascopy XAUUSD.d21 in the optimisations)'),
    'Dukascopy XAUUSD.d21 (2021 patch)': (lambda: b60('CalyxOOS/XAUUSD_duka2021_m1.bin'), 0.001, 'gold 2021 patch'),
    'FTMO USDJPY.ftm2': (lambda: b60('CalyxFTMO2/USDJPY_m1.bin'), 0.001, 'FTMO USDJPY runs'),
    'FTMO USDJPY.ftm5 (spread repaired)': (lambda: b60('CalyxFTMO2/USDJPY_m1.spfix.bin'), 0.001, 'repaired 2026-12-30'),
    'FTMO BTCUSD.ftm2': (lambda: b60('CalyxFTMO2/BTCUSD_m1.bin'), 0.01, 'Steady 12 BTC Gold Breakout (FTMO runs)'),
    'Exness USTEC.exm1': (lambda: b44('CalyxDuka/USTEC.exm1_ohlc.bin'), 0.01, 'Exness runs of the US100 EAs (Live Profile, Exness sims)'),
    'Exness XAUUSD.exm1': (lambda: b44('CalyxDuka/XAUUSD.exm1_ohlc.bin'), 0.001, 'Exness gold runs'),
    'Exness USDJPY.exm1': (lambda: npy(B / 'Best 1-Step Since 2019 2026-12-15/bars/USDJPY_m1.npy'), 0.001, 'Exness USDJPY runs'),
    'Exness DE30.exm1': (lambda: b44('CalyxDuka/DE30_M1.bin'), 0.01, 'Live Profile DAX box'),
}
def month(t): return datetime.fromtimestamp(int(t), UTC).strftime('%Y-%m')
out = {'spread': {}, 'flags': {}}; loaded = {}
for nm, (ld, pt, used) in SERIES.items():
    try: t, o, h, l, c, s = ld()
    except Exception as e: out['spread'][nm] = dict(error=str(e)); continue
    k = (t >= T0) & (t < T1); t, o, h, l, c, s = t[k], o[k], h[k], l[k], c[k], s[k] * pt; loaded[nm] = (t, o, h, l, c, s)
    ms = np.array([month(x) for x in t]); rows = {}
    for m in sorted(set(ms.tolist())):
        v = s[ms == m]; vals, cnt = np.unique(v, return_counts=True)
        rows[m] = dict(bars=int(len(v)), median=round(float(np.median(v)), 4), p90=round(float(np.percentile(v, 90)), 4), zero_pct=round(100 * float((v == 0).mean()), 1),
                       modal_pct=round(100 * float(cnt.max() / len(v)), 1), price=round(float(np.median(c[ms == m])), 2))
    med = np.median([r['median'] for r in rows.values()]); fl = {}
    for m, r in rows.items():
        why = []
        if r['zero_pct'] > 50: why.append(f"spread 0 on {r['zero_pct']}% of bars")
        if r['modal_pct'] > 95 and r['median'] > 0: why.append(f"same spread on {r['modal_pct']}% of bars (flat)")
        rel = r['median'] / max(med, 1e-12)
        if r['median'] > 0 and (rel > 3 or rel < 1 / 3): why.append(f"median {r['median']} = {rel:.1f}x the series median {med:.4f}")
        if why: fl[m] = why
    out['spread'][nm] = dict(used_by=used, series_median=round(float(med), 4), months=rows); out['flags'][nm] = fl
    print(nm, '| median', round(float(med), 4), '| flagged months', len(fl), list(fl)[:24], flush=True)
# price cross-checks (same UTC minute close)
def cross(a, b, tag, tol):
    ta, *_, ca, _ = loaded[a]; tb, *_, cb, _ = loaded[b]; _, i, j = np.intersect1d(ta, tb, return_indices=True)
    d = np.abs(ca[i] - cb[j]); ms = np.array([month(x) for x in ta[i]]); res = {}
    hia, loa = loaded[a][2][i], loaded[a][3][i]; hib, lob = loaded[b][2][j], loaded[b][3][j]
    for m in sorted(set(ms.tolist())):
        k = ms == m; res[m] = dict(bars=int(k.sum()), median_close_gap=round(float(np.median(d[k])), 4), p99=round(float(np.percentile(d[k], 99)), 4),
                                    outside=int(((hia[k] > hib[k] + tol) | (loa[k] < lob[k] - tol)).sum()))
    return res
PAIRS = [('FTMO US100.ftm2 (FTMO export)', 'Exness USTEC.exm1', 2.0), ('FTMO US100.h20 (stitch: Dukascopy to 2021-09-20, FTMO after)', 'Exness USTEC.exm1', 2.0),
         ('FTMO XAUUSD.ftm2', 'Exness XAUUSD.exm1', 1.0), ('Dukascopy XAUUSD.d21 (2021 patch)', 'Exness XAUUSD.exm1', 1.0), ('FTMO USDJPY.ftm2', 'Exness USDJPY.exm1', 0.03)]
out['cross'] = {}
for a, b, tol in PAIRS:
    if a in loaded and b in loaded:
        r = cross(a, b, a + ' vs ' + b, tol); out['cross'][f'{a} vs {b}'] = r
        print('CROSS', a, 'vs', b, {m: (v['median_close_gap'], v['outside']) for m, v in r.items() if v['outside'] > 200 or v['median_close_gap'] > {2.0: 3, 1.0: 1, 0.03: 0.02}[tol]}, flush=True)
(H / 'SCAN.json').write_text(json.dumps(out, indent=1))
