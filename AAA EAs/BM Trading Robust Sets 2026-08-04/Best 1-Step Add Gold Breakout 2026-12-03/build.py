"""Owner 2026-12-03: "add both the profile and run full profile simulation now and show difference". No new backtests.
Current profile = INPUTS_N75 (Best 1-Step BEST1STEP-20261118, 10 EAs, Nasdaq 5M x0.75, weekend / holiday flat).
Gold Breakout QL lanes from `Gold Breakout QL Optimization 2026-12-03/prop.py build` (native Model 4 ledgers, same window, same weekend-flat transform):
  A = frozen pick (INPUTS_GBQL), C = raw reel version (INPUTS_GBQLRAW). Variants: N75_GBA, N75_GBC, N75_GBAC (both; separate magics, both on XAUUSD).
Engine = Multi Firm Funded 2026-11-17/sim_crb.py (profile risks 0.25-1%), MC 1,000 x 36 months + history + 0.05R cost. Same decision rule as 2026-12-01 / 12-02:
add only if FTMO 1-Step 0.75% first-try pass stays within 2 points of N75 and monthly income is higher. In-sample (A was selected on 2019-2024).
Run from AAA EAs/EA store: uv run python "<this>" build | sim <variant> | table"""
import json, os, statistics, subprocess, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
VARIANTS = ['N75_GBA', 'N75_GBC', 'N75_GBAC']
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def build():
    n75 = json.loads((MF / 'INPUTS_N75.json').read_text()); end = n75['year_end_exclusive_epoch']; meta = {k: v for k, v in n75.items() if k != 'candidates'}
    lanes = {}
    for tag, f in (('A', 'INPUTS_GBQL.json'), ('C', 'INPUTS_GBQLRAW.json')):
        d = json.loads((MF / f).read_text()); assert d['window'] == n75['window'], (d['window'], n75['window'])
        lanes[tag] = [dict(c, ea=f'gold-breakout-ql-{tag.lower()}', id=f'gold-breakout-ql-{tag.lower()}|{c["position_id"]}') for c in d['candidates']]
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else end - 1, timezone.utc).strftime('%Y-%m-%d')
    prof = defaultdict(float); gold = defaultdict(float)
    for c in n75['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper().startswith('XAU'): gold[day(c['cl'])] += R(c)
    info = {}
    for tag, L in lanes.items():
        d = defaultdict(float)
        for c in L: d[day(c['cl'])] += R(c)
        ks = sorted(set(d) | set(prof)); kg = sorted(set(d) | set(gold))
        info[tag] = dict(trades=len(L), per_month=round(len(L) / 60, 2), per_day=round(len(L) / 60 / 21.74, 2), r=round(sum(R(c) for c in L), 1),
                         daily_corr_with_profile=round(statistics.correlation([d.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
                         daily_corr_with_profile_gold=round(statistics.correlation([d.get(k, 0) for k in kg], [gold.get(k, 0) for k in kg]), 3))
    sets = {'N75_GBA': n75['candidates'] + lanes['A'], 'N75_GBC': n75['candidates'] + lanes['C'], 'N75_GBAC': n75['candidates'] + lanes['A'] + lanes['C']}
    for name, cands in sets.items():
        (MF / f'INPUTS_{name}.json').write_text(json.dumps(dict(meta, candidates=cands), separators=(',', ':')), encoding='utf-8')
        info[name] = dict(trades=len(cands), per_month=round(len(cands) / 60, 1), r=round(sum(R(c) for c in cands), 1))
    info['N75'] = dict(trades=len(n75['candidates']), per_month=round(len(n75['candidates']) / 60, 1), r=round(sum(R(c) for c in n75['candidates']), 1))
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def sim(name):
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
    out = {}; g = lambda d, x: d.get(str(x), d.get(x))
    for arm in ['N75'] + VARIANTS:
        D = json.loads((MF / f'INPUTS_{arm}.json').read_text()); t1 = D['year_end_exclusive_epoch']
        out[f'stats_{arm}'] = {w: stats_of(D['candidates'], *v, t1) for w, v in Wn.items()}
        Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
        for t in ('FTMO_1S', 'FTMO_2S', 'FP_STD', 'FP_PRO', 'T5_HS', 'FN_2S25'):
            for r in ('0.5', '0.75', '1'):
                k = f'{t}@{r}'; m, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']
                out[f'{arm}|{k}'] = dict(first=m['one_attempt_share'], hist_first=h['one_attempt_share'], w60=g(m['funded_within'], 60), w90=g(m['funded_within'], 90),
                                         med=m['first_funded_day_median'], attempts=m['attempts_to_first_funded_mean'], month=m['monthly_median'],
                                         fbreach=m['breaches_funded_mean'], cost_first=c['one_attempt_share'], cost_month=c['monthly_median'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'sim': sim(sys.argv[2])
    else: {'build': build, 'table': table}[a]()
