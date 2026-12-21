"""Merged G7 + G8 EA (EA/USDJPY Range Merged.mq5): compile, parity runs, profile-format runs. Run from AAA EAs/EA store: uv run python "<this>" ea | parity | profile
parity  = $10k, 1% per slot (InpRiskPercent 1, InpSlotRiskFactor 1), 2019-01-01 -> 2026-12-19, Model 4: compare trade for trade with G7_MAIN + G8_MAIN (separate EAs).
profile = Best 1-Step stream format (Best 1-Step 13 Since 2019 2026-12-15/run.py settings): $100k, 0.5% per slot, 2019-01-01 -> 2026-12-15 exclusive, Model 4,
          one run per slot (other slot disabled) so the report's FIFO deal pairing cannot mix the two slots' positions."""
import importlib.util, shutil, subprocess, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('st', H / 'study.py'); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
SRC = H / 'EA/USDJPY Range Merged.mq5'; EX5 = SRC.with_suffix('.ex5')


def ea():
    editor = st.harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-200:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def go(nat, cases, dep, end):
    st.NAT = nat; b = st.harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxUJMerged'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'ujm.ex5')
    for k, inp in cases.items():
        b.CONFIG.update(model=4, end_date=st.dot(end), periods={'all': st.dot('2019-01-01')}, deposit=dep, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxUJMerged', expert_file='ujm.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        for attempt in range(3):
            try: b.run_case('USDJPY', k, 'all'); break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'ea': ea()
    elif a == 'parity': go('native-merged', {'MERGED_PARITY': dict(InpRiskPercent='1.0', InpSlotRiskFactor='1.0')}, 10000, '2026-12-19')
    elif a == 'profile': go('native-profile', {'PROF_G7': dict(InpRiskPercent='0.5', InpSlotRiskFactor='1.0', InpEnableG8='false'),
                                               'PROF_G8': dict(InpRiskPercent='0.5', InpSlotRiskFactor='1.0', InpEnableG7='false')}, 100000, '2026-12-15')
