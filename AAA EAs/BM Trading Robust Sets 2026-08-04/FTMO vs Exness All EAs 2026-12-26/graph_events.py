"""Owner 2026-12-27: PROFILES_FTMO graph + every FTMO 1-Step event marked (challenge passed / challenge failed / funded account lost).
Path rules = ea2026.py path (FTMO 1-Step $100k, fee $463, payout every 30 d, new challenge the day after any loss), from 2022-01-03 to 2026-12-15,
NAT_FS_* streams (FTMO prices + FTMO real swaps, weekend flat). Top = guard ON, bottom = guard OFF. Curve = raw stream cumulative R (1R = 0.5%).
-> graphs/PROFILES_FTMO_EVENTS.png, PROFILES_FTMO_EVENTS.json"""
import importlib.util, json, sys
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
H = Path(__file__).resolve().parent; BPS = H.parent / 'Best Profile Search 2026-12-25'
s = importlib.util.spec_from_file_location('simv', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM); SIM.S = H
SIZE, FEE = 100000, 463
PROF = (('Steady 12', 'NAT_FS_STD', '#2a6fdb'), ('Current 12', 'NAT_FS_CUR', '#e07b12'))
OUT = {}


def path(stream, g):
    F = SIM.setup(stream, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    END = FP.pts(date(2026, 12, 15)); t = FP.pts(date(2022, 1, 3)); n = 0; ev = []; paid = 0.0; npay = 0
    while t < END:
        n += 1; ch = FP.phase(SIZE, g, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': ev.append(dict(date=str(FP.pday(t)), kind='running', n=n)); break
            d = FP.pday(ch['t']); ev.append(dict(date=str(d), kind='challenge failed', n=n, why=ch.get('kind'))); t = FP.pts(d + timedelta(days=1)); continue
        pd_ = FP.pday(ch['t']); ev.append(dict(date=str(pd_), kind='challenge passed', n=n, days=(pd_ - FP.pday(t)).days + 1))
        tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(SIZE, g, tf, True, END)
        pays = [p for _, p in FP.PAYS]; paid += sum(pays); npay += len(pays)
        if fu['status'] != 'breach': ev.append(dict(date='2026-12-15', kind='funded alive', n=n, payouts=len(pays), paid=round(sum(pays)))); break
        d = FP.pday(fu['t']); ev.append(dict(date=str(d), kind='funded lost', n=n, payouts=len(pays), paid=round(sum(pays)), why=fu.get('kind'))); t = FP.pts(d + timedelta(days=1))
    return dict(challenges=n, fees=n * FEE, payouts=npay, paid=round(paid), net=round(paid - n * FEE), events=ev)


curves = {}
for name, stream, _ in PROF:
    C = json.loads((H / f'INPUTS-{stream}.json').read_text())['candidates']
    rows = sorted(((c['cl'] or c['op']), (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']) for c in C)
    x, y, acc = [], [], 0.0
    for t, r in rows: acc += r; x.append(datetime.fromtimestamp(t, timezone.utc)); y.append(acc)
    curves[name] = (x, y, len(rows))
    for g in (True, False): OUT[f"{name} | guard {'ON' if g else 'OFF'}"] = p = path(stream, g); print(name, g, {k: p[k] for k in ('challenges', 'payouts', 'net')}, flush=True)

fig, axes = plt.subplots(2, 2, figsize=(16, 10), dpi=130, sharex=True, sharey=True)
for r, g in enumerate(('ON', 'OFF')):
    for c, (name, _, col) in enumerate(PROF):
        ax = axes[r][c]; x, y, nt = curves[name]; p = OUT[f'{name} | guard {g}']
        fails = sum(e['kind'] == 'challenge failed' for e in p['events']); lost = sum(e['kind'] == 'funded lost' for e in p['events'])
        ax.plot(x, y, color=col, lw=1.8)
        k = 0
        for e in p['events']:
            d = datetime.fromisoformat(e['date']).replace(tzinfo=timezone.utc); i = max(bisect_right(x, d) - 1, 0); yy = y[i]
            if e['kind'] == 'challenge passed':
                k += 1; ax.plot(d, yy, marker='$\\checkmark$', ms=12, color='#18a14a', zorder=5)
                ax.annotate(f"#{e['n']} pass\n{e['date']}\n{e['days']} d", (d, yy), xytext=(-4, 16), textcoords='offset points', ha='right', fontsize=7, color='#18a14a')
            elif e['kind'] == 'challenge failed':
                ax.plot(d, yy, marker='X', ms=11, color='#d62728', mec='white', mew=0.8, zorder=6)
                ax.annotate(f"#{e['n']} FAIL\n{e['date']}", (d, yy), xytext=(0, -26), textcoords='offset points', ha='center', fontsize=7, color='#d62728')
            elif e['kind'] == 'funded lost':
                ax.plot(d, yy, marker='X', ms=12, color='#000', mec='white', mew=0.8, zorder=6)
                ax.annotate(f"#{e['n']} funded lost\n{e['date']}\n${e['paid']/1000:.0f}k paid", (d, yy), xytext=(6, -30), textcoords='offset points', ha='left', fontsize=7)
        ax.set_title(f"{name}, guard {g}: {p['challenges']} challenges, {fails} failed, {lost} funded lost, {p['payouts']} payouts, net ${p['net']:,}", fontsize=10, color=col if True else None)
        for yv in range(2023, 2027): ax.axvline(datetime(yv, 1, 1, tzinfo=timezone.utc), color='#bbb', lw=0.8, ls=':')
        ax.grid(alpha=0.25)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
        if c == 0: ax.set_ylabel('Cumulative R (whole stream)')
        if r == 0 and c == 0:
            ax.plot([], [], marker='$\\checkmark$', ls='', ms=11, color='#18a14a', label='challenge passed')
            ax.plot([], [], marker='X', ls='', ms=10, color='#d62728', label='challenge failed')
            ax.plot([], [], marker='X', ls='', ms=10, color='#000', label='funded account lost')
            ax.legend(loc='upper left', fontsize=9, frameon=False)
for ax in axes[1]: ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.suptitle('FTMO 1-Step $100k from 3 Jan 2022: every pass and fail (FTMO prices + FTMO swaps, 0.5% risk, payout every 30 d, new challenge the day after any loss)', fontsize=12)
fig.tight_layout(); fig.savefig(H / 'graphs' / 'PROFILES_FTMO_EVENTS.png')
(H / 'PROFILES_FTMO_EVENTS.json').write_text(json.dumps(OUT, indent=1)); print('saved')
