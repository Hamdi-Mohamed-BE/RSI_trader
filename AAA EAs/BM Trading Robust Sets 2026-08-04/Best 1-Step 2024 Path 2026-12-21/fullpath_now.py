"""2026-12-22 owner: re-create the profile report on the latest build. 'Starting an FTMO 1-Step account' section for the CURRENT 12-EA Donchian build, data from 2020:
guard rows = TEN_K.json / HUNDRED_K.json (ten_k.py / hundred_k.py, every weekday start 2020-01-01 -> 2025-11-28, 400 days max); no-guard rows run here with the same
path.py replay (guard off: FTMO rules only, lots rounded up). Writes FULLPATH_NOW.json in the key format of the report's fullpath section. In-sample replay."""
import json, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import path as P
H = Path(__file__).resolve().parent; EV = None
def init():
    global EV
    P.START = date(2020, 1, 1); EV = P.events('CUR'); P.events = lambda name: EV
def one(a):
    d, size = a; d = date.fromisoformat(d)
    P.START = d; P.END = d + timedelta(days=400); P.C = float(size); P.R1 = size * 0.005
    log = P.run(('CUR', False, False))['log']
    pas = next((l for l in log if l[0] == 'passed'), None); pay = next((l for l in log if l[0] == 'payout'), None); br = next((l for l in log if l[0] == 'breach'), None)
    return dict(start=str(d), passed=(date.fromisoformat(pas[1]) - d).days if pas else None, payout_day=(date.fromisoformat(pay[1]) - d).days if pay else None,
                payout=pay[2] if pay else None, breach=br[1] if br and (not pay or br[2] < pay[1]) else None)
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None
def summ(rows):
    n = len(rows); ps = [r['passed'] for r in rows if r['passed'] is not None]; pay = [r for r in rows if r['payout_day'] is not None]
    pd_ = [r['payout_day'] for r in pay]; pv = [r['payout'] for r in pay]
    return dict(n=n, pass60=100 * sum(p <= 60 for p in ps) / n, pass90=100 * sum(p <= 90 for p in ps) / n, pass180=100 * sum(p <= 180 for p in ps) / n, pass_any=100 * len(ps) / n,
                ch_breach=100 * sum(r['breach'] == 'challenge' for r in rows) / n, pass_med=st.median(ps) if ps else None, pass_p25=q(ps, .25), pass_p75=q(ps, .75),
                paid_pct=100 * len(pay) / n, funded_breach_before_payout=100 * sum(r['breach'] == 'funded' for r in rows) / n,
                payout_day_med=st.median(pd_) if pd_ else None, payout_day_p25=q(pd_, .25), payout_day_p75=q(pd_, .75),
                payout_med=round(st.median(pv), 2) if pv else None, payout_p25=q(pv, .25), payout_p75=q(pv, .75), payout_mean=round(st.mean(pv), 2) if pv else None)
W = (('all 2020-25', '2020-01-01', '2025-11-29'), ('2020-23', '2020-01-01', '2023-12-15'), ('2024', '2023-12-15', '2024-12-15'), ('last 2y', '2024-12-15', '2025-11-29'))
if __name__ == '__main__':
    G = {10000: json.loads((H / 'TEN_K.json').read_text()), 100000: json.loads((H / 'HUNDRED_K.json').read_text())}
    out = {}
    with ProcessPoolExecutor(10, initializer=init) as ex:
        for size, rows in G.items():
            ng = list(ex.map(one, [(r['start'], size) for r in rows], chunksize=20)); lab = f'{size // 1000}k'
            (H / f'NOGUARD_{lab.upper()}.json').write_text(json.dumps(ng, indent=0))
            for gl, rr in (('guard', rows), ('NO guard', ng)):
                for w, a, b in W: out[f'{lab} {gl} {w}'] = summ([r for r in rr if a <= r['start'] < b])
                x = out[f'{lab} {gl} all 2020-25']; print(lab, gl, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in x.items()}, flush=True)
    (H / 'FULLPATH_NOW.json').write_text(json.dumps(out, indent=1))
