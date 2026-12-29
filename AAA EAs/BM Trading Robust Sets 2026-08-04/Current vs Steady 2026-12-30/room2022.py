"""Owner 2026-12-30: Steady guard blocked trades over the 2026 run, per EA, and what they would have made. Same engine / rules as side.py (Steady one-click: no 7/3), single
FTMO 1-Step $100k path from 2026-01-01 (new challenge after any loss, payout every 30 d). Every candidate the guard refuses or shrinks is logged with the reason; its own
result (R at full size, from the stream) shows what it would have made. $ = R x 0.5% of the balance at the moment it was blocked. -> BLOCKED2026.json"""
import importlib.util, json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys
START = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2026, 1, 1); TAG = '' if len(sys.argv) < 2 else '_' + sys.argv[1][:4]
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; BPS = H.parent / 'Best Profile Search 2026-12-25'; UTC = timezone.utc; DAY = 86400
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
BP = [("best_ok() and not (guard and c['ea'] in GB): continue", "best_ok() and not (guard and c['ea'] in GB): _b(t, c, 'target reached, waiting to finish', bal); continue"),
      ("if lot <= 0: continue", "if lot <= 0: _b(t, c, 'lot 0', bal); continue"),
      ("if latch or (LIM73 and (ent >= 7 or losses >= 3)) or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): continue",
       "if latch or (LIM73 and (ent >= 7 or losses >= 3)) or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): _b(t, c, 'daily latch (-2.5% today)' if latch else ('7/3 limit' if LIM73 and (ent >= 7 or losses >= 3) else 'target reached'), bal); continue"),
      ("if e - anchor >= BESTCAP * C - 1e-8: continue", "if e - anchor >= BESTCAP * C - 1e-8: _b(t, c, 'best-day stop (+4.9% today)', bal); continue"),
      ("if SPACING and t < last + 3: continue", "if SPACING and t < last + 3: _b(t, c, '3 s spacing', bal); continue"),
      ("if not FIT: continue", "if not FIT: _b(t, c, 'no room', bal); continue"),
      ("mn, st = SPEC[c['symbol']]; lot = round(", "lot0 = lot; mn, st = SPEC[c['symbol']]; lot = round("),
      ("if lot < mn - 1e-9 or risk < 0.001 * bal: continue",
       "if lot < mn - 1e-9 or risk < 0.001 * bal: ROOM.append((room, c['unit_risk'] * SPEC[c['symbol']][0], bal)); _b(t, c, 'no room left (open risk / daily reserve / symbol cap)', bal); continue\n                    SHR.append((t, c['id'], lot / lot0, bal))")]
def init():
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = SRC; SIM.PATCH = SIM.PATCH + HS.XP + BP; F = SIM.setup('STD_OLD_NAS', 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True
    FP.BLK = []; FP.SHR = []; FP.ROOM = []; FP._b = lambda t, c, why, bal: FP.BLK.append((t, c['id'], why, bal)); return F
F = init(); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
cand = {c['id']: c for c in json.loads((SRC / 'INPUTS-STD_OLD_NAS.json').read_text())['candidates']}
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
END = FP.pts(date(2026, 12, 15)); t = FP.pts(START); fee = 463; events = []; log = []
while t < END:
    a = len(FP.BLK); b = len(FP.SHR); ch = FP.phase(100000, True, t, False, END); tag = f"challenge from {FP.pday(t)}"
    log += [(x, tag) for x in FP.BLK[a:]]; shr = [(x, tag) for x in FP.SHR[b:]]
    events.append(f"{tag}: {ch['status']} {FP.pday(ch['t']) if ch['t'] else ''}")
    if ch['status'] != 'passed':
        if ch['status'] != 'breach': break
        t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
    tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; a = len(FP.BLK); b = len(FP.SHR); fu = FP.phase(100000, True, tf, True, END); tag = f"funded from {FP.pday(tf)}"
    log += [(x, tag) for x in FP.BLK[a:]]; shr += [(x, tag) for x in FP.SHR[b:]]
    events.append(f"{tag}: {fu['status']} {FP.pday(fu['t']) if fu['t'] else ''}, payouts {[(str(FP.pday(x)), p) for x, p in FP.PAYS]}")
    if fu['status'] != 'breach': break
    t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
import numpy as np
rm = np.array([r for r, m, b in FP.ROOM]); mn = np.array([m for r, m, b in FP.ROOM]); bl = np.array([b for r, m, b in FP.ROOM])
out = dict(n=len(rm), room_le_0=int((rm <= 0).sum()), room_pos_below_minlot=int(((rm > 0) & (rm < mn)).sum()), room_ge_minlot_below_01pct=int(((rm >= mn) & (rm < 0.001 * bl)).sum()),
           room_pos_median_usd=round(float(np.median(rm[rm > 0])), 1) if (rm > 0).any() else None, minlot_risk_median_usd=round(float(np.median(mn)), 1))
print(out); (H / 'ROOM_2022.json').write_text(json.dumps(out, indent=1))
