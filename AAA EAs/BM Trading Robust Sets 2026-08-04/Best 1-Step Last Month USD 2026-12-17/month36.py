"""Month-by-month table of RESTART-W36NG-W36.json (3 years, new account after each breach). Profit = closed trades by close month (+ open positions valued at the
breach on the breach day); rewards = 90% payouts by payout month; lost = accounts breached that month. Writes MONTH36.md."""
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; d = json.loads((H / 'RESTART-W36NG-W36.json').read_text())
mk = lambda e: datetime.fromtimestamp(e, timezone.utc).strftime('%Y-%m')
T = {}
for n, accs in d.items():
    pnl = defaultdict(float); cnt = defaultdict(int); pay = defaultdict(float); lost = defaultdict(int); worst = defaultdict(float); day = defaultdict(float)
    for a in accs:
        for t in a['trades']: pnl[mk(t['cl'])] += t['net']; cnt[mk(t['cl'])] += 1; day[datetime.fromtimestamp(t['cl'], timezone.utc).date()] += t['net']
        for p in a['payouts']: pay[mk(p['epoch'])] += p['payout']
        if a['breached']: m = a['end'][:7]; lost[m] += 1; pnl[m] += a['open_at_end_value']
    for k, v in day.items(): worst[k.strftime('%Y-%m')] = min(worst[k.strftime('%Y-%m')], v)
    T[n] = (pnl, cnt, pay, lost, worst)
months = sorted(set(T['W36'][0]) | set(T['W36NG'][0]))
L = ['| Month | No guard: trades | No guard: profit | No guard: rewards | No guard: accounts lost | Guard: trades | Guard: profit | Guard: rewards | Guard: accounts lost | Guard minus no guard (rewards) |',
     '|---|---|---|---|---|---|---|---|---|---|']
f = lambda x: f'{x:+,.0f}'.replace('+-', '-') if x else '0'
tot = defaultdict(float)
for m in months:
    a, b = T['W36NG'], T['W36']
    L.append(f"| {m} | {a[1][m]} | {f(a[0][m])} | {a[2][m]:,.0f} | {a[3][m] or ''} | {b[1][m]} | {f(b[0][m])} | {b[2][m]:,.0f} | {b[3][m] or ''} | {f(b[2][m] - a[2][m])} |")
    for k, v in (('nt', a[1][m]), ('np', a[0][m]), ('nr', a[2][m]), ('nl', a[3][m]), ('gt', b[1][m]), ('gp', b[0][m]), ('gr', b[2][m]), ('gl', b[3][m])): tot[k] += v
L.append(f"| **Total** | **{tot['nt']:.0f}** | **{f(tot['np'])}** | **{tot['nr']:,.0f}** | **{tot['nl']:.0f}** | **{tot['gt']:.0f}** | **{f(tot['gp'])}** | **{tot['gr']:,.0f}** | **{tot['gl']:.0f}** | **{f(tot['gr'] - tot['nr'])}** |")
yr = ['| Year | No guard: profit | No guard: rewards | No guard: lost | Guard: profit | Guard: rewards | Guard: lost |', '|---|---|---|---|---|---|---|']
for y in ('2023', '2024', '2025', '2026'):
    g = lambda n, i: sum(v for k, v in T[n][i].items() if k.startswith(y))
    yr.append(f"| {y} | {f(g('W36NG', 0))} | {g('W36NG', 2):,.0f} | {g('W36NG', 3)} | {f(g('W36', 0))} | {g('W36', 2):,.0f} | {g('W36', 3)} |")
acc = ['| Version | # | Start | End | Why | Trades | Rewards paid |', '|---|---|---|---|---|---|---|']
for n, lab in (('W36NG', 'No guard'), ('W36', 'Guard')):
    for i, a in enumerate(d[n], 1): acc.append(f"| {lab} | {i} | {a['start']} | {a['end'][:10]} | {a['breached'] or 'still running'} | {len(a['trades'])} | {sum(p['payout'] for p in a['payouts']):,.0f} |")
txt = '\n'.join(L) + '\n\n' + '\n'.join(yr) + '\n\n' + '\n'.join(acc) + '\n'
(H / 'MONTH36.md').write_text('# Best 1-Step funded, last 3 years, month by month (new account after each breach)\n\n' + txt); print(txt)
