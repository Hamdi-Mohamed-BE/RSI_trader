"""Native parity of Packages/Live13 (owner 2026-12-29). Exness .exm1 / broker symbols, Model 1, $100k, 150 ms, 2026-06-01 -> 2026-12-19, each EA alone.
  OLD = natively tested package EX5 + its inputs (old magic), 0.5% of balance
  NEW = Live13 EX5 + Live13 inputs (own magic), InpLiveRisk=false, 0.5%           -> must be trade for trade identical (times, sides, volumes, prices)
  ON  = Live13 EX5, InpLiveRisk=true, MIN 1 / MAX 3, caps 9% / 6% / 2,500, $10k   -> same signals, sizes from the dynamic rule (journal CALYX_LIVE_RISK lines)
Run from AAA EAs/EA store: uv run python "<this>" run [OLD|NEW|ON ...] | report"""
import gzip, importlib.util, json, os, re, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; P = H.parent / 'Packages'; B = H.parents[1]; OUT = H / 'parity'
START, END = '2026.06.01', '2026.12.19'
spec = importlib.util.spec_from_file_location('lr', B / 'Live Profile 10K 2026-12-29/run.py'); LR = importlib.util.module_from_spec(spec); spec.loader.exec_module(LR)
spec = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(spec); spec.loader.exec_module(NI)
LIVE = json.loads((P / 'Live13/Package.json').read_text(encoding='utf-8'))
ON_INPUTS = dict(InpLiveRisk='true', InpLiveRiskMax='3.0', InpLiveRiskMin='1.0', InpLiveDDSpan='15.0', InpLiveOpenRiskCap='9.0', InpLiveDailyStop='6.0',
                 InpLiveMaxRiskMoney='2500.0', InpLiveMinCut='0.5', InpLiveMinLotMultiple='1.5', InpLiveStart='0')


def cases(mode):
    for e in LIVE['entries']:
        key = e['key']; old = next(x for x in LR.entries() if x['key'] == key)
        if mode == 'OLD': ex5, inp = P / old['pkg'] / old['expert'], dict(old['inputs'])
        else: ex5, inp = P / 'Live13' / e['expert'], dict(e['inputs'])
        inp.update(InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        if key == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
        if 'InpRefSymbol' in inp: inp['InpRefSymbol'] = 'US500.exm1'
        if mode == 'ON': inp.update(ON_INPUTS)
        yield key, LR.FEED[e['canonical']], LR.TF[int(e['period'])], ex5, inp


def run(modes):
    NI.H = H; b = NI.harness(); b.OUT = OUT; b.STATUS = OUT / 'status.json'; OUT.mkdir(exist_ok=True)
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxLive13Parity'; dest.mkdir(parents=True, exist_ok=True)
    for mode in modes:
        for key, sym, tf, ex5, inp in cases(mode):
            name = f'{mode}-{key}'; final = OUT / name
            if (final / 'trades.json.gz').exists(): continue
            fn = name + '.ex5'; shutil.copy2(ex5, dest / fn)
            b.CONFIG.update(model=1, end_date=END, periods={'p': START}, deposit=10000 if mode == 'ON' else 100000, currency='USD', execution_delay_ms=150,
                            profile='Calyx Research Empty', timeout_seconds=7200, period=tf, expert_dir='CalyxLive13Parity', expert_file=fn, controls={},
                            common_inputs={}, variants={name: {'label': name, 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(sym, name, 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            s = OUT / f'nw-{sym}-{name}-p'
            if s.exists():
                if final.exists(): shutil.rmtree(final)
                shutil.move(str(s), str(final))
            print('DONE', name, flush=True)
    print('RUN DONE', flush=True)


def trades(name):
    f = OUT / name / 'trades.json.gz'
    return json.load(gzip.open(f, 'rt', encoding='utf-8')) if f.exists() else None


def journal(name):
    f = OUT / name / 'journal.txt.gz'
    return gzip.open(f, 'rt', encoding='utf-8', errors='replace').read() if f.exists() else ''


def report():
    res = {}
    for e in LIVE['entries']:
        k = e['key']; o, n, on = trades(f'OLD-{k}'), trades(f'NEW-{k}'), trades(f'ON-{k}')
        row = {}
        if o is not None and n is not None:
            f = lambda t: [(x['open_time'], x['side'], x['volume'], x['open_price'], x['close_time'], x['close_price']) for x in t]
            row.update(old_trades=len(o), new_trades=len(n), identical=f(o) == f(n), old_net=round(sum(x['net_profit'] for x in o), 2), new_net=round(sum(x['net_profit'] for x in n), 2))
        if on is not None and o is not None:
            so = {(x['open_time'][:16], x['side']) for x in o}; sn = {(x['open_time'][:16], x['side']) for x in on}
            j = journal(f'ON-{k}'); pcts = [float(m) for m in re.findall(r'CALYX_LIVE_RISK pct=([\d.]+)', j)]
            row.update(on_trades=len(on), on_same_signal=len(so & sn), on_only=len(sn - so), old_only=len(so - sn), on_net=round(sum(x['net_profit'] for x in on), 2),
                       on_final=round(10000 + sum(x['net_profit'] for x in on), 2), risk_pct_min=min(pcts) if pcts else None, risk_pct_max=max(pcts) if pcts else None,
                       cut_lines=len(re.findall(r'Calyx Live: .* volume', j)), refused=len(re.findall(r'Calyx no-opposite: Calyx Live', j)))
        res[k] = row; print(k, row)
    (H / 'PARITY.json').write_text(json.dumps(res, indent=1), encoding='utf-8')


def harness():
    NI.H = H; b = NI.harness(); b.OUT = H / 'harness'; b.STATUS = b.OUT / 'status.json'
    assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxLive13Parity'; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(H / 'harness/LiveRiskHarness.ex5', dest / 'LiveRiskHarness.ex5')
    inp = dict(ON_INPUTS, InpLiveDailyStop='1.0', InpLiveMaxRiskMoney='200.0')
    b.CONFIG.update(model=1, end_date='2026.11.06', periods={'p': '2026.11.02'}, deposit=10000, currency='USD', execution_delay_ms=0, profile='Calyx Research Empty',
                    timeout_seconds=1800, period='M1', expert_dir='CalyxLive13Parity', expert_file='LiveRiskHarness.ex5', controls={}, common_inputs={},
                    variants={'harness': {'label': 'harness', 'inputs': inp}})
    try: b.run_case('XAUUSD.exm1', 'harness', 'p')
    except SystemExit as x: print('run_case exit', x, flush=True)
    j = ''
    for f in (H / 'harness').rglob('journal.txt.gz'): j += gzip.open(f, 'rt', encoding='utf-8', errors='replace').read()
    lines = [m[1] for m in re.finditer(r'((?:CHECK \S+ (?:PASS|FAIL) \| |HARNESS DONE|Calyx Live:).*)$', j, re.M)]
    (H / 'HARNESS.json').write_text(json.dumps(lines, indent=1), encoding='utf-8'); print('\n'.join(lines))


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2:] or ['OLD', 'NEW', 'ON'])
    elif sys.argv[1] == 'harness': harness()
    else: report()
