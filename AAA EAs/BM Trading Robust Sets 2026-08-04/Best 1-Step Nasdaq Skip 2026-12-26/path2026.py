"""2026 single path (as Guard Fit 2026-12-24/path2026.py): FTMO 1-Step $100k and $25k, challenge from 2026-01-01, funded 3 days after a pass, payout every 30 days,
new challenge the day after any loss (fee $463 / $25k fee EUR 199 ~ $230 ASSUMED from FTMO list), data end 2026-12-15. Streams NREP (installed REPLACE) vs NSKIP; guard NEW_US2
(installed) and no guard. Plus the Nasdaq lane R per month in 2026. -> PATH2026.json"""
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('f3', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); F3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F3); FP = F3.FP
DAY = 86400; END = FP.pts(date(2026, 12, 15)); out = {}
for k in ('NREP', 'NSKIP'):
    FP.SRC = H / f'INPUTS-{k}.json'; FP.EV = None; FP.load()
    d = json.loads(FP.SRC.read_text()); m = defaultdict(float)
    for c in d['candidates']:
        if c['ea'] == 'nasdaq-5m-candle-momentum' and c['op'] >= FP.pts(date(2026, 1, 1)):
            m[datetime.fromtimestamp(c['op'], timezone.utc).strftime('%m')] += (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
    out[k] = {'nasdaq_R_2026_by_month': {x: round(v, 1) for x, v in sorted(m.items())}}
    for C, fee in ((100000, 463), (25000, 230)):
        for guard in (True, False):
            FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F3.VARS['NEW_US2']; t = FP.pts(date(2026, 1, 1)); ev = []; fees = 0; paid = 0.0
            while t < END:
                fees += fee; ch = FP.phase(C, guard, t, False, END)
                if ch['status'] != 'passed':
                    ev.append(f"challenge {FP.pday(t)} -> {ch['status']}" + (f" {FP.pday(ch['t'])} ({ch.get('kind')})" if ch['status'] == 'breach' else ''))
                    if ch['status'] != 'breach': break
                    t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
                ev.append(f"challenge {FP.pday(t)} -> PASSED {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []
                fu = FP.phase(C, guard, tf, True, END)
                for tt, p in FP.PAYS: ev.append(f"  payout {FP.pday(tt)} ${p:,.0f}"); paid += p
                ev.append(f"  funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])} ({fu.get('kind')})" if fu['status'] == 'breach' else 'still alive at data end'))
                if fu['status'] != 'breach': break
                t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
            key = f"{C // 1000}k {'guard' if guard else 'no guard'}"
            out[k][key] = dict(events=ev, challenges=fees // fee, fees=fees, paid=round(paid), net=round(paid - fees))
            print(k, key, 'challenges', fees // fee, 'paid', round(paid), 'net', round(paid - fees)); [print('   ', e) for e in ev]
(H / 'PATH2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
