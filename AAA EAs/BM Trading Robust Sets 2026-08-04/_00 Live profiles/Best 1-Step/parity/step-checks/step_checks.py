"""CoTrader audit 2026-12-14: tester proof for steps 4, 5 and 7. TEST-ONLY copies, never installed.
GUARD: GuardHarness.mq5 drives the real package guard (account lock -> 'in the tester', install inputs -> variables) through
scripted H1/H3/H4/H5/H7 cases on XAUUSD, Mon 2026-11-02 -> Fri 2026-11-06, Model 1, $100k. Prints CHECK lines.
GBQL: no-guard Gold Breakout wrapper, OLD (package now) vs NEW (audit step 7 retry), each with and without an injected rejection of
the first placement on every M30 bar. Model 4 real ticks, 2026-09-01 -> 2026-12-01, $100k, 0.5%.
python step_checks.py build | run | report"""
import gzip, importlib.util, json, os, re, shutil, subprocess, datetime as dt
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PROF = H.parents[1]; PKG = PROF / '1-Step' / 'package'; NG = PROF.parent / 'Packages' / 'Best1Step'; B = PROF.parents[1]
EDITOR = str(B / '_Backtests/MT5-DMC-20260811/MetaEditor64.exe')
spec = importlib.util.spec_from_file_location('af', PROF / 'audit_fixes.py'); AF = importlib.util.module_from_spec(spec); spec.loader.exec_module(AF)
GB_VARIANTS = {'BASE': (False, False), 'NEW': (True, False), 'OLD-INJ': (False, True), 'NEW-INJ': (True, True)}
INJ_FN = ('bool GBInject() { static datetime fb = 0; datetime b = iTime(_Symbol, _Period, 0); if(b != fb) { fb = b; Print("TEST: injected rejection of the first placement on this bar"); return true; } return false; }   // TEST-ONLY\n')


def compile_(p):
    log = p.with_suffix('.compile.log'); subprocess.run(f'"{EDITOR}" /portable /compile:"{p}" /log:"{log}"', timeout=300)
    b = log.read_bytes(); t = b.decode('utf-16', errors='replace') if b[:2] == b'\xff\xfe' else b.decode(errors='replace')
    r = re.findall(r'\d+ errors?, \d+ warnings?', t); assert r and r[-1].startswith('0 error'), t[-2000:]; print('COMPILED', p.name, r[-1], flush=True)


