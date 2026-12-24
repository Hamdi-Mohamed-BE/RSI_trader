"""2026-12-21 owner: "let's always count 30 days on first payout from now on and avg too is each 30 days".
Funded FTMO 1-Step model with the payout cycle changed from 14 to 30 days: first reward request 30 days after the first funded trade, then every 30 days
(all profit withdrawn, 90% split, best day <= 50% of the cycle profit, guard re-installed after each reward = REINSTALL). Everything else = the frozen engine
of Best 1-Step USDJPY Replace 2026-12-21 (2020-01-01 -> 2026-12-15, $100k, 0.5% per EA, MC same seed). Reports per-payout average / median as well.
Streams: CUR = current build (Donchian, S_3WG), CURTT = + Turnaround Tuesday DE40, CUT7 = the 7 EAs >= 50R.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" <name> [<name> ...]"""
import importlib.util, json, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
SRC = {'CUR': B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json', 'CURTT': B / 'Best 1-Step Add Turnaround Tuesday 2026-12-21/INPUTS-CURTT.json',
       'CUT7': B / 'Best 1-Step Cut Under 50R 2026-12-21/INPUTS-CUT7.json'}
DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300); CYCLE = 30
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def job(name):
    REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    dst = H / f'INPUTS-{name}.json'
    if not dst.exists(): dst.write_bytes(SRC[name].read_bytes())
    g, S, F1 = SM.engines(name); prev = S.T.splan_for

    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('DE30', dict(DE_SPEC)); return plan
    S.T.splan_for = splan_for; S.C.P.FIRST_AFTER = CYCLE
    g.make_funded = SM.patch(g, g.make_funded, [('timedelta(days=14)', f'timedelta(days={CYCLE})')])
    rows = []; one = g.funded_one
    def rec(*a, **k): r = one(*a, **k); rows.append(r); return r
    g.funded_one = rec; g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    mc = rows[-S.C.P.PATHS:]; pays = [x for x in mc if x['payouts']]
    per = [x['income'] / x['payouts'] for x in pays]
    f = H / f'F1F-{name}-0.50-REINSTALL.json'; out = json.loads(f.read_text())
    out['payout_cycle_days'] = CYCLE
    out['mc_payouts'] = dict(paths_with_payout=round(len(pays) / len(mc), 4), payouts_per_path_median=statistics.median(x['payouts'] for x in mc),
                             avg_payout_per_30d_mean=round(statistics.mean(per), 2), avg_payout_per_30d_median=round(statistics.median(per), 2),
                             first_payout_day_median=statistics.median(x['first_payout_day'] for x in pays), first_payout_median=round(statistics.median(x['first_payout'] for x in pays), 2),
                             first_payout_mean=round(statistics.mean(x['first_payout'] for x in pays), 2))
    f.write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print(name, json.dumps(out['mc_payouts']), flush=True); return name


if __name__ == '__main__':
    names = [n for n in sys.argv[1:] if not (H / f'F1F-{n}-0.50-REINSTALL.json').exists() or 'payout_cycle_days' not in (H / f'F1F-{n}-0.50-REINSTALL.json').read_text()]
    with ProcessPoolExecutor(len(names) or 1) as ex:
        for n in ex.map(job, names): print('finished', n, flush=True)
    print('ALL DONE', flush=True)
