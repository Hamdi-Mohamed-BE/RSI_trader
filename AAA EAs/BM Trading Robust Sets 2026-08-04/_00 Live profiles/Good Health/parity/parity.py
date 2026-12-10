"""Native parity for the Good Health NO-GUARD wrappers that had no earlier no-guard build. Model 4, 150 ms, $10k, 2026-08-16 -> 2026-11-16
(real ticks), each EA alone, isolated tester only.
  OLD = the production / research EX5 with its own sizing at 1% (Full EA preset, InpRiskPercent 1, adaptive governor off; Noise Band: tested WIDE SET)
  NEW = the Good Health wrapper (RiskSupport budget InpPortfolioPercent 1.0, InpRiskPercent 0.5 calibration, no-opposite OFF, news block OFF)
  -> must be identical (open time, side, volume, close time, net).
  Noise Area: NEW is a deliberate change (protective stop at the opposite band, risk-sized) -> compared on entry minute + side only.
The guarded wrappers cannot run in the tester (the guard refuses it).  python parity.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; GH = H.parent; L = GH.parent; B = L.parent; PKG = GH / 'No guard'
START, END = '2026-08-16', '2026-11-16'
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}
FULL = {i['label']: i for i in json.loads((B / 'Portfolio October 2026 ATR6 2026-11-03/FULL_ITEMS.json').read_text(encoding='utf-8'))}
NEW_KEYS = {'btc-poc-fibonacci': 'BTC POC Fibonacci', 'btc-top-down-fvg-liquidity': 'BTC Top Down FVG Liquidity', 'xau-weakness': 'AAA Final XAU Weakness',
            'sell-nasdaq-15min': 'Sell Nasdaq 15min', 'orb-volume-profile': 'ORB Volume Profile', 'xau-elliott-wave-1-2-3': 'XAU Elliott Wave 1-2-3',
            'xau-regime-switch': 'XAU Regime Switch', 'dmc-fresh-reaction-xau': 'DMC Fresh Reaction XAU', 'nasdaq-overnight': 'Nasdaq Overnight'}
NB_EX5 = B / 'Noise Band Raw 2026-11-11/EA/Noise Band Research EA.ex5'; NA_EX5 = B / 'Noise Area Paper Raw 2026-12-04/EA/Noise Area Paper Research EA.ex5'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entry(key): return next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == key)


def cases():
    for k, label in NEW_KEYS.items():
        e = entry(k); old = {kk: str(v) for kk, v in FULL[label]['inputs'].items()}; old['InpAdaptivePortfolioControls'] = 'false'
        if 'InpRiskMode' in old: old['InpRiskMode'] = '0'
        yield e, 'OLD', Path(FULL[label]['expert_path']), old
        yield e, 'NEW', PKG / e['expert'], dict(e['inputs'], InpPortfolioPercent='1.0')
    e = entry('noise-band-wide'); old = {k: v for k, v in e['inputs'].items() if not k.startswith(('InpPortfolio', 'InpCalyx')) and k != 'InpAdaptivePortfolioControls'}
    yield e, 'OLD', NB_EX5, dict(old, InpRiskPercent='1.0')
    yield e, 'NEW', PKG / e['expert'], dict(e['inputs'], InpPortfolioPercent='1.0')
    e = entry('noise-area-paper'); old = {k: v for k, v in e['inputs'].items() if not k.startswith(('InpPortfolio', 'InpCalyx')) and k not in ('InpAdaptivePortfolioControls', 'InpRiskPercent')}
    yield e, 'OLD', NA_EX5, old
    yield e, 'NEW', PKG / e['expert'], dict(e['inputs'], InpPortfolioPercent='1.0')


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxGHParity'; dest.mkdir(parents=True, exist_ok=True)
    for e, tag, ex5, inp in cases():
        name = f"{e['key']}-{tag}"; final = H / 'native' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        fn = f'{name}.ex5'; shutil.copy2(ex5, dest / fn)
        b.CONFIG.update(model=4, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period=TF[int(e['period'])], expert_dir='CalyxGHParity', expert_file=fn, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case(e['canonical'], name, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native' / f"nw-{e['canonical']}-{name}-p"
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


def key(t): return (t['open_time'][:19], t['side'], round(t['volume'], 4), t['close_time'][:19], round(t['net_profit'], 2))


def load(p): return sorted(json.loads(gzip.open(p).read()), key=lambda t: (t['open_time'], t['close_time'])) if p.exists() else None


def report():
    out = {}
    for k in list(NEW_KEYS) + ['noise-band-wide', 'noise-area-paper']:
        o, n = (load(H / 'native' / f'nw-{k}-{t}' / 'trades.json.gz') for t in ('OLD', 'NEW'))
        if o is None or n is None: out[k] = 'missing run'; continue
        row = dict(old_trades=len(o), new_trades=len(n), old_net=round(sum(t['net_profit'] for t in o), 2), new_net=round(sum(t['net_profit'] for t in n), 2))
        if k == 'noise-area-paper':
            eo = [(t['open_time'][:16], t['side']) for t in o]; en = [(t['open_time'][:16], t['side']) for t in n]
            row.update(same_entries=sum(1 for x in en if x in eo), stops_hit=sum(1 for t in n if 'sl' in str(t.get('close_reason', '')).lower()))
        else:
            row['identical'] = [key(t) for t in o] == [key(t) for t in n]
            if not row['identical']: row['same_open_side'] = sum(1 for a, c in zip(o, n) if (a['open_time'][:19], a['side']) == (c['open_time'][:19], c['side']))
        out[k] = row
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
