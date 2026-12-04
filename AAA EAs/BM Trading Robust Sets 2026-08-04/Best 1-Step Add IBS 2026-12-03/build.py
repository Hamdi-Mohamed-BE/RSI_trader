"""Owner 2026-12-03: "is it worth adding to the profile?" = the IBS 3-index trailing basket (Index IBS Frequency Raw 2026-12-03, Addendum 1, Trail 1.5 ATR,
15:55 entries; ENGINE ledgers, no native confirmation yet). Current profile = INPUTS_N75_GBA (Best 1-Step BEST1STEP-20261203, 11 EAs).
Lanes USTEC / US500 / US30: 1R = the 1.5 ATR trailing distance at entry, each lane at 1/3 of the profile risk (unit_risk x 3); 5-minute marks from the bars;
weekend / holiday flat transform as all Best 1-Step studies. Same decision rule as 2026-12-01..03: add only if FTMO 1-Step 0.75% first try stays within
2 points of the current profile and monthly income is higher. In-sample. Run from AAA EAs/EA store: uv run --with numba python "<this>" build | sim | table"""
import importlib.util, json, os, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'; IB = B / 'Index IBS Frequency Raw 2026-12-03'; sys.path.insert(0, str(IB))
import engine as E  # noqa: E402
BASE = 'N75_GBA'; NEW = 'N75_GBA_IBS'
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    Wf = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MF / f'INPUTS_{BASE}.json').read_text()); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    lanes = []; st = Counter()
    for sym in ('USTEC', 'US500', 'US30'):
        D = E.Data(sym); tr = E.run_trail(D, 1.5, False); bt = D.t; m = np.load(IB / f'bars/{sym}_m1.npy'); bc = m[:, 4]; cls = Wf.sym_class(sym)
        for i, (op, cl, ea, ex, dist) in enumerate(zip(tr['op'], tr['cl'], tr['ent'], tr['ext'], tr['dist'])):
            op, cl = int(op), int(cl)
            if not (t0 <= op < t1): continue
            nights = cl // 86400 - op // 86400
            marks = []
            for mm in range(op - op % 300 + 300, min(cl, int(t1)), 300):
                k = np.searchsorted(bt, mm, 'right') - 1
                if k >= 0: marks.append([mm, float(bc[k] - ea)])
            c = dict(id=f'ibs-{sym.lower()}|{i}', ea=f'ibs-trail-{sym.lower()}', symbol=sym, position_id=i, op=op, cl=cl if cl < t1 else None, side='Long', open_price=float(ea),
                     close_price=float(ex), unit_risk=float(dist) * 3.0, source_volume=1.0, entry_unit_cost=-D.comm, unit_gross=float(ex - ea), unit_commission=-D.comm,
                     unit_swap=-D.swl * nights, marks=marks)
            if Wf.in_flat(op, cls): st['removed'] += 1; continue
            f = Wf.first_flat(op, cl, cls)
            if f is not None:
                mk = [x for x in marks if x[0] < f]; g = mk[-1][1] if mk else 0.0
                c.update(cl=f, unit_gross=g, unit_swap=-D.swl * (f // 86400 - op // 86400), marks=mk, weekend_flat_cut=True); st['cut'] += 1
            else: st['unchanged'] += 1
            lanes.append(c)
    meta = {k: v for k, v in base.items() if k != 'candidates'}
    (MF / f'INPUTS_{NEW}.json').write_text(json.dumps(dict(meta, candidates=base['candidates'] + lanes), separators=(',', ':')), encoding='utf-8')
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); nas = defaultdict(float); d = defaultdict(float)
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper() in ('USTEC', 'US100', 'US500', 'US30', 'UK100'): nas[day(c['cl'])] += R(c)
    for c in lanes: d[day(c['cl'])] += R(c)
    ks = sorted(set(d) | set(prof)); kn = sorted(set(d) | set(nas))
    W = [R(c) for c in lanes]
    out = dict(transform=dict(st), ibs_trades=len(lanes), per_month=round(len(lanes) / 60, 2), per_week=round(len(lanes) / 60 * 12 / 52.18, 2), ibs_r_at_one_third=round(sum(W), 1),
               ibs_win=round(100 * sum(w > 0 for w in W) / len(W), 1), ibs_pf=round(sum(w for w in W if w > 0) / -sum(w for w in W if w < 0), 3),
               daily_corr_with_profile=round(statistics.correlation([d.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
               daily_corr_with_profile_indices=round(statistics.correlation([d.get(k, 0) for k in kn], [nas.get(k, 0) for k in kn]), 3),
               profile_trades=len(base['candidates']), profile_r=round(sum(R(c) for c in base['candidates']), 1))
    (H / 'STREAMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


def sim():
    env = dict(os.environ, VARIANT=f'_{NEW}')
    for a in (['days'], ['run'], ['run', '0.05']):
        subprocess.run([sys.executable, str(MF / 'sim_crb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
    print('SIM DONE')


def table():
    g = lambda d, x: d.get(str(x), d.get(x))  # noqa: E731
    out = {}
    for arm in (BASE, NEW):
        Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
        for t in ('FTMO_1S', 'FTMO_2S', 'FP_STD', 'T5_HS'):
            for r in ('0.5', '0.75', '1'):
                k = f'{t}@{r}'; m, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']
                out[f'{arm}|{k}'] = dict(first=m['one_attempt_share'], hist_first=h['one_attempt_share'], w60=g(m['funded_within'], 60), med=m['first_funded_day_median'],
                                         month=m['monthly_median'], fbreach=m['breaches_funded_mean'], cost_first=c['one_attempt_share'], cost_month=c['monthly_median'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items(): print(k, v)


if __name__ == '__main__':
    {'build': build, 'sim': sim, 'table': table}[sys.argv[1]]()
