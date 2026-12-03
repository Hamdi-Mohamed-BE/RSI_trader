"""BM Range Breakout gold replication (RULES.md). Run from AAA EAs/EA store: uv run python "<this>" smoke | main | m4 | report"""
import gzip, importlib.util, json, math, os, re, shutil, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402

BASE = dict(TimeframeRangeCalculation='1', Volume='3', Lots='0.01', LotsPerMoney='1000', RiskPercent='1.0', RiskMoney='500.0',   # owner 2026-11-26: $500 fixed per trade like the video, $50k start (= 1%)
 OrderBufferPoints='0',
            TargetCalcMode='0', TargetValue='0.0', StopCalcMode='2', StopValue='1.0', TimeStartHour='3', TimeStartMin='5', TimeEndHour='6', TimeEndMin='5',
            TimeDeleteHour='18', TimeDeleteMin='55', IsClose='true', TimeCloseHour='18', TimeCloseMin='55', BeCalcMode='0', BeTriggerValue='0.0', BeBufferValue='0.05',
            TslCalcMode='0', TslTriggerValue='0.0', TslValue='100.0', TslStepValue='10.0', MaxBuy='1', MaxSell='1', MaxTrades='2', MinRangePoints='0',
            MinRangePercent='0.0', MaxRangePoints='1000000', MaxRangePercent='100.0', RangeColor='16776960', Commentary='', Magic='111', IsChartComment='false', IsDebug='false')
TSL = dict(TslCalcMode='1', TslTriggerValue='0.5', TslValue='0.5', TslStepValue='0.5')
VERSIONS = {'A': {}, 'B': TSL, 'C': dict(TSL, IsClose='false')}
VERSIONS['D'] = dict(TSL, IsClose='false', TslTriggerValue='1.0')                         # his Pass 38: 1.0 / 0.5 / 0.50
VERSIONS['E'] = dict(TSL, IsClose='false', TslTriggerValue='1.0', TslStepValue='0.25')  # his Pass 2: 1.0 / 0.5 / 0.25
CLOCKS = {'EX_UTC2': ('XAUUSD', -2, '2019.01.01'), 'EX_UTC3': ('XAUUSD', -3, '2019.01.01'), 'FT_UTC2': ('XAUUSD.ftmo', -2, '2021.07.01'), 'FT_UTC3': ('XAUUSD.ftmo', -3, '2021.07.01')}   # Addendum 3
END = '2026.11.27'


def shift(inp, h):
    out = dict(inp)
    for k in ('TimeStartHour', 'TimeEndHour', 'TimeDeleteHour', 'TimeCloseHour'): out[k] = str((int(inp[k]) + h) % 24)
    return out


