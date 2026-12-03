"""Owner 2026-11-30: "how will having DI ON affect the current profile results, pass rate and avg days to pass?" No new backtests.
Current profile stream = Multi Firm Funded 2026-11-17/INPUTS_N75.json (Best 1-Step: B9 + Asia Breakout, Nasdaq 5M x0.75, weekend / holiday flat).
Its Nasdaq 5M lane is replaced, for BOTH arms, by the same native study (Nasdaq 5M Carry Fix 2026-11-09, Model 4, REPLACE, Edge 10 inputs, $10k, 1%):
  NAS_OFF = native/nw-USTEC-REPLACE-all       (DI OFF, control: should land close to INPUTS_N75)
  NAS_ON  = native/nw-USTEC-REPLACE_DION-all  (DI ON)
Per trade: R unit = 1% of the balance at entry; money per point per lot from the trade itself; 5-minute marks from Exness USTEC M1 closes;
x0.75 (unit_risk unchanged, like INPUTS_N75); same weekend / holiday flat transform (Best 1-Step Search 2026-11-11/weekend_flat.py).
Then the frozen multi-firm engine (sim_crb.py = sim.py + never-funded guard). Run from AAA EAs/EA store: uv run python "<this>" build | sim | table"""
import gzip, importlib.util, json, os, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'; CF = B / 'Nasdaq 5M Carry Fix 2026-11-09/native'
ARMS = {'NAS_OFF': 'REPLACE', 'NAS_ON': 'REPLACE_DION'}
NAS = 'nasdaq-5m-candle-momentum'


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MF / 'INPUTS_N75.json').read_text())
    t0, t1 = int(base['year_begin_epoch']), int(base['year_end_exclusive_epoch']); meta = {k: v for k, v in base.items() if k != 'candidates'}
    x = np.load(B / 'FTMO vs Exness 2026-11-24/exness/USTEC_m1.npy'); bt = x[:, 0].astype('int64'); bc = x[:, 4]
    cls = W.sym_class('USTEC'); out = {'N75_nasdaq_lane': dict(trades=sum(c['ea'] == NAS for c in base['candidates']), total_r=round(sum(R(c) for c in base['candidates'] if c['ea'] == NAS), 1))}
    for arm, key in ARMS.items():
        T = sorted(json.loads(gzip.open(CF / f'nw-USTEC-{key}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time'])
        bal = 10000.0; cands = []; st = Counter()
        for i, t in enumerate(T):
            risk = 0.01 * bal; bal += t['net_profit']
            op, cl = ep(t['open_time']), ep(t['close_time'])
            if not (t0 <= op < t1): continue
            v = t['volume']; side = 1 if t['side'] == 'Long' else -1; move = (t['close_price'] - t['open_price']) * side
            ppl = t['gross_profit'] / (move * v) if abs(move) > 1e-9 else 1.0   # money per point per lot
            marks = []
            for m in range(op - op % 300 + 300, min(cl, t1), 300):
                k = np.searchsorted(bt, m, 'right') - 1
                if k >= 0: marks.append([m, 0.75 * (bc[k] - t['open_price']) * side * ppl])
            c = dict(id=f'{NAS}|{arm}|{i}', ea=NAS, symbol='USTEC', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=t['open_price'],
                     close_price=t['close_price'], unit_risk=risk / v, source_volume=v, entry_unit_cost=0.75 * t['commission'] / v, unit_gross=0.75 * t['gross_profit'] / v,
                     unit_commission=0.75 * t['commission'] / v, unit_swap=0.75 * t['swap'] / v, marks=marks)
            if W.in_flat(op, cls): st['removed'] += 1; continue
            f = W.first_flat(op, cl, cls)
            if f is not None:
                mk = [m for m in marks if m[0] < f]; g = mk[-1][1] if mk else 0.0
                c.update(cl=f, unit_gross=g, unit_swap=c['unit_swap'] * (f - op) / max(1, cl - op), marks=mk, weekend_flat_cut=True); st['cut'] += 1
            else: st['unchanged'] += 1
            cands.append(c)
        allc = [c for c in base['candidates'] if c['ea'] != NAS] + cands
        (MF / f'INPUTS_{arm}.json').write_text(json.dumps(dict(meta, candidates=allc), separators=(',', ':')), encoding='utf-8')
        out[arm] = dict(transform=dict(st), nasdaq_trades=len(cands), nasdaq_total_r_x075=round(sum(R(c) for c in cands), 1), profile_trades=len(allc), profile_total_r=round(sum(R(c) for c in allc), 1))
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


def sim():
    for arm in ARMS:
        env = dict(os.environ, VARIANT=f'_{arm}')
        for a in (['days'], ['run'], ['run', '0.05']):
            subprocess.run([sys.executable, str(MF / 'sim_crb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
        print('SIM DONE', arm, flush=True)


END = None


def stats_of(C, a, b, t1):
    day = lambda ts: datetime.fromtimestamp(ts if ts else t1 - 1, timezone.utc).strftime('%Y-%m-%d')
    x = sorted(((c['cl'] or t1 - 1, R(c)) for c in C if a <= day(c['op']) < b))
    gw = sum(r for _, r in x if r > 0); gl = -sum(r for _, r in x if r < 0); eq = pk = dd = 0.0; ds = defaultdict(float)
    for t, r in x: eq += r; pk = max(pk, eq); dd = max(dd, pk - eq); ds[day(t)] += r
    mo = (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.7, 2), r=round(sum(r for _, r in x), 1), pf=round(gw / gl, 3), closed_dd_r=round(dd, 1), worst_day_r=round(min(ds.values()), 2))


def table():
    W = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06'), 'last12m': ('2025-10-06', '2026-10-06')}
    out = {}
    for arm in ('N75',) + tuple(ARMS):
        D = json.loads((MF / f'INPUTS_{arm}.json').read_text()); t1 = D['year_end_exclusive_epoch']
        out[f'stats_{arm}'] = {w: stats_of(D['candidates'], *v, t1) for w, v in W.items()}
        Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
        for k in ('FTMO_1S@0.5', 'FTMO_1S@0.75', 'FTMO_1S@1', 'FTMO_2S@0.75', 'FTMO_2S@1', 'T5_HS@0.75', 'FP_STD@0.75'):
            m, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']; g = lambda d, x: d.get(str(x), d.get(x))
            out[f'{arm}|{k}'] = dict(first=m['one_attempt_share'], w30=g(m['funded_within'], 30), w60=g(m['funded_within'], 60), w90=g(m['funded_within'], 90),
                                     w180=g(m['funded_within'], 180), med=m['first_funded_day_median'], mean=m['first_funded_day_mean'], month=m['monthly_median'],
                                     fbreach=m['breaches_funded_mean'], hist_first=h['one_attempt_share'], hist_med=h['first_funded_day_median'],
                                     cost_first=c['one_attempt_share'], cost_med=c['first_funded_day_median'], cost_month=c['monthly_median'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
