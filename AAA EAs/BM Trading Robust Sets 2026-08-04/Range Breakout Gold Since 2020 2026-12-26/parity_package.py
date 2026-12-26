"""No-guard package EX5 (Packages/Best1Step, Calyx Best1Step - range-breakout-gold, SET as installed, 0.5% of the balance) vs the live source LIVE_STOP ledger (PARITY_LIVE.json, = the
research ledger trade for trade), same symbol XAUUSD.exm1, Model 1, 2020-01-01 -> 2026-12-19, $50k. Sizes differ by design (0.5% of balance vs fixed $500), so the check is the
trade path: same open minute, side, close time, entry and exit price. -> PARITY_PACKAGE.json"""
import gzip, importlib.util, json, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; PK = B / '_00 Live profiles/Packages/Best1Step'
s = importlib.util.spec_from_file_location('nidx', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); N = importlib.util.module_from_spec(s); s.loader.exec_module(N)
if __name__ == '__main__':
    pk = json.loads((PK / 'Package.json').read_text(encoding='utf-8-sig')); e = next(x for x in pk['entries'] if x['key'] == 'range-breakout-gold'); inp = dict(e['inputs'])
    b = N.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxRB2020'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(PK / e['expert'], dest / 'rbpkg.ex5')
    k = 'PKG_NOGUARD'; final = H / 'native' / k
    if not (final / 'trades.json.gz').exists():
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2020.01.01'}, deposit=50000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M5', expert_dir='CalyxRB2020', expert_file='rbpkg.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        try: b.run_case('XAUUSD.exm1', k, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-XAUUSD.exm1-{k}-p'
        if src.exists(): shutil.move(str(src), str(final))
    ref = json.loads(gzip.open(H / 'native/LIVE_STOP/trades.json.gz').read()); T = json.loads(gzip.open(final / 'trades.json.gz').read())
    key = lambda t: (t['open_time'], t['side'], t['close_time'], round(t['open_price'], 3), round(t['close_price'], 3)); R = {key(t) for t in ref}; L = {key(t) for t in T}
    out = dict(package_ex5=e['expert'], reference_trades=len(ref), package_trades=len(T), identical_path=len(R & L), only_package=len(L - R), only_reference=len(R - L),
               package_net=round(sum(t['net_profit'] for t in T), 2), min_volume=min(t['volume'] for t in T), max_volume=max(t['volume'] for t in T))
    print(out); (H / 'PARITY_PACKAGE.json').write_text(json.dumps(out, indent=1))
