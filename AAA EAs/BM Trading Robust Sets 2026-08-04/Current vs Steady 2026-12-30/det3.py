"""Owner 2026-12-30: 2026 path (one FTMO 1-Step $100k account from 2026-01-01), installed Steady vs P5 three only (Morning Momentum, ONB, NEB may close other EAs'
trades at >= +0.5R), broken down per EA: trades taken, R, win, PF, blocked, shrunk, closed early, trades let in. Same engine as p5detail.py / p5three.py. -> DET3_2026.json"""
import importlib.util, json, statistics as st
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('p5d', H / 'p5detail.py'); D = importlib.util.module_from_spec(s); s.loader.exec_module(D)
THREE = ('twin-mom', 'overnight-bias-orb', 'viewer-ndq-nx')
GATE = ("                if PMODE >= 0 and risk > room + 1e-7:\n", "                if PMODE >= 0 and (not ONLY or c['ea'] in ONLY) and risk > room + 1e-7:\n")
D.PP = [(a, b.replace(*GATE)) for a, b in D.PP]; assert GATE[1] in D.PP[1][1]
BASE = dict(D.PRI); THREE_PRI = {k: (100.0 if k in THREE else v) for k, v in BASE.items()}
NAME = {'viewer-ndq-nx': 'NEB', 'overnight-bias-orb': 'Overnight Bias ORB', 'twin-mom': 'Morning Momentum', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'nq-box-b2': 'NQ Box B2',
        'orb-volume-profile-volume-confirmed': 'ORB VP VC', 'us100-selective-orb-v3': 'Selective V3', 'range-breakout-gold': 'Range Breakout', 'donchian-scalper-xau': 'Donchian',
        'xau-rsi-vwap': 'RSI VWAP', 'usdjpy-london-open-momentum': 'USDJPY London', 'gold-breakout-ql-a': 'Gold Breakout', 'btc-gold-breakout-ql': 'BTC Breakout', 'usdjpy-gotobi': 'Gotobi'}
def run(mode):
    D.V = {'x': 3 if mode else -1}; D.init('x'); FP = D.F.FP; FP.PRI = THREE_PRI if mode else BASE; FP.ONLY = THREE if mode else ()
    r = D.path(date(2026, 1, 1)); months = (date(2026, 12, 15) - date(2026, 1, 1)).days / 30.4375
    T = defaultdict(list); B = defaultdict(list); SH = defaultdict(int); CE = defaultdict(lambda: [0, 0.0, 0.0]); LET = defaultdict(lambda: [0, 0.0]); seen = set()
    for tt, cid, net, rk in FP.CL: T[D.cand[cid]['ea']].append((net, net / rk if rk > 0 else 0))
    for tt, cid, nid, net, rk, bal in FP.PCL:
        e = D.cand[cid]['ea']; T[e].append((net, net / rk if rk > 0 else 0)); CE[e][0] += 1; CE[e][1] += net / rk; CE[e][2] += D.RR(D.cand[cid])
        if nid not in seen: seen.add(nid); n = D.cand[nid]; LET[n['ea']][0] += 1; LET[n['ea']][1] += D.RR(n)
    for tt, cid, why, bal in FP.BLK: B[D.cand[cid]['ea']].append(D.RR(D.cand[cid]))
    for tt, cid, frac, bal in FP.SHR: SH[D.cand[cid]['ea']] += 1
    rows = {}
    for e in set(T) | set(B):
        R = [x[1] for x in T[e]]; W = [x for x in R if x > 0]; L = [x for x in R if x < 0]; n = len(R)
        rows[NAME.get(e, e)] = dict(taken=n, per_month=round(n / months, 1), R=round(sum(R), 1), usd=round(sum(x[0] for x in T[e])), win=round(100 * len(W) / n, 1) if n else None,
                                    PF=round(sum(W) / -sum(L), 2) if L else None, blocked=len(B[e]), blocked_R=round(sum(B[e]), 1), shrunk=SH[e],
                                    closed_early=CE[e][0], R_at_close=round(CE[e][1], 1), R_if_held=round(CE[e][2], 1), let_in=LET[e][0], let_in_R=round(LET[e][1], 1))
    return dict(rows=rows, totals=r['trade_stats'], net=r['net'], paid=r['paid'], payouts=r['payouts'], events=r['events'], blocked=len(FP.BLK), blocked_R=round(sum(sum(v) for v in B.values()), 1), closes=len(FP.PCL))
out = {'Steady installed': run(False), 'P5 three only': run(True)}
json.dump(out, open(H / 'DET3_2026.json', 'w'), indent=1)
for k, v in out.items():
    print(k, v['totals'], v['net'], v['payouts'], v['blocked'], v['blocked_R'], v['closes'], [ (e['kind'], e['start'], e['end'], e['result']) for e in v['events']])
    for e, x in sorted(v['rows'].items(), key=lambda kv: -kv[1]['R']): print('  ', e, x)
