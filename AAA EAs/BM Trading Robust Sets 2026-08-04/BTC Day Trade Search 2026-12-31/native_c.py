"""Idea C native MT5 check (owner 2026-12-31 "run native MT5 and the long-only version"): EA/BTC Prior Day Breakout.ex5 on BTCUSD.ftm2 (FTMO prices + swaps),
Model 1, $100k, $500 risk per trade, 2020-01-01 -> 2026-12-27. MAIN = both sides (= ideas.py pdhl), LONG = long only (chosen AFTER seeing the robustness split).
python native_c.py run [VARIANT ...] | report  -> NATIVE_C.json (R via analyze.rows: FTMO 0.032%/side commission added, R = fill-to-initial-SL)"""
import importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; EX5 = H / 'EA/BTC Prior Day Breakout.ex5'
VARIANTS = {'MAIN': {}, 'LONG': {'InpSide': '1'}, 'LIVE': {}}
LIVE_EX5 = H.parent / '_00 Live profiles/Firm Profiles/EA/BTC Prior Day Breakout.ex5'   # 2026-12-31 live long-only EA (market entry at the break), parity vs LONG


def run(only):
    s = importlib.util.spec_from_file_location('r', H / 'run.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
    b = R.harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxBTCDay'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'pdhl.ex5')
    for v, inp in VARIANTS.items():
        if only and v not in only: continue
        final = H / 'native' / f'BTCUSD.ftm2-pdhl-{v}'
        if (final / 'trades.json.gz').exists(): continue
        fn = 'pdhl-live.ex5' if v == 'LIVE' else 'pdhl.ex5'
        if v == 'LIVE': shutil.copy2(LIVE_EX5, dest / fn)
        b.CONFIG.update(model=1, end_date=R.END.replace('-', '.'), periods={'p': R.START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=7200, period='M1', expert_dir='CalyxBTCDay', expert_file=fn, controls={}, common_inputs={},
                        variants={v: {'label': v, 'inputs': dict(InpRiskPercent='0.5') if v == 'LIVE' else dict(InpRiskUSD='500', **inp)}})
        try: b.run_case('BTCUSD.ftm2', v, 'p')
        except SystemExit as x: print('run_case exit', x, flush=True)
        s_ = H / 'native' / f'nw-BTCUSD.ftm2-{v}-p'
        if s_.exists(): shutil.move(str(s_), str(final))
        print('DONE', v, flush=True)


def report():
    import io, contextlib
    s = importlib.util.spec_from_file_location('an', H / 'analyze.py'); src = (H / 'analyze.py').read_text(encoding='utf-8').split('\nout = {}')[0]
    A = type(sys)('an'); A.__file__ = str(H / 'analyze.py'); exec(compile(src, 'analyze.py', 'exec'), A.__dict__)
    out = {}
    for v in VARIANTS:
        r = A.rows(f'BTCUSD.ftm2-pdhl-{v}'); out[v] = {k: A.stats(r, *w) for k, w in A.W.items()}
        yrs = {}
        for q in r:
            from datetime import datetime, timezone
            y = datetime.fromtimestamp(q[0], timezone.utc).year; yrs[y] = round(yrs.get(y, 0) + q[2], 1)
        out[v]['years'] = yrs
    print(json.dumps(out, indent=1)); (H / 'NATIVE_C.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    run(sys.argv[2:]) if sys.argv[1] == 'run' else report()
