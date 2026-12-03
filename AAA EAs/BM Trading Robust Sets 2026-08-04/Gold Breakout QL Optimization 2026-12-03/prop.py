"""Prop stage (PLAN.md): the frozen pick alone in the Multi Firm Funded engine (sim_gb.py = sim_crb.py with risks 0.5 / 0.75 / 1 / 1.5 / 2 %).
Stream = native Model 4 PICK ledger 2021-10-07 -> 2026-10-06, 1R = engine stop distance x 100 oz per lot (matched entry), 5-minute marks from bars/XAUUSD_m1.npy,
weekend / holiday flat transform (Best 1-Step Search 2026-11-11/weekend_flat.py). Run from AAA EAs/EA store: uv run --with numba --with pandas python "<this>" build | sim | table"""
import gzip, importlib.util, json, os, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'; sys.path.insert(0, str(H))
import engine as E  # noqa: E402
VERS = {'A': ('PICK', '_GBQL'), 'C': ('RAW', '_GBQLRAW')}; V = sys.argv[2] if len(sys.argv) > 2 else 'A'; NAME, TAG = VERS[V]
RISKS = ('0.5', '0.75', '1', '1.5', '2'); TYPES = ('FTMO_1S', 'FTMO_2S', 'FP_STD', 'FP_PRO', 'T5_HS', 'FN_2S25')


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MF / 'INPUTS_N75.json').read_text()); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    D = E.Data(); F = json.loads((H / 'FINAL.json').read_text()); tr = E.run(D, F['pick']['cfg'] if V == 'A' else E.RAW, '2019-01-01', '2026-11-28')
    dist = {(int(o) // 60, int(s)): float(d) for o, s, d in zip(tr['op'], tr['side'], tr['dist'])}
    bt = D.t; bc = D.c; cands = []; st = Counter(); bal = 1e5
    T = sorted(json.loads(gzip.open(H / f'native/nw-XAUUSD-{NAME}-all/trades.json.gz').read()), key=lambda t: t['close_time'])
    for i, t in enumerate(T):
        op, cl = E.ep(t['open_time']), E.ep(t['close_time']); side = 1 if t['side'] == 'Long' else -1; v = t['volume']
        d = dist.get((op // 60, side)); st['matched' if d else 'sized_from_balance'] += 1
        ur = d * 100.0 if d else 0.01 * bal / v; bal += t['net_profit']
        if not (t0 <= op < t1): continue
        marks = []
        for m in range(op - op % 300 + 300, min(cl, t1), 300):
            k = np.searchsorted(bt, m, 'right') - 1
            if k >= 0: marks.append([m, (bc[k] - t['open_price']) * side * 100.0])
        c = dict(id=f'gold-breakout-ql|{i}', ea='gold-breakout-ql', symbol='XAUUSD', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=t['open_price'],
                 close_price=t['close_price'], unit_risk=ur, source_volume=v, entry_unit_cost=t['commission'] / v, unit_gross=t['gross_profit'] / v, unit_commission=t['commission'] / v,
                 unit_swap=t['swap'] / v, marks=marks)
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
    (MF / f'INPUTS{TAG}.json').write_text(json.dumps(dict(meta, candidates=cands), separators=(',', ':')), encoding='utf-8')
    out = dict(transform=dict(st), trades=len(cands), per_month=round(len(cands) / 60, 2), total_r=round(sum(R(c) for c in cands), 1), window=base['window'])
    (H / f'PROP_STREAM_{V}.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(out)


def sim():
    env = dict(os.environ, VARIANT=TAG)
    for a in (['days'], ['run'], ['run', '0.05']):
        subprocess.run([sys.executable, str(MF / 'sim_gb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
    print('SIM DONE')


def table():
    R = json.loads((MF / f'TYPES{TAG}.json').read_text()); C = json.loads((MF / f'TYPES{TAG}_cost0.05.json').read_text()); out = {}
    g = lambda d, x: d.get(str(x), d.get(x))
    for t in TYPES:
        for r in RISKS:
            k = f'{t}@{r}'; m, h, c = R[k]['mc'], R[k]['hist'], C[k]['mc']
            out[k] = dict(first_try=m['one_attempt_share'], hist_first_try=h['one_attempt_share'], funded_30=g(m['funded_within'], 30), funded_60=g(m['funded_within'], 60),
                          funded_90=g(m['funded_within'], 90), funded_180=g(m['funded_within'], 180), funded_365=g(m['funded_within'], 365), never_funded=m['never_funded'],
                          median_days=m['first_funded_day_median'], hist_median_days=h['first_funded_day_median'], attempts=m['attempts_to_first_funded_mean'],
                          challenge_breaches=m['breaches_challenge_mean'], funded_breaches=m['breaches_funded_mean'], month_median=m['monthly_median'], month_mean=m['monthly_mean'],
                          total_36m_p10=m['total_p10'], fees_36m=m['fees_mean'], first_payout_median=m['first_payout_day_median'],
                          cost_first_try=c['one_attempt_share'], cost_month_median=c['monthly_median'])
            print(k, out[k])
    (H / f'PROP_RESULTS_{V}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
