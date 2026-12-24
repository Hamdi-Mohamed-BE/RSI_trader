"""Firm Profiles 2026-12-24: tester proof of the firm guard rules (firm_rules.py). TEST-ONLY copy of the built firm guard, never installed.
python firm_checks.py build | run | report"""
import gzip, importlib.util, json, os, re, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; LIVE = H.parents[1]; PKG = LIVE / 'Firm Current 12/1-Step/package'; B = LIVE.parent
SC = importlib.util.spec_from_file_location('sc', LIVE / 'Best 1-Step/parity/step-checks/step_checks.py'); SCm = importlib.util.module_from_spec(SC); SC.loader.exec_module(SCm)
VARS = ('FTMOReferenceBalance', 'FTMOStartUtcTime', 'FTMOPhase', 'FTMOInitialBalance', 'FTMO1TargetPercent', 'FTMO1MaxLossPercent', 'FTMO1DailyReservePercent', 'FirmFloorStatic', 'FirmDailyEquityBasis',
        'FirmServerDay', 'FirmBestDayRule', 'FirmMinTradingDays', 'FirmCloseAtTarget', 'FirmDayLatchPercent', 'FirmHardDayClosePercent', 'FirmMaxEntriesPerDay', 'FirmMaxLossesPerDay')
NAME = 'firm-harness'


def build():
    g = H / 'guard'
    if g.exists(): shutil.rmtree(g)
    shutil.copytree(PKG, g); t = (g / 'CalyxFTMOGuard.mqh').read_text(encoding='utf-8')
    t2 = re.sub(r'bool FTMOAccountOK\(\) \{.*?\n\}', 'bool FTMOAccountOK() {   // TEST-ONLY copy: tester allowed, account lock removed\n   return MQLInfoInteger(MQL_TESTER) && FTMOReferenceBalance>0 && FTMOPhase>=1 && FTMOPhase<=3;\n}', t, count=1, flags=re.S)
    t2 = t2.replace('if(r.symbol!=FTMOExpectedSymbol || !TerminalInfoInteger(TERMINAL_CONNECTED))', 'if(r.symbol!=FTMOExpectedSymbol || (!TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER)))')
    for name in VARS:
        t2, n = re.subn(r'^input (\w+)\s+' + name + r'\s*=', r'\1 ' + name + '=', t2, count=1, flags=re.M); assert n == 1, name
    assert t2.count('TEST-ONLY') == 1
    (g / 'CalyxFTMOGuard.mqh').write_text(t2, encoding='utf-8'); shutil.copy2(H / 'FirmHarness.mq5', g / 'FirmHarness.mq5'); SCm.compile_(g / 'FirmHarness.mq5')


def run():
    b = SCm.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    gi = SCm.sets(PKG / 'C12-gold-breakout-ql.set'); gi = {k: v for k, v in gi.items() if k.startswith('FTMO') or k.startswith('InpCalyx') or k.startswith('Firm')}
    gi.update(FTMOAllocationMode='1', FTMOAllocationValue='0.5', FTMORiskCapPercent='0.5', FTMOMinLotMaxMultiple='0', FTMO1FloorStop='false', FTMOExpectedSymbol='XAUUSD', FTMOExpectedServer='TEST',
              FTMOExpectedCurrency='USD', FTMOExpectedLogin='1', FTMOAllowStopOrders='false', FTMOStopOrdersNoChecks='false', FTMOStopOrderMagic='0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false',
              FTMOOpenRiskPercent='0', FTMOTotalRiskMultiple='0', FTMOSymbolRiskMultiple='0', FTMO1BestDayCapPercent='0', FTMO1DailyLossPercent='5.0')
    for k in VARS: gi.pop(k, None)
    SCm.H = H; SCm.one(b, 'XAUUSD', NAME, H / 'guard' / 'FirmHarness.ex5', 'M1', '2026.11.02', '2026.11.05', 1, gi)


def report():
    SCm.H = H; out = []
    for line in SCm.journal(NAME).splitlines():
        m = re.search(r'(CHECK \S+ (PASS|FAIL) \| .*|INSTALL .*|HARNESS DONE|Firm rules: .*|entry \d+ refused.*)$', line)
        if m: out.append(m[1]); print(m[1])
    (H / 'FIRM_CHECKS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': {'build': build, 'run': run, 'report': report}[sys.argv[1]]()
