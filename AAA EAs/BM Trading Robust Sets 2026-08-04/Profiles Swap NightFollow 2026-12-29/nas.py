"""Owner 2026-12-29: "if we add nasdaq 5m to steady how it will perform with ftmo?" STD_NEW_NAS = Steady 12 NEW + Nasdaq 5M (the exact Nasdaq lane of CUR_NEW: FTMO prices, EMA120 trail,
SKIP, DI ON, 0.5%); STD_OLD_NAS for reference. Same sims as sims.py (history, paths) + fromnow (live $10k at $9,800). -> SIMS_NAS.json, FROMNOW_NAS.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import sims as SI
def build():
    nas = [c for c in json.loads((H / 'INPUTS-CUR_NEW.json').read_text())['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum']
    for v in ('NEW', 'OLD'):
        d = json.loads((H / f'INPUTS-STD_{v}.json').read_text()); assert not any(c['ea'] == 'nasdaq-5m-candle-momentum' for c in d['candidates'])
        d['candidates'] = sorted(d['candidates'] + nas, key=lambda c: c['op']); (H / f'INPUTS-STD_{v}_NAS.json').write_text(json.dumps(d), encoding='utf-8'); print(v, len(d['candidates']), 'nasdaq', len(nas))
if __name__ == '__main__':
    build(); SM = SI.load('bps_sim0', SI.BPS / 'sim.py'); P = H / 'SIMS_NAS.json'; OUT = {}; first = date(2022, 1, 3)
    starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    for k in ('STD_NEW_NAS', 'STD_OLD_NAS'):
        for guard in (True, False):
            name = f'{k} {"guard" if guard else "no guard"}'
            with ProcessPoolExecutor(8, initializer=SI.init, initargs=(k,)) as ex: res = list(ex.map(SI.one, [(d, guard) for d in starts], chunksize=20))
            OUT[name] = dict(history=SM.summ(res), paths={nm: SI.path(k, st, guard) for nm, st in (('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)), ('from2022', first))})
            g = OUT[name]['history']['all starts']; P.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
            print(name, '| pass60', g.get('pass_60'), 'pass180', g['pass_180'], 'lost', g['lost'], 'days', g['days_median'], 'fundlost12m', g.get('funded_lost_12m_pct'), '3y med', g.get('total_3y_median'),
                  '/month', g.get('per_month_alive_median'), '|', {n: (x['challenges'], x['failed'], x['funded_lost'], x['payouts'], x['net']) for n, x in OUT[name]['paths'].items()}, flush=True)
    print('DONE')
