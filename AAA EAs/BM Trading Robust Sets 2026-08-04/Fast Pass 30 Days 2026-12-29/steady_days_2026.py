"""Owner 2026-12-29: 'show me steady best and worst day in 2026 run in usd values on 10k acc'. Current Steady (one-click FTMO BATs, 14 charts, 7/3 off) on FTMO prices,
guard as installed, 0.5% both phases, FTMO 1-Step $10k from 2026-01-01: challenge -> pass -> funded 3 days later, payout every 30 days (balance back to $10k), to 2026-12-15.
Day P&L = closed trades (exit time, UTC day), USD. -> STEADY_DAYS_2026.json, STEADY_DAYS_2026.png"""
import json, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import search as S
matplotlib.rcParams['text.parse_math'] = False
S.RP.append(("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
             "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['ea'], CURRISK)); bal += net;"))
name = S.stream(S.STEADY, False); S.init(name, 0.005, 0.025, 0.025, 0.025, False); FP = S.F.FP; FP.load()
FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = S.F.VARS['NEW_US2']; C = 10000; END = FP.pts(date(2026, 12, 15)); FEE = 46.3   # FTMO 1-Step $10k fee ~ EUR 40 (scaled from $463 / 100k)


def run(guard):
    """challenge -> funded (3-day handover, payout every 30 d) ; after any breach a new challenge the next day"""
    FP.TR = []; t = FP.pts(date(2026, 1, 1)); ev = []; pays = []; fees = 0.0; tag = []
    while t < END:
        fees += FEE; k0 = len(FP.TR); FP.PAYS = []; ch = FP.phase(C, guard, t, False, END); tag += ['challenge'] * (len(FP.TR) - k0)
        d = FP.pday(ch['t']) if ch.get('t') else None
        if ch['status'] != 'passed':
            ev.append(f"challenge {datetime.fromtimestamp(t, timezone.utc).date()} -> {ch['status']} {d or ''} ({ch.get('kind') or ''})")
            if ch['status'] != 'breach': break
            t = FP.pts(d + timedelta(days=1)); continue
        ev.append(f"challenge {datetime.fromtimestamp(t, timezone.utc).date()} -> PASSED {d}"); tf = FP.pts(d + timedelta(days=3)); k0 = len(FP.TR); FP.PAYS = []
        fu = FP.phase(C, guard, tf, True, END); tag += ['funded'] * (len(FP.TR) - k0); pays += [(str(datetime.fromtimestamp(x, timezone.utc).date()), p) for x, p in FP.PAYS]
        fd = FP.pday(fu['t']) if fu.get('t') else None; ev.append(f"funded {d + timedelta(days=3)} -> {fu['status']} {fd or ''} ({fu.get('kind') or ''})")
        if fu['status'] != 'breach': break
        t = FP.pts(fd + timedelta(days=1))
    day = defaultdict(float); n = defaultdict(int); ph = {}
    for (x, net, ea, rk), tg in zip(FP.TR, tag):
        dd = datetime.fromtimestamp(x, timezone.utc).date(); day[dd] += net; n[dd] += 1; ph[dd] = tg
    ds = sorted(day); v = np.array([day[q] for q in ds]); o = np.argsort(v); bt = max(FP.TR, key=lambda x: x[1]); wt = min(FP.TR, key=lambda x: x[1])
    mon = defaultdict(float)
    for q in ds: mon[q.strftime('%Y-%m')] += day[q]
    res = dict(events=ev, challenges=int(round(fees / FEE)), fees=round(fees, 2), payouts=pays, paid=round(sum(p for _, p in pays), 2), net=round(sum(p for _, p in pays) - fees, 2),
               trades=len(FP.TR), trading_days=len(ds), green_days=int((v > 0).sum()), red_days=int((v < 0).sum()), avg_day=round(float(v.mean()), 2),
               best_days=[dict(date=str(ds[i]), usd=round(float(v[i]), 2), trades=n[ds[i]], phase=ph[ds[i]]) for i in o[::-1][:5]],
               worst_days=[dict(date=str(ds[i]), usd=round(float(v[i]), 2), trades=n[ds[i]], phase=ph[ds[i]]) for i in o[:5]],
               best_trade=dict(date=str(datetime.fromtimestamp(bt[0], timezone.utc).date()), usd=round(bt[1], 2), ea=bt[2]),
               worst_trade=dict(date=str(datetime.fromtimestamp(wt[0], timezone.utc).date()), usd=round(wt[1], 2), ea=wt[2]), months={k: round(x, 2) for k, x in sorted(mon.items())})
    return res, ds, v


out = {}; DS = {}
for g, nm in ((True, 'guard'), (False, 'no guard')): out[nm], ds_, v_ = run(g); DS[nm] = (ds_, v_)
print(json.dumps(out, indent=1))
(H / 'STEADY_DAYS_2026.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
fig, axs = plt.subplots(2, 1, figsize=(16, 10))
for a1, nm in zip(axs, ('guard', 'no guard')):
    ds, v = DS[nm]; o = out[nm]; a1.bar(ds, v, color=['#2ca02c' if x > 0 else '#d62728' for x in v], width=1.0)
    for lst, c in ((o['best_days'][:3], '#1a7f1a'), (o['worst_days'][:3], '#b01515')):
        for x in lst: a1.annotate(f"{x['date'][5:]}\n${x['usd']:+,.0f}", (date.fromisoformat(x['date']), x['usd']), ha='center', va='bottom' if x['usd'] > 0 else 'top', fontsize=8, color=c)
    for e in o['events']:
        if 'PASSED' in e: a1.axvline(date.fromisoformat(e.split('PASSED ')[1][:10]), color='#555', ls='--', lw=1)
        if 'breach' in e: a1.axvline(date.fromisoformat(e.split('breach ')[1][:10]), color='#d62728', ls=':', lw=1.5)
    a1.set_title(f"{nm.upper()}: {o['challenges']} challenge(s), {len(o['payouts'])} payouts ${o['paid']:,.0f}, net ${o['net']:,.0f} | {o['green_days']} green / {o['red_days']} red days, avg ${o['avg_day']:+,.0f} | best ${o['best_days'][0]['usd']:+,.0f}  worst ${o['worst_days'][0]['usd']:+,.0f}  (grey = pass, red dotted = account lost)", fontsize=9.5)
    a1.grid(alpha=.25); a1.set_ylabel('USD per day (closed)')
fig.suptitle('Steady (current one-click), FTMO 1-Step $10k from 1 Jan 2026, 0.5% per trade, FTMO prices - closed P&L per day', fontsize=12)
fig.tight_layout(); fig.savefig(H / 'STEADY_DAYS_2026.png', dpi=100)
