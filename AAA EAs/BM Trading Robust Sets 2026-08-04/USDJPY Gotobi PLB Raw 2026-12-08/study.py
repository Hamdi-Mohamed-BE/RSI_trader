"""USDJPY raw tests (RULES.md, frozen 2026-12-08): Gotobi fix short + PLB v4 overnight range breakout, on USDJPY.duka (Dukascopy real ticks).
Run from AAA EAs/EA store: uv run python "<this>" ea | import | native [CASE,...] | bars | report | buyhold"""
import gzip, importlib.util, json, os, random, shutil, subprocess, sys, time
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import buy_hold, data_split, robustness  # noqa: E402
SRC = H / 'EA/USDJPY Gotobi PLB Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); SYM = 'USDJPY.duka'; DEP = 10000
START, END = '2016-01-04', '2026-12-05'; SPLIT = data_split.research_split(START, END)
WINDOWS = {k: (SPLIT[n]['start'], SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
WINDOWS.update(all=(START, END), last12m=('2025-12-05', END))
YEARS = [(str(y), (f'{y}-01-01' if y > 2016 else START, f'{y + 1}-01-01' if y < 2026 else END)) for y in range(2016, 2027)]
dot = lambda s: s.replace('-', '.')  # noqa: E731
GOT = sorted(json.loads((H / 'GOTOBI.json').read_text(encoding='utf-8'))['gotobi'])
G = dict(InpStrategy='1', InpRiskPercent='0.5'); P = dict(InpStrategy='2', InpRiskPercent='1.0')
CASES = {'G_MAIN': G, 'G_ALLDAYS': dict(G, InpAllDays='true'),
         'P_MAIN': P, 'P_NOOCO': dict(P, InpOCO='false'), 'P_T2R': dict(P, InpTargetR='2.0'), 'P_TOKYO': dict(P, InpRangeMode='1'),
         'P_NARROW': dict(P, InpNarrow='true'), 'P_NY22': dict(P, InpFlatClock='1'),
         'P_RAND1': dict(P, InpRandomSide='true', InpSeed='1'), 'P_RAND2': dict(P, InpRandomSide='true', InpSeed='2')}
RISK = {k: float(v['InpRiskPercent']) for k, v in CASES.items()}
STOP_PIPS_G = 12.0


def harness():
    s = importlib.util.spec_from_file_location('nw', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def compile_(src):
    editor = harness().TESTER / 'MetaEditor64.exe'; log = src.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{src}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-400:])
    assert '0 errors, 0 warnings' in txt and src.with_suffix('.ex5').stat().st_mtime >= t - 2; print('COMPILED', src.name)


def ea(): compile_(SRC)


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxUSDJPYGP'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'usdjpygp.ex5')
    todo = sys.argv[2].split(',') if len(sys.argv) > 2 else list(CASES)
    for k in todo:
        if (H / 'native' / f'nw-{SYM}-{k}-all' / 'trades.json.gz').exists(): print('SKIP', k); continue
        b.CONFIG.update(model=4, end_date=dot(END), periods={'all': dot(START)}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=6 * 3600, period='M1', expert_dir='CalyxUSDJPYGP', expert_file='usdjpygp.ex5', controls={}, common_inputs={},
                        variants={k: {'label': k, 'inputs': CASES[k]}})
        for attempt in range(3):
            try: b.run_case(SYM, k, 'all'); break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)
    print('NATIVE DONE', flush=True)


