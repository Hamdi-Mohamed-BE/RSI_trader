"""Native Model 4 confirmation (PLAN.md), headless. Run from AAA EAs/EA store: uv run python "<this>" ea | parity | pick
parity: v1.10 with T10 inputs and new inputs at default = raw v1.00 T10 (all period) trade for trade. pick: frozen pick, all + 6m / 1y / 3y / 5y."""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent
SRC = H / 'EA/Riptide IBS v110.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'USTEC'; END = '2026-11-28'; START = '2019-07-16'
RAWN = PACKAGE / 'Nasdaq IBS Riptide Raw 2026-12-03/native'
T10 = dict(InpEntryIBS='0.10', InpExitIBS='0.90')
PICK = dict(InpEntryIBS='0.05', InpExitIBS='0.90', InpFullRange='true', InpProfitExit='true', InpSkipFriday='true')   # FINAL.json pick (15:55, no hold / stop / trend / filter)
STD = {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28'}
dot = lambda s: s.replace('-', '.')  # noqa: E731


def harness():
    s = importlib.util.spec_from_file_location('nw', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def ea():
    editor = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-300:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def go(cases):
    b = harness(); assert not b.isolated_running(), 'tester busy'; assert not b.visual_mode()
    dest = b.TESTER / 'MQL5/Experts/CalyxRiptide'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'riptide110.ex5')
    for name, inputs, periods in cases:
        b.CONFIG.update(model=4, end_date=dot(END), periods={k: dot(v) for k, v in periods.items()}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period='M5', expert_dir='CalyxRiptide', expert_file='riptide110.ex5', controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': inputs}})
        for w in periods:
            for attempt in range(3):
                try: b.run_case(SYM, name, w); break
                except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', name, w, flush=True); time.sleep(60)


def parity():
    go([('DEFAULT', T10, {'all': START})])
    key = lambda t: (t['open_time'], t['volume'], round(t['open_price'], 2), t['close_time'], round(t['close_price'], 2), round(t['net_profit'], 2))  # noqa: E731
    a = [key(t) for t in json.loads(gzip.open(RAWN / 'nw-USTEC-T10-all/trades.json.gz').read())]
    b = [key(t) for t in json.loads(gzip.open(H / 'native/nw-USTEC-DEFAULT-all/trades.json.gz').read())]
    out = dict(v100_trades=len(a), v110_trades=len(b), identical=a == b, first_diff=next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None))
    (H / 'EA_PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(out)


def pick():
    go([('PICK', PICK, dict(all=START, **STD))]); print('PICK DONE')


if __name__ == '__main__':
    {'ea': ea, 'parity': parity, 'pick': pick}[sys.argv[1]]()
