"""Owner 2026-12-04: "run ftmo 1-step sim with morning momentum added to best 1-step and both setups optimized too, i want to see the difference".
Current profile = INPUTS_N75_GBA (Best 1-Step BEST1STEP-20261203, 11 EAs). Lanes (USTEC, 2021-10-07 -> 2026-10-06, weekend / holiday flat transform):
  MOM  = raw Morning Momentum, native Model 4 ledger (Twin Continuation Raw 2026-12-04, nw-USTEC-MOM-all), 1R = 75-point stop.
  TCB  = raw BOTH (swing + momentum, one position at a time), native ledger, 1R = |entry - stop| from the EA's TC_ENTRY lines.
  TCO  = optimised BOTH finalist 1 (Twin Continuation Optimization 2026-12-04, REJECTED_AT_VALIDATION), ENGINE ledger (no native run), 1R = engine stop.
Marks every 5 minutes from the USTEC M1 bid closes. Engine = Multi Firm Funded 2026-11-17/sim_crb.py, MC 1,000 x 36 months + history + 0.05R cost.
Run from AAA EAs/EA store: uv run --with numba python "<this>" build | sim <variant> | table"""
import gzip, importlib.util, json, os, re, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'; RAWS = B / 'Twin Continuation Raw 2026-12-04'; OPT = B / 'Twin Continuation Optimization 2026-12-04'
VARIANTS = ['N75_GBA_MOM', 'N75_GBA_TCB', 'N75_GBA_TCO']
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((MF / 'INPUTS_N75_GBA.json').read_text())
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; meta = {k: v for k, v in base.items() if k != 'candidates'}
    m = np.load(B / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); bt = m[:, 0].astype(np.int64); bc = m[:, 4]
    cls = W.sym_class('USTEC')

    def lane(tag, rows):
        out = []; st = Counter()
        for i, (op, cl, side, oprice, ur, ug, ucm, usw) in enumerate(rows):
            if not (t0 <= op < t1): continue
            marks = []
            for mm in range(op - op % 300 + 300, min(cl, int(t1)), 300):
                k = np.searchsorted(bt, mm, 'right') - 1
                if k >= 0: marks.append([mm, (bc[k] - oprice) * side])
            c = dict(id=f'twin-{tag}|{i}', ea=f'twin-{tag}', symbol='USTEC', position_id=i, op=op, cl=cl if cl < t1 else None, side='Long' if side > 0 else 'Short',
                     open_price=oprice, unit_risk=ur, source_volume=1.0, entry_unit_cost=ucm, unit_gross=ug, unit_commission=ucm, unit_swap=usw, marks=marks)
            if W.in_flat(op, cls): st['removed'] += 1; continue
            f = W.first_flat(op, cl, cls)
            if f is not None:
                mk = [x for x in marks if x[0] < f]; g = mk[-1][1] if mk else 0.0
                c.update(cl=f, unit_gross=g, unit_swap=usw * (f - op) / max(1, cl - op), marks=mk, weekend_flat_cut=True); st['cut'] += 1
            else: st['unchanged'] += 1
            out.append(c)
        return out, dict(st)

    def native(name):
        d = RAWS / 'native' / f'nw-USTEC-{name}-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
        j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); seen = {}
        for x in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+TC_ENTRY (TC_\w+) (buy|sell) e=([\d.]+) sl=([\d.]+)', j): seen.setdefault(x.group(1), abs(float(x.group(4)) - float(x.group(5))))
        dist = [seen[k] for k in sorted(seen)]; assert len(dist) == len(T)
        return [(ep(t['open_time']), ep(t['close_time']), 1 if t['side'] == 'Long' else -1, t['open_price'], dd, t['gross_profit'] / t['volume'],
                 t['commission'] / t['volume'], t['swap'] / t['volume']) for t, dd in zip(T, dist)]

    sys.path.insert(0, str(OPT)); S = load('tcsearch', OPT / 'search.py'); F = json.loads((OPT / 'SEARCH_A.json').read_text())
    E = S.Ev('A'); cfg = tuple(F['finalists'][0]['cfg']); X = E.window(cfg, ('2019-07-16', '2026-11-28')); comm = 0.63
    opt = [(int(a), int(b), int(s), float(f), float(d), float(r * d + comm), -comm, 0.0) for a, b, s, f, d, r in zip(X['t'], X['xt'], X['side'], X['fill'], X['d'], X['r'])]
    lanes = {}; info = {}
    for tag, rows in (('MOM', native('MOM')), ('TCB', native('BOTH')), ('TCO', opt)):
        L, st = lane(tag.lower(), rows); lanes[tag] = L
        info[tag] = dict(trades=len(L), per_month=round(len(L) / 60, 2), per_day=round(len(L) / 60 / 21.74, 2), r=round(sum(R(c) for c in L), 1), transform=st)
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); nas = defaultdict(float)
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper().startswith('USTEC'): nas[day(c['cl'])] += R(c)
    for tag, L in lanes.items():
        d = defaultdict(float)
        for c in L: d[day(c['cl'])] += R(c)
        ks = sorted(set(d) | set(prof)); kn = sorted(set(d) | set(nas))
        info[tag].update(daily_corr_with_profile=round(statistics.correlation([d.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
                         daily_corr_with_profile_ustec=round(statistics.correlation([d.get(k, 0) for k in kn], [nas.get(k, 0) for k in kn]), 3))
        name = f'N75_GBA_{tag}'; cands = base['candidates'] + L
        (MF / f'INPUTS_{name}.json').write_text(json.dumps(dict(meta, candidates=cands), separators=(',', ':')), encoding='utf-8')
        info[name] = dict(trades=len(cands), per_month=round(len(cands) / 60, 1), r=round(sum(R(c) for c in cands), 1))
    info['N75_GBA'] = dict(trades=len(base['candidates']), per_month=round(len(base['candidates']) / 60, 1), r=round(sum(R(c) for c in base['candidates']), 1))
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def sim(name):
    env = dict(os.environ, VARIANT=f'_{name}')
    for a in (['days'], ['run'], ['run', '0.05']):
        subprocess.run([sys.executable, str(MF / 'sim_crb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
    print('SIM DONE', name, flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'sim': sim(sys.argv[2])
    elif a == 'build': build()
    else:
        T = load('t', B / 'Best 1-Step Add Gold Breakout 2026-12-03/build.py'); T.H = H; T.VARIANTS = VARIANTS; base = T.table
        # reuse the Dec-3 table with the current profile as the baseline
        orig = T.table
        def table():
            import builtins
            Wn = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06'), 'last12m': ('2025-10-06', '2026-10-06')}
            out = {}; g = lambda d, x: d.get(str(x), d.get(x))  # noqa: E731
            for arm in ['N75_GBA'] + VARIANTS:
                D = json.loads((MF / f'INPUTS_{arm}.json').read_text()); t1 = D['year_end_exclusive_epoch']
                out[f'stats_{arm}'] = {w: T.stats_of(D['candidates'], *v, t1) for w, v in Wn.items()}
                Rm = json.loads((MF / f'TYPES_{arm}.json').read_text()); Cm = json.loads((MF / f'TYPES_{arm}_cost0.05.json').read_text())
                for t in ('FTMO_1S', 'FTMO_2S'):
                    for r in ('0.5', '0.75', '1'):
                        k = f'{t}@{r}'; m_, h, c = Rm[k]['mc'], Rm[k]['hist'], Cm[k]['mc']
                        out[f'{arm}|{k}'] = dict(first=m_['one_attempt_share'], hist_first=h['one_attempt_share'], w30=g(m_['funded_within'], 30), w60=g(m_['funded_within'], 60),
                                                 w90=g(m_['funded_within'], 90), med=m_['first_funded_day_median'], hist_med=h['first_funded_day_median'],
                                                 attempts=m_['attempts_to_first_funded_mean'], cbreach=m_['breaches_challenge_mean'], month=m_['monthly_median'],
                                                 fbreach=m_['breaches_funded_mean'], cost_first=c['one_attempt_share'], cost_month=c['monthly_median'])
            (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
            for k, v in out.items(): print(k, v)
        table()
