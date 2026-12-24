"""Edgeful ES ORB 2-target raw test (RULES.md frozen 2026-12-22). Reuses the TT raw study harness. Run from AAA EAs/EA store: uv run python "<this>" ea | native <variants> | report"""
import gzip, importlib.util, json, re, statistics, sys
from collections import defaultdict
from pathlib import Path
H = Path(__file__).resolve().parent; RAW = H.parent / 'DE40 Turnaround Tuesday Raw 2026-12-21'
s = importlib.util.spec_from_file_location('raw', RAW / 'study.py'); R0 = importlib.util.module_from_spec(s); s.loader.exec_module(R0)
R0.H = H; R0.SRC = H / 'EA/Edgeful ES ORB 2TP Research EA.mq5'; R0.EX5 = R0.SRC.with_suffix('.ex5'); R0.SYM = 'US500'; R0.START = '2020-01-01'; R0.STD = {'all': R0.START}
R0.SPLIT = R0.data_split.research_split(R0.START, R0.END)
R0.WINDOWS = {k: (R0.SPLIT[n]['start'], R0.SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
R0.WINDOWS.update(all=(R0.START, R0.END), last12m=('2025-12-19', R0.END), last6m=('2026-06-19', R0.END))
R0.YEARS = [(str(y), (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else R0.END)) for y in range(2020, 2027)]
R0.V = {'MAIN': {'InpSideMode': '0'}, 'RAND1': {'InpSideMode': '3', 'InpSeed': '1'}, 'RAND2': {'InpSideMode': '3', 'InpSeed': '2'}}


def order_sl(k):
    h = gzip.open(H / 'native' / f'nw-US500-{k}-all' / f'nw-US500-{k}-all.htm.gz').read(); t = h.decode('utf-16' if h[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8', errors='ignore')
    out = {}
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        c = [re.sub('<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(c) >= 10 and c[3] in ('buy stop', 'sell stop') and c[9] == 'filled' and c[6]: out[(c[0][:10].replace('.', '-'), 'Long' if c[3] == 'buy stop' else 'Short')] = float(c[6])
    return out


def rows_of(k, w='all'):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-US500-{k}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); SL = order_sl(k)
    us = [t['gross_profit'] / ((t['close_price'] - t['open_price']) * t['volume'] * (1 if t['side'] == 'Long' else -1)) for t in T if abs(t['close_price'] - t['open_price']) > 2]
    um = statistics.median(us); out = []
    for t in T:
        sl = SL.get((t['open_time'][:10], t['side'])); risk = abs(t['open_price'] - sl) * t['volume'] * um if sl else None
        out.append(dict(o=t['open_time'], c=t['close_time'], net=t['net_profit'], risk=risk, why=(t.get('exit_comment') or '').lower(), cost=abs(t['total_costs']), side=t['side']))
    g = {}   # one setup = both halves of the same day and side
    for r in out:
        x = g.setdefault((r['o'][:10], r['side']), dict(r, net=0.0, risk=0.0, cost=0.0, c=r['c'], why=''))
        x['net'] += r['net']; x['cost'] += r['cost']; x['risk'] = (x['risk'] or 0) + (r['risk'] or 0); x['c'] = max(x['c'], r['c']); x['why'] += r['why'][:2] + ' '
    out = sorted(g.values(), key=lambda r: r['c'])
    rk = sorted(r['risk'] for r in out if r['risk']); med = rk[len(rk) // 2]; miss = sum(1 for r in out if not r['risk'])
    for r in out: rr = r['risk'] or med; r['r'] = r['net'] / rr; r['cost_r'] = r['cost'] / rr
    return out, miss


def report(only=None):
    out = dict(variants={})
    for k in R0.V:
        d = H / 'native' / f'nw-US500-{k}-all'
        if not (d / 'trades.json.gz').exists(): continue
        rows, miss = rows_of(k); ex = defaultdict(int)
        for r in rows: ex[r['why'].strip() or 'time'] += 1
        rv = [r['r'] for r in rows]
        v = out['variants'][k] = dict(windows={w: R0.stats(rows, *x) for w, x in R0.WINDOWS.items()}, years={y: R0.stats(rows, *x).get('total_r') for y, x in R0.YEARS}, exits=dict(ex), sl_missing=miss,
                                      longs=round(sum(r['r'] for r in rows if r['side'] == 'Long'), 1), shorts=round(sum(r['r'] for r in rows if r['side'] == 'Short'), 1),
                                      native_return_pct=round(sum(r['net'] for r in rows) / R0.DEP * 100, 2), equity_dd_relative_pct=R0.buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'),
                                      stop_out_median_r=(lambda z: round(z[len(z) // 2], 3) if z else None)(sorted(r['r'] for r in rows if r['why'].strip() == 'sl sl')))
        if k == 'MAIN': v['three_way'] = (lambda t: dict(resample_red=t['resample']['red_pct'], randomize_red=t['randomize']['both']['red_pct']))(R0.robustness.three_monte_carlo(rv, runs=1000, seed=20261104))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for k, v in out['variants'].items(): print(k, json.dumps({x: v[x] for x in v if x != 'windows'}), '\n  ', {w: {i: v['windows'][w].get(i) for i in ('trades', 'per_month', 'per_day', 'total_r', 'pf', 'win', 'closed_dd_r')} for w in v['windows']})


def native():
    import shutil, time
    b = R0.harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxEdgefulESORB2TP'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(R0.EX5, dest / 'edgeful_es_orb2tp.ex5')
    for k in sys.argv[2].split(','):
        b.CONFIG.update(model=4, end_date=R0.dot(R0.END), periods={'all': R0.dot(R0.START)}, deposit=R0.DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=21600, period='M1', expert_dir='CalyxEdgefulESORB2TP', expert_file='edgeful_es_orb2tp.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': R0.V[k]}})
        for attempt in range(3):
            try: b.run_case(R0.SYM, k, 'all'); break
            except SystemExit: print('RETRY' if attempt < 2 else 'CASE FAILED', k, flush=True); time.sleep(60)
        print('DONE', k, flush=True)


if __name__ == '__main__':
    {'ea': R0.ea, 'native': native, 'report': report}[sys.argv[1]]()
