"""2026 single path, FTMO 1-Step $100k, guard variants of full3y.py (CUR, NEW, CUR_US2, NEW_US2): challenge from 2026-01-01; on a pass, funded 3 days later with a payout
every 30 days (flat, in profit, best day <= 50%); after any loss (challenge or funded) buy a new challenge the next day (fee EUR 399 = $463, the price the owner checked);
data end 2026-12-15. Same replay and assumptions as full3y.py."""
import json, sys
from datetime import date, timedelta
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('f3', H / 'full3y.py'); F3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F3); FP = F3.FP
FEE = 463; DAY = 86400; END = FP.pts(date(2026, 12, 15)); out = {}
for v in ('CUR', 'NEW', 'CUR_US2', 'NEW_US2'):
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F3.VARS[v]; t = FP.pts(date(2026, 1, 1)); ev = []; fees = 0; paid = 0.0
    while t < END:
        fees += FEE; ch = FP.phase(100000, True, t, False, END)
        if ch['status'] != 'passed':
            ev.append(f"challenge {FP.pday(t)} -> {ch['status']}" + (f" {FP.pday(ch['t'])} ({ch.get('kind')})" if ch['status'] == 'breach' else ''))
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        ev.append(f"challenge {FP.pday(t)} -> PASSED {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []
        fu = FP.phase(100000, True, tf, True, END)
        for tt, p in FP.PAYS: ev.append(f"  payout {FP.pday(tt)} ${p:,.0f}"); paid += p
        ev.append(f"  funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])} ({fu.get('kind')})" if fu['status'] == 'breach' else 'still alive at data end'))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    out[v] = dict(events=ev, challenges=fees // FEE, fees=fees, paid=round(paid), net=round(paid - fees))
    print(v, 'challenges', fees // FEE, 'paid', round(paid), 'net', round(paid - fees)); [print('   ', e) for e in ev]
(H / 'PATH2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
