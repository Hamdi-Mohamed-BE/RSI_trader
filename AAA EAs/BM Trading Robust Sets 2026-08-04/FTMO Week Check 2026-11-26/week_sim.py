"""Owner 2026-11-26: "compare the current results to the true results, run simulations". What the 10 Best 1-Step bots would have done this week on the FTMO account
WITHOUT manual actions: each EA alone, native MT5 Model 4 on FTMO's own real ticks (custom symbols *.ftmo, UTC clock, export_ftmo.py v2 + ImportFTMO.mq5, data to
2026-11-26 ~18:09 UTC), $10k, Best 1-Step no-guard package EX5 + inputs, risk 0.75% of balance (Nasdaq 5M 0.5625% = 0.75 x 0.75), 150 ms.
Window 2026-11-23 00:00 UTC -> data end (open trades closed at the end of the data). The FTMO guard, weekend / holiday flat and news guard are NOT simulated
(the guard refuses the tester; the helpers are separate EAs) - see REPORT. Run from AAA EAs/EA store: uv run python "<this>" run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('c2m', B / 'FTMO vs Exness 2026-11-24/compare2m.py'); C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
START, END = '2026.11.23', '2026.11.27'


def run():
    b = C.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxFTMOWeek'; dest.mkdir(parents=True, exist_ok=True)
    for e in C.entries():
        sym = C.FTMO[e['canonical']]; name = e['key']; final = H / 'native' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        fn = f"{e['key']}.ex5"; shutil.copy2(C.PKG / e['expert'], dest / fn)
        pct = '0.5625' if e['key'] == 'nasdaq-5m-candle-momentum' else '0.75'
        inp = dict(e['inputs'], InpPortfolioPercent=pct, InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        b.CONFIG.update(model=4, end_date=END, periods={'w': START}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=3600, period=C.TF[int(e['period'])], expert_dir='CalyxFTMOWeek', expert_file=fn, controls={}, common_inputs={},
                        variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case(sym, name, 'w')
        except SystemExit as x: print('run_case exit', x, flush=True)
        src = H / 'native' / f'nw-{sym}-{name}-w'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


def report():
    out = {}
    for e in C.entries():
        p = H / 'native' / f"nw-{e['key']}" / 'trades.json.gz'
        T = json.loads(gzip.open(p).read()) if p.exists() else None
        out[e['label']] = None if T is None else [dict(open=t['open_time'], close=t['close_time'], side=t['side'], vol=t['volume'], op=t['open_price'], cp=t['close_price'],
                                                       net=round(t['net_profit'], 2), why=t.get('exit_comment', '')) for t in T]
    (H / 'SIM.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
