"""Addendum 8.4: Best 1-Step (INPUTS_N75 = current profile stream) with and without the Calyx Range Breakout (CRB, no filter) in the Multi Firm Funded engine.
CRB candidates: Exness stitched CRB ledger (study.stitch('EX','CRB') source trades), 2021-10-07 -> 2026-10-06, 5-minute marks from exness/XAUUSD_m1.npy,
weekend / holiday flat transform as in Best 1-Step Add Gold 2026-11-18. Run from AAA EAs/EA store: uv run python "<this>" build | sim | table"""
import gzip, importlib.util, json, os, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def build():
    S = load('study', H / 'study.py'); W = load('weekend_flat', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    base = json.loads((MF / 'INPUTS_N75.json').read_text()); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    x = np.load(B / 'FTMO vs Exness 2026-11-24/exness/XAUUSD_m1.npy'); bt = x[:, 0].astype('int64'); bc = x[:, 4]
    raw = []
    for h in (2, 3):
        for t in json.loads(gzip.open(H / 'native' / f'nw-EX_UTC{h}_CRB' / 'trades.json.gz').read()):
            if (h == 3) == S.us_dst(t['open_time']): raw.append(t)
    cands = []; st = Counter()
    for i, t in enumerate(sorted(raw, key=lambda t: t['open_time'])):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): continue
        side = 1 if t['side'] == 'Long' else -1; v = t['volume']; ur = t['open_price'] * 0.01 * 100.0
        marks = []
        for m in range(op - op % 300 + 300, min(cl, t1), 300):
            k = np.searchsorted(bt, m, 'right') - 1
            if k >= 0: marks.append([m, (bc[k] - t['open_price']) * side * 100.0])
        c = dict(id=f'calyx-range-breakout|{i}', ea='calyx-range-breakout', symbol='XAUUSD', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'],
                 open_price=t['open_price'], close_price=t['close_price'], unit_risk=ur, source_volume=v, entry_unit_cost=t['commission'] / v,
                 unit_gross=t['gross_profit'] / v, unit_commission=t['commission'] / v, unit_swap=t['swap'] / v, marks=marks)
        cls = W.sym_class('XAUUSD')
        if W.in_flat(op, cls): st['removed'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [m for m in marks if m[0] < f]; g = mk[-1][1] if mk else 0.0
            c.update(cl=f, unit_gross=g, unit_swap=c['unit_swap'] * (f - op) / max(1, cl - op), marks=mk, weekend_flat_cut=True); st['cut'] += 1
        else: st['unchanged'] += 1
        cands.append(c)
    R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
    meta = {k: v for k, v in base.items() if k != 'candidates'}
    (MF / 'INPUTS_N75_CRB.json').write_text(json.dumps(dict(meta, candidates=base['candidates'] + cands), separators=(',', ':')), encoding='utf-8')
    # daily correlation with the rest and with the other gold EAs
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')
    d, rest, gold = defaultdict(float), defaultdict(float), defaultdict(float)
    for c in cands: d[day(c['cl'])] += R(c)
    for c in base['candidates']:
        rest[day(c['cl'])] += R(c)
        if c['symbol'] == 'XAUUSD': gold[day(c['cl'])] += R(c)
    ks = sorted(set(d) | set(rest)); xs = [d.get(k, 0.0) for k in ks]
    out = dict(transform=dict(st), crb_trades=len(cands), crb_total_r=round(sum(R(c) for c in cands), 1),
               crb_per_month=round(len(cands) / ((t1 - t0) / 86400 / 30.4375), 1), base_trades=len(base['candidates']), base_total_r=round(sum(R(c) for c in base['candidates']), 1),
               daily_corr_with_rest=round(statistics.correlation(xs, [rest.get(k, 0.0) for k in ks]), 3), daily_corr_with_other_gold=round(statistics.correlation(xs, [gold.get(k, 0.0) for k in ks]), 3))
    (H / 'PROP_STREAM.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


def sim():
    env = dict(os.environ, VARIANT='_N75_CRB')
    for a in (['days'], ['run'], ['run', '0.05']):
        subprocess.run([sys.executable, str(MF / 'sim.py')] + a, cwd=MF, env=env, check=True)


def table():
    out = {}
    for tag in ('_N75', '_N75_CRB'):
        R = json.loads((MF / f'TYPES{tag}.json').read_text()); C = json.loads((MF / f'TYPES{tag}_cost0.05.json').read_text())
        for k in ('FTMO_1S@0.5', 'FTMO_1S@0.75', 'FTMO_1S@1', 'FTMO_2S@0.75', 'FTMO_2S@1', 'T5_HS@0.75', 'FP_STD@0.75'):
            m = R[k]['mc']; c = C[k]['mc']; h = R[k]['hist']
            out[f'{tag}|{k}'] = dict(first=m['one_attempt_share'], w30=m['funded_within']['30'] if '30' in m['funded_within'] else m['funded_within'][30],
                                     w60=m['funded_within'].get('60', m['funded_within'].get(60)), w90=m['funded_within'].get('90', m['funded_within'].get(90)),
                                     w180=m['funded_within'].get('180', m['funded_within'].get(180)), med=m['first_funded_day_median'], fees=m['fees_mean'], month=m['monthly_median'],
                                     funded_breaches=m['breaches_funded_mean'], hist_first=h['one_attempt_share'], hist_med=h['first_funded_day_median'],
                                     cost_first=c['one_attempt_share'], cost_med=c['first_funded_day_median'], cost_month=c['monthly_median'])
    (H / 'PROP.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
