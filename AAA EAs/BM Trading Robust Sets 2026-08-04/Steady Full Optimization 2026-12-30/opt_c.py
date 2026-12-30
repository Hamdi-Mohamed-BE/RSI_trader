"""Addendum C: opt.py procedure unchanged, USDJPY spread-repaired data -> spfix/. uv run --with numpy --with numba --with matplotlib python "<this>" """
import importlib.util, shutil, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; SUB = H / 'spfix'; (SUB / 'native').mkdir(parents=True, exist_ok=True)
SRC = H.parent / 'FTMO vs Exness All EAs 2026-12-26/native-spfix'; KEYS = ['usdjpy-gotobi', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily']
for k in KEYS:
    if not (SUB / 'native' / k).exists(): shutil.copytree(SRC / f'{k}-ftm5', SUB / 'native' / k)
s = importlib.util.spec_from_file_location('opt', H / 'opt.py'); O = importlib.util.module_from_spec(s); sys.argv = ['opt.py', 'none']; s.loader.exec_module(O)
O.H = SUB; O.BD.H = SUB; b0 = O.bars
def bars(sym):
    if sym != 'USDJPY': return b0(sym)
    a = np.fromfile(O.CF / 'CalyxFTMO2/USDJPY_m1.spfix.bin', dtype=O.DT); return a[(a['t'] >= O.T0 - 40 * 86400) & (a['t'] < O.T1 + 10 * 86400)]
O.bars = bars
for st in ('prep', 'parity', 'search', 'gates'):
    getattr(O, st)(KEYS); print('STAGE', st, 'done', flush=True)
