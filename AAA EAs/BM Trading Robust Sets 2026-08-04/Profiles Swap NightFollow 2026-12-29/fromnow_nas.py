"""Owner 2026-12-29: "if i run steady now when i expect the pass date and when i expect first payout?" Live FTMO 1-Step $10k at ~$9,800 (highest EOD balance $10,000 assumed), start Wed 2026-12-30,
Steady 12 NEW (as just built: RSI VWAP + Selective out, NightFollow B in) vs OLD, FTMO-price streams with FTMO swaps (INPUTS-STD_*.json). Engine = FTMO vs Exness All EAs/fromnow_ftmo.py
(Best Profile Search fromnow.py: guard NEW_US2, 0.5% both phases, FTMO trailing floor never locks, funded = fresh $10k 3 days after the pass, payout every 30 d at 90%), every weekday start
2022-01-03 -> 2025-12-15. -> FROMNOW_NAS.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; S0 = H.parent / 'Best Profile Search 2026-12-25'
s = importlib.util.spec_from_file_location('fromnow0', S0 / 'fromnow.py'); FN = importlib.util.module_from_spec(s); sys.path.insert(0, str(S0)); s.loader.exec_module(FN)
def init(stream): FN.RC.S = H; FN._init(stream)
def one(a): return FN._one(a)
if __name__ == '__main__':
    starts = [d for d in (date(2022, 1, 3) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2022, 1, 3)).days)) if d.weekday() < 5]
    MON = date(2026, 12, 30); OUT = {}; q = FN.q
    for k in ('STD_NEW_NAS', 'STD_OLD_NAS'):
        with ProcessPoolExecutor(6, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, [(d, True) for d in starts], chunksize=20))
        for seg, a, z in (('all', '2022', '2026'), ('2022-2023', '2022', '2024'), ('2024-2025', '2024', '2026')):
            r = [x for x in res if a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']; f = [x for x in r if x['ch'] == 'passed']
            p1 = [x['pays'][0] for x in f if x['pays']]
            st = dict(starts=n, pass_pct=round(100 * len(ps) / n, 1), lost_pct=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1),
                      pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                      pass_days=[q(ps, p) for p in (.25, .5, .75)], payout_pct=round(100 * len(p1) / n, 1),
                      funded_lost_12m=round(100 * sum(x['fu'] == 'breach' for x in f) / max(1, len(f)), 1),
                      funded_lost_before_payout=round(100 * sum(x['fu'] == 'breach' and not x['pays'] for x in f) / max(1, len(f)), 1),
                      payout_day=[q([p[0] for p in p1], p) for p in (.25, .5, .75)], payout_usd=[q([p[1] for p in p1], p) for p in (.25, .5, .75)],
                      payouts_12m_median=q([sum(v for _, v in x['pays']) for x in f], .5), payouts_12m_count_median=q([len(x['pays']) for x in f], .5))
            st['pass_dates'] = [str(MON + timedelta(days=x - 1)) if x else None for x in st['pass_days']]
            st['payout_dates'] = [str(MON + timedelta(days=x - 1)) if x else None for x in st['payout_day']]
            OUT[f'{k} | {seg}'] = st; print(f'{k} | {seg}', json.dumps(st), flush=True)
    (H / 'FROMNOW_NAS.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
