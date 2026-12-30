# 2026-12-30 owner: "run the best 16 ftmo sim, find a setting that passes 90+% and fails 0 funded accounts, try lower risks etc and show me the stats vs current version".
"""Guard / risk search for Best Plus 16 (18 charts, INPUTS-P18 = FTMO prices 2022-01-03 -> 2026-12-15) on FTMO 1-Step $100k.
Engine = Best Profile Search sim.py (installed guard NEW_US2: shrink-to-fit, Gold Breakout + USDJPY breakout pending reservations) with these switches patched in:
  RC / RF  risk per trade in the challenge / funded phase (installed 0.5 / 0.5); Gold Breakout lots and all pending reservations scale with it
  OPEN     total open risk cap, % of balance (installed 2.5)
  RES      projected daily reserve, % of account size (installed 2.5)  -- the day latch uses the same level
  LIM73    7 entries / 3 losing trades a day (installed ON in the firm BATs)
  SYMM     same-symbol cap = SYMM x per-trade risk (installed 3); USTEC fixed 2.0% of balance (installed)
  TRAIL    FTMO 1-Step 10% floor trails the highest end-of-day balance and never locks (FTMO email 2026-12-25) -> always True here
Stage 'screen': challenge grid on every weekday start 2022-01-03 -> 2025-12-15 (<= 365 d) and funded grid on every weekday start (12 months, payout every 30 d,
 balance back to $100k at each payout) -> SCREEN.json. Funded is screened independently of the challenge pass date (stricter: every start date).
Stage 'final': coupled challenge -> funded (3 years) for the chosen configs + the installed version -> FINAL.json.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" screen|final [workers]"""
import importlib.util, itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; DAY = 86400
XP = [("    i = bisect.bisect_left(T, t0); bal = float(C);", "    global CURR\n    CURR = RF if funded else RC\n    i = bisect.bisect_left(T, t0); bal = float(C);"),
      ("lots_for(bal, c, guard); risk", "lots_for(bal, c, guard, CURR); risk"),
      ("e = eq(); cap = 0.005 * bal; opn", "e = eq(); cap = CURR * bal; opn"),
      ("if latch or ent >= 7 or losses >= 3 or (not funded", "if latch or (LIM73 and (ent >= 7 or losses >= 3)) or (not funded"),
      ("room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, 0.025 * C - (anchor - min(e, bal - opn)))",
       "room = min(OPEN * bal - opn, (SYMUS * bal if (US2 and c['symbol'] == 'USTEC') else SYMM * cap) - sym, RES * C - (anchor - min(e, bal - opn)))"),
      ("if guard and e <= anchor - 0.025 * C + 1e-8: latch = True", "if guard and e <= anchor - RES * C + 1e-8: latch = True"),
      ("e <= min(hwm - 0.10 * C, C) + 1e-8: return", "e <= ((hwm - 0.10 * C) if TRAIL else min(hwm - 0.10 * C, C)) + 1e-8: return")]
INSTALLED = dict(RC=0.005, RF=0.005, OPEN=0.025, RES=0.025, LIM73=True, SYMM=3.0, SYMUS=0.02)
F = None


def init():
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + XP; F = SIM.setup('P18', 0, 0); FP = F.FP; FP.TRAIL = True; FP.CURR = 0.005
    import math
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURR / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    pend0 = FP.PEND
    FP.GBLOT = GBLOT; FP.PEND = lambda t, c, live, bal: tuple(v * FP.CURR / 0.005 for v in pend0(t, c, live, bal))


def setcfg(cfg):
    FP = F.FP
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    for k, v in cfg.items(): setattr(FP, k, v)


def challenge(a):
    cfg, d = a; setcfg(cfg); FP = F.FP; t0 = FP.pts(d)
    ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY)
    return dict(st=ch['status'], days=(FP.pday(ch['t']) - d).days + 1 if ch['status'] == 'passed' else None, kind=ch.get('kind'))


def funded(a):
    cfg, d, years = a; setcfg(cfg); FP = F.FP; t0 = FP.pts(d); tend = min(t0 + years * 365 * DAY, FP.pts(FP.END)); FP.PAYS = []
    fu = FP.phase(100000, True, t0, True, tend); alive = ((fu['t'] if fu['status'] == 'breach' else tend) - t0) / DAY
    return dict(lost=fu['status'] == 'breach', alive=round(alive, 1), paid=round(sum(p for _, p in FP.PAYS), 2), n=len(FP.PAYS), kind=fu.get('kind'))


