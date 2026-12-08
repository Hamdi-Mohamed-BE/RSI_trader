"""Gotobi MAIN (USDJPY Gotobi PLB Raw 2026-12-08 research EX5 v1.20, InpStrategy=1, 0.5%, server offset 0) on FTMO prices vs Dukascopy.
USDJPY.ftmo = read-only FTMO export converted to UTC (FTMO vs Exness 2026-11-24/export_ftmo.py, 24 h sessions), real ticks 2026-09-21 -> 2026-11-20, M1 bars from 2021-06.
USDJPY.duka = Dukascopy real ticks (USDJPY Gotobi PLB Raw 2026-12-08). Custom symbols record no commission: FTMO USDJPY $2.5 / lot / side is ASSUMED and applied in report().
Runs: FT_M4 / DK_M4 (Model 4, 2026-09-22 -> 2026-11-20), FT_M1 / DK_M1 (Model 1 OHLC M1, 2021-07-01 -> 2026-11-20). $10k, 150 ms.  python run.py run | report"""
import gzip, importlib.util, json, os, shutil, statistics, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; EX5 = B / 'USDJPY Gotobi PLB Raw 2026-12-08/EA/USDJPY Gotobi PLB Research EA.ex5'
RUNS = {'FT_M4': ('USDJPY.ftmo', 4, '2026-09-22'), 'DK_M4': ('USDJPY.duka', 4, '2026-09-22'), 'FT_M1': ('USDJPY.ftmo', 1, '2021-07-01'), 'DK_M1': ('USDJPY.duka', 1, '2021-07-01')}
END = '2026-11-20'; INP = dict(InpStrategy='1', InpRiskPercent='0.5', InpServerUTCOffsetHours='0', InpAllDays='false')


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxGotobiFT'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'gt.ex5')
    for tag, (sym, model, start) in RUNS.items():
        final = H / 'native' / f'nw-{tag}'
        if (final / 'trades.json.gz').exists(): continue
        b.CONFIG.update(model=model, end_date=END.replace('-', '.'), periods={'p': start.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=6 * 3600, period='M1', expert_dir='CalyxGotobiFT', expert_file='gt.ex5', controls={}, common_inputs={}, variants={tag: {'label': tag, 'inputs': INP}})
        try: b.run_case(sym, tag, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native' / f'nw-{sym}-{tag}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', tag, flush=True)


def load(tag):
    p = H / 'native' / f'nw-{tag}' / 'trades.json.gz'
    return json.loads(gzip.open(p).read()) if p.exists() else None


def stats(t, comm):
    if not t: return None
    pips = [(x['open_price'] - x['close_price']) * 100 for x in t]; cpips = 2 * comm / (1e5 / 100 * 0.01 * 1e2 / x['open_price'] * 100) if False else None
    # commission in pips: $2.5 per lot per side, 1 lot = 100k USD; 1 pip = 1,000 JPY per lot = 1000 / price USD -> pips = 2 * comm / (1000 / price)
    net = [p - 2 * comm / (1000.0 / x['open_price']) for p, x in zip(pips, t)]
    months = max(1.0, (len({x['open_time'][:7] for x in t})))
    days = sorted({x['open_time'][:10] for x in t})
    return dict(trades=len(t), per_month=round(len(t) / months, 2), pips_per_trade=round(statistics.mean(pips), 2), pips_after_comm=round(statistics.mean(net), 2),
                win=round(sum(p > 0 for p in pips) / len(t) * 100, 1), net_usd=round(sum(x['net_profit'] for x in t), 2), first=days[0], last=days[-1])


def report():
    T = {k: load(k) for k in RUNS}; out = {}
    for k, t in T.items(): out[k] = stats(t, 2.5 if k.startswith('FT') else 0.0)
    for a, b2 in (('FT_M4', 'DK_M4'), ('FT_M1', 'DK_M1')):
        if T[a] and T[b2]:
            A = {x['open_time'][:10]: x for x in T[a]}; Bd = {x['open_time'][:10]: x for x in T[b2]}; both = sorted(set(A) & set(Bd))
            d = [((A[k]['open_price'] - A[k]['close_price']) - (Bd[k]['open_price'] - Bd[k]['close_price'])) * 100 for k in both]
            ent = [(A[k]['open_price'] - Bd[k]['open_price']) * 100 for k in both]
            out[f'{a} vs {b2}'] = dict(same_days=len(both), only_ftmo=sorted(set(A) - set(Bd)), only_duka=sorted(set(Bd) - set(A)),
                                       mean_pip_diff_ftmo_minus_duka=round(statistics.mean(d), 2) if d else None, mean_entry_diff_pips=round(statistics.mean(ent), 2) if ent else None,
                                       same_exit_sign=sum((A[k]['open_price'] > A[k]['close_price']) == (Bd[k]['open_price'] > Bd[k]['close_price']) for k in both))
    if T['FT_M1']:
        years = {}
        for x in T['FT_M1']:
            y = x['open_time'][:4]; years.setdefault(y, []).append((x['open_price'] - x['close_price']) * 100 - 5.0 / (1000.0 / x['open_price']))
        out['FT_M1_years_pips_after_comm'] = {y: dict(n=len(v), pips=round(statistics.mean(v), 2), total=round(sum(v), 1)) for y, v in sorted(years.items())}
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
