"""Owner 2026-12-10: "show me gold breakout results with buy stops only vs buy and sell stops, especially for the last year".
Production Gold Breakout QL v1.21 EX5 (Best 1-Step package source), PICK inputs (channel 150 h, direction 144 h, stop 5 ATR, target 2.5R, trail 2.5 ATR,
D1 SMA20 trend filter, max 3 a day, 01-20 UTC, flat 20:45) + InpSameLevel 2 (live behaviour). Only InpSide changes:
  LONG = 1 (production: buy stops only), BOTH = 0 (buy + sell stops; shorts only when yesterday's D1 close < SMA20), SHORT = 2 (sell stops only, to split BOTH).
Native Model 4, 150 ms, $100k, 0.5% risk... NOTE InpRiskPercent stays at the PICK default (1.0) like every earlier GBQL native run; R per trade is what matters.
Windows end 2026-12-09 (exclusive): 1y 2025-12-09, 3y 2023-12-09, 5y 2021-12-09, all 2019-01-01.
The short side was never chosen by the optimisation: dev 2019-23 long-only beat both sides (search stage 'side'), so BOTH is a what-if, not a qualified version.
Run from AAA EAs/EA store:  uv run python "<this>" run | report"""
import gzip, importlib.util, json, sys
from datetime import datetime
from pathlib import Path

H = Path(__file__).resolve().parent; OPT = H.parent / 'Gold Breakout QL Optimization 2026-12-03'
s = importlib.util.spec_from_file_location('gbn', OPT / 'native.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
N.SRC = OPT / 'EA/Gold Breakout QL v121.mq5'; N.EX5 = N.SRC.with_suffix('.ex5'); N.END = '2026-12-09'
_h = N.harness
def harness():
    b = _h(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b
N.harness = harness
WIN = {'1y': '2025-12-09', '3y': '2023-12-09', '5y': '2021-12-09', 'all': '2019-01-01'}
VARS = {'LONG': '1', 'BOTH': '0', 'SHORT': '2', 'TOG': 'T'}


def run():
    for w in WIN:   # 1y first for every version
        for v, side in VARS.items():
            if (H / f'native/nw-XAUUSD-{v}-{w}/trades.json.gz').exists(): continue
            if side == 'T':   # v1.30 research copy: both stops together (owner 2026-12-10 "try the new together version just backtest for now")
                N.SRC = H / 'EA/Gold Breakout QL v130 Together Research.mq5'; N.EX5 = N.SRC.with_suffix('.ex5')
                N.go([(v, dict(N.PICK, InpSide='0', InpD1Trend='false', InpTogether='true', InpSameLevel='2'), {w: WIN[w]})])
                N.SRC = OPT / 'EA/Gold Breakout QL v121.mq5'; N.EX5 = N.SRC.with_suffix('.ex5')
            else: N.go([(v, dict(N.PICK, InpSide=side, InpSameLevel='2'), {w: WIN[w]})])
    print('RUN DONE', flush=True)


def stats(T, months, r):
    T = sorted(T, key=lambda t: t['open_time']); R = [t['net_profit'] / r[t['open_time']] if r.get(t['open_time']) else 0 for t in T]
    net = sum(t['net_profit'] for t in T); g = sum(t['net_profit'] for t in T if t['net_profit'] > 0); l = -sum(t['net_profit'] for t in T if t['net_profit'] < 0)
    eq = pk = dd = 0.0
    for t in T: eq += t['net_profit']; pk = max(pk, eq); dd = max(dd, pk - eq)
    n = len(T)
    return dict(trades=n, per_month=round(n / months, 1), per_day=round(n / (months * 30.4375), 2), net=round(net, 0), ret_pct=round(net / 1000, 1), pf=round(g / l, 2) if l else None,
                win=round(100 * sum(t['net_profit'] > 0 for t in T) / max(1, n), 1), closed_dd=round(dd, 0), closed_dd_pct=round(dd / 1000, 1),
                longs=sum(t['side'].lower().startswith('b') for t in T), shorts=sum(t['side'].lower().startswith('s') for t in T),
                long_net=round(sum(t['net_profit'] for t in T if t['side'].lower().startswith('b')), 0), short_net=round(sum(t['net_profit'] for t in T if t['side'].lower().startswith('s')), 0))


def report():
    out = {}
    for w, start in WIN.items():
        months = (datetime(2026, 12, 9) - datetime.fromisoformat(start)).days / 30.4375; out[w] = {}
        for v in VARS:
            f = H / f'native/nw-XAUUSD-{v}-{w}'
            if not (f / 'trades.json.gz').exists(): continue
            T = json.loads(gzip.open(f / 'trades.json.gz').read()); rep = json.loads((f / 'run.json').read_text()) if (f / 'run.json').exists() else {}
            out[w][v] = dict(stats(T, months, {}), mt5_return_pct=rep.get('metrics', {}).get('return_pct'), mt5_equity_dd_pct=rep.get('metrics', {}).get('max_drawdown_pct'), history_quality=rep.get('metrics', {}).get('history_quality'))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'compile': N.SRC = H / 'EA/Gold Breakout QL v130 Together Research.mq5'; N.EX5 = N.SRC.with_suffix('.ex5'); N.ea()
    else: {'run': run, 'report': report}[sys.argv[1]]()
