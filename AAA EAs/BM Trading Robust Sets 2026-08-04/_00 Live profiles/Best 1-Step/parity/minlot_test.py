"""Owner 2026-12-08 (plan A1): no-guard Best 1-Step trades the broker minimum lot when the budget is smaller (GBQL + Gotobi used to skip).
Native Model 4 (Exness real ticks), 150 ms, isolated tester only.
 GT_10K   = new Gotobi wrapper, $10k, 2026-01-02 -> 11-28: must equal PARITY_GOTOBI NEW (65 trades, +325.83) = normal path unchanged.
 GT_100   = new Gotobi wrapper, $100 (budget $0.50 < 0.01 lot x 12 pips): must trade (old build: 0 trades), all at the minimum lot.
 GBQL_100 = new GBQL wrapper, $100, 2026-08-28 -> 11-28: must trade at the minimum lot (old build skipped).
python minlot_test.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'; OUT = H / 'native-minlot'


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = OUT; b.STATUS = OUT / 'status.json'; OUT.mkdir(exist_ok=True); return b


def entry(k): return next(e for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == k)


def cases():
    gt = dict(entry('usdjpy-gotobi')['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    gb = dict(entry('gold-breakout-ql')['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
    yield 'GT_10K', 'USDJPY', 'usdjpy-gotobi', gt, 10000, '2026-01-02', '2026-11-28'
    yield 'GT_100', 'USDJPY', 'usdjpy-gotobi', gt, 100, '2026-01-02', '2026-11-28'
    yield 'GBQL_100', 'XAUUSD', 'gold-breakout-ql', gb, 100, '2026-08-28', '2026-11-28'


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB1MinLot'; dest.mkdir(parents=True, exist_ok=True)
    for tag, sym, k, inp, dep, s, e in cases():
        ex5 = f'{k}.ex5'; shutil.copy2(PKG / entry(k)['expert'], dest / ex5); final = OUT / f'nw-{tag}'
        if (final / 'trades.json.gz').exists(): continue
        period = 'M1' if k == 'usdjpy-gotobi' else 'M30'
        b.CONFIG.update(model=4, end_date=e.replace('-', '.'), periods={'p': s.replace('-', '.')}, deposit=dep, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=10800, period=period, expert_dir='CalyxB1MinLot', expert_file=ex5, controls={}, common_inputs={}, variants={tag: {'label': tag, 'inputs': inp}})
        try: b.run_case(sym, tag, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = OUT / f'nw-{sym}-{tag}-p'
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', tag, flush=True)


def load(tag):
    p = OUT / f'nw-{tag}' / 'trades.json.gz'
    return sorted(json.loads(gzip.open(p).read()), key=lambda t: (t['open_time'], t['close_time'])) if p.exists() else None


def report():
    out = {}
    for tag, *_ in cases():
        t = load(tag)
        out[tag] = None if t is None else dict(trades=len(t), net=round(sum(x['net_profit'] for x in t), 2), volumes=sorted({round(x['volume'], 4) for x in t}))
    ref = json.loads((H / 'PARITY_GOTOBI.json').read_text(encoding='utf-8'))['NEW']
    new = load('GT_10K'); old = [(x['open_time'][:19], x['side'], round(x['volume'], 4), x['close_time'][:19], round(x['net_profit'], 2)) for x in
          sorted(json.loads(gzip.open(H / 'native/nw-usdjpy-gotobi-NEW/trades.json.gz').read()), key=lambda t: (t['open_time'], t['close_time']))]
    out['GT_10K == old NEW (trade for trade)'] = new is not None and [(x['open_time'][:19], x['side'], round(x['volume'], 4), x['close_time'][:19], round(x['net_profit'], 2)) for x in new] == old
    out['old NEW reference'] = ref
    (H / 'MINLOT.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
