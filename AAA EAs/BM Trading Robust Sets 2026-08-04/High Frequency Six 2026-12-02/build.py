"""Owner 2026-12-02: "run FTMO simulation with those 6 high-frequency EAs and suggest which one is worth adding to the current profile". No new backtests.
HF6 = Nasdaq 5M (INPUTS_N75 lane, x0.75 as installed), Range Breakout gold (INPUTS_CRB lane), Noise Band USTEC (INPUTS_N75_NB lane),
      LTA Volume Profile, XAU Slow Trend, Gold Overnight VA (Prop Portfolio Selection 2026-11-03/INPUTS-FULL.json + the same weekend / holiday flat transform).
Add-one tests on the current profile (INPUTS_N75): + LTA, + Slow Trend, + Gold Overnight (Range Breakout / Noise Band already done: Best 1-Step Add NB TT 2026-12-01,
BM Range Breakout Gold Replication Addendum 8 / PROP_RISKFACTOR.json). Engine = Multi Firm Funded 2026-11-17/sim_crb.py. Decision rule (same as 2026-12-01):
add only if FTMO 1-Step 0.75% first-try pass stays within 2 points of N75 and monthly income is higher. Run from AAA EAs/EA store: uv run python "<this>" build | sim | table"""
import importlib.util, json, os, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
FULL_EAS = {'lta-volume-profile': 'LTA', 'xau-slow-trend': 'SLOW', 'gold-overnight-value-area': 'GOVA'}
VARIANTS = ['HF6', 'N75_LTA', 'N75_SLOW', 'N75_GOVA']
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def flat(cands, W, end):
    out = []; st = Counter()
    for c in cands:
        cls = W.sym_class(c['symbol']); cl = c['cl'] if c['cl'] is not None else end
        if W.in_flat(c['op'], cls): st['removed'] += 1; continue
        f = W.first_flat(c['op'], cl, cls)
        if f is None: out.append(c); st['unchanged'] += 1; continue
        x = dict(c); mk = [m for m in c['marks'] if m[0] < f]; g = mk[-1][1] if mk else 0.0; frac = (f - c['op']) / max(1, cl - c['op'])
        x.update(cl=f, unit_gross=g, unit_swap=c['unit_swap'] * frac, marks=mk, weekend_flat_cut=True); out.append(x); st['cut'] += 1
    return out, dict(st)


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    n75 = json.loads((MF / 'INPUTS_N75.json').read_text()); full = json.loads((B / 'Prop Portfolio Selection 2026-11-03/INPUTS-FULL.json').read_text())
    assert full['window'] == n75['window'], (full['window'], n75['window'])
    end = n75['year_end_exclusive_epoch']; meta = {k: v for k, v in n75.items() if k != 'candidates'}; info = {}
    lanes = {}
    for ea in FULL_EAS:
        lanes[ea], st = flat([c for c in full['candidates'] if c['ea'] == ea], W, end)
        info[ea] = dict(transform=st, trades=len(lanes[ea]), per_month=round(len(lanes[ea]) / 60, 1), r=round(sum(R(c) for c in lanes[ea]), 1))
    lanes['nasdaq'] = [c for c in n75['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum']
    lanes['crb'] = [c for c in json.loads((MF / 'INPUTS_CRB.json').read_text())['candidates']]
    lanes['nb'] = [c for c in json.loads((MF / 'INPUTS_N75_NB.json').read_text())['candidates'] if c['ea'] == 'noise-band-ustec']
    for k in ('nasdaq', 'crb', 'nb'): info[k] = dict(trades=len(lanes[k]), per_month=round(len(lanes[k]) / 60, 1), r=round(sum(R(c) for c in lanes[k]), 1))
    sets = {'HF6': [c for k in ('nasdaq', 'crb', 'nb', 'lta-volume-profile', 'xau-slow-trend', 'gold-overnight-value-area') for c in lanes[k]]}
    for ea, tag in FULL_EAS.items(): sets[f'N75_{tag}'] = n75['candidates'] + lanes[ea]
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else end - 1, timezone.utc).strftime('%Y-%m-%d')
    prof = defaultdict(float)
    for c in n75['candidates']: prof[day(c['cl'])] += R(c)
    for ea in FULL_EAS:
        d = defaultdict(float)
        for c in lanes[ea]: d[day(c['cl'])] += R(c)
        ks = sorted(set(d) | set(prof)); info[ea]['daily_corr_with_profile'] = round(statistics.correlation([d.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3)
    for name, cands in sets.items():
        (MF / f'INPUTS_{name}.json').write_text(json.dumps(dict(meta, candidates=cands), separators=(',', ':')), encoding='utf-8')
        info[name] = dict(trades=len(cands), per_month=round(len(cands) / 60, 1), r=round(sum(R(c) for c in cands), 1))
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
    for arm in ['N75'] + VARIANTS:
        D = json.loads((MF / f'INPUTS_{arm}.json').read_text()); t1 = D['year_end_exclusive_epoch']
        out[f'stats_{arm}'] = {w: stats_of(D['candidates'], *v, t1) for w, v in Wn.items()}
        Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
        for k in ('FTMO_1S@0.5', 'FTMO_1S@0.75', 'FTMO_1S@1', 'FTMO_2S@0.75', 'FP_STD@0.75'):
            m, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']; g = lambda d, x: d.get(str(x), d.get(x))
            out[f'{arm}|{k}'] = dict(first=m['one_attempt_share'], hist_first=h['one_attempt_share'], w60=g(m['funded_within'], 60), med=m['first_funded_day_median'],
                                     month=m['monthly_median'], fbreach=m['breaches_funded_mean'], cost_first=c['one_attempt_share'], cost_month=c['monthly_median'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
