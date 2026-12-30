"""Owner 2026-12-29: "re run steady and current with fixed risk per trade 0.5% of the initial balance always ($50 on 10k, $500 on 100k) ... difference vs dynamic risk".
Engine = Profiles Swap NightFollow 2026-12-29/compare.py (Best Profile Search sim.py, installed guard NEW_US2 + pending reservations, FTMO 1-Step trailing floor, payout every 30 d,
$100k, every weekday start 2022-01-03 -> 2025-12-15, paths from 2022 / 2025 / 2026, fee $463). Only change: FIXED -> lots sized from the INITIAL balance C (also Gold Breakout and the
pending-order reservation); guard caps (2.5% open, symbol cap, 2.5% daily reserve, latch) unchanged = % of current balance / of C as installed.
  DYNAMIC = installed (0.5% of the CURRENT balance).  Steady = STD_OLD_NAS, 7/3 off (one-click BATs).  Current 12 = CUR_NEW (Best 1-Step / Firm Current 12 as built 2026-12-29, 7/3 on).
-> RESULTS.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; SW = B / 'Profiles Swap NightFollow 2026-12-29'
s = importlib.util.spec_from_file_location('cmp', SW / 'compare.py'); CM = importlib.util.module_from_spec(s); s.loader.exec_module(CM)
FX = [("c = x; lot = GBLOT(bal, c) if (guard and c['ea'] in GB) else lots_for(bal, c, guard); risk",
       "c = x; SB = C if FIXED else bal; lot = GBLOT(SB, c) if (guard and c['ea'] in GB) else lots_for(SB, c, guard); risk"),
      ("pt, ps = PEND(t, c, live, bal); opn += pt", "pt, ps = PEND(t, c, live, C if FIXED else bal); opn += pt")]
V = {'Steady DYNAMIC': ('STD_OLD_NAS', False, False), 'Steady FIXED': ('STD_OLD_NAS', False, True),
     'Current 12 DYNAMIC': ('CUR_NEW', True, False), 'Current 12 FIXED': ('CUR_NEW', True, True)}
def init(v):
    st, lim, fixed = V[v]; SIM = CM.importlib.util.module_from_spec(CM.importlib.util.spec_from_file_location('bps_sim', CM.BPS / 'sim.py'))
    SIM.__spec__.loader.exec_module(SIM); SIM.S = SW; SIM.PATCH = SIM.PATCH + CM.XP + FX
    CM.F = SIM.setup(st, 0, 0); FP = CM.F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = lim, .025, .025, 0; FP.HC = [0]; FP.TRAIL = True; FP.FIXED = fixed
def one(a): return CM.one(a)
def pathjob(a): return CM.pathjob(a)
if __name__ == '__main__':
    s = importlib.util.spec_from_file_location('bps_sim0', CM.BPS / 'sim.py'); SM = importlib.util.module_from_spec(s); s.loader.exec_module(SM)
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    P = H / 'RESULTS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; W = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    for v in V:
        if v in OUT: continue
        with ProcessPoolExecutor(W, initializer=init, initargs=(v,)) as ex:
            res = list(ex.map(one, [(d, 100000, 0) for d in starts], chunksize=20))
            paths = ex.submit(pathjob, (('from2022', first), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))).result()
        OUT[v] = dict(stream=V[v][0], limit_7_3=V[v][1], fixed=V[v][2], history=SM.summ(res), paths=paths, per_start=res)
        P.write_text(json.dumps(OUT), encoding='utf-8'); print(v, OUT[v]['history']['all starts'], paths, flush=True)
    print('DONE')
