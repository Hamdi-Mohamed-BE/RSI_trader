"""FTMO 1-Step $100k with the installed Steady guard (NEW_US2, frozen Best Profile Search engine as in Current vs Steady p5checks.py): one 3-year path per start,
rebuy after a loss ($463), rewards every 30 days. -> F1S_PATHS.json {profile: {start: {...}}}"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; CVS = H.parent / 'Current vs Steady 2026-12-30'
s = importlib.util.spec_from_file_location('p5c', CVS / 'p5checks.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
F = None
SIZE, FEE = 25000, round(199 * 1.16)
def init(stream):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', C.BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + C.HS.XP + C.PP; F = SIM.setup(stream, 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = C.HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True
    FP.PRI = {}; FP.PMODE = -1; FP.THR = 0.5; FP.PC = [0]; C.HS.F = F; FP.SIM_START, FP.END = date(2019, 12, 31), date(2026, 12, 15)
    FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
def path(start):
    FP = F.FP; t = FP.pts(start); END = min(FP.pts(start + timedelta(days=1096)), FP.pts(FP.END)); pays = []; fees = 0; first = None; lost = 0
    while t < END:
        fees += FEE; ch = FP.phase(SIZE, True, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            lost += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        if first is None: first = (FP.pday(ch['t']) - start).days
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(SIZE, True, tf, True, END); pays += [((FP.pday(x) - start).days, p) for x, p in FP.PAYS]
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return str(start), dict(fees=fees, paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees), first_funded=first, lost=lost, pays=[(d, round(p)) for d, p in pays])
def starts(): a = date(2020, 1, 2); return [a + timedelta(days=i) for i in range(0, (date(2023, 12, 30) - a).days, 3)]
if __name__ == '__main__':
    P = H / 'F1S_PATHS_25.json'; out = json.loads(P.read_text()) if P.exists() else {}
    for st in (sys.argv[1].split(',') if len(sys.argv) > 1 else ['STD', 'STD_NO', 'NDX_NO', 'GJB_NO', 'PA_NO', 'PB_NO']):
        if st in out: continue
        with ProcessPoolExecutor(8, initializer=init, initargs=(st,)) as ex: out[st] = dict(ex.map(path, starts(), chunksize=8))
        P.write_text(json.dumps(out)); v = list(out[st].values()); print(st, len(v), 'mean net', round(sum(x['net'] for x in v) / len(v)), flush=True)
