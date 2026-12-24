"""Run sim30.py (multi-firm, no guard, 0.5%, payouts every 30 days) for profiles A/B/C + the installed current profile, then combos.py. Run with the EA store uv env."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; P = H.parent; B = P.parent
S = {'PA': P / 'INPUTS-PANG.json', 'PB': P / 'INPUTS-PBNG.json', 'PC': P / 'INPUTS-PCNG.json', 'CUR': B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'}   # installed = Donchian INSTEAD of 3WG (first run used ADDNG = Donchian added; moved to wrong-cur-ADD/)
def one(n):
    env = dict(os.environ, VARIANT=f'_{n}', SRCFILE=str(S[n]))
    for a in (['days'], ['run'], ['run', '0.05']): subprocess.run([sys.executable, str(H / 'sim30.py')] + a, cwd=H, env=env, check=True, stdout=subprocess.DEVNULL)
    print('SIM DONE', n, flush=True); return n
with ThreadPoolExecutor(4) as ex: list(ex.map(one, sys.argv[1:] or list(S)))