def trades(k):
    return sorted(json.loads(gzip.open(H / 'native' / f'nw-{SYM}-{k}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time'])


def rows_of(k):
    """fixed-R accounting: R = net / (risk% x balance before the trade); pips from prices."""
    bal = float(DEP); out = []; f = RISK[k] / 100.0
    for t in trades(k):
        u = f * bal; sgn = 1 if t['side'] == 'Long' else -1
        out.append(dict(o=t['open_time'], c=t['close_time'], r=t['net_profit'] / u, pips=(t['close_price'] - t['open_price']) * sgn / 0.01, side=sgn,
                        setup=t.get('entry_comment', ''), net=t['net_profit'], cost_r=abs(t['total_costs']) / u, swap=t.get('swap', 0.0), vol=t['volume'],
                        exit=t.get('exit_comment', ''), hold_h=(datetime.fromisoformat(t['close_time'][:19]) - datetime.fromisoformat(t['open_time'][:19])).total_seconds() / 3600))
        bal += t['net_profit']
    return out


def stats(rows, a, b_):
    x = [r for r in rows if a <= r['o'][:10] < b_]
    if not x: return dict(trades=0)
    gw = sum(r['r'] for r in x if r['r'] > 0); gl = -sum(r['r'] for r in x if r['r'] < 0); eq = pk = dd = 0.0; days = defaultdict(float)
    for r in x: eq += r['r']; pk = max(pk, eq); dd = max(dd, pk - eq); days[r['c'][:10]] += r['r']
    mo = (datetime.fromisoformat(b_) - datetime.fromisoformat(a)).days / 30.4375; tot = sum(r['r'] for r in x)
    W = [r['r'] for r in x if r['r'] > 0]; pp = [r['pips'] for r in x]
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), total_r=round(tot, 1), mean_r=round(tot / len(x), 4),
                pf=round(gw / gl, 3) if gl else None, win=round(100 * len(W) / len(x), 1), pips_per_trade=round(float(np.mean(pp)), 2),
                t_pips=round(float(np.mean(pp) / (np.std(pp, ddof=1) / np.sqrt(len(pp)))), 2) if len(pp) > 2 else None,
                closed_dd_r=round(dd, 1), worst_day_r=round(min(days.values()), 2), without_best5=round(tot - sum(sorted(days.values(), reverse=True)[:5]), 1),
                median_hold_h=round(float(np.median([r['hold_h'] for r in x])), 2), swap=round(sum(r['swap'] for r in x), 0), net=round(sum(r['net'] for r in x), 0))


def bdays(a, b_):
    """weekdays (Mon-Fri) in [a, b_) as ISO strings: the ALLDAYS universe."""
    d = date.fromisoformat(a); e = date.fromisoformat(b_); out = []
    while d < e:
        if d.weekday() < 5: out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def gotobi_analysis():
    """Python subsets of the native ALLDAYS ledger (each trade closes the same morning, fixed R): gotobi vs other weekdays, random calendars, shifted calendars."""
    al = rows_of('G_ALLDAYS'); by = {r['o'][:10]: r for r in al}; gs = set(GOT)
    on = [r for r in al if r['o'][:10] in gs]; off = [r for r in al if r['o'][:10] not in gs]
    trd = sorted(by)  # traded weekdays (entry happened)
    jp_b = [d for d in trd]  # JP business-day proxy for shifting = traded weekdays (JP holidays excluded below)
    import holidays as _h
    jp = _h.country_holidays('JP', years=range(2015, 2028)); closed = lambda d: date.fromisoformat(d) in jp or d[5:] in ('12-31', '01-02', '01-03')  # noqa: E731
    jpb = [d for d in jp_b if not closed(d)]; idx = {d: i for i, d in enumerate(jpb)}
    shifts = {}
    for s in (-2, -1, 1, 2):
        sel = [jpb[idx[d] + s] for d in GOT if d in idx and 0 <= idx[d] + s < len(jpb)]
        x = [by[d] for d in sel if d in by]; shifts[str(s)] = dict(trades=len(x), mean_pips=round(float(np.mean([r['pips'] for r in x])), 3), total_r=round(sum(r['r'] for r in x), 1))
    # random calendars: same number of gotobi trades per year, drawn from that year's traded JP business days
    peryear = defaultdict(list); [peryear[d[:4]].append(d) for d in jpb]
    cnt = defaultdict(int); [cnt.__setitem__(r['o'][:4], cnt[r['o'][:4]] + 1) for r in on]
    rng = random.Random(20261208); real = float(np.mean([r['pips'] for r in on])); sims = []
    for _ in range(10000):
        pk = []
        for y, n in cnt.items(): pk += rng.sample(peryear[y], min(n, len(peryear[y])))
        sims.append(float(np.mean([by[d]['pips'] for d in pk])))
    sims = np.array(sims)
    rnd200 = sims[:200]
    yrs = {y: dict(gotobi=stats(on, *v).get('pips_per_trade'), gotobi_trades=stats(on, *v).get('trades'), other=stats(off, *v).get('pips_per_trade'),
                   gotobi_r=stats(on, *v).get('total_r')) for y, v in YEARS}
    return dict(gotobi_trades=len(on), other_trades=len(off), gotobi_pips=round(real, 3), other_pips=round(float(np.mean([r['pips'] for r in off])), 3),
                gotobi_t=stats(on, START, END)['t_pips'], other_t=stats(off, START, END)['t_pips'],
                gotobi_win=stats(on, START, END)['win'], other_win=stats(off, START, END)['win'],
                random_calendars=dict(n=10000, mean=round(float(sims.mean()), 3), p95=round(float(np.percentile(sims, 95)), 3), max=round(float(sims.max()), 3),
                                      p_value=round(float((sims >= real).mean()), 4)),
                random_entry_200=dict(p_value=round(float((rnd200 >= real).mean()), 4)), shifts=shifts, years=yrs,
                main_vs_subset=dict(native_main_trades=len(rows_of('G_MAIN')) if (H / 'native' / f'nw-{SYM}-G_MAIN-all').exists() else None, subset_trades=len(on)))


