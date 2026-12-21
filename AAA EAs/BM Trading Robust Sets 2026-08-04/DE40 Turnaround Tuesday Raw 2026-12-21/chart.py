"""Balance charts in R (cumulative R, 1R = 1% of the balance at entry) + metrics (Sharpe annualised daily, consistency = share of profitable months, streaks,
closed DD in R and %, equity DD % from the MT5 report) from the native ledgers. DE40 G9."""
import gzip, json, math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt   # noqa: E702
H = Path(__file__).resolve().parent; R = json.loads((H / 'RESULTS.json').read_text())
COL = {'MAIN': '#1f5fbf', 'OTHERDAY2': '#c7c7c7', 'OTHERDAY3': '#9a9a9a', 'OTHERDAY4': '#6e6e6e', 'NOSMA': '#d98c1f'}
NAME = {'G10': 'G10 Turnaround Tuesday DE40 (Monday buy below D1 SMA40, out Tuesday 15:55 NY; $10k notional, 1R = $100)'}
out = {}; fig, ax0 = plt.subplots(1, 1, figsize=(11, 5.5)); axes = [ax0]
for ax, idea in zip(axes, ('G10',)):
    for s in COL:
        k = f'{idea}_{s}'; p = H / 'native' / f'nw-DE30-{k}-all' / 'trades.json.gz'
        if not p.exists(): continue
        T = sorted(json.loads(gzip.open(p).read()), key=lambda t: t['close_time'])
        bal = 10000.0; cum = 0.0; xs = [datetime(2019, 7, 16)]; ys = [0.0]; day = defaultdict(float); mon = defaultdict(float); pk = 0.0; dd = 0.0; bpk = bal; bdd = 0.0
        streaks = {'w': [], 'l': []}; cur = None; n = 0
        for t in T:
            r = t['net_profit'] / 100.0; bal += t['net_profit']; cum += r; day[t['close_time'][:10]] += r; mon[t['close_time'][:7]] += r
            pk = max(pk, cum); dd = max(dd, pk - cum); bpk = max(bpk, bal); bdd = max(bdd, 1 - bal / bpk)
            xs.append(datetime.fromisoformat(t['close_time'][:19])); ys.append(cum); w = 'w' if r > 0 else 'l'
            if w == cur: n += 1
            else:
                if cur: streaks[cur].append(n)
                cur, n = w, 1
        if cur: streaks[cur].append(n)
        d = list(day.values()); nd = 1925; mu = sum(d) / nd; sd = math.sqrt(max(1e-12, sum(x * x for x in d) / nd - mu * mu))
        v = R['variants'][k]
        out[k] = dict(total_r=round(cum, 1), closed_dd_r=round(dd, 1), sharpe_annual_daily=round(mu / sd * math.sqrt(252), 2),
                      consistency_pct=round(100 * sum(1 for x in mon.values() if x > 0) / max(1, len(mon)), 1), months_traded=len(mon),
                      avg_win_streak=round(sum(streaks['w']) / max(1, len(streaks['w'])), 2), avg_loss_streak=round(sum(streaks['l']) / max(1, len(streaks['l'])), 2),
                      max_loss_streak=max(streaks['l'] or [0]), balance_dd_pct=round(100 * bdd, 2), equity_dd_pct=v['equity_dd_relative_pct'], return_pct=v['native_return_pct'])
        ax.plot(xs, ys, color=COL[s], lw=2 if s == 'MAIN' else 1.2, label=f"{s}  {cum:+.1f}R  ({v['native_return_pct']:+.1f}%)")
    ax.axvspan(datetime(2023, 12, 19), datetime(2024, 12, 19), color='#e8e8e8', zorder=0, label='validation'); ax.axvspan(datetime(2024, 12, 19), datetime(2026, 12, 19), color='#f4f4f4', zorder=0, label='OOS')
    ax.axhline(0, color='#333', lw=.6); ax.set_title(NAME[idea], fontsize=10); ax.set_ylabel('Cumulative R (1R = $100)'); ax.grid(alpha=.3); ax.legend(loc='upper left', fontsize=8)
fig.suptitle('DE40 (Exness DE30) Turnaround Tuesday, native MT5 Model 4, $10k account, $10k notional, 2019-07-16 to 2026-12-19', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'BALANCE.png', dpi=130)
(H / 'METRICS.json').write_text(json.dumps(out, indent=1)); [print(k, v) for k, v in out.items()]
