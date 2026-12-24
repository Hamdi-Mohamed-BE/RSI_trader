"""2026-12-24 owner: "what if I invested 10k real capital on each EA by itself and ran each EA of the aggressive profile; will they make more or is the profile better? risk 1% on each EA alone".
Same $120k total, NO guard, compounding (risk % of that account's current balance), lots rounded UP / broker minimum (no-guard builds), 5-minute marks:
  SPLIT       = 12 separate $10k accounts, one EA each, 1% per trade
  POOL_MATCH  = one $120k account with all 12 EAs at 1/12 % (= the same $100 first-trade risk per EA as SPLIT)
  POOL_05     = one $120k account at 0.5% per trade (the profile as built)
Windows: 2020-01-01 -> 2026-12-15 and 2026 only. Engine = Best 1-Step Last Week 2026-12-20/week.py run(guard=False), FTMO stop removed."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; W = B / 'Best 1-Step Last Week 2026-12-20/week.py'
src = W.read_text(encoding='utf-8')
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in CANDS if A <= c['op'] < Z]"),
             ('        if failed: break\n', ''), ("        e = eq(); mineq = min(mineq, (e, t));", "        EQ.append((t, eq())); e = eq(); mineq = min(mineq, (e, t));"),
             ('c = x; lot, why = lots_for(bal, c, guard)', 'c = x; lot, why = lots_for(bal, c, guard, RISK)')]:
    assert src.count(a) == 1, a[:50]; src = src.replace(a, b)
code = compile(src.split("if __name__ == '__main__':")[0], 'split', 'exec')
ALL = json.loads((H / 'INPUTS-AGG.json').read_text(encoding='utf-8'))['candidates']
NAMES = {'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC (G7)', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily (G8)', 'nq-box-a1': 'NQ Box A1',
         'nq-box-b2': 'NQ Box B2', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M (EMA120)', 'overnight-bias-orb': 'Overnight Bias ORB', 'noise-band-ql2-nq': 'Nasdaq Noise Band',
         'twin-mom': 'Morning Momentum', 'usdjpy-london-open-momentum': 'USDJPY London', 'usdjpy-gotobi': 'USDJPY Gotobi', 'gold-breakout-ql-a': 'Gold Channel Breakout'}


def run(cands, size, risk, a, z):
    G = dict(__name__='wk', __file__=str(W)); exec(code, G); G['CANDS'] = cands; G['RISK'] = risk; G['EQ'] = []
    G['A'] = datetime(*a, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(*z, tzinfo=G['PR']).timestamp(); G['SPEC']['US500'] = dict(minimum=0.05, step=0.01)
    r = G['run'](size, False); t = np.array([x[0] for x in G['EQ']]); e = np.array([x[1] for x in G['EQ']])
    return r, t, e


def dd(e): pk = np.maximum.accumulate(e); return float(((pk - e) / pk).max() * 100)


out = {}
for wname, a, z in (('2020-2026', (2020, 1, 1), (2026, 12, 15)), ('2026', (2026, 1, 1), (2026, 12, 15))):
    rows = []; grid = None; curves = []
    for k, nm in NAMES.items():
        cs = [c for c in ALL if c['ea'] == k]; r, t, e = run(cs, 10000.0, 0.01, a, z)
        rows.append(dict(ea=nm, trades=len(r['trades']), R=round(sum(x['R'] for x in r['trades']), 1), end=round(r['end_balance']), ret_pct=round((r['end_balance'] / 1e4 - 1) * 100, 1),
                         max_floating_dd_pct=round(dd(e), 1), lowest=round(r['lowest_equity'])))
        curves.append((t, e)); print(wname, rows[-1], flush=True)
    # combined equity of the 12 separate accounts (each held flat at its last value between events)
    ts = np.unique(np.concatenate([c[0] for c in curves])); tot = np.zeros(len(ts))
    for t, e in curves: idx = np.searchsorted(t, ts, 'right') - 1; tot += np.where(idx >= 0, e[np.clip(idx, 0, None)], 10000.0)
    split = dict(end=round(sum(x['end'] for x in rows)), ret_pct=round((sum(x['end'] for x in rows) / 120000 - 1) * 100, 1), max_floating_dd_pct=round(dd(tot), 1),
                 lowest=round(float(tot.min())), accounts_down=sum(1 for x in rows if x['end'] < 10000))
    pm, tm, em = run(ALL, 120000.0, 0.01 / 12, a, z); p5, t5, e5 = run(ALL, 120000.0, 0.005, a, z)
    pool_m = dict(end=round(pm['end_balance']), ret_pct=round((pm['end_balance'] / 1.2e5 - 1) * 100, 1), max_floating_dd_pct=round(dd(em), 1), lowest=round(pm['lowest_equity']))
    pool_5 = dict(end=round(p5['end_balance']), ret_pct=round((p5['end_balance'] / 1.2e5 - 1) * 100, 1), max_floating_dd_pct=round(dd(e5), 1), lowest=round(p5['lowest_equity']))
    out[wname] = dict(per_ea=rows, SPLIT=split, POOL_MATCH=pool_m, POOL_05=pool_5); print(wname, 'SPLIT', split, 'POOL_MATCH', pool_m, 'POOL_05', pool_5, flush=True)
(H / 'SPLIT_VS_POOL.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('saved')
