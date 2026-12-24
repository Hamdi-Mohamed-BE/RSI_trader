"""TT with a protective stop (RULES.md frozen 2026-12-22). Reuses the raw study's harness. Run from AAA EAs/EA store: uv run python "<this>" ea | native | report"""
import gzip, importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
H = Path(__file__).resolve().parent; RAW = H.parent / 'DE40 Turnaround Tuesday Raw 2026-12-21'
s = importlib.util.spec_from_file_location('raw', RAW / 'study.py'); R0 = importlib.util.module_from_spec(s); s.loader.exec_module(R0)
R0.H = H; R0.SRC = H / 'EA/Turnaround Tuesday Stop Research EA.mq5'; R0.EX5 = R0.SRC.with_suffix('.ex5'); R0.START = '2020-01-01'; R0.STD = {'all': R0.START}
R0.SPLIT = R0.data_split.research_split(R0.START, R0.END)
R0.WINDOWS = {k: (R0.SPLIT[n]['start'], R0.SPLIT[n]['end_exclusive']) for k, n in (('dev', 'development'), ('val', 'validation'), ('oos', 'oos'))}
R0.WINDOWS.update(all=(R0.START, R0.END), last12m=('2025-12-19', R0.END))
R0.YEARS = [(str(y), (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else R0.END)) for y in range(2020, 2027)]
G = {'InpEntryWeekday': '1', 'InpUseSMA': 'true'}
R0.V = {'STOP0': dict(G, InpStopATR='0'), 'SL20': dict(G, InpStopATR='2.0'), 'SL15': dict(G, InpStopATR='1.5'), 'SL30': dict(G, InpStopATR='3.0')}


def order_sl(k, w='all'):
    import re
    h = gzip.open(H / 'native' / f'nw-DE30-{k}-{w}' / f'nw-DE30-{k}-{w}.htm.gz').read(); t = h.decode('utf-16' if h[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8', errors='ignore')
    out = {}
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        c = [re.sub('<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(c) >= 10 and c[3] == 'buy' and c[9] == 'filled' and c[6]: out[c[0].replace('.', '-').replace(' ', 'T')] = float(c[6])
    return out


def rows_of(k, w='all'):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-DE30-{k}-{w}' / 'trades.json.gz').read()), key=lambda t: t['close_time']); out = []
    SL = order_sl(k, w) if k != 'STOP0' else {}
    for t in T:
        t['sl'] = SL.get(t['open_time'])
        mv = t['close_price'] - t['open_price']; usd = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 20 else None
        sl = t.get('sl') or t.get('initial_sl') or 0
        risk = (t['open_price'] - sl) * t['volume'] * usd if (sl and usd) else None
        out.append(dict(o=t['open_time'], c=t['close_time'], net=t['net_profit'], risk=risk, side=t['side'], why=(t.get('exit_comment') or '').lower(), cost=abs(t['total_costs'])))
    if k != 'STOP0':
        rk = sorted(r['risk'] for r in out if r['risk']); med = rk[len(rk) // 2]
        for r in out: r['risk'] = r['risk'] or med
    for r in out: rr = r['risk'] if k != 'STOP0' else 100.0; r['r'] = r['net'] / rr; r['cost_r'] = r['cost'] / rr
    return out


def report():
    raw = sorted(json.loads(gzip.open(RAW / 'native/nw-DE30-G10_MAIN-all/trades.json.gz').read()), key=lambda t: t['open_time'])
    raw = [t for t in raw if t['open_time'] >= '2020-01-01']; out = dict(variants={}, parity=None)
    for k in R0.V:
        d = H / 'native' / f'nw-DE30-{k}-all'
        if not (d / 'trades.json.gz').exists(): continue
        rows = rows_of(k); ex = defaultdict(int)
        for r in rows: ex['sl' if r['why'].startswith('sl') else 'time'] += 1
        rv = [r['r'] for r in rows]
        out['variants'][k] = dict(windows={w: R0.stats(rows, *v) for w, v in R0.WINDOWS.items()}, years={y: R0.stats(rows, *v).get('total_r') for y, v in R0.YEARS}, exits=dict(ex),
                                  native_return_pct=round(sum(r['net'] for r in rows) / R0.DEP * 100, 2), equity_dd_relative_pct=R0.buy_hold.relative_equity_dd(d / f'{d.name}.htm.gz'),
                                  stop_out_median_r=(lambda z: round(z[len(z) // 2], 3) if z else None)(sorted(r['r'] for r in rows if r['why'].startswith('sl'))),
                                  three_way=(lambda t: dict(resample_red=t['resample']['red_pct'], randomize_red=t['randomize']['both']['red_pct']))(R0.robustness.three_monte_carlo(rv, runs=1000, seed=20261104)))
        if k == 'STOP0':
            T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
            same = sum(1 for a, b in zip(raw, T) if a['open_time'] == b['open_time'] and abs(a['net_profit'] - b['net_profit']) < 0.5)
            out['parity'] = dict(raw_v100=len(raw), v110_stop0=len(T), identical=same)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print('PARITY', out['parity'])
    for k, v in out['variants'].items(): print(k, v['windows']['all'], v['exits'], v['stop_out_median_r'], v['equity_dd_relative_pct'], v['three_way'], {w: v['windows'][w].get('total_r') for w in ('dev', 'val', 'oos', 'last12m')})


if __name__ == '__main__':
    {'ea': R0.ea, 'native': R0.native, 'report': report}[sys.argv[1]]()
