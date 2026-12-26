"""Range Breakout gold (CRB rebuild) since 2020: stitched EET run (run.py) -> RESULTS.json, BALANCE.png. R = net / $500 (fixed risk). % return = compounding at 1% of balance (R path).
Pipeline checks from the shared Calyx Research Pipeline: three-way Monte Carlo, best-day dependence; random-entry control reused from the replication study (Exness 2019 -> 2026-11, same rules)."""
import gzip, json, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness  # noqa: E402
def us_dst(day):
    d = datetime.fromisoformat(day[:10]); y = d.year; m = datetime(y, 3, 1); s2 = m + timedelta(days=(6 - m.weekday()) % 7 + 7); n = datetime(y, 11, 1); s1 = n + timedelta(days=(6 - n.weekday()) % 7)
    return s2 <= d < s1
def ledger(k): return [dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / 500.0, side=t['side'], net=t['net_profit']) for t in json.loads(gzip.open(H / 'native' / k / 'trades.json.gz').read())]
A = sorted([r for r in ledger('CRB_UTC2') if not us_dst(r['o'])] + [r for r in ledger('CRB_UTC3') if us_dst(r['o'])], key=lambda r: r['c'])
END = '2026-12-19'
W = {'all': ('2020-01-01', END), 'dev 2020-23': ('2020-01-01', '2023-12-19'), 'val 2024': ('2023-12-19', '2024-12-19'), 'oos 2025-26': ('2024-12-19', END), 'last 12 m': ('2025-12-19', END)}
def st(a, b):
    x = [r for r in A if a <= r['o'][:10] < b]; R = [r['r'] for r in x]; w = [v for v in R if v > 0]; l = [v for v in R if v < 0]; eq = pk = dd = 0.0; bal = pb = 1.0; ddp = 0.0
    for v in R: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq); bal *= 1 + 0.01 * v; pb = max(pb, bal); ddp = max(ddp, 1 - bal / pb)
    mo = (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days / 30.4375
    return dict(trades=len(R), per_month=round(len(R) / mo, 1), per_day=round(len(R) / mo / 21.74, 2), R=round(sum(R), 1), PF=round(sum(w) / -sum(l), 2), win=round(100 * len(w) / len(R), 1),
                RR=round((sum(w) / len(w)) / (-sum(l) / len(l)), 2), return_pct=round((bal - 1) * 100, 1), dd_R=round(dd, 1), dd_pct=round(ddp * 100, 1))
out = {w: st(*v) for w, v in W.items()}
yr = defaultdict(float); mo = defaultdict(float)
for r in A: yr[r['c'][:4]] += r['r']; mo[r['c'][:7]] += r['r']
out['years'] = {y: round(v, 1) for y, v in sorted(yr.items())}
out['positive_months_pct'] = round(100 * sum(v > 0 for v in mo.values()) / len(mo), 1); out['worst_month'] = min(mo.items(), key=lambda kv: kv[1]); out['best_month'] = max(mo.items(), key=lambda kv: kv[1])
out['sides'] = {s: round(sum(r['r'] for r in A if r['side'] == s), 1) for s in ('Long', 'Short')}
t = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
out['monte_carlo'] = dict(resample_red_pct=t['resample']['red_pct'], randomize_red_pct=t['randomize']['both']['red_pct'], clumped=t['reshuffle'].get('clumped'))
dep = robustness.dependence([dict(net_profit=r['r'], close_time=r['c']) for r in A]); out['best_day_dependence'] = {k: dep.get(k) for k in ('verdict', 'without_best_day', 'without_top5_days')}
out['random_entry_control'] = dict(source='replication study ROBUST.json random_entry_EX (Exness 2019 -> 2026-11, same rules, 200 copies)', p_value=0.0398, verdict='PASS')
for k, v in out.items(): print(k, v)
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str))
fig, ax = plt.subplots(2, 1, figsize=(12, 7.5), sharex=True); d = [datetime.fromisoformat(r['c']) for r in A]; e = 0.0; b = 1.0; cr = []; cp = []
for r in A: e += r['r']; b *= 1 + 0.01 * r['r']; cr.append(e); cp.append((b - 1) * 100)
s = out['all']; ax[0].plot(d, cr, color='#c98a00', lw=1.6); ax[1].plot(d, cp, color='#2a78d6', lw=1.6)
ax[0].set_title(f"Range Breakout gold (BM rule, our rebuild), XAUUSD, native MT5, 2020-01-01 -> {END}: {s['trades']} trades, {s['R']:+.1f}R, PF {s['PF']}, win {s['win']}%, RR {s['RR']}", loc='left', fontsize=10)
ax[0].set_ylabel('Cumulative R'); ax[1].set_ylabel('% return (1% risk, compounding)')
for a in ax: a.grid(alpha=.25)
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=115)