def harness(out='native'):
    s = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / out; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def case(b, sym, key, inputs, start, end, model, ed='BM Trading', ef='Range Breakout EA.ex5'):
    if (b.OUT / f'nw-{key}' / 'trades.json.gz').exists(): return
    b.CONFIG.update(model=model, end_date=end, periods={'p': start}, deposit=50000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=14400, period='M5', expert_dir=ed, expert_file=ef, controls={}, common_inputs={},
                    variants={key: {'label': key, 'inputs': inputs}})
    try: b.run_case(sym, key, 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    src = b.OUT / f'nw-{sym}-{key}-p'
    if src.exists(): shutil.move(str(src), str(b.OUT / f'nw-{key}'))
    print('DONE', key, flush=True)


def smoke():
    b = harness('smoke'); assert not b.isolated_running()
    case(b, 'XAUEET.ftmo', 'SMOKE_A', dict(BASE, IsDebug='true'), '2026.10.01', '2026.11.01', 1)
    case(b, 'XAUEET.ftmo', 'SMOKE_C', dict(BASE, **VERSIONS['C'], IsDebug='true'), '2026.10.01', '2026.11.01', 1)
    for k in ('SMOKE_A', 'SMOKE_C'):
        d = b.OUT / f'nw-{k}'; T = json.loads(gzip.open(d / 'trades.json.gz').read()); j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace')
        orders = [l.split('\t')[-1][:160] for l in j.splitlines() if re.search(r'(buy|sell) stop [\d.]+ \S+ at [\d.]+', l) and 'sl:' in l][:4]
        mods = [l.split('\t')[-1][:120] for l in j.splitlines() if 'modify' in l and 'sl:' in l][:3]
        print(k, len(T), 'trades'); [print('  ORDER', o) for o in orders]; [print('  MODIFY', m) for m in mods]
        for t in T[:6]: print('  ', t['open_time'], t['side'], t['volume'], t['open_price'], '->', t['close_time'], t['close_price'], round(t['net_profit'], 2), t.get('exit_comment', ''))


def probe():
    b = harness('smoke'); assert not b.isolated_running()
    case(b, sys.argv[2], 'PROBE_' + sys.argv[2].replace('.', '_') + (sys.argv[4].replace('.', '') if len(sys.argv) > 4 else ''), shift(dict(BASE, IsDebug='true'), int(sys.argv[3])), sys.argv[4] if len(sys.argv) > 4 else '2026.10.01', sys.argv[5] if len(sys.argv) > 5 else '2026.11.01', 1)
    d = b.OUT / ('nw-PROBE_' + sys.argv[2].replace('.', '_')); T = json.loads(gzip.open(d / 'trades.json.gz').read()); print(json.loads((d / 'run.json').read_text())['metrics'])
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); print([l.split('	')[-1][:120] for l in j.splitlines() if 'calcLots' in l][:1])
    for t in T[:4]: print('  ', t['open_time'], t['side'], t['volume'], t['open_price'], '->', t['close_price'], round(t['net_profit'], 2))


def main():
    b = harness(); assert not b.isolated_running()
    for clock, (sym, h, start) in CLOCKS.items():
        for v, extra in VERSIONS.items():
            case(b, sym, f'{clock}_{v}', shift(dict(BASE, **extra), h), start, END, 1)
    for sym in ('XAUUSD',):
        try: buy_hold.load(H, sym, 'all')
        except Exception:
            try: buy_hold.run(H, sym, {'all': ('2019-01-01', '2026-11-27')})
            except Exception as e: print('BUYHOLD FAILED', repr(e)[:200], flush=True)
    print('MAIN DONE', flush=True)


def m4():
    b = harness(); assert not b.isolated_running()
    for v in ('A', 'C'):
        case(b, 'XAUUSD', f'EX_UTC2_{v}_M4', shift(dict(BASE, **VERSIONS[v]), -2), '2019.01.01', END, 4)
    print('M4 DONE', flush=True)


def pct():   # Addendum 4: best version (A) re-run at 1% of balance (Volume = PERCENT)
    b = harness(); assert not b.isolated_running()
    for clock, (sym, h, start) in CLOCKS.items():
        case(b, sym, f'{clock}_A_PCT1', shift(dict(BASE, Volume='2', RiskPercent='1.0'), h), start, END, 1)
    print('PCT DONE', flush=True)


SIDES = {'F': dict(MaxTrades='1'), 'G': dict(MaxBuy='2', MaxSell='2', MaxTrades='4')}   # Addendum 5: F first breakout only, G re-entries both ways


def sides():
    b = harness(); assert not b.isolated_running()
    for clock in ('FT_UTC2', 'FT_UTC3'):
        sym, h, start = CLOCKS[clock]
        for v, extra in SIDES.items(): case(b, sym, f'{clock}_{v}', shift(dict(BASE, **extra), h), start, END, 1)
    print('SIDES DONE', flush=True)


ASSETS = {'USDJPY': 'USDJPY.ftmo', 'BTCUSD': 'BTCUSD.ftmo', 'US100': 'US100.ftmo'}   # Addendum 6: rule F (first breakout only) on FTMO prices


TPS = {'TP050': '0.5', 'TP075': '0.75', 'TP100': '1.0'}   # Addendum 10


def tp():
    b = harness(); assert not b.isolated_running()
    for k, v in TPS.items():
        for h in (-2, -3): case(b, 'XAUUSD.ftmo', f'FT_UTC{-h}_{k}', shift(dict(BASE, **SIDES['F'], TargetCalcMode='2', TargetValue=v), h), '2021.07.01', END, 1)
    print('TP DONE', flush=True)


