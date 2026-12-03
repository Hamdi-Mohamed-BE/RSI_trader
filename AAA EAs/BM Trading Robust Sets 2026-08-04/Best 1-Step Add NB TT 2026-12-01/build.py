"""Owner 2026-12-01: "yes start with noise band us100 and the Turnaround Tuesday". Add to Best 1-Step (INPUTS_N75, Nasdaq 5M x0.75, weekend / holiday flat)?
No new backtests:
  NB  = Noise Band Raw 2026-11-11/native/nw-USTEC-WIDE-all (raw WIDE, Model 4, $10k, 1% of balance)
  TT3 = BM Trading Free EAs 2026-12-01/native/nw-TurnTue_{US30,USTEC,DE30} (Turnaround Tuesday defaults, Model 1, $10k, 1% of balance)
Per trade: R unit = 1% of the balance at entry (deposit + trades closed before it); money per point per lot from the trade itself; 5-minute marks from M1 closes
(USTEC: FTMO vs Exness 2026-11-24/exness; US30 / DE30: bars/ exported read-only from the isolated tester); same weekend / holiday flat transform as INPUTS_N75.
Window = INPUTS_N75 (2021-10-07 -> 2026-10-06). Engine = Multi Firm Funded 2026-11-17/sim_crb.py (no guard). Decision rule (declared before the sims): a lane is
added only if FTMO 1-Step 0.75% first-try pass stays within 2 points of N75 and monthly income is higher. Run from AAA EAs/EA store: uv run python "<this>" build | sim | table"""
import gzip, importlib.util, json, os, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
LANES = {'noise-band-ustec': [(B / 'Noise Band Raw 2026-11-11/native/nw-USTEC-WIDE-all/trades.json.gz', 'USTEC')],
         'turnaround-tuesday': [(B / f'BM Trading Free EAs 2026-12-01/native/nw-TurnTue_{s}/trades.json.gz', s) for s in ('US30', 'USTEC', 'DE30')]}