def coupled(a):
    cfg, d = a; setcfg(cfg); FP = F.FP; t0 = FP.pts(d)
    ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, True, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def path(cfg, start, C=100000, fee=463):
    setcfg(cfg); FP = F.FP; END = FP.pts(date(2026, 12, 15)); t = FP.pts(start); fees = paid = 0.0; failed = lost = pays = 0
    while t < END:
        fees += fee; ch = FP.phase(C, True, t, False, END)
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            failed += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(C, True, tf, True, END); paid += sum(p for _, p in FP.PAYS); pays += len(FP.PAYS)
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(challenges=int(fees // fee), failed=failed, funded_lost=lost, payouts=pays, net=round(paid - fees))


def pathjob(cfg): return {n: path(cfg, s) for n, s in (('from2022', date(2022, 1, 3)), ('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)))}


STARTS = [date(2022, 1, 3) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2022, 1, 3)).days) if (date(2022, 1, 3) + timedelta(days=i)).weekday() < 5]
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))] if xs else None
CAPS = [dict(OPEN=o, RES=r, LIM73=l, SYMM=3.0, SYMUS=0.02) for o in (0.025, 0.02, 0.015) for r in (0.025, 0.02) for l in (True, False)]
name = lambda c: f"R{c['RC'] * 100:.2f}/{c['RF'] * 100:.2f} open{c['OPEN'] * 100:.1f} res{c['RES'] * 100:.1f} {'7/3' if c['LIM73'] else 'no7/3'}"

if __name__ == '__main__':
    stage = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 11
    with ProcessPoolExecutor(W, initializer=init) as ex:
        if stage == 'screen':
            P = H / 'SCREEN.json'; OUT = json.loads(P.read_text()) if P.exists() else {'challenge': {}, 'funded': {}}
            for caps in CAPS:
                for r in (0.005, 0.004, 0.003, 0.0025):
                    cfg = dict(caps, RC=r, RF=r); k = name(cfg).split(' ', 1)[1] + f" | ch {r * 100:.2f}"
                    if k in OUT['challenge']: continue
                    res = list(ex.map(challenge, [(cfg, d) for d in STARTS], chunksize=16)); ps = [x['days'] for x in res if x['st'] == 'passed']; n = len(res)
                    OUT['challenge'][k] = dict(cfg=cfg, pass_60=round(100 * sum(x <= 60 for x in ps) / n, 1), pass_90=round(100 * sum(x <= 90 for x in ps) / n, 1),
                                               pass_180=round(100 * sum(x <= 180 for x in ps) / n, 1), pass_365=round(100 * len(ps) / n, 1),
                                               lost=round(100 * sum(x['st'] == 'breach' for x in res) / n, 1), days_median=q(ps, .5))
                    P.write_text(json.dumps(OUT, indent=1)); print('CH', k, {x: OUT['challenge'][k][x] for x in ('pass_60', 'pass_180', 'lost', 'days_median')}, flush=True)
                for r in (0.005, 0.004, 0.003, 0.0025, 0.002):
                    cfg = dict(caps, RC=r, RF=r); k = name(cfg).split(' ', 1)[1] + f" | fu {r * 100:.2f}"
                    if k in OUT['funded']: continue
                    res = list(ex.map(funded, [(cfg, d, 1) for d in STARTS], chunksize=16)); n = len(res); al = [x for x in res if not x['lost']]
                    OUT['funded'][k] = dict(cfg=cfg, lost_12m=round(100 * sum(x['lost'] for x in res) / n, 1), paid_12m_median=q([x['paid'] for x in res], .5),
                                            paid_12m_mean=round(sum(x['paid'] for x in res) / n), per_month_median=q([x['paid'] / max(x['alive'] / 30.44, 1) for x in res], .5))
                    P.write_text(json.dumps(OUT, indent=1)); print('FU', k, {x: OUT['funded'][k][x] for x in ('lost_12m', 'paid_12m_median', 'per_month_median')}, flush=True)
        else:
            P = H / 'FINAL.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
            s = importlib.util.spec_from_file_location('bps_sim0', BPS / 'sim.py'); SM = importlib.util.module_from_spec(s); s.loader.exec_module(SM)
            cfgs = [('installed', INSTALLED)] + [(n_, c) for n_, c in json.loads((H / 'PICKS.json').read_text()).items()]
            for nm, cfg in cfgs:
                if nm in OUT: continue
                res = list(ex.map(coupled, [(cfg, d) for d in STARTS], chunksize=16)); g = SM.summ(res)['all starts']
                OUT[nm] = dict(cfg=cfg, history=g, paths=ex.submit(pathjob, cfg).result()); P.write_text(json.dumps(OUT, indent=1))
                print(nm, {x: g.get(x) for x in ('pass_60', 'pass_180', 'lost', 'days_median', 'funded_lost_12m_pct', 'per_month_alive_median', 'total_3y_median')}, OUT[nm]['paths'], flush=True)
    print('DONE')
