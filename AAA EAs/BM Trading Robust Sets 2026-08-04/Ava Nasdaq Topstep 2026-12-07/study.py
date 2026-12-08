"""Owner 2026-12-07: "go ahead with the Nasdaq bots on Ava. find raw results and best risk management approach on prop firms like topstep and show me
pass rate etc per BOT" + "restart only nasdaq bots for now, redo all from 0".

Data: Ava demo CME continuous E-mini Nasdaq-100 ENQc1 ($20 / point, tick 0.25 = $5, 1-contract minimum), isolated tester copy
_Backtests/MT5-Ava-Futures-20260909 ONLY (never the live Ava terminal or its profile). Server clock = UTC (export.py / CLOCK in README:
cash-open volume spike 13:30 UTC in summer, 14:30 UTC in December; server time = UTC now), so every EA runs unchanged with offset 0.
EAs = the UNDERLYING strategy EX5s the Best 1-Step package wrappers were tested against (the wrappers refuse a netting account: "account is not
hedging"; Ava demo is netting): production Nasdaq 5M REPLACE (Carry Replace Deployment 2026-11-09, sha 2488443f62a8), ONB = Video Ideas Raw EA
(strategy 4), Morning Momentum = Twin Continuation Research EA (InpSwing=false), US100 Selective ORB V3 = US100 Selective ORB Research 2026-08-21
EA (FULL_ITEMS). Inputs = the package inputs (Packages/Best1Step, BEST1STEP-20261204B-NOGUARD) without the wrapper-only keys, InpRiskPercent 1.0. Owner 2026-12-07: $50,000 test account, FIXED 1 contract per trade (all four EAs round size UP to the broker minimum, so no signal is skipped for size).
Native MODEL 1 (1-minute OHLC from the hcc bars), 150 ms: real NQ ticks are ~300 MB / month (~20 GB for 5 y) vs 12.8 GB free on C:
(2026-12-07). Model 4 vs Model 1 check per bot on 2026-11-02 -> 2026-12-05 (the two tick months already downloaded): `check`. Nasdaq 5M also run with a 15:55 NY = 14:55 CT session close (InpCloseAtSessionEnd) = the
Topstep-compliant version; the other three bots are already flat before 15:10 CT.
Run from AAA EAs/EA store:  uv run python "<this>" probe | run"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
AVA = B / '_Backtests/MT5-Ava-Futures-20260909'
START, END = '2021-03-01', '2026-12-05'
SRC = {'nasdaq-5m-candle-momentum': B / 'Nasdaq 5M Carry Replace Deployment 2026-11-09/EA/Nasdaq 5M DI Wide ATR EA.mq5',
       'overnight-bias-orb': B / 'Video ORB VWAP Ideas Raw 2026-11-09/EA/Video Ideas Raw EA.mq5',
       'morning-momentum': B / 'Twin Continuation Raw 2026-12-04/EA/Twin Continuation Research EA.mq5',
       'us100-selective-orb-v3': B / 'US100 Selective ORB Research 2026-08-21/EA/US100 Selective ORB Retest EA.mq5'}
EA = H / 'EA'; BASE = {k: EA / f'Ava Tick {k}.ex5' for k in SRC}
# The only change in the research copies (2026-12-07): exchange-executed futures reject prices that are not a multiple of the tick size
# ("invalid stops", ENQc1 tick 0.25); every order price / SL / TP / stop-limit is rounded to the nearest tick before OrderSend (CTrade included).
# Owner 2026-12-07 "no need to risk 1% ... just use 1 micro contract or 1 contract of whatever is valid": every OPENING order (no position ticket)
# is sent at the broker minimum = 1 ENQc1 contract (Ava has no micro history); closes keep the position volume. 1 MNQ = 1/10 of the NQ P&L.
TICK_HDR = '''// ===== RESEARCH COPY 2026-12-07 (Ava Nasdaq Topstep): round every order price to the symbol tick size. NEVER attach to a live chart. =====
double CalyxTickRound(const string sym,const double p)
  {
   double ts=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE); int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   if(p<=0.0 || ts<=0.0) return p;
   return NormalizeDouble(MathRound(p/ts)*ts,dg);
  }
bool CalyxTickOrderSend(const MqlTradeRequest &q,MqlTradeResult &res)
  {
   MqlTradeRequest r=q; string s=(r.symbol=="" ? _Symbol : r.symbol);
   if((r.action==TRADE_ACTION_DEAL || r.action==TRADE_ACTION_PENDING) && r.position==0)   // owner 2026-12-07: "just use 1 micro contract or 1 contract"
      r.volume=SymbolInfoDouble(s,SYMBOL_VOLUME_MIN);
   r.price=CalyxTickRound(s,r.price); r.sl=CalyxTickRound(s,r.sl); r.tp=CalyxTickRound(s,r.tp); r.stoplimit=CalyxTickRound(s,r.stoplimit);
   if(r.action==TRADE_ACTION_SLTP && r.position>0 && PositionSelectByTicket(r.position)
      && MathAbs(PositionGetDouble(POSITION_SL)-r.sl)<1e-9 && MathAbs(PositionGetDouble(POSITION_TP)-r.tp)<1e-9)
     { ZeroMemory(res); res.retcode=TRADE_RETCODE_DONE; return true; }   // the rounded stop equals the current one: nothing to change
   return OrderSend(r,res);
  }
#define OrderSend CalyxTickOrderSend
'''


def build():
    import hashlib, subprocess, time
    EA.mkdir(exist_ok=True); b = harness('probe')
    for n in ('SafeRegimeFilter.mqh', 'DynamicTrailingSessionFilter.mqh'): shutil.copy2(SRC['nasdaq-5m-candle-momentum'].parent / n, EA / n)
    info = {}
    for k, src in SRC.items():
        s = src.read_text(encoding='utf-8'); i = s.index('#include <Trade/Trade.mqh>'); assert s.count('#include <Trade/Trade.mqh>') == 1
        dst = EA / f'Ava Tick {k}.mq5'; dst.write_text(s[:i] + TICK_HDR + s[i:], encoding='utf-8')
        log = dst.with_suffix('.compile.log'); started = time.time()
        subprocess.run(f'"{AVA / "MetaEditor64.exe"}" /portable /compile:"{dst}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
        r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith(bytes([255, 254])) else 'utf-8-sig'); assert '0 errors' in txt, txt[-1500:]
        assert dst.with_suffix('.ex5').stat().st_mtime >= started - 2
        info[k] = dict(source=str(src), source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(), copy_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
                       ex5_sha256=hashlib.sha256(dst.with_suffix('.ex5').read_bytes()).hexdigest(), compile=txt.strip().splitlines()[-1])
    (H / 'BUILD.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))
TF = {5: 'M5', 10: 'M10', 15: 'M15'}
FLAT = {'InpCloseAtSessionEnd': 'true', 'InpCloseHourNY': '15', 'InpCloseMinuteNY': '55'}   # 16:05 NY failed: Ava ENQc1 trading ends 21:00 UTC (first runs in native-INVALID-flat1605/)
CASES = [('NAS_OFF', 'nasdaq-5m-candle-momentum', {}), ('NAS_ON', 'nasdaq-5m-candle-momentum', {'InpRequireDIAgreement': 'true'}),
         ('NAS_OFF_FLAT', 'nasdaq-5m-candle-momentum', FLAT), ('NAS_ON_FLAT', 'nasdaq-5m-candle-momentum', dict(FLAT, InpRequireDIAgreement='true')),
         ('ONB', 'overnight-bias-orb', {}), ('MOM', 'morning-momentum', {}), ('SELV3', 'us100-selective-orb-v3', {})]


def harness(out='native'):
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / out; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True)
    b.TESTER = AVA; b.REPORT_DIR = AVA / 'reports' / 'calyx-no-wick'   # harness writes Report=reports\calyx-no-wick\<case>.htm
    b.CONFIG.update(login=100057610, server='Ava-Demo 1-MT5', leverage='1:2000', profile='Default')
    return b


def one(b, name, key, extra, period, start, end, model=1):
    pk = json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig')); dest = AVA / 'MQL5/Experts/CalyxAvaNasdaq'; dest.mkdir(parents=True, exist_ok=True)
    if (b.OUT / f'nw-ENQc1-{name}-{period}' / 'trades.json.gz').exists(): return
    e = next(x for x in pk['entries'] if x['key'] == key); fn = key + '.ex5'; shutil.copy2(BASE[key], dest / fn)
    inputs = {k: v for k, v in e['inputs'].items() if not k.startswith(('InpPortfolio', 'InpCalyx'))}; inputs.update(InpRiskPercent='1.0', **extra)
    b.CONFIG.update(model=model, end_date=end.replace('-', '.'), periods={period: start.replace('-', '.')}, deposit=50_000, currency='USD', execution_delay_ms=150,
                    timeout_seconds=6 * 3600, period=TF[int(e['period'])], expert_dir='CalyxAvaNasdaq', expert_file=fn, controls={}, common_inputs={},
                    variants={name: {'label': name, 'inputs': inputs}})
    b.run_case('ENQc1', name, period); print('DONE', name, period, flush=True)


def probe():
    b = harness('probe'); assert not b.isolated_running(), 'Tester is occupied'
    one(b, 'NAS_OFF', 'nasdaq-5m-candle-momentum', {}, '6m', '2026-06-01', END)


def check():
    for model in (4, 1):
        b = harness(f'check-m{model}'); assert not b.isolated_running(), 'Tester is occupied'
        for name, key, extra in CASES: one(b, name, key, extra, 'nov', '2026-11-02', END, model)
    print('CHECK DONE', flush=True)


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'
    for name, key, extra in CASES: one(b, name, key, extra, 'all', START, END)
    print('RUN DONE', flush=True)


if __name__ == '__main__':
    {'build': build, 'probe': probe, 'check': check, 'run': run}[sys.argv[1]]()
