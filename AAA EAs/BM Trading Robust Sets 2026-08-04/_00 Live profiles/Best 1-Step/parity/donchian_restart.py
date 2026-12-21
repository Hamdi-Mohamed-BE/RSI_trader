"""2026-12-21 test of the live-only restart rule of the Gold Donchian Scalper (donchian.py RebuildArm): a tester copy keeps the real armed state while trading and every 97 M1 bars rebuilds it from the
price bars, as after an MT5 restart. Expected: the same state, except where the running EA knows something the bars cannot (counted by type). Test copy only, never installed.
Run from AAA EAs/EA store after parity_donchian.py: uv run python "<this>" """
import gzip, importlib.util, json, re, shutil, subprocess
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('pd_', H / 'parity_donchian.py'); P = importlib.util.module_from_spec(s); s.loader.exec_module(P); b = P.b
s = importlib.util.spec_from_file_location('dc_', H.parent / 'donchian.py'); DC = importlib.util.module_from_spec(s); s.loader.exec_module(DC)
t = DC.text(False).replace('#include "FTMO_Trade.mqh"', '#include <Trade/Trade.mqh>')
t = DC.sub1(t, 'void OnTick()\n', 'int g_n = 0;\nvoid OnTick()\n')
end = '   else g_failS = 0;'; assert t.count(end) == 1
t = t.replace(end, end + '''
   if(++g_n % 97 == 0)
     { bool aL = g_armL, aS = g_armS; ulong q; bool pL = SlotPosition("L", q), pS = SlotPosition("S", q);
       if(RebuildArm()) PrintFormat("RST L=%d%d S=%d%d posL=%d posS=%d", aL && !pL, g_armL && !pL, aS && !pS, g_armS && !pS, pL, pS); else Print("RST not ready");
       g_armL = aL; g_armS = aS; }''')
d = H / 'restart-test'; d.mkdir(exist_ok=True); src = d / 'DCS Restart Test.mq5'; src.write_text(t, encoding='utf-8')
subprocess.run(f'"{b.TESTER / "MetaEditor64.exe"}" /compile:"{src}" /log:"{src.with_suffix(".log")}"', check=False); print(src.with_suffix('.log').read_text(encoding='utf-16').strip().splitlines()[-1])
dest = b.TESTER / 'MQL5/Experts/CalyxB1Donchian'; shutil.copy2(src.with_suffix('.ex5'), dest / 'restart.ex5'); assert not b.isolated_running()
b.OUT = d / 'native'; b.OUT.mkdir(exist_ok=True); b.STATUS = b.OUT / 'status.json'
b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2024.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200, period='M1', expert_dir='CalyxB1Donchian',
                expert_file='restart.ex5', controls={}, common_inputs={}, variants={'RST': {'label': 'RST', 'inputs': DC.inputs()}})
try: b.run_case('XAUUSD', 'RST', 'p')
except SystemExit as x: print('exit', x)
j = gzip.open(b.OUT / 'nw-XAUUSD-RST-p/journal.txt.gz', 'rt', encoding='utf-8', errors='replace').read()
c = Counter(); bad = []
for m in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+RST L=(\d)(\d) S=(\d)(\d)', j):
    for side, x, y in (('L', m[2], m[3]), ('S', m[4], m[5])):
        c['same' if x == y else f'{side} running={x} rebuilt={y}'] += 1
        if x != y: bad.append((m[1], side, x, y))
c['not ready'] = len(re.findall('RST not ready', j)); out = dict(counts=dict(c), first_differences=bad[:20]); (H / 'DONCHIAN_RESTART.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out)[:1500])
