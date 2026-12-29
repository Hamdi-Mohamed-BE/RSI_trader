"""Owner 2026-12-29: "Steady 12 OLD + Nasdaq 5M without rsi vwap, selective orb and orb vp (show this results) on ftmo". STD_OLD_NAS minus XAU RSI VWAP, US100 Selective ORB V3, Gold ORB VP Volume
Confirmed = 11 charts. Same sims as nas.py (guard / no guard, $100k 2022-25 weekday starts, paths 2022 / 2025 / 2026) -> SIMS_CUT3.json; fromnow (live $10k at $9,800) -> FROMNOW_CUT3.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sims as SI
CUT = ('xau-rsi-vwap', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed')
if __name__ == '__main__':
    d = json.loads((H / 'INPUTS-STD_OLD_NAS.json').read_text()); n0 = len(d['candidates']); d['candidates'] = [c for c in d['candidates'] if c['ea'] not in CUT]
    (H / 'INPUTS-STD_OLD_NAS_CUT3.json').write_text(json.dumps(d), encoding='utf-8'); print('trades', n0, '->', len(d['candidates']))
    SM = SI.load('bps_sim0', SI.BPS / 'sim.py'); P = H / 'SIMS_CUT3.json'; OUT = {}; first = date(2022, 1, 3)
    starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    k = 'STD_OLD_NAS_CUT3'
    for guard in (True, False):
        name = f'{k} {"guard" if guard else "no guard"}'
        with ProcessPoolExecutor(8, initializer=SI.init, initargs=(k,)) as ex: res = list(ex.map(SI.one, [(d_, guard) for d_ in starts], chunksize=20))
        OUT[name] = dict(history=SM.summ(res), paths={nm: SI.path(k, st, guard) for nm, st in (('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)), ('from2022', first))})
        g = OUT[name]['history']['all starts']; P.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
        print(name, '| pass60', g.get('pass_60'), 'pass180', g['pass_180'], 'lost', g['lost'], 'days', g['days_median'], 'fundlost12m', g.get('funded_lost_12m_pct'), '3y med', g.get('total_3y_median'),
              '/month', g.get('per_month_alive_median'), '|', {n: (x['challenges'], x['failed'], x['funded_lost'], x['payouts'], x['net']) for n, x in OUT[name]['paths'].items()}, flush=True)
    print('DONE')
