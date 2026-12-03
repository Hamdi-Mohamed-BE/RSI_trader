"""BM Trading free EAs on 5 markets (RULES.md). Run from AAA EAs/EA store: uv run python "<this>" run [EAS] | report"""
import gzip, importlib.util, json, os, shutil, statistics, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import data_split, robustness  # noqa: E402
START, END = '2019-01-01', '2026-11-28'
MARKETS = ('XAUUSD', 'BTCUSD', 'US30', 'USTEC', 'DE30')
RB = dict(TimeframeRangeCalculation='1', Volume='3', Lots='0.01', LotsPerMoney='1000', RiskPercent='1.0', RiskMoney='100.0', OrderBufferPoints='0', TargetCalcMode='0', TargetValue='0.0',
          StopCalcMode='2', StopValue='1.0', TimeStartHour='1', TimeStartMin='5', TimeEndHour='4', TimeEndMin='5', TimeDeleteHour='16', TimeDeleteMin='55', IsClose='true',
          TimeCloseHour='16', TimeCloseMin='55', BeCalcMode='0', BeTriggerValue='0.0', BeBufferValue='0.05', TslCalcMode='0', TslTriggerValue='0.0', TslValue='100.0', TslStepValue='10.0',
          MaxBuy='1', MaxSell='1', MaxTrades='1', MinRangePoints='0', MinRangePercent='0.0', MaxRangePoints='1000000', MaxRangePercent='100.0', RangeColor='16776960', Commentary='',
          Magic='111', IsChartComment='false', IsDebug='false')   # version F, times -2 h
EAS = {'GoLong': ('BMFree', 'Go Long EA.ex5', dict(Volume='2', RiskPercent='1.0', IsChartComment='false')),
       'TurnTue': ('BMFree', 'Turnaround Tuesday EA.ex5', dict(Volume='2', RiskPercent='1.0', IsChartComment='false')),
       'Ninja': ('BMFree', 'Ninja Turtle Scalper EA.ex5', dict(VolumeMode='1', Volume='100.0', IsSendLogs='false')),
       'Fisher': ('BMFree', 'The Fisherman EA.ex5', dict(Volume='2', RiskPercent='1.0', BaseMoney='10000', IsChartComment='false')),
       'ATRCandle': ('BMFree', 'ATR Candle Breakout EA.ex5', dict(InpRiskAmount='100.0')),
       'RangeBO': ('BM Trading', 'Range Breakout EA.ex5', RB)}


def harness():
    s = importlib.util.spec_from_file_location('nw', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def run():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    for ea, (ed, ef, inp) in EAS.items():
        if only and ea not in only: continue
        for m in MARKETS:
            key = f'{ea}_{m}'; final = H / 'native' / f'nw-{key}'
            if (final / 'trades.json.gz').exists(): continue
            start = '2019.07.16' if m == 'USTEC' else '2019.01.01'
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': start}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                            timeout_seconds=14400, period='M15', expert_dir=ed, expert_file=ef, controls={}, common_inputs={}, variants={key: {'label': key, 'inputs': inp}})
            try: b.run_case(m, key, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            src = H / 'native' / f'nw-{m}-{key}-p'
            if src.exists(): shutil.move(str(src), str(final))
            print('DONE', key, flush=True)
    print('RUN DONE', flush=True)


def ledger(key):
    p = H / 'native' / f'nw-{key}' / 'trades.json.gz'
    if not p.exists(): return None
    T = sorted(json.loads(gzip.open(p).read()), key=lambda t: t['close_time'])
    return [dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / 100.0) for t in T]


def stats(x, a, b_):
    x = [r for r in x if a <= r['o'][:10] < b_]; R = [r['r'] for r in x]
    if not R: return dict(trades=0, r=0.0)
    months = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375
    gw = sum(v for v in R if v > 0); gl = -sum(v for v in R if v < 0); eq = pk = dd = 0.0; day = defaultdict(float)
    for r in x: eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); day[r['c'][:10]] += r['r']
    tot = sum(R)
    return dict(trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / (months * 21.74), 2), r=round(tot, 1), pf=round(gw / gl, 2) if gl else None,
                win=round(100 * sum(v > 0 for v in R) / len(R), 1), avg_r=round(tot / len(R), 3), closed_dd_r=round(dd, 1),
                without_best5=round(tot - sum(sorted(day.values(), reverse=True)[:5]), 1), worst_day=round(min(day.values()), 2))


def report():
    sp = data_split.research_split(START, END)
    W = {'all': (START, END), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-11-28', END)}
    out = dict(windows=W, combos={}, profile=None); passing = []
    for ea in EAS:
        for m in MARKETS:
            key = f'{ea}_{m}'; A = ledger(key)
            if not A: out['combos'][key] = 'missing or no trades'; continue
            st = {w: stats(A, *v) for w, v in W.items()}; yrs = defaultdict(float)
            for r in A: yrs[r['o'][:4]] += r['r']
            row = dict(win=st, years={y: round(v, 1) for y, v in sorted(yrs.items())})
            if len(A) >= 30:
                mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
                row['mc'] = dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'])
            a = st['all']
            row['gate'] = dict(pf=(a.get('pf') or 0) >= 1.15, dev=st['dev'].get('r', 0) > 0, val=st['val'].get('r', 0) > 0, best5=a.get('without_best5', -1) > 0,
                               freq=a.get('per_month', 0) >= 1, mc=row.get('mc', {}).get('resample', 100) <= 5)
            row['pass'] = all(row['gate'].values()); out['combos'][key] = row
            if row['pass']: passing.append(key)
    out['passing'] = passing
    if passing:
        P = sorted([dict(r, k=k) for k in passing for r in ledger(k)], key=lambda r: r['c'])
        yrs = defaultdict(float)
        for r in P: yrs[r['o'][:4]] += r['r']
        mc = robustness.three_monte_carlo([r['r'] for r in P], runs=1000, seed=20261104)
        days = {k: defaultdict(float) for k in passing}
        for r in P: days[r['k']][r['c'][:10]] += r['r']
        allD = sorted(set().union(*[set(d) for d in days.values()])); corr = {}
        for i, a_ in enumerate(passing):
            for b_ in passing[i + 1:]:
                try: corr[f'{a_}|{b_}'] = round(statistics.correlation([days[a_].get(d, 0) for d in allD], [days[b_].get(d, 0) for d in allD]), 3)
                except Exception: pass
        out['profile'] = dict(members=passing, win={w: stats(P, *v) for w, v in W.items()}, years={y: round(v, 1) for y, v in sorted(yrs.items())},
                              mc=dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'], clumped=mc['reshuffle']['real_drawdown_worse_than_pct']), daily_corr=corr)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out['combos'].items():
        if isinstance(v, str): print(k, v); continue
        a = v['win']['all']
        print(f"{k:18s} n {a.get('trades'):5} /m {a.get('per_month')} R {a.get('r')} PF {a.get('pf')} win {a.get('win')} DD {a.get('closed_dd_r')} dev {v['win']['dev'].get('r')} val {v['win']['val'].get('r')} oos {v['win']['oos'].get('r')} 12m {v['win']['last12m'].get('r')} mc {v.get('mc')} PASS {v['pass']}")
    print('PASSING', passing); print('PROFILE', json.dumps(out['profile'], default=str)[:3000])


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
