"""Tester proof that the 2026-12-08 live fix changes nothing in backtests (the new code is live-only). One tester job at a time.
Run from AAA EAs/EA store: uv run python "<this>"
OLD production EX5 (2488443f62a8) vs NEW production EX5, Edge 10 inputs, DI OFF, Model 4, 2026-05-28 -> 2026-11-28 (6 months, real ticks): must be identical trade for trade."""
import gzip, importlib.util, json, os, shutil
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('carry', B / 'Nasdaq 5M Carry Fix 2026-11-09/carry.py'); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
OLD = B / 'Nasdaq 5M Carry Replace Deployment 2026-11-09/EA/Nasdaq 5M DI Wide ATR EA.ex5'; NEW = H / 'EA/Nasdaq 5M DI Wide ATR EA.ex5'
key = lambda T: [(t['open_time'], t['close_time'], t['side'], t['volume'], t['net_profit']) for t in sorted(T, key=lambda t: t['open_time'])]  # noqa: E731

b = C.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
res = {}
for di in (False, True):
    C.setup(b, di); dest = b.TESTER / 'MQL5/Experts/CalyxCarry'; shutil.copy2(OLD, dest / 'old.ex5'); shutil.copy2(NEW, dest / 'new.ex5')
    b.CONFIG['periods'] = {'6m': '2026.05.28'}; b.CONFIG['end_date'] = '2026.11.28'; b.CONFIG['common_inputs'] = C.edge_inputs(di)
    T = {}
    for tag, ex in (('OLD', 'old.ex5'), ('NEW', 'new.ex5')):
        name = tag + ('_DION' if di else ''); b.CONFIG['expert_file'] = ex; b.CONFIG['variants'][name] = {'label': name, 'inputs': {}}; b.run_case('USTEC', name, '6m')
        T[tag] = json.loads(gzip.open(b.OUT / f'nw-USTEC-{name}-6m' / 'trades.json.gz').read())
    r = dict(trades_old=len(T['OLD']), trades_new=len(T['NEW']), identical=key(T['OLD']) == key(T['NEW']),
             net_old=round(sum(t['net_profit'] for t in T['OLD']), 2), net_new=round(sum(t['net_profit'] for t in T['NEW']), 2))
    res['DI_ON' if di else 'DI_OFF'] = r; print(r, flush=True)
(H / 'VERIFY.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); assert all(v['identical'] for v in res.values())
