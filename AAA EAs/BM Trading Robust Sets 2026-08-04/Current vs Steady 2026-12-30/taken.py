"""Owner 2026-12-30: installed Steady (P0) per EA: trades TAKEN vs BLOCKED (vs shrunk), one FTMO 1-Step $100k account path from 2022-01-03 and from 2026-01-01.
Same engine / logs as p3detail.py (P0 installed). R of taken trades = net / planned risk of that trade; blocked R = what the signal made (own R). -> TAKEN.json"""
import importlib.util, json, statistics as st
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('p3d', H / 'p3detail.py'); D = importlib.util.module_from_spec(s); s.loader.exec_module(D)
NAME = {'viewer-ndq-nx': 'NEB', 'overnight-bias-orb': 'Overnight Bias ORB', 'twin-mom': 'Morning Momentum', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'nq-box-b2': 'NQ Box B2',
        'orb-volume-profile-volume-confirmed': 'ORB VP VC', 'us100-selective-orb-v3': 'Selective V3', 'range-breakout-gold': 'Range Breakout', 'donchian-scalper-xau': 'Donchian',
        'xau-rsi-vwap': 'RSI VWAP', 'usdjpy-london-open-momentum': 'USDJPY London', 'gold-breakout-ql-a': 'Gold Breakout', 'btc-gold-breakout-ql': 'BTC Breakout', 'usdjpy-gotobi': 'Gotobi'}
D.init('P0 installed'); FP = D.F.FP; out = {}
for lab, start in (('from2022', date(2022, 1, 3)), ('from2026', date(2026, 1, 1))):
    r = D.path(start); months = (date(2026, 12, 15) - start).days / 30.4375
    t = defaultdict(list); b = defaultdict(list); sh = defaultdict(int)
    for tt, cid, net, rk in FP.CL: t[D.cand[cid]['ea']].append((net, net / rk if rk > 0 else 0))
    for tt, cid, why, bal in FP.BLK: b[D.cand[cid]['ea']].append(D.RR(D.cand[cid]))
    for tt, cid, frac, bal in FP.SHR: sh[D.cand[cid]['ea']] += 1
    rows = []
    for e in sorted(set(t) | set(b), key=lambda e: -len(t[e])):
        R = [x[1] for x in t[e]]; W = [x for x in R if x > 0]; L = [x for x in R if x < 0]; n = len(R); nb = len(b[e])
        rows.append(dict(ea=NAME.get(e, e), taken=n, per_month=round(n / months, 1), per_day=round(n / months / 21.74, 2), R=round(sum(R), 1), usd=round(sum(x[0] for x in t[e])),
                         win=round(100 * len(W) / n, 1) if n else None, PF=round(sum(W) / -sum(L), 2) if L else None, shrunk=sh[e], blocked=nb, blocked_pct=round(100 * nb / (n + nb), 1) if n + nb else 0,
                         blocked_R=round(sum(b[e]), 1), blocked_win=round(100 * sum(x > 0 for x in b[e]) / nb, 1) if nb else None))
    out[lab] = dict(rows=rows, totals=r['trade_stats'], blocked=dict(total=len(FP.BLK), R=round(sum(sum(v) for v in b.values()), 1)), shrunk=len(FP.SHR), net=r['net'], events=r['events'])
    print(lab, out[lab]['totals'], out[lab]['blocked'], out[lab]['shrunk'])
    for x in rows: print(' ', x)
json.dump(out, open(H / 'TAKEN.json', 'w'), indent=1)