TRAIL = {'TR_A': dict(TslCalcMode='1', TslTriggerValue='0.5', TslValue='0.5', TslStepValue='0.05'),
         'TR_B': dict(TslCalcMode='1', TslTriggerValue='0.5', TslValue='0.25', TslStepValue='0.05'),
         'TR_C': dict(TslCalcMode='1', TslTriggerValue='1.0', TslValue='0.5', TslStepValue='0.05'),
         'TR_D': dict(TslCalcMode='1', TslTriggerValue='0.25', TslValue='0.25', TslStepValue='0.05'),
         'BE05': dict(BeCalcMode='1', BeTriggerValue='0.5', BeBufferValue='0.05')}   # Addendum 11


def trail():
    b = harness(); assert not b.isolated_running()
    for k, v in TRAIL.items():
        for h in (-2, -3): case(b, 'XAUUSD.ftmo', f'FT_UTC{-h}_{k}', shift(dict(BASE, **SIDES['F'], **v), h), '2021.07.01', END, 1)
    print('TRAIL DONE', flush=True)


def assets():
    b = harness(); assert not b.isolated_running()
    for name, sym in ASSETS.items():
        for h in (-2, -3): case(b, sym, f'FT{name}_UTC{-h}_F', shift(dict(BASE, **SIDES['F']), h), '2021.07.01', END, 1)
    print('ASSETS DONE', flush=True)


