"""What if the blocked trades had been taken: Steady 2026 FTMO 1-Step $100k path (same as blocked2026.py) with (A) installed guard, (B) the guard's open-risk / daily-reserve /
symbol caps removed (latch, best-day stop and FTMO breach rules kept), (C) no guard at all (FTMO breach rules only). -> WHATIF2026.json"""
import importlib.util, json
from datetime import date, timedelta
from pathlib import Path
import sys
START = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2026, 1, 1); TAG = '' if len(sys.argv) < 2 else '_' + sys.argv[1][:4]
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; BPS = H.parent / 'Best Profile Search 2026-12-25'
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
NOCAP = [("room = min(0.025 * bal - opn,", "room = 1e18 if NOCAP else min(0.025 * bal - opn,")]
def make(nocap):
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = SRC; SIM.PATCH = SIM.PATCH + HS.XP + NOCAP; F = SIM.setup('STD_OLD_NAS', 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True; FP.NOCAP = nocap
    FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; return FP
def run(FP, guard):
    END = FP.pts(date(2026, 12, 15)); t = FP.pts(START); ev = []; fees = paid = 0
    while t < END:
        fees += 463; ch = FP.phase(100000, guard, t, False, END); ev.append(f"challenge {FP.pday(t)} -> {ch['status']} {FP.pday(ch['t']) if ch['t'] else ''} {ch.get('kind') or ''}")
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(100000, guard, tf, True, END); paid += sum(p for _, p in FP.PAYS)
        ev.append(f"funded {FP.pday(tf)} -> {fu['status']} {FP.pday(fu['t']) if fu['t'] else ''} {fu.get('kind') or ''} payouts " + ', '.join(f'{FP.pday(x)} ${p:,.0f}' for x, p in FP.PAYS))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    return dict(events=ev, challenges=fees // 463, paid=round(paid), fees=fees, net=round(paid - fees))
out = {'A installed guard': run(make(False), True), 'B guard without the room caps (blocked trades taken)': run(make(True), True), 'C no guard': run(make(False), False)}
(H / f'WHATIF2026{TAG}.json').write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, {a: b for a, b in v.items() if a != 'events'}); [print('   ', e) for e in v['events']]
