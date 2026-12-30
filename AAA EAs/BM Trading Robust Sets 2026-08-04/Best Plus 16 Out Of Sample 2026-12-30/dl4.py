"""Owner 2026-12-30 "limit daily loss on 2 steps to 4% and see if this effects the results". Same engine / streams / windows as ftmo2step.py (installed 2-Step pick:
challenge 0.25% + close all at target, funded 0.25%, FTMO limits). Variants, applied in BOTH challenge and funded:
  BASE  = installed (only FTMO's 5% daily)
  RES4  = refuse a new entry if the day could lose more than 4% if every open stop is hit (daily reserve 4%)
  LATCH4= no new entries for the rest of the day once equity is 4% below the day-start balance
  CLOSE4= close everything once equity is 4% below the day-start balance (rest of the day stopped)
  RES4+CLOSE4. $25k, every weekday start. -> DL4.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2
VAR = {'BASE': (0, 0, 0), 'RES4': (0, .04, 0), 'LATCH4': (.04, 0, 0), 'CLOSE4': (0, 0, .04), 'RES4+CLOSE4': (0, .04, .04)}
def _patch():
    F2.pch = lambda r, oc, dr, tg, ld=0, hc=0: np.array([r, ld, dr, oc, 0, hc, 0, tg, 0.0] + list(F2.V), float)
    F2.pfu = lambda r, oc, dr, hc0, ld=0, hc=0: np.array([r, ld, dr, oc, 0, max(hc0, hc), 0, 0, 0.0] + list(F2.V), float)
def one(job): _patch(); return F2.one(job)
def jobs(ss, v):
    ld, dr, hc = VAR[v]; return [(s, (.0025, 0, dr, 1, ld, hc), (.0025, 0, dr, 0, ld, hc)) for s in ss]
if __name__ == '__main__':
    out = {}; win = {'IN 2022-25': F2.starts(date(2022, 1, 3), date(2025, 12, 15)), 'IN 2024-25': F2.starts(date(2024, 1, 1), date(2025, 12, 15)), 'OOS 2020-21': F2.starts(date(2020, 1, 2), date(2021, 6, 30))}
    for w, ss in win.items():
        with ProcessPoolExecutor(11, initializer=F2.init, initargs=('OOS' if w.startswith('OOS') else 'IN',)) as ex:
            for v in VAR:
                out[f'{w} | {v}'] = s = F2.summ(list(ex.map(one, jobs(ss, v), chunksize=24)))
                print(w, v, {k: s.get(k) for k in ('pass_60', 'pass_180', 'challenges_lost', 'pass_days_q', 'funded_lost_12m', 'paid_12m_q', 'paid_365_from_start_mean')}, flush=True)
    (H / 'DL4.json').write_text(json.dumps(out, indent=1, default=str))