def assets_report():
    sp = data_split.research_split('2021-07-01', '2026-11-27'); out = {}
    W = {'all': ('2021-07-01', '2026-11-27'), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-11-27', '2026-11-27')}
    for name in ['XAUUSD'] + list(ASSETS):
        feed = 'FT' if name == 'XAUUSD' else f'FT{name}'
        A = stitch(feed, 'F')
        if not A: print(name, 'missing'); continue
        yrs = defaultdict(float)
        for r in A: yrs[r['o'][:4]] += r['r']
        row = dict(win={k: stats(A, *w) for k, w in W.items()}, years={y: round(x, 1) for y, x in sorted(yrs.items())}, native={})
        for h in (2, 3):
            m = json.loads((H / 'native' / f'nw-{feed}_UTC{h}_F' / 'run.json').read_text())['metrics']; row['native'][f'UTC{h}'] = dict(mt5_dd=m['max_drawdown_pct'], sharpe=m.get('sharpe_ratio'), pf=m['profit_factor'], trades=m['trades'])
        if len(A) >= 30:
            mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
            row['mc'] = dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'], clumped=mc['reshuffle']['real_drawdown_worse_than_pct'])
            cs = robustness.cost_stress([r['r'] for r in A], [r['cost'] for r in A]); row['cost_stress'] = dict(x2=cs['multiples']['2x'], verdict=cs['verdict'])
            dep = robustness.dependence([dict(net_profit=r['r'], close_time=r['c']) for r in A]); row['dependence'] = {k: dep.get(k) for k in ('verdict', 'without_best_day', 'without_top5_days')}
        out[name] = row; print(name, json.dumps(row, default=str))
    (H / 'RESULTS_ASSETS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


CRB = dict(InpStartHour='3', InpStartMin='5', InpEndHour='6', InpEndMin='5', InpCloseHour='18', InpCloseMin='55', InpStopPct='1.0', InpRiskMode='0', InpRiskMoney='500.0',
           InpRiskPercent='1.0', InpMaxTrades='1', InpAdxMode='0', InpAdxTF='16385', InpAdxPeriod='14', InpAdxMin='25.0', InpAdxMax='25.0', InpMagic='2611270')
ADX = {'CRB': {}, 'ADX_H1_20': dict(InpAdxMode='1', InpAdxMin='20.0'), 'ADX_H1_25': dict(InpAdxMode='1'), 'ADX_M15_25': dict(InpAdxMode='1', InpAdxTF='15'),
       'DI_H1': dict(InpAdxMode='3'), 'ADX_H1_25_DI': dict(InpAdxMode='4'), 'LOWADX_H1_25': dict(InpAdxMode='2')}   # Addendum 7


def cshift(inp, h):
    out = dict(inp)
    for k in ('InpStartHour', 'InpEndHour', 'InpCloseHour'): out[k] = str((int(inp[k]) + h) % 24)
    return out


def rebuild():
    b = harness(); assert not b.isolated_running()
    for v, extra in ADX.items():
        for h in (-2, -3): case(b, 'XAUUSD.ftmo', f'FT_UTC{-h}_{v}', cshift(dict(CRB, **extra), h), '2021.07.01', END, 1, 'CalyxRB', 'Calyx Range Breakout.ex5')
    print('REBUILD DONE', flush=True)


def parity():
    out = {}
    for h in (2, 3):
        o = ledger(f'FT_UTC{h}_F'); n = ledger(f'FT_UTC{h}_CRB')
        To = {t['open_time'][:10]: t for t in json.loads(gzip.open(H / 'native' / f'nw-FT_UTC{h}_F' / 'trades.json.gz').read())}
        Tn = {t['open_time'][:10]: t for t in json.loads(gzip.open(H / 'native' / f'nw-FT_UTC{h}_CRB' / 'trades.json.gz').read())}
        same = [d for d in To if d in Tn and To[d]['side'] == Tn[d]['side'] and abs(To[d]['volume'] - Tn[d]['volume']) < 1e-9]
        diff = sorted(set(To) ^ set(Tn)) + [d for d in To if d in Tn and d not in same]
        ro, rn = sum(r['r'] for r in o), sum(r['r'] for r in n)
        out[f'UTC{h}'] = dict(orig_trades=len(To), new_trades=len(Tn), same_day_side_volume=len(same), pct=round(100 * len(same) / max(len(To), 1), 2), orig_r=round(ro, 2), new_r=round(rn, 2),
                              r_diff_pct=round(100 * (rn - ro) / abs(ro), 2) if ro else None, examples=[(d, To.get(d, {}).get('side'), To.get(d, {}).get('volume'), Tn.get(d, {}).get('side'), Tn.get(d, {}).get('volume')) for d in diff[:12]])
    out['verdict'] = 'PASS' if all(out[k]['pct'] >= 98 and abs(out[k]['r_diff_pct'] or 0) <= 2 for k in ('UTC2', 'UTC3')) else 'FAIL'
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


# ------------------------------------------------------------------ report
def ledger(key):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-{key}' / 'trades.json.gz').read()), key=lambda t: t['close_time'])
    return [dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / 500.0, net=t['net_profit'], cost=-(t['commission'] + min(0.0, t['swap'])) / 500.0) for t in T]


def stats(x, a, b):
    x = [r for r in x if a <= r['o'][:10] < b]; R = [r['r'] for r in x]
    if not R: return dict(trades=0)
    d0, d1 = datetime.fromisoformat(a), datetime.fromisoformat(b); months = (d1 - d0).days / 30.4375
    wd = sum(1 for i in range((d1 - d0).days) if (d0 + timedelta(days=i)).weekday() < 5)
    gw = sum(v for v in R if v > 0); gl = -sum(v for v in R if v < 0); eq = pk = dd = 0.0
    for v in R: eq += v; pk = max(pk, eq); dd = max(dd, pk - eq)
    mon = defaultdict(float); day = defaultdict(float)
    for r in x: mon[r['c'][:7]] += r['r']; day[r['c'][:10]] += r['r']
    dv = [day.get((d0 + timedelta(days=i)).strftime('%Y-%m-%d'), 0.0) for i in range((d1 - d0).days) if (d0 + timedelta(days=i)).weekday() < 5]
    mu = sum(dv) / len(dv); sd = math.sqrt(sum((v - mu) ** 2 for v in dv) / max(1, len(dv) - 1))
    return dict(trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / wd, 2), r=round(sum(R), 1), usd=round(sum(R) * 500), pf=round(gw / gl, 2) if gl else None,
                win=round(100 * sum(v > 0 for v in R) / len(R), 1), avg_r=round(sum(R) / len(R), 3), closed_dd_r=round(dd, 1),
                losing_months_pct=round(100 * sum(1 for v in mon.values() if v <= 0) / max(1, len(mon)), 1), sharpe=round(mu / sd * math.sqrt(252), 2) if sd else None)


