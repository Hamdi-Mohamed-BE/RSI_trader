"""Owner 2026-12-29: "show me results on the steady build for 1 steps vs 2 steps in graphs and also in details the 2026 run".
Current Steady (STD_OLD_NAS, FTMO prices + swaps, 2022-01-03 -> 2026-12-15), $100k.
1-Step = Best Profile Search sim.py engine, installed 1-Step guard (one-click BATs: NEW_US2, 7/3 off, reserve / latch 2.5%), 0.5% both phases, trailing max loss, 90% split,
  payout every 30 d (Profiles Swap NightFollow compare.py). History numbers = COMPARE.json 'Current (one-click, + Nasdaq 5M, no 7/3)'.
2-Step = Best 1-Step FTMO 2-Step 2026-12-23/engine.py (trade level, static 10% max loss, 5% daily, +10% then +5%, >= 4 trading days per phase, next phase the next day,
  funded 4 days after the pass, 80% split, fee refund with the first reward, reward every 30 d) with the Steady 2-Step BAT presets (FIRM_PRESETS FTMO_2S):
  challenge 0.5%, open risk <= 2.5%, close all at target; funded 0.4%, daily reserve 3%. Gold Breakout / USDJPY pending-order reservations are NOT modelled in the
  2-Step engine (they are in the 1-Step engine) -> 2-Step slightly optimistic. Starts: every weekday 2022-01-03 -> 2025-12-15; challenge <= 365 d, funded 3 years.
2026 path: from 2026-01-01, new challenge after any loss; fees 1-Step EUR 399 = $463, 2-Step EUR 439 = $509 (refunded with the first 2-Step reward). -> RESULTS.json"""
import json, sys, importlib.util, inspect, textwrap
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc
sys.path.insert(0, str(B / 'Best 1-Step FTMO 2-Step 2026-12-23')); import engine as E2  # noqa: E402
E2.SRC = B / 'Profiles Swap NightFollow 2026-12-29/INPUTS-STD_OLD_NAS.json'; E2.REFUND = 509 / 1e5
CH = np.array([0.005, 0, 0, 0.025, 0, 0, 0, 1, 0], float); FU = np.array([0.004, 0, 0.03, 0, 0, 0, 0, 0, 0], float); D0 = date(2022, 1, 3)
# python copy of the 2-Step run() that logs every closed P&L (day, amount in account units)
src = textwrap.dedent(inspect.getsource(E2.run.py_func)).replace('@njit(cache=True)\n', '').replace('def run(', 'def run_log(LOG, ')
for a, b in (("bal += f[o] * v; flt -= f[o] * v; st[o] = 2; closed_today = True", "bal += f[o] * v; flt -= f[o] * v; st[o] = 2; closed_today = True; LOG.append((d, f[o] * v))"),
             ("a = act[q]; bal += f[a] * cur[a]; st[a] = 2", "a = act[q]; bal += f[a] * cur[a]; st[a] = 2; LOG.append((d, f[a] * cur[a]))")):
    assert src.count(a) == 1, a; src = src.replace(a, b)
ns = dict(E2.__dict__); exec(src, ns); run_log = ns['run_log']


def two_step_hist(E):
    first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); out = []
    last = (date(2025, 12, 15) - D0).days
    for s in range(0, last):
        if (D0 + timedelta(days=s)).weekday() >= 5: continue
        st, dd = E2.run(*A, first[s], s, 365, 0, CH, np.zeros((E2.MAXP, 2)))
        r = dict(start=str(D0 + timedelta(days=s)), ch='passed' if st == 1 else ('breach' if st == 2 else 'open'))
        if st == 1:
            r['pass_days'] = int(dd); f0 = s + dd + 4; hz = 3 * 365
            if f0 + hz <= E['nd']:
                op = np.zeros((E2.MAXP, 2)); u, v = E2.run(*A, first[f0], f0, hz, 1, FU, op)
                r.update(full3y=True, lost_day=(-u if u < -1 else None), pays=[(float(op[q, 0]), float(op[q, 1]) * 1e5) for q in range(v)])
            else:
                op = np.zeros((E2.MAXP, 2)); u, v = E2.run(*A, first[f0], f0, 365, 1, FU, op) if f0 + 365 <= E['nd'] else (0, 0)
                r.update(full3y=False, lost12=(u < -1 and -u <= 365) if f0 + 365 <= E['nd'] else None)
        out.append(r)
    return out


def summ(res, one_step):
    n = len(res); p = [r['pass_days'] for r in res if r['ch'] == 'passed']; f = [r for r in res if r.get('full3y')]
    tot = [sum(x for _, x in r['pays']) for r in f]
    if one_step: lost12 = [r for r in res if r['ch'] == 'passed' and r.get('fu_end') is not None]
    return dict(starts=n, pass_30=round(100 * sum(d <= 30 for d in p) / n, 1), pass_60=round(100 * sum(d <= 60 for d in p) / n, 1), pass_90=round(100 * sum(d <= 90 for d in p) / n, 1),
                pass_180=round(100 * sum(d <= 180 for d in p) / n, 1), lost=round(100 * sum(r['ch'] == 'breach' for r in res) / n, 1), days_median=float(np.median(p)) if p else None,
                funded_3y_starts=len(f), total_3y_median=round(float(np.median(tot))) if tot else None,
                funded_lost_3y=round(100 * sum(1 for r in f if r.get('lost_day')) / max(1, len(f)), 1),
                funded_lost_12m=round(100 * sum(1 for r in f if r.get('lost_day') and r['lost_day'] <= 365) / max(1, len(f)), 1))


