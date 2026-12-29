"""Owner 2026-12-27: Steady 12 vs Current 12 over the years, FTMO prices only (NAT_FT_* streams, 2022-01-03 -> 2026-12-15), cumulative R by trade close, + yearly table.
-> graphs/PROFILES_FTMO.png, PROFILES_FTMO.json"""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
H = Path(__file__).resolve().parent; OUT = {}
fig, ax = plt.subplots(figsize=(13, 6.5), dpi=130)
for k, name, col in (('NAT_FT_STD', 'Steady 12', '#2a6fdb'), ('NAT_FT_CUR', 'Current 12', '#e07b12')):
    C = json.loads((H / f'INPUTS-{k}.json').read_text())['candidates']
    rows = sorted(((c['cl'] or c['op']), (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']) for c in C)
    x, y, s, pk, dd = [], [], 0.0, 0.0, 0.0; yr = defaultdict(lambda: [0, 0.0, 0, 0.0, 0.0]); mon = defaultdict(float)
    for t, r in rows:
        s += r; pk = max(pk, s); dd = max(dd, pk - s); d = datetime.fromtimestamp(t, timezone.utc); x.append(d); y.append(s)
        a = yr[d.year]; a[0] += 1; a[1] += r; a[2] += r > 0; a[3] += max(r, 0); a[4] += -min(r, 0); mon[(d.year, d.month)] += r
    months = len(mon) or 1
    OUT[name] = dict(trades=len(rows), R=round(s, 1), closed_dd_R=round(dd, 1), trades_per_month=round(len(rows) / 59.4, 1), positive_months_pct=round(100 * sum(v > 0 for v in mon.values()) / months, 1),
                     years={y_: dict(trades=a[0], R=round(a[1], 1), win_pct=round(100 * a[2] / a[0], 1), PF=round(a[3] / a[4], 2)) for y_, a in sorted(yr.items())})
    ax.plot(x, y, color=col, lw=2, label=f"{name}: {s:+.0f}R, PF {sum(max(r,0) for _,r in rows)/-sum(min(r,0) for _,r in rows):.2f}, max DD {dd:.0f}R, {len(rows)} trades")
    ax.annotate(f'{name} {s:+.0f}R', (x[-1], y[-1]), xytext=(6, 9 if name == 'Steady 12' else -9), textcoords='offset points', color=col, fontsize=10, va='center', fontweight='bold')
for yv in range(2023, 2027): ax.axvline(datetime(yv, 1, 1, tzinfo=timezone.utc), color='#bbb', lw=0.8, ls=':')
for i, yv in enumerate(range(2022, 2027)):
    s_ = OUT['Steady 12']['years'].get(yv, {}).get('R'); c_ = OUT['Current 12']['years'].get(yv, {}).get('R')
    ax.text(datetime(yv, 7, 1, tzinfo=timezone.utc), 0.97, f'{yv}\nSteady {s_:+.0f}R\nCurrent {c_:+.0f}R', transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=8.5, color='#333')
ax.set_title('Steady 12 vs Current 12 on FTMO prices, 2022 - Dec 2026 (each trade 1R = 0.5% risk, no guard, weekend flat)', fontsize=11)
ax.set_ylabel('Cumulative R'); ax.grid(alpha=0.25); ax.legend(loc='lower right', fontsize=9, frameon=False); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
ax.set_ylim(top=ax.get_ylim()[1] * 1.15); fig.tight_layout(); fig.savefig(H / 'graphs' / 'PROFILES_FTMO.png')
(H / 'PROFILES_FTMO.json').write_text(json.dumps(OUT, indent=1)); print(json.dumps(OUT, indent=1))
