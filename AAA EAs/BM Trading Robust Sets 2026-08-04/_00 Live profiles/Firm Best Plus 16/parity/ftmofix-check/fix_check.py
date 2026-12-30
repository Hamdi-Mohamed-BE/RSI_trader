"""2026-12-30 TEST-ONLY: tester proof of the Best Plus 16 three FTMO 2-Step fixes (news block, latches, target margin + resume) on no-check stop orders. Real guard from ../../1-Step/package
(test-only patches as Best 1-Step/parity/oco-check). XAUUSD Model 1, Mon 2026-11-02, $100k. python pair_check.py build | run | report"""
import importlib.util, json, re, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; PROF = H.parents[1]; PKG = PROF / '1-Step' / 'package'
OC = H.parents[2] / 'Best 1-Step/parity/oco-check'
s = importlib.util.spec_from_file_location('sc', OC.parent / 'step-checks/step_checks.py'); SC = importlib.util.module_from_spec(s); s.loader.exec_module(SC)


def build():
    g = H / 'guard'
    if g.exists(): shutil.rmtree(g)
    shutil.copytree(PKG, g); t = (g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8'); assert 'fix 3' in t
    t2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy\n   return MQLInfoInteger(MQL_TESTER) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', t, count=1, flags=re.S)
    for name in ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance', 'FTMOAllowStopOrders', 'FTMOStopOrdersNoChecks', 'FirmMinTradingDays', 'FirmBestDayRule', 'FTMO1TargetPercent', 'FirmCloseAtTarget', 'FirmTargetMarginPercent'):
        t2, n = re.subn(r'^input (\w+)\s+' + name + r'\s*=', r'\1 ' + name + '=', t2, count=1, flags=re.M); assert n == 1, name
    (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8')
    n = (g / 'CalyxNoOpposite.mqh').read_text(encoding='utf-8'); n2, k = re.subn(r'^input bool InpCalyxNewsBlock=', 'bool InpCalyxNewsBlock=', n, count=1, flags=re.M); assert k == 1; (g / 'CalyxNoOpposite.mqh').write_text(n2, encoding='utf-8')
    t2 = (g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8'); t2 = t2.replace('datetime firm_close_try', 'datetime firm_close_try') ; (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8'); shutil.copy2(H / 'FixHarness.mq5', g / 'FixHarness.mq5'); SC.compile_(g / 'FixHarness.mq5')


def run():
    b = SC.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    st = next((PROF / '1-Step' / 'Sets').glob('*gold-breakout-ql*'))
    gi = {k: v for k, v in SC.sets(st).items() if k.startswith('FTMO')}
    gi.update(FTMOExpectedLogin='0', FTMOExpectedServer='', FTMOExpectedSymbol='XAUUSD', FTMOSymbolRiskMultiple='3')
    SC.one(b, 'XAUUSD', 'fix-harness', H / 'guard' / 'FixHarness.ex5', 'M1', '2026.11.02', '2026.11.04', 1, gi)


def report():
    lines = []
    for p in (H / 'native').rglob('*'):
        if p.is_file() and p.suffix in ('.log', '.txt', '.gz'):
            b = p.read_bytes()
            if p.suffix == '.gz': import gzip; b = gzip.decompress(b)
            t = b.decode('utf-16', errors='replace') if b[:2] == b'\xff\xfe' else b.decode(errors='replace')
            lines += [m[1] for m in re.finditer(r'((?:CHECK \S+ (?:PASS|FAIL) \| |SETUP |HARNESS DONE).*)$', t, re.M)]
    lines = list(dict.fromkeys(lines)); (H / 'FIX_CHECK.json').write_text(json.dumps(lines, indent=1), encoding='utf-8'); print('\n'.join(lines))


if __name__ == '__main__': {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
