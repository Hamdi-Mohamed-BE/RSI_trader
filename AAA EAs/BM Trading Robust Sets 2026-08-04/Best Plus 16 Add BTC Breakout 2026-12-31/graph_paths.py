"""Owner 2026-12-31: "show me full run since 2022 in graphs with this profile on 2 step and 1 step". From PATHS.json (fixed stream): one account path from 2022-01-03, $25k and $100k.
Top: cumulative money after fees (payouts minus challenge fees), 2-Step vs 1-Step, $25k. Middle: same at $100k. Bottom: 1-Step funded account balance per day ($25k; 2-Step engine has no daily balance).
Markers: pass (green ^), challenge lost (red x), funded lost (red v). -> PATHS_2022.png"""
import json, sys
from datetime import date, datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); UTC = timezone.utc
import trace1, paths as P   # noqa: E401
D = json.loads((H / 'PATHS.json').read_text()); FEES = {('2-Step', 25): 290, ('2-Step', 100): 626, ('1-Step', 25): 232, ('1-Step', 100): 463}
CP = P.CP; CP.init(P.NAME, 'IN'); FP = CP.F.FP; FP.TRACE = []; P.path1(date(2022, 1, 3), 25000, 232); TR = [r for r in FP.TRACE if r[4]]
import matplotlib; matplotlib.use('Agg'); matplotlib.rcParams['text.parse_math'] = False; import matplotlib.pyplot as plt, matplotlib.dates as md
dt = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC)  # noqa: E731
fig, axs = plt.subplots(3, 1, figsize=(14, 12), dpi=130, gridspec_kw=dict(height_ratios=[2, 2, 1.6])); col = {'2-Step': '#2a6fdb', '1-Step': '#d9822b'}
for ax, sz in zip(axs[:2], (25, 100)):
    for firm, key in (('2-Step', f'2-Step 0.25% | ${sz}k | from 2022-01-03'), ('1-Step', f'1-Step one-click | ${sz}k | from 2022-01-03')):
        r = D[key]; fee = FEES[(firm, sz)]; ev = []
        for e in r['events']:
            if e[0] in ('challenge passed', 'CHALLENGE LOST'): ev.append((dt(e[1]), -fee))
        pts = sorted(ev + [(dt(d_), v) for d_, v in r['pay_list']]); xs = [datetime(2022, 1, 3, tzinfo=UTC)]; ys = [0.0]
        for t, v in pts: xs += [t, t]; ys += [ys[-1], ys[-1] + v]
        xs.append(datetime(2026, 12, 15, tzinfo=UTC)); ys.append(ys[-1])
        ax.plot(xs, ys, color=col[firm], lw=1.8, label=f"FTMO {firm}: net ${r['net']:,}, {r['payouts']} payouts, {r['challenges']} challenge(s) bought")
        for e in r['events']:
            y = max([yy for xx, yy in zip(xs, ys) if xx <= dt(e[2] or e[1])] or [0])
            if e[0] == 'challenge passed': ax.scatter(dt(e[2]), y, marker='^', s=70, color='#1f9e6e', zorder=5)
            if e[0] == 'CHALLENGE LOST': ax.scatter(dt(e[2]), y, marker='x', s=70, color='#c0392b', zorder=5)
            if e[0] == 'FUNDED LOST': ax.scatter(dt(e[2]), y, marker='v', s=80, color='#c0392b', zorder=5)
    ax.set_title(f'${sz}k account from 2022-01-03: money paid out minus challenge fees (green ^ = passed, red x = challenge lost, red v = funded account lost)', fontsize=10)
    ax.set_ylabel('USD'); ax.legend(loc='upper left', frameon=False, fontsize=9); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'${v:,.0f}'))
bx = axs[2]; x = [datetime.fromtimestamp(r[0], UTC) for r in TR]; y = [r[1] for r in TR]
bx.plot(x, y, color='#d9822b', lw=0.9); bx.axhline(25000, color='#888', lw=0.6, ls='--')
bx.set_title('FTMO 1-Step $25k funded account balance per day (drops back to $25,000 at each payout; gaps = not funded)', fontsize=10); bx.set_ylabel('Balance USD')
bx.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'${v:,.0f}'))
for a in axs:
    a.xaxis.set_major_locator(md.YearLocator()); a.xaxis.set_major_formatter(md.DateFormatter('%Y')); a.set_xlim(datetime(2022, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))
    for s_ in ('top', 'right'): a.spines[s_].set_visible(False)
fig.suptitle('Best Plus 16 as built 2026-12-31 (BTC = long-only prior-day breakout), FTMO prices; 2-Step 0.25% both phases, 1-Step one-click 0.25% / 0.20%', fontsize=11)
fig.tight_layout(); fig.savefig(H / 'PATHS_2022.png'); print('saved')
