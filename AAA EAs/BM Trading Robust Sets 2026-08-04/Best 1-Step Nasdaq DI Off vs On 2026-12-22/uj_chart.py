"""2026-12-22 owner: USDJPY London DI ON / OFF graphs + full table. Native runs of run_uj.py (installed EA, Model 4, $100k, 0.5% of balance, 2019 -> 2026-12-14).
R = net / (0.5% x balance before the trade); from 2020-01-01 (owner rule); dev / val / OOS = the study windows (to 2023-12-15 / 2024-12-15 / 2026-12-15)."""
import gzip, json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; T0 = '2020-01-01'
V = [('uj_dion', 'DI ON + ADX20 (installed)', '#1f4e9c', 2.4), ('uj_dioff', 'DI OFF + ADX20', '#d1495b', 1.8), ('uj_nofilter', 'No filter (ADX + DI off)', '#c9a227', 1.6)]


def led(k):
    t = json.load(gzip.open(H / f'native/{k}/trades.json.gz')); bal = 100000.0; out = []
    for x in sorted(t, key=lambda x: x['close_time']):
        r = x['net_profit'] / (0.005 * bal); bal += x['net_profit']
        if x['open_time'] >= T0: out.append((x['open_time'], x['close_time'], r, x['side']))
    return out


def stats(rows):
    r = [v for _, _, v, _ in rows]; w = sum(v for v in r if v > 0); l = -sum(v for v in r if v < 0); eq = pk = dd = 0; day = defaultdict(float); yr = defaultdict(lambda: [0, 0.0]); ls = run = 0
    for o, c, v, _ in rows:
        eq += v; pk = max(pk, eq); dd = max(dd, pk - eq); day[c[:10]] += v; yr[o[:4]][0] += 1; yr[o[:4]][1] += v; run = run + 1 if v < 0 else 0; ls = max(ls, run)
    y0, y1 = datetime.fromisoformat(rows[0][0]), datetime.fromisoformat(rows[-1][0]); n = len(r)
    seg = lambda a, b: round(sum(v for o, _, v, _ in rows if a <= o < b), 1)
    return dict(trades=n, per_month=round(n / ((y1 - y0).days / 30.4375), 1), per_day=round(n / ((y1 - y0).days * 252 / 365.25), 2), win=round(100 * sum(v > 0 for v in r) / n, 1),
                r=round(sum(r), 1), pct=round(sum(r) * 0.5, 1), pf=round(w / l, 2), avg_r=round(sum(r) / n, 3), dd=round(dd, 1), worst_day=round(min(day.values()), 2),
                losing_run=ls, longs=sum(s == 'Long' for *_, s in rows), dev=seg('2020', '2023-12-15'), val=seg('2023-12-15', '2024-12-15'), oos=seg('2024-12-15', '2027'),
                last12=seg('2025-12-15', '2027'), years={y: [a, round(b, 1)] for y, (a, b) in sorted(yr.items())})


L = {k: led(k) for k, *_ in V}; S = {k: stats(v) for k, v in L.items()}
fig, ax = plt.subplots(figsize=(13, 6.5))
for k, lab, col, lw in V:
    c = 0; xs = []; ys = []
    for o, cl, v, _ in L[k]: c += v; xs.append(datetime.fromisoformat(cl)); ys.append(c)
    s = S[k]; ax.plot(xs, ys, color=col, lw=lw, label=f"{lab}: {s['r']:+.0f}R, PF {s['pf']}, DD {s['dd']}R, {s['trades']} trades, win {s['win']}%")
ax.axhline(0, color='#999', lw=0.8); ax.grid(alpha=0.25); ax.legend(fontsize=9, loc='upper left'); ax.set_ylabel('cumulative R')
ax.set_title('USDJPY London Open Momentum: DI ON vs OFF (installed EA, native Model 4, Jan 2020 - 14 Dec 2026)', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'UJ_DI.png', dpi=110); plt.close(fig)
(H / 'UJ_DI.json').write_text(json.dumps(S, indent=1), encoding='utf-8')
for k, lab, *_ in V: print(lab, json.dumps(S[k]))