def path2026_two(E):
    """2-Step path from 2026-01-01 with day-by-day closed P&L (account units -> $)"""
    first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
    s = (date(2026, 1, 1) - D0).days; end = (date(2026, 12, 15) - D0).days; ev = []; fees = 0.0; pays = []; DAYPNL = defaultdict(float); refund_paid = False
    while s < end:
        fees += 509; LOG = []; st, dd = run_log(LOG, *A, first[s], s, end - s, 0, CH, np.zeros((E2.MAXP, 2))); st, dd = int(st), int(dd)
        for d, x in LOG: DAYPNL[int(d)] += x * 1e5
        if st != 1:
            ev.append(f"challenge {D0 + timedelta(days=s)} -> {'LOST' if st == 2 else 'not passed'} {D0 + timedelta(days=s + dd - 1) if st == 2 else ''}")
            if st != 2: break
            s = s + dd; continue
        pday = s + dd - 1; ev.append(f"challenge {D0 + timedelta(days=s)} -> passed both phases {D0 + timedelta(days=pday)}"); f0 = pday + 5
        LOG = []; op = np.zeros((E2.MAXP, 2)); u, v = run_log(LOG, *A, first[f0], f0, end - f0, 1, FU, op); u, v = int(u), int(v)
        for d, x in LOG: DAYPNL[int(d)] += x * 1e5
        pays += [(str(D0 + timedelta(days=f0 + int(op[q, 0]))), round(float(op[q, 1]) * 1e5, 2)) for q in range(v)]
        if u < -1: ev.append(f"funded {D0 + timedelta(days=f0)} -> LOST {D0 + timedelta(days=f0 - u - 1)}"); s = f0 - u; continue
        ev.append(f"funded {D0 + timedelta(days=f0)} -> still open 2026-12-15"); break
    daily = {str(D0 + timedelta(days=d)): round(x, 2) for d, x in sorted(DAYPNL.items())}
    return dict(events=ev, challenges_bought=int(round(fees / 509)), fees=fees, payouts=pays, paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees), daily=daily)


def path2026_one():
    sys.path.insert(0, str(B / 'Fast Pass 30 Days 2026-12-29')); import search as S
    S.RP.append(("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                 "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['ea'], CURRISK)); bal += net;"))
    name = S.stream(S.STEADY, False); S.init(name, 0.005, 0.025, 0.025, 0.025, False); FP = S.F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = S.F.VARS['NEW_US2']
    C = 100000; END = FP.pts(date(2026, 12, 15)); FP.TR = []; t = FP.pts(date(2026, 1, 1)); ev = []; pays = []; fees = 0.0
    while t < END:
        fees += 463; FP.PAYS = []; ch = FP.phase(C, True, t, False, END); d = FP.pday(ch['t']) if ch.get('t') else None
        if ch['status'] != 'passed':
            ev.append(f"challenge {datetime.fromtimestamp(t, UTC).date()} -> {'LOST' if ch['status'] == 'breach' else 'not passed'} {d or ''}")
            if ch['status'] != 'breach': break
            t = FP.pts(d + timedelta(days=1)); continue
        ev.append(f"challenge {datetime.fromtimestamp(t, UTC).date()} -> passed {d}"); tf = FP.pts(d + timedelta(days=3)); FP.PAYS = []
        fu = FP.phase(C, True, tf, True, END); pays += [(str(datetime.fromtimestamp(x, UTC).date()), round(p, 2)) for x, p in FP.PAYS]
        fd = FP.pday(fu['t']) if fu.get('t') else None
        if fu['status'] == 'breach': ev.append(f"funded {d + timedelta(days=3)} -> LOST {fd}"); t = FP.pts(fd + timedelta(days=1)); continue
        ev.append(f"funded {d + timedelta(days=3)} -> still open 2026-12-15"); break
    DAY = defaultdict(float)
    for x in FP.TR: DAY[str(datetime.fromtimestamp(x[0], UTC).date())] += x[1]
    return dict(events=ev, challenges_bought=int(round(fees / 463)), fees=fees, payouts=pays, paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees),
                daily={k: round(v, 2) for k, v in sorted(DAY.items())})


if __name__ == '__main__':
    E = E2.load(); out = {}
    res = two_step_hist(E); out['2-Step history'] = summ(res, False); out['2-Step per_start'] = res; print('2-Step', out['2-Step history'], flush=True)
    C = json.loads((B / 'Profiles Swap NightFollow 2026-12-29/COMPARE.json').read_text())['Current (one-click, + Nasdaq 5M, no 7/3)']
    out['1-Step history'] = C['history']['all starts']; out['1-Step per_start'] = C['per_start']
    out['2026 2-Step'] = path2026_two(E); print('2026 2-Step', {k: v for k, v in out['2026 2-Step'].items() if k != 'daily'}, flush=True)
    out['2026 1-Step'] = path2026_one(); print('2026 1-Step', {k: v for k, v in out['2026 1-Step'].items() if k != 'daily'}, flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(out, default=float), encoding='utf-8')
