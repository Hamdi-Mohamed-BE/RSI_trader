"""Two-phase FTMO 1-Step path (owner agreed 2026-12-04): challenge on one stream / risk, funded on another (Ready for FTMO style: challenge 0.75%, funded 0.5%).
Same engine rules as Multi Firm Funded 2026-11-17/sim_crb.py (account() re-implemented with separate challenge / funded day rows); MC paths use the SAME
28-day block draws for both streams (same seed), history = every 14-day start. A funded breach buys a new challenge (challenge stream again).
Run from AAA EAs/EA store: uv run python "<this>" -> HYBRID.json"""
import importlib.util, json, statistics, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; MF = H.parent / 'Multi Firm Funded 2026-11-17'
s = importlib.util.spec_from_file_location('sc', MF / 'sim_crb.py'); S = importlib.util.module_from_spec(s); sys.argv = ['x']; s.loader.exec_module(S)
import random
T = S.TYPES['FTMO_1S']


def account(rch, rf, fch, ff, cost=0.0):
    NM, MONTH = S.NM, S.MONTH; inc = [0.0] * NM; fees = [0.0] * NM
    st = dict(buys=0, breaches_ch=0, breaches_f=0, payouts=0, first_payout_day=None, first_funded_day=None, buys_to_first_funded=None, days_funded=0)
    state = 'buy'; size = T['size']
    for d in range(len(rch)):
        m = min(NM - 1, int(d / MONTH))
        if state == 'buy':
            fees[m] += T['fee']; st['buys'] += 1; state = 'ch'; b = hwm = 1.0; dp = []
        if state == 'wait':
            if d < ready: continue
            state = 'fund'; b = hwm = 1.0; dp = []; next_pay = d + T['first']
            if st['first_funded_day'] is None: st['first_funded_day'] = d; st['buys_to_first_funded'] = st['buys']
        f = fch if state == 'ch' else ff
        dc, fl0, mn, fl1, ntr = rch[d] if state == 'ch' else rf[d]
        if cost: dc -= cost * ntr; mn -= cost * ntr
        if state == 'fund': st['days_funded'] += 1
        floor = min(hwm - T['ml'], 1.0); mineq = b + f * mn
        if mineq <= floor + 1e-12 or b - mineq >= T['daily'] - 1e-12:
            st['breaches_ch' if state == 'ch' else 'breaches_f'] += 1; state = 'buy'; continue
        b += f * dc; hwm = max(hwm, b); dp.append(f * dc)
        if state == 'ch':
            prof = b - 1
            if prof >= T['phases'][0][0] - 1e-12 and prof > 0 and max(dp) <= T['best'] * prof + 1e-12: state = 'wait'; ready = d + 4
        elif d >= next_pay:
            prof = b - 1
            if prof > 0 and max(dp) <= T['best'] * prof + 1e-12:
                inc[m] += T['split'] * prof * size; st['payouts'] += 1
                if st['first_payout_day'] is None: st['first_payout_day'] = d
                b = hwm = 1.0; dp = []; next_pay = d + T['cycle']
    return [i - x for i, x in zip(inc, fees)], st


def rows(v): return [tuple(r) for r in json.loads((MF / f'DAYS_{v}.json').read_text())['rows']]


def summarise(P, fch, ff, cost=0.0):
    M, St = zip(*(account(a, b, fch, ff, cost) for a, b in P)); M = np.array(M); tot = M.sum(1); n = len(P)
    ff_ = [s['first_funded_day'] for s in St if s['first_funded_day'] is not None]; fp = [s['first_payout_day'] for s in St if s['first_payout_day'] is not None]
    return dict(n=n, first_try=round(100 * sum(1 for s in St if s['buys_to_first_funded'] == 1) / n, 1),
                funded_within={w: round(100 * sum(1 for x in ff_ if x <= w) / n, 1) for w in (30, 60, 90, 180)}, median_days=statistics.median(ff_) if ff_ else None,
                attempts=round(statistics.mean(s['buys_to_first_funded'] for s in St if s['buys_to_first_funded']), 2) if ff_ else None,
                month_median=round(float(np.median(tot) / S.NM)), month_mean=round(float(tot.mean() / S.NM)), total_p10=round(float(np.percentile(tot, 10))),
                total_median=round(float(np.median(tot))), funded_breaches=round(float(np.mean([s['breaches_f'] for s in St])), 2),
                challenge_breaches=round(float(np.mean([s['breaches_ch'] for s in St])), 2), buys=round(float(np.mean([s['buys'] for s in St])), 2),
                first_payout_median=statistics.median(fp) if fp else None, payouts=round(float(np.mean([s['payouts'] for s in St])), 1),
                funded_share=round(float(np.mean([s['days_funded'] for s in St]) / S.HORIZON * 100), 1))


cur, mom = rows('N75_GBA'), rows('N75_GBA_MOM'); assert len(cur) == len(mom)
rnd = random.Random(S.SEED); nb = len(cur) // S.BLOCK; need = S.HORIZON // S.BLOCK + 1; idx = [[rnd.randrange(nb) for _ in range(need)] for _ in range(S.PATHS)]
def path(r, ks): out = []; [out.extend(r[k * S.BLOCK:(k + 1) * S.BLOCK]) for k in ks]; return out[:S.HORIZON]  # noqa: E702
starts = range(0, len(cur) - S.HORIZON + 1, 14)
ARMS = {'H0 current -> current (Ready for FTMO today)': (cur, cur), 'H1 current -> +MOM funded (recommended)': (cur, mom), 'H2 +MOM -> +MOM': (mom, mom)}
out = {}
for name, (a, b) in ARMS.items():
    mc = [(path(a, k), path(b, k)) for k in idx]; hi = [(a[s_:s_ + S.HORIZON], b[s_:s_ + S.HORIZON]) for s_ in starts]
    for fch, ff in ((0.0075, 0.005), (0.005, 0.005)):
        key = f'{name} | challenge {fch * 100:g}% funded {ff * 100:g}%'
        out[key] = dict(mc=summarise(mc, fch, ff), hist=summarise(hi, fch, ff), mc_cost005=summarise(mc, fch, ff, 0.05))
        print(key, '\n   MC', out[key]['mc'], '\n   HIST', out[key]['hist'], '\n   +0.05R', {k: out[key]['mc_cost005'][k] for k in ('first_try', 'month_median', 'funded_breaches')}, flush=True)
(H / 'HYBRID.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