def report():
    out = dict(windows=WINDOWS, variants={}, missing=[])
    for k in CASES:
        d = H / 'native' / f'nw-{SYM}-{k}-all'
        if not (d / 'trades.json.gz').exists(): out['missing'].append(k); continue
        rows = rows_of(k); rv = [r['r'] for r in rows]
        stop_pips = STOP_PIPS_G if k.startswith('G') else None
        comm_r = [0.7 / (stop_pips or max(1e-9, abs(r['pips']) if r['exit'].startswith('sl') else 20.0)) for r in rows]  # 0.7 pip RT in R (PLB: stop pips from SL exits, else ~20 pip assumption)
        v = dict(windows={w: stats(rows, *x) for w, x in WINDOWS.items()}, years={y: stats(rows, *x).get('total_r') for y, x in YEARS},
                 native_return_pct=round(sum(r['net'] for r in rows) / DEP * 100, 1), equity_dd_relative_pct=buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'),
                 three_way=robustness.three_monte_carlo(rv, runs=1000, seed=20261104), cost_stress=robustness.cost_stress(rv, [r['cost_r'] for r in rows]),
                 commission_0p7=round(sum(rv) - sum(comm_r), 1), exits=dict(sorted(defaultdict(int, {e: sum(1 for r in rows if r['exit'][:2] == e) for e in {r['exit'][:2] for r in rows}}).items())))
        out['variants'][k] = v
        print(k, v['windows']['all'], 'ret', v['native_return_pct'], 'eqDD', v['equity_dd_relative_pct'], 'MC', v['three_way']['resample']['red_pct'], v['three_way']['randomize']['both']['red_pct'])
        print('   split', {s: (v['windows'][s].get('total_r'), v['windows'][s].get('pf'), v['windows'][s].get('trades')) for s in ('dev', 'val', 'oos', 'last12m')}, 'years', v['years'])
        print('   cost', {m: round(x['total'], 1) for m, x in v['cost_stress']['multiples'].items()}, '0.7pip', v['commission_0p7'], 'exits', v['exits'])
    if 'G_ALLDAYS' in out['variants']:
        out['gotobi'] = gotobi_analysis(); print('GOTOBI', json.dumps(out['gotobi'], indent=0)[:3000])
    ctl = json.loads((H / 'CONTROLS.json').read_text()) if (H / 'CONTROLS.json').exists() else {}
    Vv = out['variants']
    for k, ctrls in (('G_MAIN', ()), ('P_MAIN', ('P_RAND1', 'P_RAND2'))):
        if k not in Vv: continue
        g = Vv[k]; w = g['windows']; t = g['three_way']
        g['gate'] = dict(pf=(w['all']['pf'] or 0) >= 1.15, dev_val_oos=all(w[s]['total_r'] >= 0 for s in ('dev', 'val', 'oos')), without_best5=w['all']['without_best5'] > 0,
                         controls=(all(w['all']['total_r'] > Vv[c]['windows']['all']['total_r'] for c in ctrls if c in Vv) if ctrls else
                                   out.get('gotobi', {}).get('random_calendars', {}).get('p_value', 1) <= 0.10),
                         random_entry=(out.get('gotobi', {}).get('random_entry_200', {}).get('p_value', 1) <= 0.10) if k == 'G_MAIN' else ctl.get(k, {}).get('p_value', 1) <= 0.10 if ctl else None,
                         mc=t['resample']['red_pct'] <= 5 and t['randomize']['both']['red_pct'] <= 10, cost2x=g['cost_stress']['multiples']['2x']['total'] > 0)
        g['passes'] = all(x is not False for x in g['gate'].values()); print('GATE', k, g['gate'], g['passes'])
    try: out['buy_hold'] = {w: {x: buy_hold.load(H, SYM, w)[x] for x in ('return_pct', 'max_dd_pct')} for w in WINDOWS}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    print('BUY_HOLD', out['buy_hold'], 'missing', out['missing'])
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


def _last_sun(y, m):
    d = date(y, m, 31) if m in (3, 10) else date(y, m, 30)
    while d.weekday() != 6: d -= timedelta(days=1)
    return d


