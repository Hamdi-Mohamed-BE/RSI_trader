"""2026-12-22 owner: "compare all the option profiles we have side by side: expected pass date and rate, expected first payout value after 30 days of funded,
values on a 10k FTMO account". path.py replay (FTMO 1-Step $10k, 0.5% of balance, guard as installed or no guard, funded 3 d after the pass, first reward
>= 30 days after the first funded trade, then every 30 d, 90% split), ONE ACCOUNT per start, start every STEP-th weekday 2020-01-01 -> 2025-11-28, 400 d max.
In-sample replay of native ledgers (same streams as the 2026-12-21 profile studies). python compare10k.py [step] -> COMPARE_10K.json"""
import json, sys, time, statistics as st
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import path as P
B = Path(__file__).resolve().parent.parent
PROFILES = {  # key: (label, stream file)
    'CUR':    ('Current build: 12 EAs with Donchian (installed)', 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CUR.json'),
    'OLD3WG': ('Previous build: 12 EAs with 3 Way Gold', 'Best 1-Step USDJPY Replace 2026-12-21/INPUTS-CUR.json'),
    'CURRS':  ('Current + Relative Strength (13 EAs)', 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CURRS.json'),
    'CURTT':  ('Current + Turnaround Tuesday DE40 (13)', 'Best 1-Step Add Turnaround Tuesday 2026-12-21/INPUTS-CURTT.json'),
    'ADDATR': ('Current + ATR Candle gold (13)', 'Best 1-Step Add ATR Candle 2026-12-21/INPUTS-ADD.json'),
    'NORSI':  ('Current minus RSI VWAP (11)', 'Best 1-Step No RSI VWAP 2026-12-21/INPUTS-NORSI.json'),
    'CUT7':   ('Cut under 50R (7 EAs)', 'Best 1-Step Cut Under 50R 2026-12-21/INPUTS-CUT7.json'),
    'C7G7TT': ('Core 7 Plus: 7 + USDJPY NYC + TT DE40 (9)', 'Best 1-Step Core 7 Plus 2026-12-21/INPUTS-C7G7TT.json'),
    'RG7':    ('USDJPY London -> NYC breakout (G7)', 'Best 1-Step USDJPY Replace 2026-12-21/INPUTS-RG7.json'),
    'RG8':    ('USDJPY London -> Daily breakout (G8)', 'Best 1-Step USDJPY Replace 2026-12-21/INPUTS-RG8.json'),
    'RMF':    ('USDJPY London -> merged G7+G8 (full risk)', 'Best 1-Step USDJPY Replace 2026-12-21/INPUTS-RMF.json'),
    'GOLD':   ('Gold EAs only (6)', 'Best 1-Step By Symbol 2026-12-21/INPUTS-GOLDN.json'),
    'NAS':    ('US100 EAs only (5)', 'Best 1-Step By Symbol 2026-12-21/INPUTS-NAS.json'),
    'UJ':     ('USDJPY EAs only (4)', 'Best 1-Step By Symbol 2026-12-21/INPUTS-UJN.json'),
}
P.SPEC['DE30'] = (0.07, 0.01)
for k, (_, f) in PROFILES.items(): P.SRC[k] = B / f
CACHE = {}
def ev(name):
    if name not in CACHE:
        CACHE.clear(); P.START = date(2020, 1, 1); CACHE[name] = P.events(name)
    return CACHE[name]
P_events = P.events
def task(args):
    name, guard, starts = args; E = ev(name); P.events = lambda n: E; out = []
    for d in starts:
        P.START = date.fromisoformat(d); P.END = P.START + timedelta(days=400); P.C = 10000.0; P.R1 = 50.0
        r = P.run((name, guard, False)); log = r['log']
        pas = next((l for l in log if l[0] == 'passed'), None); pay = next((l for l in log if l[0] == 'payout'), None); br = next((l for l in log if l[0] == 'breach'), None)
        fs = next((l for l in log if l[0] == 'funded_start'), None)
        out.append(dict(start=d, passed=(date.fromisoformat(pas[1]) - P.START).days if pas else None,
                        pay_day=(date.fromisoformat(pay[1]) - P.START).days if pay else None, pay=pay[2] if pay else None,
                        pay_after_funded=(date.fromisoformat(pay[1]) - date.fromisoformat(fs[1])).days if pay and fs else None,
                        lost=(br[1] if br and (not pay or br[2] <= pay[1]) else None)))
    P.events = P_events; return name, guard, out
def summ(rows):
    n = len(rows); ps = sorted(r['passed'] for r in rows if r['passed'] is not None); pr = [r for r in rows if r['pay'] is not None]
    pv = sorted(r['pay'] for r in pr); pd_ = sorted(r['pay_day'] for r in pr); q = lambda a, f: a[min(len(a) - 1, int(f * len(a)))] if a else None
    return dict(starts=n, pass_rate=round(100 * len(ps) / n, 1), pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1),
                pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1), pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1),
                pass_median_day=st.median(ps) if ps else None, challenge_lost=round(100 * sum(r['lost'] == 'challenge' for r in rows) / n, 1),
                funded_lost_before_pay=round(100 * sum(r['lost'] == 'funded' for r in rows) / n, 1), paid=round(100 * len(pr) / n, 1),
                pay_day_median=st.median(pd_) if pd_ else None, pay_day_p25=q(pd_, .25), pay_day_p75=q(pd_, .75),
                pay_after_funded_median=st.median(r['pay_after_funded'] for r in pr) if pr else None,
                pay_median=round(st.median(pv), 2) if pv else None, pay_mean=round(st.mean(pv), 2) if pv else None, pay_p25=q(pv, .25), pay_p75=q(pv, .75))
if __name__ == '__main__':
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 3; only = sys.argv[2].split(',') if len(sys.argv) > 2 else list(PROFILES)
    days = []; d = date(2020, 1, 1)
    while d <= date(2025, 11, 28):
        if d.weekday() < 5: days.append(d.isoformat())
        d += timedelta(days=1)
    starts = days[::step]; CH = 40; t0 = time.time()
    tasks = [(k, g, starts[i:i + CH]) for k in only for g in (True, False) for i in range(0, len(starts), CH)]
    res = {}
    with ProcessPoolExecutor(10) as ex:
        for k, g, out in ex.map(task, tasks): res.setdefault(f'{k}|{"guard" if g else "noguard"}', []).extend(out)
    S = {k: dict(label=PROFILES[k.split('|')[0]][0], **summ(v)) for k, v in res.items()}
    (Path(__file__).parent / ('COMPARE_10K.json' if len(only) == len(PROFILES) else 'COMPARE_10K_pilot.json')).write_text(json.dumps(dict(step=step, starts=len(starts), summary=S, rows=res), indent=0))
    for k, v in S.items(): print(k, {q: v[q] for q in ('pass_rate', 'pass_60', 'pass_median_day', 'challenge_lost', 'paid', 'pay_day_median', 'pay_median', 'pay_mean')})
    print('seconds', round(time.time() - t0))
