"""Owner 2026-12-04: "show me results for the last 2 months on FTMO (break down trades taken by each EA and trades blocked by guards and why), win rate and RR
per EA and overall, full breakdown with all these new EAs". Native part: the two EAs not in FTMO vs Exness 2026-11-24 (Gold Breakout QL v1.21, Morning Momentum),
same harness / window / feed as that study: FTMO custom symbols (FTMO-Server4 real ticks, UTC clock), Model 4, $10k, 1% of balance, 150 ms,
2026-09-22 -> 2026-11-21 (FTMO tick export ends 2026-11-20). The other 10 EAs reuse that study's FTMO runs (same package lineage, same inputs).
Run from AAA EAs/EA store: uv run python "<this>" """
import importlib.util, json, os, shutil
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; FX = B / 'FTMO vs Exness 2026-11-24'
spec = importlib.util.spec_from_file_location('c2m', FX / 'compare2m.py'); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
NEW = {'gold-breakout-ql': 'M30', 'morning-momentum': 'M1'}   # other EAs: chart period from the package
# 2026-12-04: first runs had 'Market closed' after the US clock change (custom-symbol session table cloned from Exness at import); fixed with
# _Backtests/.../Scripts/CalyxFTMO/FixSessionsFTMO.mq5 (24 h sessions, trading wherever an FTMO tick exists). Old runs: native-INVALID-sessions/. ALL 12 EAs re-run.


def run():
    b = C.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOvsExness'; dest.mkdir(parents=True, exist_ok=True)
    for e in C.entries():
        sym = C.FTMO[e['canonical']]; name = f"{e['key']}-FTMO"; final = H / 'native' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        fn = f"{e['key']}.ex5"; shutil.copy2(C.PKG / e['expert'], dest / fn)
        inp = dict(e['inputs'], InpPortfolioPercent='1.0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        b.CONFIG.update(model=4, end_date=C.END, periods={'m': C.START}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period=NEW.get(e['key']) or C.TF[int(e['period'])], expert_dir='CalyxFTMOvsExness', expert_file=fn, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case(sym, name, 'm')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native' / f'nw-{sym}-{name}-m'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    run()
