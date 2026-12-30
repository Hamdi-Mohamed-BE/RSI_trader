"""2026-12-30 v2 (owner "show me 2026 run and blocked R per EA"): one-click build now = 0.25% challenge / 0.20% funded, 3x symbol cap, $100k, fee $463 (copy of run2026_25k.py).
Copy of run2026.py. Original doc:
Owner 2026-12-30: Best Plus 16 (18 charts) at 0.20% risk both phases, total open risk 2.5%, daily reserve 2.5%, 7/3 rule OFF: the 2026 run + skipped R and trade count per EA.
Single FTMO 1-Step $100k path from 2026-01-01 (new challenge the day after any loss, funded 3 days after the pass, payout every 30 d, trailing 10% floor), engine = search.py
(Best Profile Search sim.py + its XP switches) with every taken / blocked / shrunk candidate logged. R = the trade's own result net of costs at full size (stream);
$ blocked = R x planned risk % x balance at that moment. Also run for the installed version (0.5%, 7/3 ON) for comparison. -> RUN2026_100K.json
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import importlib.util, json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; UTC = timezone.utc
s = importlib.util.spec_from_file_location('srch', H / 'search.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
BP = [("best_ok() and not (guard and c['ea'] in GB): continue", "best_ok() and not (guard and c['ea'] in GB): _b(t, c, 'target reached, waiting to finish', bal); continue"),
      ("if lot <= 0: continue", "if lot <= 0: _b(t, c, 'lot 0', bal); continue"),
      ("if latch or (LIM73 and (ent >= 7 or losses >= 3)) or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): continue",
       "if latch or (LIM73 and (ent >= 7 or losses >= 3)) or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): _b(t, c, 'daily latch (-2.5% today)' if latch else ('7/3 limit' if LIM73 and (ent >= 7 or losses >= 3) else 'target reached'), bal); continue"),
      ("if e - anchor >= BESTCAP * C - 1e-8: continue", "if e - anchor >= BESTCAP * C - 1e-8: _b(t, c, 'best-day stop (+4.9% today)', bal); continue"),
      ("if SPACING and t < last + 3: continue", "if SPACING and t < last + 3: _b(t, c, '3 s spacing', bal); continue"),
      ("if not FIT: continue", "if not FIT: _b(t, c, 'no room', bal); continue"),
      ("mn, st = SPEC[c['symbol']]; lot = round(", "lot0 = lot; mn, st = SPEC[c['symbol']]; lot = round("),
      ("if lot < mn - 1e-9 or risk < 0.001 * bal: continue",
       "if lot < mn - 1e-9 or risk < 0.001 * bal: _b(t, c, 'no room left (open risk / daily reserve / symbol cap)', bal); continue\n                    SHR.append((t, c['id'], lot / lot0, bal))"),
      ("live[c['id']] = dict(lots=lot, risk=risk,", "TAK.append((t, c['id'], risk, bal)); live[c['id']] = dict(lots=lot, risk=risk,")]
_init = S.init
def init():
    import importlib.util as iu
    sp = iu.spec_from_file_location('bps_sim', S.BPS / 'sim.py'); SIM = iu.module_from_spec(sp); sp.loader.exec_module(SIM)
    SIM.S = H; SIM.PATCH = SIM.PATCH + S.XP + BP; F = SIM.setup('P18', 0, 0); FP = F.FP; FP.TRAIL = True; FP.CURR = 0.005
    import math
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * FP.CURR / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    pend0 = FP.PEND; FP.GBLOT = GBLOT; FP.PEND = lambda t, c, live, bal: tuple(v * FP.CURR / 0.005 for v in pend0(t, c, live, bal))
    FP.BLK, FP.SHR, FP.TAK = [], [], []; FP._b = lambda t, c, why, bal: FP.BLK.append((t, c['id'], why, bal)); S.F = F; return F
F = init(); FP = F.FP
cand = {c['id']: c for c in json.loads((H / 'INPUTS-P18.json').read_text())['candidates']}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
CFGS = {'one-click 0.25/0.20 3x $100k': dict(RC=0.0025, RF=0.002, OPEN=0.025, RES=0.025, LIM73=False, SYMM=3.0, SYMUS=0.02)}


def go(cfg):
    S.setcfg(cfg); FP.BLK, FP.SHR, FP.TAK = [], [], []; END = FP.pts(date(2026, 12, 15)); t = FP.pts(date(2026, 1, 1)); fee = 463; events = []; seg = []; fees = paid = 0
    while t < END:
        fees += fee; a, b, k = len(FP.BLK), len(FP.SHR), len(FP.TAK); ch = FP.phase(100000, True, t, False, END); tag = f'challenge from {FP.pday(t)}'
        seg.append((tag, a, b, k, len(FP.BLK), len(FP.SHR), len(FP.TAK))); events.append(dict(phase=tag, result=ch['status'], date=str(FP.pday(ch['t'])) if ch['t'] else None))
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; a, b, k = len(FP.BLK), len(FP.SHR), len(FP.TAK); fu = FP.phase(100000, True, tf, True, END); tag = f'funded from {FP.pday(tf)}'
        seg.append((tag, a, b, k, len(FP.BLK), len(FP.SHR), len(FP.TAK))); paid += sum(p for _, p in FP.PAYS)
        events.append(dict(phase=tag, result=fu['status'], date=str(FP.pday(fu['t'])) if fu['t'] else None, payouts=[(str(FP.pday(x)), round(p)) for x, p in FP.PAYS]))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    rp = cfg['RC']; per = defaultdict(lambda: dict(taken=0, taken_R=0.0, taken_usd=0.0, blocked=0, blocked_R=0.0, blocked_usd=0.0, shrunk=0, shrunk_R_lost=0.0, reasons=defaultdict(int)))
    for tt, cid, risk, bal in FP.TAK:
        c = cand[cid]; r = R(c); p = per[c['ea']]; p['taken'] += 1; p['taken_R'] += r * risk / (rp * bal); p['taken_usd'] += r * risk
    for tt, cid, why, bal in FP.BLK:
        c = cand[cid]; r = R(c); p = per[c['ea']]; p['blocked'] += 1; p['blocked_R'] += r; p['blocked_usd'] += r * rp * bal; p['reasons'][why] += 1
    for tt, cid, frac, bal in FP.SHR:
        c = cand[cid]; p = per[c['ea']]; p['shrunk'] += 1; p['shrunk_R_lost'] += R(c) * (1 - frac)
    rnd = lambda v: {k: (round(x, 2) if isinstance(x, float) else dict(x) if isinstance(x, defaultdict) else x) for k, x in v.items()}  # noqa: E731
    per = {k: rnd(v) for k, v in sorted(per.items(), key=lambda kv: -kv[1]['taken'])}
    tot = {k: round(sum(v[k] for v in per.values()), 2) for k in ('taken', 'taken_R', 'taken_usd', 'blocked', 'blocked_R', 'blocked_usd', 'shrunk', 'shrunk_R_lost')}
    return dict(cfg=cfg, events=events, challenges=int(fees // fee), fees=fees, payouts_usd=round(paid), net=round(paid - fees), per_ea=per, total=tot)


out = {n: go(c) for n, c in CFGS.items()}
(H / 'RUN2026_100K.json').write_text(json.dumps(out, indent=1))
for n, o in out.items():
    print('==', n, 'challenges', o['challenges'], 'payouts', o['payouts_usd'], 'net', o['net']); [print('  ', e) for e in o['events']]; print('   total', o['total'])
    for k, v in o['per_ea'].items(): print(f"   {k:40s} taken {v['taken']:4d} {v['taken_R']:+7.1f}R  blocked {v['blocked']:3d} {v['blocked_R']:+6.1f}R  shrunk {v['shrunk']:3d}  {v['reasons']}")