BARS = {'USTEC': B / 'FTMO vs Exness 2026-11-24/exness/USTEC_m1.npy', 'US30': H / 'bars/US30_m1.npy', 'DE30': H / 'bars/DE30_m1.npy'}
VARIANTS = {'N75_NB': ['noise-band-ustec'], 'N75_TT': ['turnaround-tuesday'], 'N75_NBTT': ['noise-band-ustec', 'turnaround-tuesday']}


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def lane(ea, W, t0, t1):
    out = []; st = Counter()
    for path, sym in LANES[ea]:
        x = np.load(BARS[sym]); bt = x[:, 0].astype('int64'); bc = x[:, 4]; cls = W.sym_class(sym)
        T = sorted(json.loads(gzip.open(path).read()), key=lambda t: t['close_time']); bal = 10000.0
        for i, t in enumerate(T):
            risk = 0.01 * bal; bal += t['net_profit']
            op, cl = ep(t['open_time']), ep(t['close_time'])
            if not (t0 <= op < t1): continue
            v = t['volume']; side = 1 if t['side'] == 'Long' else -1; move = (t['close_price'] - t['open_price']) * side
            ppl = t['gross_profit'] / (move * v) if abs(move) > 1e-9 else 0.0
            marks = []
            if ppl:
                for m in range(op - op % 300 + 300, min(cl, t1), 300):
                    k = np.searchsorted(bt, m, 'right') - 1
                    if k >= 0: marks.append([m, (bc[k] - t['open_price']) * side * ppl])
            c = dict(id=f'{ea}|{sym}|{i}', ea=ea, symbol=sym, position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=t['open_price'], close_price=t['close_price'],
                     unit_risk=risk / v, source_volume=v, entry_unit_cost=t['commission'] / v, unit_gross=t['gross_profit'] / v, unit_commission=t['commission'] / v,
                     unit_swap=t['swap'] / v, marks=marks)
            if W.in_flat(op, cls): st['removed'] += 1; continue
            f = W.first_flat(op, cl, cls)
            if f is not None:
                mk = [m for m in marks if m[0] < f]; g = mk[-1][1] if mk else 0.0
                c.update(cl=f, unit_gross=g, unit_swap=c['unit_swap'] * (f - op) / max(1, cl - op), marks=mk, weekend_flat_cut=True); st['cut'] += 1
            else: st['unchanged'] += 1
            out.append(c)
    return out, dict(st)


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MF / 'INPUTS_N75.json').read_text())
    t0, t1 = int(base['year_begin_epoch']), int(base['year_end_exclusive_epoch']); meta = {k: v for k, v in base.items() if k != 'candidates'}
    lanes = {}; info = {}
    for ea in LANES:
        lanes[ea], st = lane(ea, W, t0, t1)
        info[ea] = dict(transform=st, trades=len(lanes[ea]), per_month=round(len(lanes[ea]) / 60.0, 1), total_r=round(sum(R(c) for c in lanes[ea]), 1))
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')
    dd = lambda C: (lambda d: [d.__setitem__(day(c['cl']), d[day(c['cl'])] + R(c)) for c in C] and d)(defaultdict(float))
    rest = dd(base['candidates']); us = dd([c for c in base['candidates'] if c['symbol'] == 'USTEC'])
    for ea, C in lanes.items():
        d = dd(C); ks = sorted(set(d) | set(rest))
        info[ea]['daily_corr_with_profile'] = round(statistics.correlation([d.get(k, 0) for k in ks], [rest.get(k, 0) for k in ks]), 3)
        info[ea]['daily_corr_with_profile_ustec_eas'] = round(statistics.correlation([d.get(k, 0) for k in ks], [us.get(k, 0) for k in ks]), 3)
    for name, add in VARIANTS.items():
        cands = base['candidates'] + [c for ea in add for c in lanes[ea]]
        (MF / f'INPUTS_{name}.json').write_text(json.dumps(dict(meta, candidates=cands), separators=(',', ':')), encoding='utf-8')
        info[name] = dict(trades=len(cands), total_r=round(sum(R(c) for c in cands), 1))
    info['N75'] = dict(trades=len(base['candidates']), total_r=round(sum(R(c) for c in base['candidates']), 1))
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def sim():
    for name in VARIANTS:
        env = dict(os.environ, VARIANT=f'_{name}')
        for a in (['days'], ['run'], ['run', '0.05']):
            subprocess.run([sys.executable, str(MF / 'sim_crb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
        print('SIM DONE', name, flush=True)


def stats_of(C, a, b, t1):
    day = lambda ts: datetime.fromtimestamp(ts if ts else t1 - 1, timezone.utc).strftime('%Y-%m-%d')
    x = sorted(((c['cl'] or t1 - 1, R(c)) for c in C if a <= day(c['op']) < b))
    gw = sum(r for _, r in x if r > 0); gl = -sum(r for _, r in x if r < 0); eq = pk = dd = 0.0; ds = defaultdict(float)
    for t, r in x: eq += r; pk = max(pk, eq); dd = max(dd, pk - eq); ds[day(t)] += r
    mo = (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.74, 2), r=round(sum(r for _, r in x), 1), pf=round(gw / gl, 3),
                closed_dd_r=round(dd, 1), worst_day_r=round(min(ds.values()), 2))


def table():
    Wn = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06'), 'last12m': ('2025-10-06', '2026-10-06')}
    out = {}
    for arm in ('N75',) + tuple(VARIANTS):
        D = json.loads((MF / f'INPUTS_{arm}.json').read_text()); t1 = D['year_end_exclusive_epoch']
        out[f'stats_{arm}'] = {w: stats_of(D['candidates'], *v, t1) for w, v in Wn.items()}
        Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
        for k in ('FTMO_1S@0.5', 'FTMO_1S@0.75', 'FTMO_1S@1', 'FTMO_2S@0.75', 'FP_STD@0.75'):
            m, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']; g = lambda d, x: d.get(str(x), d.get(x))
            out[f'{arm}|{k}'] = dict(first=m['one_attempt_share'], hist_first=h['one_attempt_share'], w60=g(m['funded_within'], 60), w90=g(m['funded_within'], 90),
                                     med=m['first_funded_day_median'], month=m['monthly_median'], fbreach=m['breaches_funded_mean'], cost_first=c['one_attempt_share'], cost_month=c['monthly_median'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