def build():
    g = H / 'guard'
    if g.exists(): shutil.rmtree(g)
    shutil.copytree(PKG, g)
    t = (g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8')
    t2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy: tester allowed, account lock removed\n   return MQLInfoInteger(MQL_TESTER) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', t, count=1, flags=re.S)
    t2 = t2.replace('if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))', 'if(r.symbol!=FTMOExpectedSymbol || (!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)))')
    t2 = t2.replace('GlobalVariableCheck(FTMOKey("UNCERTAIN")) && TerminalInfoInteger(TERMINAL_CONNECTED)', 'GlobalVariableCheck(FTMOKey("UNCERTAIN")) && (TerminalInfoInteger(TERMINAL_CONNECTED) || MQLInfoInteger(MQL_TESTER))')
    for name in ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance'):
        t2, n = re.subn(r'^input (\w+)\s+' + name + r'\s*=', r'\1 ' + name + '=', t2, count=1, flags=re.M); assert n == 1, name
    assert t2.count('TEST-ONLY') == 1 and 'MQL_TESTER) && !' not in t2
    (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8'); shutil.copy2(H / 'GuardHarness.mq5', g / 'GuardHarness.mq5'); compile_(g / 'GuardHarness.mq5')
    if GUARD_ONLY: return
    src = NG / 'Sources' / 'gbql'
    for tag, (fix, inj) in GB_VARIANTS.items():
        d = H / 'gbql' / tag
        if d.exists(): shutil.rmtree(d)
        shutil.copytree(src, d); shutil.copy2(NG / 'RiskSupport.mqh', d / 'RiskSupport.mqh')
        w = d / 'Calyx Best1Step - gold-breakout-ql.mq5'; wt = w.read_text(encoding='utf-8').replace('#include "../../RiskSupport.mqh"', '#include "RiskSupport.mqh"'); w.unlink()
        s = (d / 'src_b1_gold-breakout-ql.mqh').read_text(encoding='utf-8'); assert 'g_gb_retry' not in s
        if fix: s = AF.patch_gbql(s); assert 'g_gb_retry' in s
        if inj:
            old = 'bool ok = (dir > 0 ? g_trade.BuyStop(v, level'; assert s.count(old) == 2
            s = s.replace(old, 'bool ok = GBInject() ? false : (dir > 0 ? g_trade.BuyStop(v, level'); s = s.replace('void PlaceSide(int dir', INJ_FN + 'void PlaceSide(int dir', 1)
        (d / 'src_b1_gold-breakout-ql.mqh').write_text(s, encoding='utf-8'); p = d / f'gb-{tag}.mq5'; p.write_text(wt, encoding='utf-8'); compile_(p)


def harness():
    s = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); return b


def sets(path): return {k: v for k, v in (l.split('=', 1) for l in path.read_text(encoding='utf-8-sig').splitlines() if '=' in l and not l.startswith(';'))}


def one(b, sym, name, ex5, tf, start, end, model, inp):
    dest = b.TESTER / 'MQL5/Experts/CalyxStepCheck'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(ex5, dest / f'{name}.ex5')
    b.CONFIG.update(model=model, end_date=end, periods={'p': start}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200,
                    period=tf, expert_dir='CalyxStepCheck', expert_file=f'{name}.ex5', controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
    try: b.run_case(sym, name, 'p')
    except SystemExit as x: print('run_case exit', x)
    print('DONE', name, flush=True)


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'
    gi = sets(PKG / 'B1O-gold-breakout-ql.set'); gi = {k: v for k, v in gi.items() if k.startswith('FTMO') or k.startswith('InpCalyx')}
    gi.update(FTMOAllocationMode='1', FTMOAllocationValue='0.5', FTMORiskCapPercent='0.5', FTMOMinLotMaxMultiple='0', FTMO1FloorStop='false', FTMOExpectedSymbol='XAUUSD', FTMOExpectedServer='TEST',
              FTMOExpectedCurrency='USD', FTMOExpectedLogin='1', FTMOAllowStopOrders='false', FTMOStopOrdersNoChecks='false', FTMOStopOrderMagic='0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    for k in ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance'): gi.pop(k, None)
    one(b, 'XAUUSD', HNAME, H / 'guard' / 'GuardHarness.ex5', 'M1', '2026.11.02', '2026.11.07', 1, gi)
    if GUARD_ONLY: return
    gb = sets(NG / 'Sets' / 'gold-breakout-ql.set'); gb['InpPortfolioPercent'] = '0.5'
    for tag in GB_VARIANTS: one(b, 'XAUUSD', f'gb-{tag}', H / 'gbql' / tag / f'gb-{tag}.ex5', 'M30', '2026.09.01', '2026.12.01', 4, gb)


def journal(name):
    for p in (H / 'native').glob(f'nw-*-{name}-p/journal.txt.gz'): return gzip.open(p, 'rt', encoding='utf-8', errors='replace').read()
    return ''


def trades(name):
    for p in (H / 'native').glob(f'nw-*-{name}-p/trades.json.gz'): return json.loads(gzip.open(p, 'rt').read())
    return None


def report():
    out = {'guard': [], 'gbql': {}}
    for line in journal(HNAME).splitlines():
        m = re.search(r'(CHECK \S+ (PASS|FAIL) \| .*|Calyx guard .*|INSTALL .*|HARNESS DONE)$', line)
        if m: out['guard'].append(m[1]); print(m[1])
    if GUARD_ONLY:
        (H / 'STEP_CHECKS_GUARD2.json').write_text(json.dumps(out['guard'], indent=1), encoding='utf-8'); return
    for tag in GB_VARIANTS:
        t = trades(f'gb-{tag}'); j = journal(f'gb-{tag}')
        if t is None: out['gbql'][tag] = 'no run'; continue
        out['gbql'][tag] = dict(trades=len(t), net=round(sum(x['net_profit'] for x in t), 2), injected=j.count('TEST: injected'), rejected_retry=j.count('retrying within this bar'),
                                market_kept=j.count('setup kept after a rejected order'), opens=[x['open_time'] for x in t])
        print(tag, {k: v for k, v in out['gbql'][tag].items() if k != 'opens'})
    base = set(out['gbql'].get('BASE', {}).get('opens', []) or [])
    for tag in ('NEW', 'OLD-INJ', 'NEW-INJ'):
        r = out['gbql'].get(tag)
        if isinstance(r, dict): r['same_open_time_as_BASE'] = len(base & set(r['opens'])); print(tag, 'same opens as BASE', r['same_open_time_as_BASE'], 'of', len(base))
    (H / 'STEP_CHECKS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    import sys; GUARD_ONLY = len(sys.argv) > 2 and sys.argv[2] == 'guard'; HNAME = 'guard-harness2' if GUARD_ONLY else 'guard-harness'; {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