def london_off(ep):
    """seconds London is ahead of UTC at epoch ep (EU DST: last Sunday March 01:00 UTC -> last Sunday October 01:00 UTC)."""
    t = datetime.utcfromtimestamp(ep); a = datetime.combine(_last_sun(t.year, 3), datetime.min.time()) + timedelta(hours=1)
    b = datetime.combine(_last_sun(t.year, 10), datetime.min.time()) + timedelta(hours=1); return 3600 if a <= t < b else 0


def controls():
    """pipeline random-entry control for PLB MAIN (robustness.random_entry_control, 200 copies): same entry clock time, side, stop distance and hold on
    random days, replayed on Dukascopy M1 bid bars. Stop distance = the overnight range recomputed from the bars (22:00 prev -> 07:00 London).
    cost_r per random trade = mean real spread cost (0.4 pip median spread / stop pips)."""
    bars = np.load(H / 'data/USDJPY_m1.npy'); ep = bars[:, 0].astype(np.int64); BL = [tuple(x[:5]) for x in bars]
    out = {}
    for k in ('P_MAIN',):
        rows = rows_of(k); tr = []
        for r in rows:
            oe = int((datetime.fromisoformat(r['o'][:19]) - datetime(1970, 1, 1)).total_seconds())
            ce = int((datetime.fromisoformat(r['c'][:19]) - datetime(1970, 1, 1)).total_seconds())
            d = datetime.utcfromtimestamp(oe + london_off(oe)).date()   # London date of the setup
            end = int((datetime.combine(d, datetime.min.time()) + timedelta(hours=7) - datetime(1970, 1, 1)).total_seconds()); end -= london_off(end)
            pd_ = d - timedelta(days=1); st = int((datetime.combine(pd_, datetime.min.time()) + timedelta(hours=22) - datetime(1970, 1, 1)).total_seconds()); st -= london_off(st)
            i0, i1 = np.searchsorted(ep, st), np.searchsorted(ep, end)
            if i1 - i0 < 30: continue
            stop = float(bars[i0:i1, 2].max() - bars[i0:i1, 3].min())
            if stop <= 0: continue
            tr.append(dict(open_epoch=oe, side=r['side'], stop=stop, target=(2 * stop if k == 'P_T2R' else None), hold_seconds=max(60, ce - oe), r=r['r'], stop_pips=stop / 0.01))
        cost = float(np.mean([0.4 / t['stop_pips'] for t in tr]))
        out[k] = robustness.random_entry_control(tr, BL, copies=200, seed=20261111, cost_r=cost); out[k]['matched_trades'] = len(tr); out[k]['cost_r'] = round(cost, 4)
        out[k]['median_stop_pips'] = round(float(np.median([t['stop_pips'] for t in tr])), 1); print(k, {x: out[k][x] for x in out[k] if x not in ('copies_detail',)})
    (H / 'CONTROLS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


def d3():
    """D3: overlap of the MAIN ledgers with production USDJPY London Open Momentum (native PROD ledger, Exness prices 2019-01 -> 2026-11-01)."""
    lon = json.loads(gzip.open(PACKAGE / 'USDJPY London MC OOS 2026-11-04/native/nw-USDJPY-PROD-all/trades.json.gz').read())
    a, b_ = min(t['open_time'] for t in lon)[:10], max(t['open_time'] for t in lon)[:10]
    L = defaultdict(float); Ls = {}
    for t in lon: L[t['close_time'][:10]] += t['net_profit'] / 100.0; Ls[t['open_time'][:10]] = 1 if t['side'] == 'Long' else -1
    out = dict(london_window=[a, b_], london_trades=len(lon))
    for k in ('G_MAIN', 'P_MAIN'):
        if not (H / 'native' / f'nw-{SYM}-{k}-all').exists(): continue
        rows = [r for r in rows_of(k) if a <= r['o'][:10] <= b_]; X = defaultdict(float); Xs = {}
        for r in rows: X[r['c'][:10]] += r['r']; Xs.setdefault(r['o'][:10], r['side'])
        days = sorted(set(L) | set(X)); u = np.array([L.get(d, 0.0) for d in days]); v = np.array([X.get(d, 0.0) for d in days])
        both = [d for d in Xs if d in Ls]
        out[k] = dict(trades=len(rows), daily_corr=round(float(np.corrcoef(u, v)[0, 1]), 3), shared_trade_days=len(both),
                      same_direction_pct=round(100 * sum(Xs[d] == Ls[d] for d in both) / max(1, len(both)), 1))
    print(out); (H / 'D3.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


def buyhold():
    buy_hold.run(H, SYM, WINDOWS); print('BUYHOLD DONE')


if __name__ == '__main__':
    {'ea': ea, 'native': native, 'report': report, 'buyhold': buyhold, 'controls': controls, 'd3': d3}[sys.argv[1]]()
