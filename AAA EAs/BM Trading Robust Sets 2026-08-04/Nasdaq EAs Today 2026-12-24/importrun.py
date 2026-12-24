"""Import USTEC_M1_S7.bin as USTEC.dks7 in the ISOLATED tester terminal (ImportNQS7 script), then wait until it has exited."""
import importlib.util, subprocess, time
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('r', H / 'run.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
b = R.harness(); assert not b.isolated_running(), 'tester busy'
subprocess.Popen([str(b.TESTER / 'terminal64.exe'), '/portable', '/config:import_nqs7.ini'], cwd=str(b.TESTER)); time.sleep(20)
t0 = time.time()
while b.isolated_running() and time.time() - t0 < 900: time.sleep(5)
log = sorted((b.TESTER / 'MQL5/Logs').glob('*.log'))[-1]; raw = log.read_bytes(); txt = raw.decode('utf-16' if raw[:2] == b'\xff\xfe' else 'utf-8', 'ignore')
print('\n'.join(l for l in txt.splitlines() if 'CALYX_NQS7' in l)[-600:])
