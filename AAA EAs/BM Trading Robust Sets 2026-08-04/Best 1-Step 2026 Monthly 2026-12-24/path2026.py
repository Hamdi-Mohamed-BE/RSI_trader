"""2026-12-24 owner: "if I had started a 100k account since Jan 2026 what would I have made on a monthly basis".
One real path: FTMO 1-Step $100k challenge from Thu 2026-01-01 (current 12 EAs = INPUTS-WEEK.json = Add Donchian S_3WG; guarded and no guard, 0.5%) -> funded 3 days after the pass
(fullpath HANDOVER_DAYS) -> rewards every 30 days (owner rule; FTMO allows 14): first reward when >= 30 days into the cycle, flat at a Prague midnight, profit > 0 and best day <= 50% of the
cycle profit; 90% split; then the account re-bases to $100k (REINSTALL / FTMOAcceptWithdrawals) and the next cycle starts. After a breach a new challenge starts the next day (fee not counted).
Engine = Best 1-Step Last Week 2026-12-20/fullpath.py phase() unchanged except the cycle length 14 -> 30 days (asserted source edit). Data end 2026-12-15.
python path2026.py [CUR|PA|PB] -> PATH2026[-PA|-PB].json (PA / PB = Three Profiles 2026-12-24 INPUTS; same FTMO 1-Step $100k guard; extra specs UK100 0.05 / ETHUSD 0.1 / DE30 0.07 min lot)"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
PROF = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('CUR', 'PA', 'PB') else 'CUR'
INP = H / 'INPUTS-WEEK.json' if PROF == 'CUR' else B / f'Three Profiles 2026-12-24/INPUTS-{PROF}.json'
SUF = '' if PROF == 'CUR' else f'-{PROF}'
src = (B / 'Best 1-Step Last Week 2026-12-20/fullpath.py').read_text(encoding='utf-8')
assert src.count('cycle_ok_from = t0 + 14 * 86400') == 1; src = src.replace('cycle_ok_from = t0 + 14 * 86400', 'cycle_ok_from = t0 + CYCLE * 86400')
assert src.count("return dict(status='open', t=None, payout=0.0, trades=n)") == 1; src = src.replace("return dict(status='open', t=None, payout=0.0, trades=n)", "return dict(status='open', t=None, payout=0.0, trades=n, balance=round(bal, 2), best_day=round(max(day_pnl.values(), default=0), 2))")
G = dict(__name__='fp', __file__=str(B / 'Best 1-Step Last Week 2026-12-20/fullpath.py')); exec(compile(src.split("if __name__ == '__main__':")[0], 'fullpath30', 'exec'), G)
G['CYCLE'] = 30; G['SRC'] = INP; G['SPEC'].update({'UK100': (0.05, 0.01), 'ETHUSD': (0.1, 0.01), 'DE30': (0.07, 0.01)}); G['load']()
C = 100000; END = G['END']; pts, pday = G['pts'], G['pday']; out = {}
for guard in (True, False):
    ev = []; t = pts(date(2026, 1, 1)); te = pts(END); funded = False; start = t; ch = 1
    while t < te:
        r = G['phase'](C, guard, t, funded, te); d = pday(r['t']) if r['t'] else None
        ev.append(dict(phase='funded' if funded else f'challenge {ch}', start=pday(start).isoformat(), status=r['status'], kind=r.get('kind'), day=d.isoformat() if d else None, payout=r['payout'], trades=r['trades'], balance_at_data_end=r.get('balance'), best_day_open_cycle=r.get('best_day')))
        if r['status'] == 'open': break
        if r['status'] == 'passed': funded = True; t = start = pts(d + timedelta(days=G['HANDOVER_DAYS']))
        elif r['status'] == 'paid': t = start = r['t']
        else: funded = False; ch += 1; t = start = pts(d + timedelta(days=1))
    out['guard' if guard else 'noguard'] = ev
(H / f'PATH2026{SUF}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, ev in out.items():
    print(k)
    for e in ev: print('  ', e)
