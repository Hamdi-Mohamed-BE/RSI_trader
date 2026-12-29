"""2026-12-29: native parity of the LIVE NightFollow B source (EA/Gold NightFollow B Live.mq5, InpServerUtcOffsetHours 0 on the UTC custom symbol) vs the stage B research run
(stageB/native, research EA InpTrailATR 1 / InpTrailStartR 0.5). Same symbol / dates / delay; sizes differ by design (live = 0.5% of balance, research = 0.1 lot) -> compare entry / exit times, sides, prices.
Run from AAA EAs/EA store: uv run python "<this>" run | check -> PARITY_LIVE.json"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; O = H.parent; B = O.parent; EX5 = O / 'EA/Gold NightFollow B Live.ex5'
def run():
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxNightFollowLive'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'nightfollowlive.ex5')
    b.CONFIG.update(model=1, end_date='2026.12.29', periods={'all': '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200,
                    period='M1', expert_dir='CalyxNightFollowLive', expert_file='nightfollowlive.ex5', controls={}, common_inputs={}, variants={'LIVE': {'label': 'LIVE', 'inputs': {'InpRiskPercent': '0.5'}}})
    b.run_case('XAUUSD.ftm2', 'LIVE', 'all'); print('RUN DONE')
def check():
    L = json.loads(gzip.open(H / 'native/nw-XAUUSD.ftm2-LIVE-all/trades.json.gz').read()); R = json.loads(gzip.open(O / 'stageB/native/nw-XAUUSD.ftm2-MAIN-all/trades.json.gz').read())
    k = lambda t: (t['open_time'], t['side'], t['close_time'], round(t['open_price'], 2), round(t['close_price'], 2))
    a, b = [k(t) for t in L], [k(t) for t in R]; same = sum(x == y for x, y in zip(a, b))
    out = dict(live_trades=len(L), research_trades=len(R), identical_in_order=same, first_diff=next(([x, y] for x, y in zip(a, b) if x != y), None))
    (H / 'PARITY_LIVE.json').write_text(json.dumps(out, indent=1)); print(out)
PKG = B / '_00 Live profiles/Packages/Best1Step'
def runpkg():   # 2026-12-29: the no-guard package wrapper (RiskSupport + CNO shim) with its SET, 0.5% of balance
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxNightFollowPkg'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(PKG / 'Experts/Calyx Best1Step - gold-nightfollow-b.ex5', dest / 'nightfollowpkg.ex5')
    inp = dict(l.split('=', 1) for l in (PKG / 'Sets/gold-nightfollow-b.set').read_text().splitlines() if '=' in l)
    b.CONFIG.update(model=1, end_date='2026.12.29', periods={'all': '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200,
                    period='M1', expert_dir='CalyxNightFollowPkg', expert_file='nightfollowpkg.ex5', controls={}, common_inputs={}, variants={'PKG': {'label': 'PKG', 'inputs': inp}})
    b.run_case('XAUUSD.ftm2', 'PKG', 'all'); print('RUN DONE')
def checkpkg():
    L = json.loads(gzip.open(H / 'native/nw-XAUUSD.ftm2-PKG-all/trades.json.gz').read()); R = json.loads(gzip.open(H / 'native/nw-XAUUSD.ftm2-LIVE-all/trades.json.gz').read())
    k = lambda t: (t['open_time'], t['side'], t['close_time'], round(t['open_price'], 2), round(t['close_price'], 2))
    a, b = [k(t) for t in L], [k(t) for t in R]; same = sum(x == y for x, y in zip(a, b)); vol = sum(abs(x['volume'] - y['volume']) < 1e-9 for x, y in zip(L, R))
    out = dict(package_trades=len(L), live_source_trades=len(R), identical_in_order=same, same_volume=vol, first_diff=next(([x, y] for x, y in zip(a, b) if x != y), None))
    (H / 'PARITY_PACKAGE.json').write_text(json.dumps(out, indent=1)); print(out)
if __name__ == '__main__': {'run': run, 'check': check, 'runpkg': runpkg, 'checkpkg': checkpkg}[sys.argv[1]]()