def us_dst(day):   # US DST by trading date (2nd Sunday of March .. 1st Sunday of November)
    d = datetime.fromisoformat(day[:10]); y = d.year
    m = datetime(y, 3, 1); s2 = m + timedelta(days=(6 - m.weekday()) % 7 + 7)
    n = datetime(y, 11, 1); s1 = n + timedelta(days=(6 - n.weekday()) % 7)
    return s2 <= d < s1


def stitch(feed, v):   # Addendum 3: EET clock = -3 h run on US-DST days, -2 h run otherwise (by open date)
    k2, k3 = f'{feed}_UTC2_{v}', f'{feed}_UTC3_{v}'
    if not all((H / 'native' / f'nw-{k}' / 'trades.json.gz').exists() for k in (k2, k3)): return None
    return sorted([r for r in ledger(k2) if not us_dst(r['o'])] + [r for r in ledger(k3) if us_dst(r['o'])], key=lambda r: r['c'])


def report():
    out = {}
    for feed, start in (('EX', '2019-01-01'), ('FT', '2021-07-01')):
        sp = data_split.research_split(start, '2026-11-27')
        W = {'all': (start, '2026-11-27'), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
             'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'live_2024_26': ('2024-01-01', '2026-11-27'), 'last12m': ('2025-11-27', '2026-11-27')}
        for v in list(VERSIONS) + list(SIDES):
            A = stitch(feed, v)
            if not A: continue
            yrs = defaultdict(float)
            for r in A: yrs[r['o'][:4]] += r['r']
            row = dict(win={k: stats(A, *w) for k, w in W.items()}, years={y: round(x, 1) for y, x in sorted(yrs.items())})
            mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
            row['mc'] = dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'], clumped=mc['reshuffle']['real_drawdown_worse_than_pct'])
            cs = robustness.cost_stress([r['r'] for r in A], [r['cost'] for r in A]); row['cost_stress'] = dict(x2=cs['multiples']['2x'], verdict=cs['verdict'])
            dep = robustness.dependence([dict(net_profit=r['r'], close_time=r['c']) for r in A]); row['dependence'] = {k: dep.get(k) for k in ('verdict', 'without_best_day', 'without_top5_days')}
            out[f'{feed}_EET_{v}'] = row; a_ = row['win']['all']
            print(f"{feed}_EET_{v:3s}     n {a_['trades']:5d} /m {a_['per_month']:5} /d {a_['per_day']} R {a_['r']:7} PF {a_['pf']} win {a_['win']} DD {a_['closed_dd_r']}R sharpe {a_['sharpe']} | dev {row['win']['dev'].get('r')} val {row['win']['val'].get('r')} oos {row['win']['oos'].get('r')} 24-26 {row['win']['live_2024_26'].get('r')} 12m {row['win']['last12m'].get('r')} | mc {row['mc']} cost2x {row['cost_stress']}")
    for clock, (sym, h, start) in CLOCKS.items():
        a = start.replace('.', '-'); sp = data_split.research_split(a, '2026-11-27')
        W = {'all': (a, '2026-11-27'), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
             'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'live_2024_26': ('2024-01-01', '2026-11-27'), 'last12m': ('2025-11-27', '2026-11-27')}
        for v in VERSIONS:
            for suffix in ('', '_M4'):
                key = f'{clock}_{v}{suffix}'
                if not (H / 'native' / f'nw-{key}' / 'trades.json.gz').exists(): continue
                A = ledger(key); run = json.loads((H / 'native' / f'nw-{key}' / 'run.json').read_text()); m = run['metrics']
                yrs = defaultdict(float)
                for r in A: yrs[r['o'][:4]] += r['r']
                try: eqdd = buy_hold.relative_equity_dd(next((H / 'native' / f'nw-{key}').glob('*.htm.gz')))
                except Exception: eqdd = None
                row = dict(native=dict(ret=m['return_pct'], pf=m['profit_factor'], mt5_dd=m['max_drawdown_pct'], mt5_sharpe=m.get('sharpe_ratio'), equity_dd_relative=eqdd, trades=m['trades'], flags=run.get('journal_flags')),
                           win={k: stats(A, *w) for k, w in W.items()}, years={y: round(s, 1) for y, s in sorted(yrs.items())})
                if len(A) >= 30:
                    mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
                    row['mc'] = dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'], clumped=mc['reshuffle']['real_drawdown_worse_than_pct'])
                    dep = robustness.dependence([dict(net_profit=r['r'], close_time=r['c']) for r in A]); row['dependence'] = {k: dep.get(k) for k in ('verdict', 'without_best_day', 'without_top5_days', 'best_day')}
                    cs = robustness.cost_stress([r['r'] for r in A], [r['cost'] for r in A]); row['cost_stress'] = dict(x2=cs['multiples']['2x'], verdict=cs['verdict'])
                out[key] = row
                a_ = row['win']['all']
                print(f"{key:16s} n {a_['trades']:5d} /m {a_['per_month']:5} R {a_['r']:7} PF {a_['pf']} win {a_['win']} DD {a_['closed_dd_r']} eqDD% {eqdd} | dev {row['win']['dev'].get('r')} val {row['win']['val'].get('r')} oos {row['win']['oos'].get('r')} live24-26 {row['win']['live_2024_26'].get('r')} | mc {row.get('mc')}")
    try: out['XAUUSD buy&hold'] = buy_hold.load(H, 'XAUUSD', 'all')
    except Exception as e: out['XAUUSD buy&hold'] = repr(e)[:100]
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


def exness():   # Addendum 8.1
    b = harness(); assert not b.isolated_running()
    for v, extra in ADX.items():
        for h in (-2, -3): case(b, 'XAUUSD', f'EX_UTC{-h}_{v}', cshift(dict(CRB, **extra), h), '2019.01.01', END, 1, 'CalyxRB', 'Calyx Range Breakout.ex5')
    print('EXNESS DONE', flush=True)


def adx_report():
    sp = data_split.research_split('2021-07-01', '2026-11-27'); out = {}
    W = {'all': ('2021-07-01', '2026-11-27'), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-11-27', '2026-11-27')}
    for v in ADX:
        A = stitch('FT', v); yrs = defaultdict(float)
        for r in A: yrs[r['o'][:4]] += r['r']
        row = dict(win={k: stats(A, *w) for k, w in W.items()}, years={y: round(x, 1) for y, x in sorted(yrs.items())}, native={})
        for h in (2, 3):
            m = json.loads((H / 'native' / f'nw-FT_UTC{h}_{v}' / 'run.json').read_text())['metrics']; row['native'][f'UTC{h}'] = dict(mt5_dd=m['max_drawdown_pct'], sharpe=m.get('sharpe_ratio'))
        mc = robustness.three_monte_carlo([r['r'] for r in A], runs=1000, seed=20261104)
        row['mc'] = dict(resample=mc['resample']['red_pct'], randomize=mc['randomize']['both']['red_pct'], clumped=mc['reshuffle']['real_drawdown_worse_than_pct'])
        dv, vl = row['win']['dev'], row['win']['val']
        row['ret_dd'] = dict(dev=round(dv['r'] / dv['closed_dd_r'], 2) if dv.get('closed_dd_r') else None, val=round(vl['r'] / vl['closed_dd_r'], 2) if vl.get('closed_dd_r') else None)
        out[v] = row
    (H / 'RESULTS_ADX.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for v, row in out.items():
        a_ = row['win']['all']
        print(f"{v:14s} n {a_['trades']} /m {a_['per_month']} /d {a_['per_day']} R {a_['r']} PF {a_['pf']} win {a_['win']} avgR {a_['avg_r']} DD {a_['closed_dd_r']} | dev {row['win']['dev']['r']} PF {row['win']['dev']['pf']} DD {row['win']['dev']['closed_dd_r']} | val {row['win']['val']['r']} PF {row['win']['val']['pf']} DD {row['win']['val']['closed_dd_r']} | oos {row['win']['oos']['r']} PF {row['win']['oos']['pf']} | 12m {row['win']['last12m']['r']} | retdd {row['ret_dd']} | mt5 {row['native']} | mc {row['mc']} | yrs {row['years']}")


def m5_bars(feed):
    import numpy as np
    if feed == 'FT':
        r = np.fromfile(Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO/XAUUSD_m1.bin', dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
        t, o, h, l, c = r['t'], r['o'], r['h'], r['l'], r['c']
    else:
        x = np.load(B / 'FTMO vs Exness 2026-11-24/exness/XAUUSD_m1.npy'); t, o, h, l, c = x[:, 0].astype('int64'), x[:, 1], x[:, 2], x[:, 3], x[:, 4]
    g = t - t % 300; out = []; i = 0; n = len(t)
    while i < n:
        j = i
        while j < n and g[j] == g[i]: j += 1
        out.append((int(g[i]), float(o[i]), float(h[i:j].max()), float(l[i:j].min()), float(c[j - 1]))); i = j
    return out


def ep(s): return int(datetime.fromisoformat(s).replace(tzinfo=__import__('datetime').timezone.utc).timestamp())


def robust():   # Addendum 8.2 + 8.3
    out = {}
    for feed in ('FT', 'EX'):
        raw = {}
        for h in (2, 3):
            for t in json.loads(gzip.open(H / 'native' / f'nw-{feed}_UTC{h}_CRB' / 'trades.json.gz').read()): raw[(h, t['open_time'], t['side'])] = t
        A = [t for (h, o, sd), t in raw.items() if (h == 3) == us_dst(o) and o >= '2021-07-01']
        tr = [dict(open_epoch=ep(t['open_time']), side=1 if t['side'] == 'Long' else -1, stop=t['open_price'] * 0.01, target=None,
                   hold_seconds=ep(t['close_time']) - ep(t['open_time']), r=t['net_profit'] / 500.0) for t in A]
        cost = sum(-(t['commission'] + min(0.0, t['swap'])) / 500.0 for t in A) / len(A)
        bars = m5_bars(feed); print(feed, 'trades', len(tr), 'bars', len(bars), 'cost_r', round(cost, 4), flush=True)
        out[f'random_entry_{feed}'] = robustness.random_entry_control(tr, bars, copies=200, seed=20261111, cost_r=cost); print(out[f'random_entry_{feed}'], flush=True)
    sp = data_split.research_split('2019-01-01', '2026-11-27'); oos = ep(sp['oos']['start'])
    led = {v: [(ep(r['o']), r['r']) for r in stitch('EX', v) if ep(r['o']) < oos] for v in ADX}
    pairs = [('CRB', 'ADX_H1_20'), ('ADX_H1_20', 'ADX_H1_25'), ('ADX_H1_25', 'ADX_M15_25'), ('ADX_H1_25', 'ADX_H1_25_DI'), ('DI_H1', 'ADX_H1_25_DI'), ('CRB', 'LOWADX_H1_25')]
    nb = defaultdict(list)
    for a_, b_ in pairs: nb[a_].append(b_); nb[b_].append(a_)
    folds = robustness.rolling_folds(ep('2019-01-01'), oos)
    out['walk_forward'] = robustness.walk_forward(led, dict(nb), folds, min_trades=30, blind_runs=2000, seed=20261111); out['walk_forward']['oos_start'] = sp['oos']['start']
    print(json.dumps(out['walk_forward'], indent=1, default=str))
    (H / 'ROBUST.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


if __name__ == '__main__':
    {'smoke': smoke, 'probe': probe, 'main': main, 'm4': m4, 'pct': pct, 'sides': sides, 'assets': assets, 'tp': tp, 'trail': trail, 'rebuild': rebuild, 'parity': parity, 'adx_report': adx_report, 'exness': exness, 'robust': robust, 'assets_report': assets_report, 'report': report}[sys.argv[1]]()
