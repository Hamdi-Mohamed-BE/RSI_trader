"""Engine parity vs ideas.py pdhl (PLAN gate: trades within 1%, R within 2%). -> PARITY.json"""
import json, sys, time
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'BTC Day Trade Search 2026-12-31'))
t0 = time.time(); import engine as E; print('load', round(time.time() - t0, 1), 's', flush=True)
et, rv, cv, sv, xt, dist = E.run_ledger(E.RAW); print('engine', len(et), round(rv.sum(), 2), round(time.time() - t0, 1), 's', flush=True)
import ideas
ref = ideas.pdhl(); rr = np.array([q[2] for q in ref]); rt = np.array([q[0] for q in ref])
same = len(set(rt.tolist()) & set(et.tolist()))
g = E.run_grid(np.vstack([E.RAW] * 24)); t1 = time.time(); g = E.run_grid(np.vstack([E.RAW] * 240)); spd = (time.time() - t1) / 240
out = dict(engine=dict(trades=len(et), R=round(float(rv.sum()), 2)), ideas=dict(trades=len(ref), R=round(float(rr.sum()), 2)), same_entry_times=same,
           trades_diff_pct=round(100 * abs(len(et) - len(ref)) / len(ref), 2), R_diff_pct=round(100 * abs(rv.sum() - rr.sum()) / abs(rr.sum()), 2), sec_per_config=round(spd, 4),
           grid_raw_windows=g[0].round(2).tolist())
out['verdict'] = 'PASS' if out['trades_diff_pct'] <= 1 and out['R_diff_pct'] <= 2 else 'FAIL'
print(out); (H / 'PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
