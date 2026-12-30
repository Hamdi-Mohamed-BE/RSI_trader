"""Same $25k by-June question (178 days, payout every 30 d, first account only) on the 2017-2020 OUT-OF-SAMPLE Steady stream (FTMO Out Of Sample 2018-2019 2026-12-27,
INPUTS-O17_STD_S8 = FTMO gold/USDJPY/BTC + Dukascopy US100 prices, FTMO costs, 0.008R slippage). Engine = Best Profile Search sim.py + Profiles Swap NightFollow compare.py XP
switches (one-click build: 7/3 off, reserve / latch 2.5%, trailing floor), daily reset events from 2016-12-31. Weekday starts 2017-01-02 -> 2020-06-30. -> JUNE.json key"""
import importlib.util, json
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; OOS = B / 'FTMO Out Of Sample 2018-2019 2026-12-27'; HZ = 178; SZ = 25000; DAY = 86400
def mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
CP = mod('cp', B / 'Profiles Swap NightFollow 2026-12-29/compare.py'); JU = mod('ju', H / 'june.py') if False else None
FP = None
def init(name):
    global FP
    SIM = mod('simv', B / 'Best Profile Search 2026-12-25/sim.py'); SIM.S = OOS; SIM.PATCH = SIM.PATCH + CP.XP; F = SIM.setup(name, 0, 0); FP = F.FP
    FP.LIM73, FP.RES, FP.LATCH, FP.HARD = False, .025, .025, 0; FP.HC = [0]; FP.TRAIL = True; FP.SIM_START, FP.END = date(2016, 12, 31), date(2021, 1, 1); FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
def one(d):
    FP.PAYS = []; t0 = FP.pts(d); tz = t0 + HZ * DAY; ch = FP.phase(SZ, True, t0, False, tz); out = dict(ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3))
    if tf >= tz: out['pays'] = []; return out
    FP.PAYS = []; fu = FP.phase(SZ, True, tf, True, tz); out.update(fu=fu['status'], pays=[(round((t - t0) / DAY), round(p)) for t, p in FP.PAYS if t <= tz]); return out
if __name__ == '__main__':
    import june as J
    days = [d for d in (date(2017, 1, 2) + timedelta(days=i) for i in range((date(2020, 6, 30) - date(2017, 1, 2)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(10, initializer=init, initargs=('O17_STD_S8',)) as ex: res = list(ex.map(one, days, chunksize=20))
    s = J.summ(res); print(s); P = H / 'JUNE.json'; O = json.loads(P.read_text()); O['1-Step OUT-OF-SAMPLE 2017-20 starts (FTMO costs + 0.008R)'] = s; P.write_text(json.dumps(O, indent=1))
