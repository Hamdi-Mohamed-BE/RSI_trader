"""Owner 2026-12-29: "what version of the steady profile reach 100% pass rate and 0% funded account lost compare to current one in graphs". Same engine and rule switches as
hardstop.py (Best Profile Search sim.py, installed guard NEW_US2 + pending reservations, FTMO 1-Step trailing floor, $100k, 0.5% both phases, payout every 30 d),
every weekday start 2022-01-03 -> 2025-12-15, per-start results kept for graphs.
  STD_OLD  = Steady 12 FIRM-STEADY12-20261226 (13 charts: RSI VWAP, Selective V3, Range Breakout, NQ B2, BTC Gold Breakout ...; no Nasdaq 5M), 7/3 limit ON (as then)
  STD_OLD_NAS no 7/3 = CURRENT one-click FTMO BATs (FIRM-STEADY12-20261229-NAS14, 14 charts, + Nasdaq 5M, 7 entries / 3 losers OFF)
-> COMPARE.json, COMPARE.png"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; DAY = 86400
V = {'Steady 100% version (26 Dec, no Nasdaq 5M)': ('STD_OLD', True, .025, .025, 0), 'Current (one-click, + Nasdaq 5M, no 7/3)': ('STD_OLD_NAS', False, .025, .025, 0)}
XP = [("def phase(C, guard, t0, funded, t_end):", "def phase(C, guard, t0, funded, t_end, bal0=None, hwm0=None):"),   # from Best Profile Search fromnow.py (live account start)
      ("i = bisect.bisect_left(T, t0); bal = float(C); hwm = float(C); anchor = float(C);", "i = bisect.bisect_left(T, t0); bal = float(bal0 or C); hwm = float(hwm0 or C); anchor = bal;"),
      ("e <= min(hwm - 0.10 * C, C) + 1e-8", "e <= ((hwm - 0.10 * C) if TRAIL else min(hwm - 0.10 * C, C)) + 1e-8"),
      ("if latch or ent >= 7 or losses >= 3 or", "if latch or (LIM73 and (ent >= 7 or losses >= 3)) or"),
      ("0.025 * C - (anchor - min(e, bal - opn)))", "((RES * C - (anchor - min(e, bal - opn))) if RES else 1e18))"),
      ("            if not funded and bal >= 1.1 * C - 1e-9 and best_ok() and not (guard and c['ea'] in GB): continue",
       "            if guard and HARD and latch: continue\n            if not funded and bal >= 1.1 * C - 1e-9 and best_ok() and not (guard and c['ea'] in GB): continue"),
      ("        if guard and e <= anchor - 0.025 * C + 1e-8: latch = True\n",
       "        if guard and HARD and live and e <= anchor - HARD * C + 1e-8 and e > anchor - 0.03 * C + 1e-8 and e > min(hwm - 0.10 * C, C) + 1e-8:\n"
       "            for _id, p in list(live.items()):\n"
       "                net = p['lots'] * p['mark']; bal += net; losses += net < 0; n += 1; dk = pday(t); day_pnl[dk] = day_pnl.get(dk, 0.0) + net; HC[0] += 1\n"
       "            live.clear(); latch = True; e = eq()\n"
       "        if guard and e <= anchor - LATCH * C + 1e-8: latch = True\n")]
F = None
def init(v):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + XP; F = SIM.setup(V[v][0], 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = V[v][1:]; FP.HC = [0]; FP.TRAIL = True   # FTMO: the 1-Step floor trails, no lock (as fromnow.py)
def one(a):
    d, cap, bal0 = a; FP = F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []; FP.HC[0] = 0
    t0 = FP.pts(d); kw = dict(bal0=bal0, hwm0=cap) if bal0 else {}
    ch = FP.phase(cap, True, t0, False, t0 + 365 * DAY, **kw) if kw else FP.phase(cap, True, t0, False, t0 + 365 * DAY)
    out = dict(start=d.isoformat(), ch=ch['status'], kind=ch.get('kind'))
    if ch['status'] != 'passed': out['closes'] = FP.HC[0]; return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(cap, True, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS], closes=FP.HC[0])
    return out
def path(start, cap=100000, fee=463):
    FP = F.FP; FP.load(); END = FP.pts(date(2026, 12, 15)); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.HC[0] = 0
    t = FP.pts(start); fees = paid = 0.0; failed = lost = pays = 0
    while t < END:
        fees += fee; ch = FP.phase(cap, True, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            failed += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(cap, True, tf, True, END); paid += sum(p for _, p in FP.PAYS); pays += len(FP.PAYS)
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(challenges=int(fees // fee), failed=failed, funded_lost=lost, payouts=pays, net=round(paid - fees), hard_closes=FP.HC[0])
def pathjob(a): return {n: path(st) for n, st in a}
if __name__ == '__main__':
    s = importlib.util.spec_from_file_location('bps_sim0', BPS / 'sim.py'); SM = importlib.util.module_from_spec(s); s.loader.exec_module(SM)
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    P = H / 'COMPARE.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    for v in V:
        if v in OUT: continue
        with ProcessPoolExecutor(8, initializer=init, initargs=(v,)) as ex:
            res = list(ex.map(one, [(d, 100000, 0) for d in starts], chunksize=20))
            paths = ex.submit(pathjob, (('from2022', first), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))).result()
        OUT[v] = dict(stream=V[v][0], limit_7_3=V[v][1], history=SM.summ(res), paths=paths, per_start=res)
        P.write_text(json.dumps(OUT), encoding='utf-8'); print(v, OUT[v]['history']['all starts'], paths, flush=True)
    print('DONE')
