"""2026-12-30 TEST-ONLY: tester proof of the FTMO gap-trading block (Best 1-Step/gap_block.py). The real Best Plus 16 guard (Firm Best Plus 16/1-Step/package) + gap_block.py,
with the test-only edits of fit-check/fit_check.py (tester allowed, install inputs -> variables). XAUUSD Model 1, Mon 2026-11-02, $100k.
python gap_check.py build | run | report   (run from AAA EAs/EA store with uv)"""
import importlib.util, json, re, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B1 = H.parents[1]; LP = B1.parent; PKG = LP / 'Firm Best Plus 16/1-Step/package'
s = importlib.util.spec_from_file_location('sc', H.parent / 'step-checks/step_checks.py'); SC = importlib.util.module_from_spec(s); s.loader.exec_module(SC)
s = importlib.util.spec_from_file_location('gb', B1 / 'gap_block.py'); GB = importlib.util.module_from_spec(s); s.loader.exec_module(GB)


def build():
    g = H / 'guard'
    if g.exists(): shutil.rmtree(g)
    g.mkdir(); [shutil.copy2(p, g / p.name) for p in PKG.glob('*.mqh')]
    t = GB.guard((g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8'))
    t2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy: tester allowed, account lock removed\n   return MQLInfoInteger(MQL_TESTER) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', t, count=1, flags=re.S)
    assert t2 != t
    t2 = t2.replace('if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))', 'if(r.symbol!=FTMOExpectedSymbol || (!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)))')
    t2 = t2.replace('GlobalVariableCheck(FTMOKey("UNCERTAIN")) && TerminalInfoInteger(TERMINAL_CONNECTED)', 'GlobalVariableCheck(FTMOKey("UNCERTAIN")) && (TerminalInfoInteger(TERMINAL_CONNECTED) || MQLInfoInteger(MQL_TESTER))')
    for name in ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance', 'FTMOGapBlock', 'FTMOAllowStopOrders', 'FTMOStopOrdersNoChecks', 'FTMOStopOrderMagic'):
        t2, n = re.subn(r'^input (\w+)\s+' + name + r'\s*=', r'\1 ' + name + '=', t2, count=1, flags=re.M); assert n == 1, name
    (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8'); shutil.copy2(H / 'GapHarness.mq5', g / 'GapHarness.mq5'); SC.compile_(g / 'GapHarness.mq5')


def run():
    b = SC.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    st = LP / 'Firm Best Plus 16/1-Step/Sets'; gi = {k: v for k, v in SC.sets(next(st.glob('*range-breakout-gold*'))).items() if k.startswith('FTMO') or k.startswith('Firm')}
    for k in ('FTMOGapBlock', 'FTMOAllowStopOrders', 'FTMOStopOrdersNoChecks', 'FTMOStopOrderMagic', 'FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance'): gi.pop(k, None)
    gi.update(FTMOExpectedLogin='0', FTMOExpectedServer='', FTMOExpectedSymbol='XAUUSD', FTMOShrinkToFit='false', FirmMaxEntriesPerDay='0', FirmMaxLossesPerDay='0')
    SC.one(b, 'XAUUSD', 'gap-harness', H / 'guard' / 'GapHarness.ex5', 'M1', '2026.11.02', '2026.11.04', 1, gi)


def report():
    import gzip
    t = gzip.open(H / 'native/nw-XAUUSD-gap-harness-p/journal.txt.gz').read().decode('utf-8', 'replace'); lines = []
    for m in re.finditer(r'((?:CHECK \S+ (?:PASS|FAIL) \| |HARNESS DONE).*)$', t, re.M):
        if m[1].strip() not in lines: lines.append(m[1].strip())   # journal holds the agent + tester logs (same lines twice)
    # note: run_nw flags inputs_applied=False for this harness (the report lists only the guard inputs the harness kept as inputs); the CHECK lines are the evidence
    (H / 'GAP_CHECK.json').write_text(json.dumps(lines, indent=1), encoding='utf-8'); print('\n'.join(lines))


if __name__ == '__main__': {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
