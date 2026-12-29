"""Owner 2026-12-27: detailed FTMO 1-Step $100k paths with the FTMO-adjusted profiles (ftmo_sim.py streams) from 2024-01-01 and from 2020-01-01 to the data end 2026-12-15.
Same engine / rules as Best 1-Step Add Range Breakout 2026-12-26/paths.py (guard NEW_US2, fee $463, payout every 30 days at 90%, new challenge the day after any loss).
Exness baselines CUR_SW_EMA3 / STD_SW_EMA3 from that folder. -> PATHS_FTMO.json"""
import importlib.util, json, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent; SRCD = H.parent / 'Best 1-Step Add Range Breakout 2026-12-26'
s = importlib.util.spec_from_file_location('paths0', SRCD / 'paths.py'); P0 = importlib.util.module_from_spec(s); s.loader.exec_module(P0); RC = P0.RC
STREAMS = {'CUR_SW_EMA3': SRCD, 'FT_CUR_MEAS': H, 'FT_CUR_CONS': H, 'STD_SW_EMA3': SRCD, 'FT_STD_MEAS': H, 'FT_STD_CONS': H}
out = json.loads((H / 'PATHS_FTMO.json').read_text()) if (H / 'PATHS_FTMO.json').exists() else {}
for k, folder in STREAMS.items():
    if k in out: continue
    RC.S = folder; F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
    out[k] = {}
    for name, st in (('from2020', date(2020, 1, 1)), ('from2024', date(2024, 1, 1))):
        x = P0.path(FP, st, END); y = defaultdict(lambda: [0, 0])
        for p in x['payout_list']: y[p['date'][:4]][0] += 1; y[p['date'][:4]][1] += p['payout']
        x['payouts_by_year'] = {a: dict(payouts=b[0], paid=b[1]) for a, b in sorted(y.items())}; out[k][name] = x
        print(k, name, {a: x[a] for a in ('challenges_bought', 'challenges_failed', 'challenges_passed', 'funded_lost', 'payouts', 'paid', 'fees', 'net', 'days_to_pass')}, x['trades'], flush=True)
    (H / 'PATHS_FTMO.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
