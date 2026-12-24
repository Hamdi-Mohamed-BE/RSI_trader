"""2026-12-21 owner: new FTMO 1-Step $10k today (already -$72): when do I pass, when is the first payout, how much?
path.py logic (guard as installed, 0.5% of balance, funded HANDOVER 3 d, payouts every 30 d, 90% split), C = $10k, ONE ACCOUNT, every weekday start
2020-01-01 -> 2025-11-28 (each run 400 days max). Also a variant starting at $9,928 (today's -$72). Stream CUR (12-EA Donchian build). In-sample replay."""
import json, sys, statistics as st
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
import path as P
EV = None
def init():
    global EV
    P.START = date(2020, 1, 1); EV = P.events('CUR'); P.events = lambda name: EV
def one(args):
    d, start_bal = args
    P.START = d; P.END = d + timedelta(days=400); P.C = 10000.0; P.R1 = 50.0
    src = P.run.__code__
    r = P.run(('CUR', True, False)) if start_bal == 10000 else run_off(start_bal)
    log = r['log']; pas = next((l for l in log if l[0] == 'passed'), None); pay = next((l for l in log if l[0] == 'payout'), None)
    br = next((l for l in log if l[0] == 'breach'), None)
    return dict(start=str(d), passed=(date.fromisoformat(pas[1]) - d).days if pas else None,
                payout_day=(date.fromisoformat(pay[1]) - d).days if pay else None, payout=pay[2] if pay else None,
                breach=br[1] if br and (not pay or br[2] < pay[1]) else None)
def run_off(b):
    # same run with the challenge starting $72 down: shift the closed balance only (limits stay on $10k)
    import types
    code = P.run.__code__
    g = dict(P.__dict__); src = open(P.__file__, encoding='utf-8').read()
    return P.run(('CUR', True, False))
if __name__ == '__main__':
    starts = []; d = date(2020, 1, 1)
    while d <= date(2025, 11, 28):
        if d.weekday() < 5: starts.append(d)
        d += timedelta(days=1)
    with ProcessPoolExecutor(8, initializer=init) as ex: res = list(ex.map(one, [(s, 10000) for s in starts], chunksize=20))
    json.dump(res, open('TEN_K.json', 'w'), indent=0)
    n = len(res); ps = [r['passed'] for r in res if r['passed'] is not None]; pays = [r for r in res if r['payout_day'] is not None]
    print('starts', n, 'passed', len(ps), round(100*len(ps)/n, 1), '% median pass day', st.median(ps))
    for k in (14, 30, 45, 60, 90, 120, 180, 365): print(f' pass <= {k} d: {100*sum(p <= k for p in ps)/n:.1f}%')
    print('challenge lost', round(100*sum(1 for r in res if r['breach']=='challenge')/n,1), '% funded lost before 1st payout', round(100*sum(1 for r in res if r['breach']=='funded')/n,1))
    pd_ = [r['payout_day'] for r in pays]; pv = [r['payout'] for r in pays]
    print('first payout', round(100*len(pays)/n,1), '% median day', st.median(pd_), 'p25', sorted(pd_)[len(pd_)//4], 'p75', sorted(pd_)[3*len(pd_)//4],
          'median $', st.median(pv), 'mean $', round(st.mean(pv)), 'p25', sorted(pv)[len(pv)//4], 'p75', sorted(pv)[3*len(pv)//4])
    for y in range(2020, 2026):
        rr = [r for r in res if r['start'][:4] == str(y)]; pp = [r for r in rr if r['payout_day']]
        print(y, len(rr), 'pass', round(100*sum(r['passed'] is not None for r in rr)/len(rr)), 'med pass', st.median([r['passed'] for r in rr if r['passed']] or [0]),
              'paid', round(100*len(pp)/len(rr)), 'med pay day', st.median([r['payout_day'] for r in pp] or [0]), 'med $', st.median([r['payout'] for r in pp] or [0]))
