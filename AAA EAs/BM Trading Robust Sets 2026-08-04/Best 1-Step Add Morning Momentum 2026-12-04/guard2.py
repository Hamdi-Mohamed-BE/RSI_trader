"""Owner 2026-12-04 ("do all"): guarded FTMO 1-Step sim of the profile AS NOW BUILT (BEST1STEP-20261204B, Ready for FTMO):
  * 12 EAs = 11 + Morning Momentum; EVERY EA at the chosen risk, Nasdaq 5M factor 1 (stream N100 = INPUTS_N75_GBA_MOM with the Nasdaq rows replaced by the
    unscaled rows of INPUTS_B9.json, same ids / ledger; checked below);
  * challenge 0.5% and funded 0.5%;
  * guard floor buffer OFF ("keep trading even if we reach the guard floor, it's okay to lose the account"): f1_profile.FLOOR_BUFFER set to -1 (check never binds);
    daily reserve / latch 2.5%, best-day cap 4.5%, caps 4.5x / 3x, 7 entries / 3 losses unchanged;
  * funded: reward withdrawals accepted (guard re-bases its trailing high-water mark = the REINSTALL mode of guard.py, same arithmetic);
  * minimum lot up to 1.5x: never binds at $100k (0.5% = $500); its effect on a $10k account is counted separately (MINLOT_10K in the output).
Comparison rows: the same new stream WITH the floor buffer (isolates the floor change), and the earlier guard.py files (old profile).
Not modelled: news closes (+-2 min funded), Gold Breakout v1.21 (stream = v1.20 ledger; v1.21 had more trades and more profit natively).
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers] | report"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
spec = importlib.util.spec_from_file_location('guard1', H / 'guard.py'); G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
NAMES = {'NEWNF': 'floor buffer OFF (as built)', 'NEWF': 'floor buffer ON (comparison)'}
JOBS = [(k, n) for n in NAMES for k in ('ch', 'fu')]


def build_stream():
    d = json.loads((MF / 'INPUTS_N75_GBA_MOM.json').read_text(encoding='utf-8'))
    full = {c['id']: c for c in json.loads((MF / 'INPUTS_B9.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum'}
    out, swapped = [], 0
    for c in d['candidates']:
        if c['ea'] == 'nasdaq-5m-candle-momentum':
            f = full[c['id']]
            assert (f['op'], f['cl'], f['unit_risk'], f['side']) == (c['op'], c['cl'], c['unit_risk'], c['side'])
            assert abs(f['unit_gross'] * 0.75 - c['unit_gross']) < 1e-6 * (1 + abs(f['unit_gross'])), c['id']   # N75 = P&L x0.75 of the same trade
            c = f; swapped += 1
        for k, v in (('end_censored', False), ('sl', None), ('tp', None), ('source_forced_close_epoch', None), ('close_price', c['open_price'])):
            c.setdefault(k, v)
        out.append(c)
    assert swapped == 1286
    txt = json.dumps(dict(d, candidates=out), separators=(',', ':'))
    for n in NAMES:
        p = H / f'INPUTS-{n}.json'
        if not p.exists() or p.read_text(encoding='utf-8') != txt: p.write_text(txt, encoding='utf-8')
    return out


def minlot_10k(rows):
    """$10k account, 0.5% = $50 per trade: how many entries need the broker minimum lot, and how many of those exceed 1.5x ($75) -> skipped."""
    S, F1 = G.engines(); plan = S.T.splan_for(json.loads((H / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'))['window']); specs = plan['risk']['specs']
    budget = 50.0; res = {}
    for c in rows:
        sp = specs[c['symbol']]; r1 = c['unit_risk'] * sp['minimum']       # $ risk of the minimum lot (unit_risk = $ per 1 lot to the stop)
        e = res.setdefault(c['ea'], dict(trades=0, needs_min_lot=0, min_lot_within_1_5x=0, skipped_over_1_5x=0))
        e['trades'] += 1
        if r1 > budget + 1e-9:
            e['needs_min_lot'] += 1
            if r1 <= 1.5 * budget + 1e-9: e['min_lot_within_1_5x'] += 1
            else: e['skipped_over_1_5x'] += 1
    tot = {k: sum(v[k] for v in res.values()) for k in ('trades', 'needs_min_lot', 'min_lot_within_1_5x', 'skipped_over_1_5x')}
    return dict(by_ea=res, total=tot, minimum_lots={s: specs[s]['minimum'] for s in sorted({c['symbol'] for c in rows})})


def run(job):
    kind, name = job
    S, F1 = G.engines(); G.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None)
    if name == 'NEWNF': F1.FLOOR_BUFFER = -1.0      # floor buffer OFF
    if kind == 'ch': F1.main(name, '0.50')
    else:
        # same as guard.funded, but with this process's engines (FLOOR_BUFFER patched) and REINSTALL (= accept withdrawals) mode
        G.engines = lambda: (S, F1); G.funded(name, '0.50', 'REINSTALL')
    return job


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def stream_stats(rows, label):
    import datetime as dt
    rows = sorted(rows, key=lambda c: c['cl']); R = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in rows]
    days = (rows[-1]['cl'] - rows[0]['op']) / 86400; g = sum(x for x in R if x > 0); l = -sum(x for x in R if x < 0)
    return dict(stream=label, trades=len(rows), per_month=round(len(rows) / (days / 30.4375), 1), per_weekday=round(len(rows) / (days * 5 / 7), 2), R=round(sum(R), 1), PF=round(g / l, 3))


def report():
    rows = json.loads((H / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'))['candidates']
    old = json.loads((H / 'INPUTS-CUR.json').read_text(encoding='utf-8'))['candidates']
    out = dict(streams=[stream_stats(old, 'OLD 11 EAs, Nasdaq x0.75'), stream_stats(rows, 'NEW 12 EAs (+MOM), Nasdaq x1')], minlot_10k=minlot_10k(rows))
    L = lambda p: json.loads((H / p).read_text(encoding='utf-8')) if (H / p).exists() else None  # noqa: E731
    out['challenge'] = {k: L(f) for k, f in (('OLD CUR 0.75 (Ready for FTMO until today)', 'F1P-CUR-0.75.json'), ('OLD CUR 0.50', 'F1P-CUR-0.50.json'),
                                             ('NEW 0.50 floor ON', 'F1P-NEWF-0.50.json'), ('NEW 0.50 floor OFF (as built)', 'F1P-NEWNF-0.50.json'))}
    out['funded'] = {k: L(f) for k, f in (('OLD CUR 0.50 AS_BUILT (one reward then locked)', 'F1F-CUR-0.50-AS_BUILT.json'), ('OLD CUR 0.50 REINSTALL', 'F1F-CUR-0.50-REINSTALL.json'),
                                          ('NEW 0.50 floor ON', 'F1F-NEWF-0.50-REINSTALL.json'), ('NEW 0.50 floor OFF (as built)', 'F1F-NEWNF-0.50-REINSTALL.json'))}
    (H / 'GUARD2_RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print(json.dumps(dict(streams=out['streams'], minlot=out['minlot_10k']['total']), indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['report']: report(); sys.exit()
    build_stream(); todo = [j for j in JOBS if not out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
