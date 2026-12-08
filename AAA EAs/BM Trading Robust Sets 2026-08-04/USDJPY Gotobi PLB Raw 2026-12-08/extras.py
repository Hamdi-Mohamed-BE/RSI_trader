"""Raw-report extras (memory format): Sharpe (annualised daily, on $ P&L / balance), consistency (% profitable months), avg win / loss streak, closed
balance DD %, cost stress using the real spread (+0.4 pip per trade = 2x the median Dukascopy spread) and the 0.7 pip commission; balance chart BALANCE.png."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import study
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
KEYS = ['G_MAIN', 'G_ALLDAYS', 'P_MAIN', 'P_NOOCO', 'P_T2R', 'P_TOKYO', 'P_NARROW', 'P_NY22', 'P_RAND1', 'P_RAND2']; out = {}
fig, ax = plt.subplots(2, 1, figsize=(11, 8))
for k in KEYS:
    tr = study.trades(k); rows = study.rows_of(k); bal = 10000.0; eq = [bal]; pk = bal; dd = 0.0; day = defaultdict(float); mon = defaultdict(float)
    for t in tr:
        b0 = bal; bal += t['net_profit']; eq.append(bal); pk = max(pk, bal); dd = max(dd, (pk - bal) / pk); day[t['close_time'][:10]] += t['net_profit'] / b0; mon[t['close_time'][:7]] += t['net_profit']
    d = np.array(list(day.values())); sh = float(d.mean() / d.std(ddof=1) * np.sqrt(252) * len(d) / max(1, len(d))) if len(d) > 2 else None
    # Sharpe over all weekdays (zeros on days without trades)
    nwd = len(study.bdays(study.START, study.END)); full = np.r_[d, np.zeros(max(0, nwd - len(d)))]; sh = float(full.mean() / full.std(ddof=1) * np.sqrt(252))
    s = [1 if t['net_profit'] > 0 else -1 for t in tr]; runs = []; c = 0
    for i, v in enumerate(s):
        c = c + 1 if i and v == s[i - 1] else 1
        if i == len(s) - 1 or s[i + 1] != v: runs.append((v, c))
    stop = study.STOP_PIPS_G if k.startswith('G') else None
    extra = lambda pip: sum(pip / (stop or max(1.0, abs(r['pips']))) for r in rows)  # noqa: E731  R per trade = pip / stop pips (PLB: |exit pips| proxy for SL exits)
    plb_stop = None
    if not stop:
        sl = [abs(r['pips']) for r in rows if r['exit'].startswith('sl')]; plb_stop = float(np.median(sl)); extra = lambda pip: len(rows) * pip / plb_stop  # noqa: E731
    R = sum(r['r'] for r in rows)
    out[k] = dict(trades=len(tr), sharpe_daily_ann=round(sh, 2), consistency_pct=round(100 * sum(v > 0 for v in mon.values()) / len(mon), 1),
                  avg_win_streak=round(np.mean([n for v, n in runs if v > 0]), 2), avg_loss_streak=round(np.mean([n for v, n in runs if v < 0]), 2),
                  max_loss_streak=max(n for v, n in runs if v < 0), closed_balance_dd_pct=round(100 * dd, 2), total_r=round(R, 1),
                  r_after_commission_0p7=round(R - extra(0.7), 1), r_after_2x_spread=round(R - extra(0.4), 1), r_after_both=round(R - extra(1.1), 1),
                  median_stop_pips=stop or round(plb_stop, 1))
    if k in ('G_MAIN', 'G_ALLDAYS', 'P_MAIN', 'P_NY22', 'P_RAND1'):
        x = [np.datetime64(tr[0]['open_time'][:10])] + [np.datetime64(t['close_time'][:10]) for t in tr]
        ax[0 if k.startswith('G') else 1].plot(x, eq, lw=1.2, label=k)
    print(k, out[k])
for a, t in zip(ax, ('Gotobi fix short, 0.5% risk', 'PLB overnight range breakout, 1% risk')):
    a.set_title(f'USDJPY Dukascopy real ticks, native MT5 Model 4: {t}'); a.legend(); a.grid(alpha=.3); a.set_ylabel('Balance $ (start $10,000)')
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=110); (H / 'EXTRAS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
