"""Native Model 4 confirmation (PLAN.md). Run from AAA EAs/EA store: uv run python "<this>" ea | parity | pick | compare
parity: v1.10 with defaults = v1.00 MAIN 3y (raw study native-m4) trade for trade.
pick:   the frozen pick, 2019-01-01 -> 2026-11-28 (stage 6 ledger) + the standard 6m / 1y / 3y / 5y windows."""
import gzip, importlib.util, json, os, shutil, subprocess, sys, time
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent
SRC = H / ("EA/Gold Breakout QL v120.mq5" if os.environ.get("GBQL_V") == "120" else "EA/Gold Breakout QL v110.mq5"); EX5 = SRC.with_suffix('.ex5'); SYM = 'XAUUSD'; END = '2026-11-28'
RAWN = PACKAGE / 'Gold Breakout QuantLaunch Raw 2026-12-03/native-m4'
PICK = dict(InpChannelBars='300', InpDirBars='288', InpStopATR='5.0', InpTargetATR='12.5', InpTrailATR='2.5', InpTrailMode='1', InpSide='1', InpD1Trend='true',
            InpMaxPerDay='3')   # FINAL.json pick: M30, channel 150 h, direction 144 h, stop 5 ATR, target 2.5 R = 12.5 ATR, trail 2.5 ATR, long only, D1 trend, max 3 a day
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
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxGoldBreakoutQL'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'gbql110.ex5')
    for name, inputs, periods in cases:
        b.CONFIG.update(model=4, end_date=dot(END), periods={k: dot(v) for k, v in periods.items()}, deposit=100000, currency='USD', execution_delay_ms=150,
                        profile='Calyx Research Empty', timeout_seconds=21600, period='M30', expert_dir='CalyxGoldBreakoutQL', expert_file='gbql110.ex5', controls={},
                        common_inputs={}, variants={name: {'label': name, 'inputs': inputs}})
        for w in periods:
            for attempt in range(3):
                try: b.run_case(SYM, name, w); break
                except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', name, w, flush=True); time.sleep(60)


def parity():
    go([('DEFAULT', {}, {'3y': '2023-11-28'})])
    key = lambda t: (t['open_time'], t['side'], t['volume'], round(t['open_price'], 3), t['close_time'], round(t['close_price'], 3), round(t['net_profit'], 2))
    a = [key(t) for t in json.loads(gzip.open(RAWN / 'nw-XAUUSD-MAIN-3y/trades.json.gz').read())]
    b = [key(t) for t in json.loads(gzip.open(H / 'native/nw-XAUUSD-DEFAULT-3y/trades.json.gz').read())]
    out = dict(v100_trades=len(a), v110_trades=len(b), identical=a == b, first_diff=next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None))
    (H / 'EA_PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(out)


def pick():
    go([('PICK', PICK, {'all': '2019-01-01'}), ('PICK', PICK, {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28'})])
    print('PICK DONE')


def raw():
    go([('RAW', {}, {'all': '2019-01-01'})]); print('RAW DONE')   # owner 2026-12-03: prop run on A (pick) and C (raw); v1.10 defaults = v1.00 (EA_PARITY.json)


def v120():
    """Best 1-Step live build (owner 2026-12-03 "add A to the best 1-step profile"). Run with GBQL_V=120. 3y window vs the v1.10 PICK 3y ledger:
    V120 defaults (must be identical), D1 from UTC-day bars (must be identical on the UTC tester), virtual stop (market entry at the level)."""
    assert os.environ.get('GBQL_V') == '120'
    w = {'3y': '2023-11-28'}
    go([('V120', PICK, w), ('V120D1', dict(PICK, InpD1FromBars='true'), w), ('V120VS', dict(PICK, InpVirtualStop='true'), w)]); print('V120 DONE')


def v120_report():
    key = lambda t: (t['open_time'], t['side'], t['volume'], round(t['open_price'], 3), t['close_time'], round(t['close_price'], 3), round(t['net_profit'], 2))
    L = lambda n: sorted(json.loads(gzip.open(H / f'native/nw-XAUUSD-{n}-3y/trades.json.gz').read()), key=lambda t: t['open_time'])
    base = L('PICK'); out = dict(pick_v110=dict(trades=len(base), net=round(sum(t['net_profit'] for t in base), 2)))
    for n in ('V120', 'V120D1', 'V120VS'):
        x = L(n); day = lambda T: {(t['open_time'][:13], t['side']) for t in T}
        out[n] = dict(trades=len(x), net=round(sum(t['net_profit'] for t in x), 2), identical=[key(t) for t in x] == [key(t) for t in base],
                      same_hour_side_pct=round(100 * len(day(x) & day(base)) / max(1, len(day(base))), 1),
                      mean_entry_diff=round(sum(abs(a['open_price'] - b['open_price']) for a, b in zip(x, base) if a['open_time'][:13] == b['open_time'][:13]) / max(1, len(x)), 3))
    (H / 'V120_PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'ea': ea, 'parity': parity, 'pick': pick, 'raw': raw, 'v120': v120, 'v120_report': v120_report}[sys.argv[1]]()
