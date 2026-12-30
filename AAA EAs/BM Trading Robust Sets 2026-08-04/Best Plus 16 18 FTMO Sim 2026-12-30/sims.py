# 2026-12-30: copy of Profiles Swap NightFollow 2026-12-29/sims.py for INPUTS-P15 / INPUTS-P18 (streams.py), weekday starts 2022-01-03 -> 2025-12-15, same engine / guard / paths.
"""FTMO 1-Step $100k sims of the OLD / NEW streams (streams.py), engine = Best Profile Search sim.py (installed guard NEW_US2 + Gold Breakout pending pair reservations), guard and no guard,
0.5% both phases, payout every 30 d. History: every weekday start (P16 2020-01-01, CUR / STD 2022-01-03) -> 2025-12-15, 3-year funded totals. Single paths ($100k, fee $463, new challenge the
day after a loss, payout every 30 d) from 2025-01-01 (owner point 5), 2026-01-01 and the stream start. Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers] -> SIMS.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = None
def init(stream):
    global F
    SIM = load('bps_sim', BPS / 'sim.py'); SIM.S = H; F = SIM.setup(stream, 0, 0)
def one(a):
    d, guard = a; FP = F.FP; DAY = 86400
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, guard, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, guard, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out
def path(stream, start, guard, C=100000, fee=463):
    init(stream); FP = F.FP; FP.load(); END = FP.pts(date(2026, 12, 15)); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    t = FP.pts(start); ev = []; fees = 0; paid = 0.0; failed = lost = 0; first = None
    while t < END:
        fees += fee; ch = FP.phase(C, guard, t, False, END)
        if ch['status'] != 'passed':
            ev.append(f"challenge {FP.pday(t)} -> {ch['status']}" + (f" {FP.pday(ch['t'])}" if ch['status'] == 'breach' else ''))
            if ch['status'] != 'breach': break
            failed += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        ev.append(f"challenge {FP.pday(t)} -> PASSED {FP.pday(ch['t'])}"); first = first or str(FP.pday(ch['t'])); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []
        fu = FP.phase(C, guard, tf, True, END)
        for tt, p in FP.PAYS: ev.append(f"  payout {FP.pday(tt)} ${p:,.0f}"); paid += p
        ev.append(f"  funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])}" if fu['status'] == 'breach' else 'alive at data end'))
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    pays = [e for e in ev if e.startswith('  payout')]
    return dict(challenges=fees // fee, failed=failed, funded_lost=lost, first_pass=first, payouts=len(pays), paid=round(paid), net=round(paid - fees), events=ev)
if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 10; SM = load('bps_sim0', BPS / 'sim.py'); P = H / 'SIMS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    for prof, first in (('P15', date(2022, 1, 3)), ('P18', date(2022, 1, 3))):
        starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
        for ver in ('',):
            k = prof
            for guard in (True, False):
                name = f'{k} {"guard" if guard else "no guard"}'
                if name in OUT: continue
                with ProcessPoolExecutor(W, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, [(d, guard) for d in starts], chunksize=20))
                OUT[name] = dict(history=SM.summ(res), paths={nm: path(k, st, guard) for nm, st in (('from2025', date(2025, 1, 1)), ('from2026', date(2026, 1, 1)), (f'from{first.year}', first))})
                g = OUT[name]['history']['all starts']; P.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
                print(name, '| pass180', g['pass_180'], 'lost', g['lost'], 'days', g['days_median'], 'fundlost12m', g.get('funded_lost_12m_pct'), '3y med', g.get('total_3y_median'), '/month', g.get('per_month_alive_median'),
                      '|', {n: (x['challenges'], x['funded_lost'], x['payouts'], x['net']) for n, x in OUT[name]['paths'].items()}, flush=True)
    print('DONE')
