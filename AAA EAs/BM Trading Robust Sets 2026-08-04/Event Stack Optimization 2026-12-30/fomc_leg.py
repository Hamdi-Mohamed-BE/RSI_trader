"""Pre-FOMC leg alone by dev / validation / OOS (+ 2017-19). -> FOMC_LEG.json, FOMC_LEG.png"""
import importlib.util, json
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('of', H / 'overfit.py'); OF = importlib.util.module_from_spec(s); s.loader.exec_module(OF); F = OF.F
D = lambda *a: int(datetime(*a, tzinfo=UTC).timestamp())
P = {'2017-19 (never searched)': (D(2017, 1, 1), D(2020, 1, 1)), 'Dev 2020-01-01 -> 2023-12-19': (D(2020, 1, 1), D(2023, 12, 19)),
     'Validation 2023-12-19 -> 2024-12-19': (D(2023, 12, 19), D(2024, 12, 19)), 'OOS 2024-12-19 -> 2026-12-19': (D(2024, 12, 19), D(2026, 12, 19)), 'All 2020-26': (D(2020, 1, 1), D(2026, 12, 19))}
VERS = {'RAW (reel reading): long t-1 15:55 -> FOMC day 13:55': ('E1 pre-FOMC', 't-1 15:55 -> t 13:55', 'LONG', 'no filter', 0.0, 0.0),
        'FIT: same + take profit +0.5%': ('E1 pre-FOMC', 't-1 15:55 -> t 13:55', 'LONG', 'no filter', 0.5, 0.0)}
worlds = [F.World('TEST 2017-19'), F.World('FIT 2020-26')]; out = {}; curves = {}
for vn, k in VERS.items():
    ops, R, Pp = [], [], []
    for w in worlds:
        o, r, p = OF.keytrades(w, OF.variants(w, OF.real_calendar(w)), k); ops += o.tolist(); R += r.tolist(); Pp += p.tolist()
    ops, R, Pp = np.array(ops), np.array(R), np.array(Pp); curves[vn] = (ops, R); out[vn] = {}
    for pn, (a, b) in P.items():
        m = (ops >= a) & (ops < b); r = R[m]; mo = (b - a) / 86400 / 30.4375; e = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)) if len(r) else 0
        gl = -r[r < 0].sum()
        out[vn][pn] = dict(trades=int(len(r)), per_month=round(len(r) / mo, 2), per_day=round(len(r) / (mo * 21), 3), R=round(float(r.sum()), 2), avg_R=round(float(r.mean()), 3) if len(r) else 0,
                          win=round(100 * float((r > 0).mean()), 1) if len(r) else 0, PF=round(float(r[r > 0].sum() / gl), 2) if gl > 0 else None, DD=round(dd, 2), pct_1pct_risk=round(float(r.sum()), 1),
                          nq_usd=round(float(Pp[m].sum()) * 20))
        print(vn[:4], pn, out[vn][pn], flush=True)
(H / 'FOMC_LEG.json').write_text(json.dumps(out, indent=1))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['text.parse_math'] = False
fig, ax = plt.subplots(figsize=(15, 6.5)); sh = [('2017-19 (never searched)', '#eeeeee'), ('Dev 2020-01-01 -> 2023-12-19', '#e8f3ec'), ('Validation 2023-12-19 -> 2024-12-19', '#f6ecd2'), ('OOS 2024-12-19 -> 2026-12-19', '#e3ecf6')]
for pn, c in sh:
    a, b = P[pn]; ax.axvspan(datetime.fromtimestamp(a, UTC), datetime.fromtimestamp(b, UTC), color=c, alpha=.8)
    ax.text(datetime.fromtimestamp((a + b) / 2, UTC), 0.97, pn.split(' ')[0], transform=ax.get_xaxis_transform(), ha='center', fontsize=9, color='#555')
for (vn, (o, r)), c in zip(curves.items(), ['#1f5fa8', '#d9822b']):
    i = np.argsort(o); al = out[vn]['All 2020-26']
    ax.step([datetime.fromtimestamp(int(t), UTC) for t in o[i]], np.cumsum(r[i]), where='post', color=c, lw=2, label=f"{vn}: 2020-26 {al['trades']} trades, {al['R']:+.1f}R, win {al['win']}%, PF {al['PF']}")
ax.legend(fontsize=9.5, frameon=False, loc='upper left', bbox_to_anchor=(0, .92)); ax.grid(alpha=.25); ax.set_ylabel('cumulative R (1R = 1% move on $100k)')
ax.set_title('Pre-FOMC leg alone, US100 (2017-19 Dukascopy; 2020-26 FTMO-level stitch), long into the Fed statement', fontsize=11.5); fig.tight_layout(); fig.savefig(H / 'FOMC_LEG.png', dpi=90)
