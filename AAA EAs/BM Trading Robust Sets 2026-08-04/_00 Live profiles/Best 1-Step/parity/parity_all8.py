"""Native parity for BEST1STEP-20261215 (all 8), no-guard package. Model 4 (real ticks), 150 ms, $10k, 0.5%, 2026-06-13 -> 2026-12-13, each EA alone.
OLD = tested original EX5 (Full EA production EX5 / FTSE S2 raw / FOMC Gold Presser raw) with the package strategy inputs, adaptive off, InpRiskPercent 0.5.
NEW = Packages/Best1Step wrapper (RiskSupport 0.5% of balance, InpRiskPercent 0.5 calibration, no-opposite OFF, news block OFF) -> must be identical.
python parity_all8.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'
START, END = '2026-06-13', '2026-12-13'
TF = {1: 'M1', 5: 'M5', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FULL = {i['label']: i for i in json.loads((B / 'Portfolio October 2026 ATR6 2026-11-03/FULL_ITEMS.json').read_text(encoding='utf-8'))}
ORIG = {'3-way-gold': '3 Way Gold', 'xau-squeeze-momentum-standard': 'XAU Squeeze Momentum Standard', 'us100-month-end-flow': 'US100 Month End Flow',
        'us100-orb-new-york-m30': 'US100 ORB New York M30', 'dmc-fresh-reaction-us100': 'DMC Fresh Reaction US100', 'orb-volume-profile': 'ORB Volume Profile'}
RAW = {'uk100-monday-dip': B / 'FTSE Three Setup Raw 2026-10-27/EA/FTSE Three Setup Research EA.ex5', 'fomc-gold': B / 'FOMC Gold Presser EA 2026-12-15/EA/FOMC Gold Presser EA.ex5'}
PORT = ('InpPortfolio', 'InpCalyx')


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native-all8'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entries(): return {e['key']: e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']}


def cases():
    E = entries()
    for key in list(ORIG) + list(RAW):
        e = E[key]; strat = {k: str(v) for k, v in e['inputs'].items() if not k.startswith(PORT)}
        if key in ORIG:
            old_ex5 = Path(FULL[ORIG[key]]['expert_path']); old = {k: str(v) for k, v in FULL[ORIG[key]]['inputs'].items()}; old.update({k: v for k, v in strat.items() if k in old})
        else:
            old_ex5 = RAW[key]; old = dict(strat)
        old.update(InpRiskPercent='0.5', InpAdaptivePortfolioControls='false')
        new = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        yield e, 'OLD', old_ex5, old
        yield e, 'NEW', PKG / e['expert'], new


def run(only=None, start=None, suffix=''):
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB19Parity'; dest.mkdir(parents=True, exist_ok=True)
    for e, tag, ex5, inp in cases():
        if only and e['key'] != only: continue
        name = f"{e['key']}-{tag}{suffix}"; final = H / 'native-all8' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        fn = f"{e['key']}-{tag}.ex5"; shutil.copy2(ex5, dest / fn)
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': (start or START).replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=10800, period=TF[int(e['period'])], expert_dir='CalyxB19Parity', expert_file=fn, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case(e['canonical'], name, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native-all8' / f"nw-{e['canonical']}-{name}-p"
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)


def key(t): return (t['open_time'][:19], t['side'], round(t['volume'], 4), t['close_time'][:19], round(t['net_profit'], 2))


def load(name):
    p = H / 'native-all8' / f'nw-{name}' / 'trades.json.gz'
    return [key(t) for t in sorted(json.loads(gzip.open(p).read()), key=lambda t: (t['open_time'], t['close_time']))] if p.exists() else None


def report():
    out = {}
    for k in list(ORIG) + list(RAW) + ['xau-squeeze-momentum-standard-5Y']:
        base, sfx = (k[:-3], '-5Y') if k.endswith('-5Y') else (k, '')
        o, n = load(f'{base}-OLD{sfx}'), load(f'{base}-NEW{sfx}')
        r = dict(old=None if o is None else dict(trades=len(o), net=round(sum(x[4] for x in o), 2)), new=None if n is None else dict(trades=len(n), net=round(sum(x[4] for x in n), 2)))
        r['identical'] = o is not None and o == n
        if o and n and o != n:
            r['same_open_side'] = sum(1 for a, c in zip(o, n) if a[:2] == c[:2]); r['first_diff'] = next((i for i, (a, c) in enumerate(zip(o, n)) if a != c), None)
            if r['first_diff'] is not None: r['diff'] = [o[r['first_diff']], n[r['first_diff']]]
        out[k] = r
    (H / 'PARITY_ALL8.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'sqz5y': run('xau-squeeze-momentum-standard', '2021-10-07', '-5Y')   # 2026-12-15: 0 trades in 6 months -> 5-year window (Model 4, generated ticks before 2026)
    else: {'run': run, 'report': report}[sys.argv[1]]()
