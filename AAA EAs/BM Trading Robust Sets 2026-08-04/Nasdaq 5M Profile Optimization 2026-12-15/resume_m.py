"""Finish stage M after the runner was stopped while reading results (the MT5 optimisation itself had finished all 3,360 passes, report n5o-M-be316f82.xml).
Same checks as runner.batch (money reconciliation vs the optimisation report, stats match, every pass present), done in parallel. Then search_m report."""
import gzip, io, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd
import runner, search_m as M
from search import stats
H = Path(__file__).resolve().parent; OUT = H / 'native/M'; TAG = 'n5o-M-be316f82'
RP = H.parent / '_Backtests/MT5-DMC-20260811/reports/n5opt-20261215' / (TAG + '.xml')


def read(i):
    g = OUT / f'{i}-deals.csv.gz'
    if g.exists(): df, sf = pd.read_csv(io.BytesIO(gzip.decompress(g.read_bytes()))), pd.read_csv(io.BytesIO(gzip.decompress((OUT / f'{i}-stats.csv.gz').read_bytes())))
    else:
        dp, sp = runner.COMMON / f'{TAG}-{i}-deals.csv', runner.COMMON / f'{TAG}-{i}-stats.csv'
        (OUT / f'{i}-deals.csv.gz').write_bytes(gzip.compress(dp.read_bytes(), mtime=0)); (OUT / f'{i}-stats.csv.gz').write_bytes(gzip.compress(sp.read_bytes(), mtime=0))
        df, sf = pd.read_csv(dp), pd.read_csv(sp)
    st = sf.iloc[0].to_dict(); return i, st, runner.ledger(df, float(st['tick_value']), float(st['tick_size']))


if __name__ == '__main__':
    profits = runner.xml_profits(RP, len(M.GRID)); print('report passes', len(profits), flush=True)
    recs = {}
    with ProcessPoolExecutor(12) as ex:
        for i, st, trades in ex.map(read, range(len(M.GRID)), chunksize=20):
            assert abs(sum(t['net'] for t in trades) - profits[i]) < max(.06, len(trades) * .001), ('Money reconciliation failed', i)
            assert abs(st['net'] - profits[i]) < .05 and not st['open_position'] and len(trades) == int(st['trades']), ('Stats mismatch', i)
            recs[i] = dict(index=i, case=M.case(M.GRID[i]), native=st, trades=trades)
    for i in range(len(M.GRID)):
        for s in ('deals', 'stats'):
            p = runner.COMMON / f'{TAG}-{i}-{s}.csv'
            if p.exists(): p.unlink()
    json.dump([recs[i] for i in range(len(M.GRID))], open(OUT / 'results.json', 'w'))
    d = {}
    for i, g in enumerate(M.GRID):
        r = recs[i]; d[str(g)] = dict(g=g, label=M.label(g), trades=[dict(op=t['op'], cl=t['cl'], R=t['R'], side=t['side']) for t in r['trades']],
                                     dev=stats(r['trades'], 'dev'), fails=dict(entry=r['native'].get('fail_entry'), close=r['native'].get('fail_close')))
    M.DB.write_text(json.dumps(d)); print('reconciled', len(d), flush=True); M.report(d)
