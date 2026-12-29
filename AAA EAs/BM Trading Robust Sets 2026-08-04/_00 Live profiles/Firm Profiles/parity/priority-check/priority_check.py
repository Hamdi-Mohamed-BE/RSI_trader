"""2026-12-24 TEST-ONLY: tester proof of the Gold Breakout pair-counts-once guard rule (priority_close.py). Real Best 1-Step guard from 1-Step/package (same test-only patches as
step-checks/step_checks.py: tester allowed, install inputs -> variables, FTMOOcoPairMagic -> variable). XAUUSD Model 1, Mon 2026-11-02, $100k. python oco_check.py build | run | report"""
import importlib.util, json, re, shutil, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; PROF = H.parents[2] / 'Firm Steady 12'; PKG = PROF / '1-Step' / 'package'; B = H.parents[3]
s = importlib.util.spec_from_file_location('sc', H.parents[2] / 'Best 1-Step/parity/step-checks/step_checks.py'); SC = importlib.util.module_from_spec(s); s.loader.exec_module(SC)


def build():
    g = H / 'guard'
    if g.exists(): shutil.rmtree(g)
    shutil.copytree(PKG, g); t = (g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8'); assert 'FTMOPriorityClose' in t
    t2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy: tester allowed, account lock removed\n   return MQLInfoInteger(MQL_TESTER) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', t, count=1, flags=re.S)
    t2 = t2.replace('if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))', 'if(r.symbol!=FTMOExpectedSymbol || (!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)))')
    t2 = t2.replace('GlobalVariableCheck(FTMOKey("UNCERTAIN")) && TerminalInfoInteger(TERMINAL_CONNECTED)', 'GlobalVariableCheck(FTMOKey("UNCERTAIN")) && (TerminalInfoInteger(TERMINAL_CONNECTED) || MQLInfoInteger(MQL_TESTER))')
    for name in ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance', 'FTMOShrinkToFit', 'FTMOSymbolRiskPercent', 'FTMOPriorityClose', 'FTMOPriorityRanks', 'FTMOPriorityMinR', 'FTMOPriorityTriggerMin'):
        t2, n = re.subn(r'^input (\w+)\s+' + name + r'\s*=', r'\1 ' + name + '=', t2, count=1, flags=re.M); assert n == 1, name
    (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8'); shutil.copy2(H / 'PriorityHarness.mq5', g / 'PriorityHarness.mq5'); SC.compile_(g / 'PriorityHarness.mq5')


def run():
    b = SC.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    gi = {k: v for k, v in SC.sets(PROF / '1-Step' / 'Sets' / next(p.name for p in (PROF / '1-Step' / 'Sets').glob('*xau-rsi-vwap*'))).items() if k.startswith('FTMO')}
    gi.update(FTMOExpectedLogin='0', FTMOExpectedServer='', FTMOExpectedSymbol='XAUUSD')
    SC.one(b, 'XAUUSD', 'priority-harness', H / 'guard' / 'PriorityHarness.ex5', 'M1', '2026.11.02', '2026.11.04', 1, gi)


def report():
    logs = sorted((H / 'native').rglob('*.log')) + sorted((SC.harness().TESTER / 'Tester').glob('Agent-*/logs/*.log'))
    lines = []
    for p in (H / 'native').rglob('*'):
        if p.is_file() and p.suffix in ('.log', '.txt'):
            b = p.read_bytes(); t = b.decode('utf-16', errors='replace') if b[:2] == b'\xff\xfe' else b.decode(errors='replace')
            lines += [m[1] for m in re.finditer(r'((?:CHECK \S+ (?:PASS|FAIL) \| |SETUP |HARNESS DONE|OLD rule).*)$', t, re.M)]
    (H / 'PRIORITY_CHECK.json').write_text(json.dumps(lines, indent=1), encoding='utf-8'); print('\n'.join(lines))


if __name__ == '__main__': {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
