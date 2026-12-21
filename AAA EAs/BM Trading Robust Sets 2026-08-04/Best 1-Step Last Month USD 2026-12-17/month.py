"""Owner 2026-12-17: "simulate the last month results for the profile on usd, risk 0.5 on 100k acc, break it down".
Profile = Best 1-Step BEST1STEP-20261215-12EA (pushed 3b6d8e7e6). Trades = the profile's native stream (Best 1-Step 13 Since 2019 2026-12-15/INPUTS-C13S.json:
installed no-guard package EX5s, Exness Model 4, Nasdaq DI ON, weekend / holiday flat applied, 5-minute floating marks).
Window: entries 2026-11-14 00:00 UTC -> tester data end 2026-12-14 23:49 UTC (positions opened before the window are not included).
One $100k account, every trade risks 0.5% of the CLOSED balance at entry (as the no-guard package), $ = R x risk (lot rounding not modelled).
Guard check: the FTMO 1-Step guard's open-risk caps (total 2.5% of balance, 1.5% per symbol) replayed on the same trades; its other limits are not modelled."""
import json
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; S = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
import sys
A = datetime.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else '2026-11-14').replace(tzinfo=timezone.utc).timestamp(); TAG = sys.argv[2] if len(sys.argv) > 2 else ''; Z = datetime(2026, 12, 15, tzinfo=timezone.utc).timestamp()
NICE = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'gold-breakout-ql-a': 'Gold Breakout QL', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'overnight-bias-orb': 'Overnight Bias ORB',
        'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', '3-way-gold#930930101': '3 Way Gold (breakout)', 'xau-rsi-vwap': 'XAU RSI VWAP',
        'ema3': 'EMA3', 'twin-mom': 'Morning Momentum', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'us100-selective-orb-v3': 'US100 Selective ORB V3'}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
D = lambda e: datetime.fromtimestamp(e, timezone.utc)


def replay(cands, guard):
    bal = 100000.0; ev = []; out = []; blocked = []
    for c in cands: ev.append((c['op'], 1, c)); ev.append((c['cl'] if c['cl'] else Z, 0, c))
    ev.sort(key=lambda x: (x[0], x[1])); live = {}
    for t, kind, c in ev:
        if kind == 0:
            if c['id'] in live: risk = live.pop(c['id']); pnl = R(c) * risk; bal += pnl; out.append(dict(c=c, risk=risk, pnl=pnl, bal=bal))
            continue
        risk = 0.005 * bal
        if guard:
            tot = sum(live.values()); sym = sum(v for k, v in live.items() if k.split('|')[0] in [x['ea'] for x in cands if x['symbol'] == c['symbol']])
            sym = sum(v for k, v in live.items() if SYM[k] == c['symbol'])
            if tot + risk > 0.025 * bal + 1e-6 or sym + risk > 0.015 * bal + 1e-6: blocked.append(c); continue
        live[c['id']] = risk
    return out, blocked, bal


def equity(trades):
    """Floating equity every 5 minutes from the stream marks (closed balance + open positions at their marks)."""
    times = sorted({m[0] for x in trades for m in x['c'].get('marks', [])} | {x['c']['cl'] or Z for x in trades})
    closes = sorted(trades, key=lambda x: x['c']['cl'] or Z); eq = []; peak = 100000.0; dd = 0.0; lo = 100000.0
    mk = {x['c']['id']: dict(x['c'].get('marks', [])) for x in trades}
    for t in times:
        bal = 100000.0 + sum(x['pnl'] for x in closes if (x['c']['cl'] or Z) <= t)
        fl = 0.0
        for x in trades:
            c = x['c']
            if c['op'] <= t < (c['cl'] or Z):
                m = mk[c['id']].get(t)
                if m is not None: fl += m / c['unit_risk'] * x['risk']
        e = bal + fl; peak = max(peak, e); dd = max(dd, peak - e); lo = min(lo, e)
    return dd, lo


d = json.loads((S / 'INPUTS-C13S.json').read_text())
cands = sorted([c for c in d['candidates'] if A <= c['op'] < Z], key=lambda c: c['op']); SYM = {c['id']: c['symbol'] for c in cands}
res = {}
for mode in ('no_guard', 'guard_caps'):
    tr, bl, bal = replay(cands, mode == 'guard_caps')
    days = defaultdict(float); weeks = defaultdict(float); eas = defaultdict(list)
    for x in tr:
        days[D(x['c']['cl'] or Z).date().isoformat()] += x['pnl']; wk = D(x['c']['cl'] or Z).date(); weeks[(wk - timedelta(days=wk.weekday())).isoformat()] += x['pnl']; eas[x['c']['ea']].append(x)
    cum = 0; pk = 0; cdd = 0
    for x in sorted(tr, key=lambda x: x['c']['cl'] or Z): cum += x['pnl']; pk = max(pk, cum); cdd = max(cdd, pk - cum)
    fdd, low = equity(tr)
    wins = [x for x in tr if x['pnl'] > 0]; gl = -sum(x['pnl'] for x in tr if x['pnl'] < 0)
    res[mode] = dict(trades=len(tr), blocked=len(bl), blocked_by_ea={NICE[e]: sum(1 for c in bl if c['ea'] == e) for e in {c['ea'] for c in bl}},
                     net=round(bal - 100000, 2), end_balance=round(bal, 2), pf=round(sum(x['pnl'] for x in wins) / gl, 2), win=round(100 * len(wins) / len(tr), 1),
                     r=round(sum(R(x['c']) for x in tr), 1), closed_dd=round(cdd, 2), floating_dd=round(fdd, 2), lowest_equity=round(low, 2),
                     still_open_at_end=sum(1 for x in tr if x['c']['end_censored']),
                     best_day=max(days.items(), key=lambda v: v[1]), worst_day=min(days.items(), key=lambda v: v[1]), green_days=sum(v > 0 for v in days.values()), days=len(days),
                     weeks={k: round(v, 2) for k, v in sorted(weeks.items())}, daily={k: round(v, 2) for k, v in sorted(days.items())},
                     by_ea={NICE[e]: dict(trades=len(v), net=round(sum(x['pnl'] for x in v), 2), r=round(sum(R(x['c']) for x in v), 2), win=round(100 * sum(x['pnl'] > 0 for x in v) / len(v), 1),
                                          best=round(max(x['pnl'] for x in v), 2), worst=round(min(x['pnl'] for x in v), 2)) for e, v in eas.items()})
(H / f'RESULTS{TAG}.json').write_text(json.dumps(res, indent=1, default=str))
for mode, r in res.items():
    print('==', mode, {k: v for k, v in r.items() if k not in ('weeks', 'daily', 'by_ea')})
    for k, v in sorted(r['by_ea'].items(), key=lambda kv: -kv[1]['net']): print(f"   {k:28s} n {v['trades']:3d} ${v['net']:+9.2f} R {v['r']:+6.2f} win {v['win']:5.1f} best {v['best']:+8.2f} worst {v['worst']:+8.2f}")
    print('   weeks', r['weeks'])
    mo = defaultdict(float)
    for k, v in r['daily'].items(): mo[k[:7]] += v
    print('   months', {k: round(v) for k, v in sorted(mo.items())})
