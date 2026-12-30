# run3.py = run2.py for Steady WITHOUT the BTCUSD chart (owner 2026-12-30), live payout date fixed (MON + pass days + 3 + payout day). -> RESULTS3.json
# run2.py = run_sims.py + no-guard variants (GUARD per variant) + live payout date fixed (start + pass days + 3 + payout day). -> RESULTS3.json
# 2026-12-30 owner: "steady ftmo performance if i add usdjpy both breakouts eas at half risk each". Copy of Profiles Swap NightFollow 2026-12-29/hardstop.py, rules = variant B (one-click Steady BATs:
# no 7 / 3 limit, 2.5% reserve + latch), streams INPUTS-STD (= STD_OLD_NAS, active Steady 12) / STD_UJHALF (USDJPY NYC + Daily lanes from FTMO prices, unit_risk x2 = 0.25% each) / STD_UJFULL. -> RESULTS.json
"""Owner 2026-12-29: "why 3 losers? 3 x 0.5% is just 1.5%; simulate if we remove it; we just close everything at 2.5-2.7% loss, no more trades, open trades close too, everything stops".
Steady 12 as built (INPUTS-STD_OLD_NAS.json), engine = Best Profile Search sim.py (installed guard NEW_US2 + pending reservations) with extra switches:
  LIM73  7 entries / 3 losing trades a day (installed: on)
  RES    pre-entry daily reserve: refuse / shrink an entry if every open stop + this one hitting would make today's loss > RES x size (installed 2.5%)
  LATCH  equity loss today at which new entries stop (installed 2.5%, open trades stay open)
  HARD   equity loss today at which EVERY open trade is closed at the current 5-minute mark and nothing trades until the next Prague day (installed: none)
Closes happen at the 5-minute mark that crosses the level (a later mark than the true touch -> slightly worse than a live close). FTMO 3% daily / 10% trailing breach checked first.
FTMO 1-Step $100k, 0.5%, every weekday start 2022-01-03 -> 2025-12-15 + paths 2022 / 2025 / 2026 + live $10k (9,856.12). -> HARDSTOP.json, HARDSTOP.png"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = H; DAY = 86400
V0 = {'STD minus BTC': ('STD_NOBTC', 1.0), 'STD': ('STD', 1.0)}
V = {k + g: v for k, v in V0.items() for g in (' | guard', ' | no guard')}
GUARD = lambda v: v.endswith(' | guard')
VOLD = {'A installed': (True, .025, .025, 0), 'B no 7/3': (False, .025, .025, 0), 'C no 7/3 + close all 2.5%': (False, .025, .025, .025),
     'D no 7/3 + close all 2.7%': (False, .027, .027, .027), 'E close all 2.5%, no reserve': (False, 0, .025, .025), 'F close all 2.7%, no reserve': (False, 0, .027, .027)}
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
F = None; G = [True]
def init(v):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    G[0] = GUARD(v); SIM.S = H; SIM.UJF = V[v][1]; SIM.PATCH = SIM.PATCH + XP; F = SIM.setup(V[v][0], 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = VOLD['B no 7/3']; FP.HC = [0]; FP.TRAIL = True   # FTMO: the 1-Step floor trails, no lock (as fromnow.py)
def one(a):
    d, cap, bal0 = a; FP = F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []; FP.HC[0] = 0
    t0 = FP.pts(d); kw = dict(bal0=bal0, hwm0=cap) if bal0 else {}
    ch = FP.phase(cap, G[0], t0, False, t0 + 365 * DAY, **kw) if kw else FP.phase(cap, G[0], t0, False, t0 + 365 * DAY)
    out = dict(start=d.isoformat(), ch=ch['status'], kind=ch.get('kind'))
    if ch['status'] != 'passed': out['closes'] = FP.HC[0]; return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(cap, G[0], tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS], closes=FP.HC[0])
    return out
def path(start, cap=100000, fee=463):
    FP = F.FP; FP.load(); END = FP.pts(date(2026, 12, 15)); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.HC[0] = 0
    t = FP.pts(start); fees = paid = 0.0; failed = lost = pays = 0
    while t < END:
        fees += fee; ch = FP.phase(cap, G[0], t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            failed += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(cap, G[0], tf, True, END); paid += sum(p for _, p in FP.PAYS); pays += len(FP.PAYS)
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(challenges=int(fees // fee), failed=failed, funded_lost=lost, payouts=pays, net=round(paid - fees), hard_closes=FP.HC[0])
def pathjob(a): return {n: path(st) for n, st in a}
if __name__ == '__main__':
    s = importlib.util.spec_from_file_location('bps_sim0', BPS / 'sim.py'); SM = importlib.util.module_from_spec(s); s.loader.exec_module(SM)
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    P = H / 'RESULTS3.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; MON = date(2026, 12, 30)
    for v in V:
        if v in OUT: continue
        with ProcessPoolExecutor(8, initializer=init, initargs=(v,)) as ex:
            res = list(ex.map(one, [(d, 100000, 0) for d in starts], chunksize=20)); live = list(ex.map(one, [(d, 10000, 9856.12) for d in starts], chunksize=20))
            paths = ex.submit(pathjob, (('from2022', first), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))).result()
        g = SM.summ(res)['all starts']; q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))] if xs else None
        lp = [x['pass_days'] for x in live if x['ch'] == 'passed']; lpay = [x['pass_days'] - 1 + 3 + x['pays'][0][0] for x in live if x.get('pays')]
        OUT[v] = dict(rules=dict(stream=V[v][0], usdjpy_risk_factor=V[v][1], guard=GUARD(v), limit_7_3=False, reserve=.025, latch=.025), history=g, paths=paths,
                      challenge_breach_kinds={k: sum(1 for x in res if x.get('kind') == k) for k in ('daily', 'max loss')},
                      live_10k=dict(pass_pct=round(100 * len(lp) / len(live), 1), lost_pct=round(100 * sum(x['ch'] == 'breach' for x in live) / len(live), 1),
                                    pass_median=str(MON + timedelta(days=q(lp, .5) - 1)) if lp else None, payout_pct=round(100 * len(lpay) / len(live), 1), payout_median=str(MON + timedelta(days=round(q(lpay, .5)))) if lpay else None, first_payout_usd_median=q([x['pays'][0][1] for x in live if x.get('pays')], .5)))
        P.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
        print(v, '|', {k: g.get(k) for k in ('pass_60', 'pass_180', 'lost', 'days_median', 'funded_lost_12m_pct', 'per_month_alive_median', 'total_3y_median', 'total_3y_mean')},
              OUT[v]['challenge_breach_kinds'], paths, OUT[v]['live_10k'], flush=True)
    print('DONE')
