"""2026-12-24 owner: "Shrink + no 3-second refusal and best-day cap 4.9%: show full details, pass rate, median days, full 3-year return".
FTMO 1-Step $100k, CURRENT profile stream, engine = fullpath.py phase() (installed guard replay) with:
  CUR  installed guard (refuse when open risk 2.5% / symbol 1.5% / daily reserve 2.5% would break, best-day stop +4.5%, 3 s spacing)
  NEW  shrink-to-fit (open smaller to the room left; skip if < 0.1% risk or below minimum lot), no 3 s refusal, best-day stop +4.9%
  both keep: 0.5% of balance, 7 entries / 3 losses a day, 2.5% day latch, target gate, floor stop OFF.
Challenge: every weekday start 2020-01-01 -> 2025-12-15, 12-month horizon. Funded (after a 3-day handover): payout every 30 days when flat, in profit and best day <= 50%
(FTMO Consistency); reward 90%; after a payout the account is back at $100k and the trailing floor re-bases (guard FTMOAcceptWithdrawals + reinstall assumption, as in
earlier REINSTALL sims); runs until breach or 3 years / data end. 3-year totals only from funded starts with 3 full years of data. In-sample history replay (no Monte Carlo)."""
import json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('fp', B / 'Best 1-Step Last Week 2026-12-20/fullpath.py'); FP = importlib.util.module_from_spec(spec); spec.loader.exec_module(FP)
FP.SRC = B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; FP.SIM_START = date(2020, 1, 1); FP.END = date(2026, 12, 15)
src = "def phase(" + Path(spec.origin).read_text(encoding='utf-8').split("def one(args):")[0].split("def phase(")[1]
OLD = """            if guard:
                e = eq(); cap = 0.005 * bal
                if (latch or ent >= 7 or losses >= 3 or e - anchor >= 0.045 * C - 1e-8 or (not funded and bal >= 1.1 * C - 1e-9 and best_ok())
                        or sum(p['risk'] for p in live.values()) + risk > 0.025 * bal + 1e-7
                        or sum(p['risk'] for p in live.values() if p['sym'] == c['symbol']) + risk > 3 * cap + 1e-7
                        or anchor - (min(e, bal - sum(p['risk'] for p in live.values())) - risk) > 0.025 * C + 1e-8 or t < last + 3): continue
"""
NEW = """            if guard:
                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['sym'] == c['symbol'])
                if latch or ent >= 7 or losses >= 3 or (not funded and bal >= 1.1 * C - 1e-9 and best_ok()): continue
                if e - anchor >= BESTCAP * C - 1e-8: continue
                if SPACING and t < last + 3: continue
                room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, 0.025 * C - (anchor - min(e, bal - opn)))
                if risk > room + 1e-7:
                    if not FIT: continue
                    mn, st = SPEC[c['symbol']]; lot = round(math.floor(room / c['unit_risk'] / st + 1e-9) * st, 2); risk = lot * c['unit_risk']
                    if lot < mn - 1e-9 or risk < 0.001 * bal: continue
"""
PAYOLD = "            if funded and t >= cycle_ok_from and not live and best_ok(): return dict(status='paid', t=t, payout=round(0.9 * (bal - C), 2), trades=n)\n"
PAYNEW = """            if funded and t >= cycle_ok_from and not live and best_ok():
                PAYS.append((t, round(0.9 * (bal - C), 2))); bal = float(C); hwm = float(C); anchor = float(C); day_pnl.clear(); cycle_ok_from = t + 30 * 86400
"""
for a, b in [(OLD, NEW), (PAYOLD, PAYNEW), ("cycle_ok_from = t0 + 14 * 86400", "cycle_ok_from = t0 + 30 * 86400")]:
    assert src.count(a) == 1, a[:60]; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__)
VARS = {'CUR': (False, True, 0.045, False), 'NEW': (True, False, 0.049, False), 'CUR_US2': (False, True, 0.045, True), 'NEW_US2': (True, False, 0.049, True)}   # 2026-12-24 owner: USTEC symbol cap 2% if total / reserve allow
DAY = 86400


def one(args):
    v, d = args
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = VARS[v]; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY); out = dict(v=v, start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; fd = pd_ + timedelta(days=3); tf = FP.pts(fd); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, True, tf, True, tend)
    alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(funded_start=fd.isoformat(), full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1),
               pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def q(v, p): v = sorted(v); return round(v[min(len(v) - 1, int(p * len(v)))], 1) if v else None


if __name__ == '__main__':
    VLIST = sys.argv[2].split(',') if len(sys.argv) > 2 else list(VARS)
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex: res = list(ex.map(one, [(v, d) for v in VLIST for d in starts], chunksize=20))
    S = {}
    for v in VLIST:
        for seg, a, z in (('all starts', '2020', '2026'), ('2020-2023 starts', '2020', '2024'), ('2024-2025 starts', '2024', '2026')):
            r = [x for x in res if x['v'] == v and a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']
            s = dict(starts=n, pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                     pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1), pass_365=round(100 * len(ps) / n, 1), lost=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1),
                     days_p25_median_p75=[q(ps, .25), q(ps, .5), q(ps, .75)])
            f = [x for x in r if x['ch'] == 'passed']; f3 = [x for x in f if x['full3y']]
            if f:
                fp = [x['pays'][0] for x in f if x['pays']]
                s.update(first_payout_pct_of_funded=round(100 * len(fp) / len(f), 1), first_payout_day_median=q([p[0] for p in fp], .5), first_payout_median=q([p[1] for p in fp], .5),
                         funded_lost_12m_pct=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in f) / len(f), 1))
            if f3:
                tot = [sum(p for _, p in x['pays']) for x in f3]; months = [x['alive_days'] / 30.44 for x in f3]
                s.update(funded_3y_starts=len(f3), total_3y_p25_median_p75=[q(tot, .25), q(tot, .5), q(tot, .75)], total_3y_mean=round(sum(tot) / len(tot)),
                         per_month_alive_median=q([t / max(m, 1) for t, m in zip(tot, months)], .5), payouts_3y_median=q([len(x['pays']) for x in f3], .5),
                         lost_36m_pct=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / len(f3), 1), alive_days_median=q([x['alive_days'] for x in f3], .5),
                         end_to_end_3y_median_per_challenge=q([sum(p for _, p in x['pays']) if x.get('full3y') else 0 for x in r if x['ch'] != 'passed' or x.get('full3y')], .5))
            S[f'{v} | {seg}'] = s; print(v, '|', seg, json.dumps(s), flush=True)
    (H / ('FULL3Y.json' if len(sys.argv) <= 2 else 'FULL3Y-' + sys.argv[2].replace(',', '_') + '.json')).write_text(json.dumps(dict(summary=S, runs=res), indent=1), encoding='utf-8'); print('saved')
