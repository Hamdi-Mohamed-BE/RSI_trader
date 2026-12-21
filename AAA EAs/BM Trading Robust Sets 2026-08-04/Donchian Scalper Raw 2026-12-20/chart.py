"""Balance chart + report-format metrics (Sharpe annualised daily, consistency = share of profitable months, streaks, balance / equity DD) from the native ledgers."""
import gzip, json, math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt   # noqa: E702
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text())
COL = {'MAIN': '#1f5fbf', 'NOTRAIL': '#d97a00', 'RAND1': '#9a9a9a', 'RAND2': '#5c5c5c', 'LONG': '#2e9e5b'}
out = {}; fig, ax = plt.subplots(figsize=(11, 5))
for k in COL:
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-XAUUSD-{k}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time'])
    bal = 10000.0; xs = [datetime(2019, 1, 1)]; ys = [bal]; day = defaultdict(float); mon = defaultdict(float); pk = bal; dd = 0.0; wins = []; streaks = {'w': [], 'l': []}; cur = None; n = 0
    for t in T:
        p = t['net_profit']; day[t['close_time'][:10]] += p / bal; mon[t['close_time'][:7]] += p; bal += p; pk = max(pk, bal); dd = max(dd, 1 - bal / pk)
        xs.append(datetime.fromisoformat(t['close_time'][:19])); ys.append(bal); s = 'w' if p > 0 else 'l'
        if s == cur: n += 1
        else:
            if cur: streaks[cur].append(n)
            cur, n = s, 1
    streaks[cur].append(n)
    d = list(day.values()); nd = 2010; mu = sum(d) / nd; sd = math.sqrt(sum(x * x for x in d) / nd - mu * mu)
    out[k] = dict(sharpe_annual_daily=round(mu / sd * math.sqrt(252), 2), consistency_pct=round(100 * sum(1 for v in mon.values() if v > 0) / len(mon), 1), months_traded=len(mon),
                  avg_win_streak=round(sum(streaks['w']) / len(streaks['w']), 2), avg_loss_streak=round(sum(streaks['l']) / len(streaks['l']), 2), max_loss_streak=max(streaks['l']),
                  balance_dd_pct=round(100 * dd, 2), equity_dd_pct=R['variants'][k]['equity_dd_relative_pct'], return_pct=R['variants'][k]['native_return_pct'])
    ax.plot(xs, ys, color=COL[k], lw=2 if k == 'MAIN' else 1.2, label=f"{k}  {out[k]['return_pct']:+.1f}%")
ax.axvspan(datetime(2023, 12, 19), datetime(2024, 12, 19), color='#e8e8e8', zorder=0, label='validation'); ax.axvspan(datetime(2024, 12, 19), datetime(2026, 12, 19), color='#f4f4f4', zorder=0, label='OOS')
ax.set_title('Donchian Channel Scalper, XAUUSD, native MT5 Model 4, $10k, 1% risk, 2019-01-01 to 2026-12-19'); ax.set_ylabel('Balance ($)'); ax.grid(alpha=.3); ax.legend(loc='upper left', fontsize=9)
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
(H / 'METRICS.json').write_text(json.dumps(out, indent=1)); [print(k, v) for k, v in out.items()]
