"""CoTrader audit 2026-12-11: no-guard EAs whose sources changed (EMA3 H12 offset rounding, XAU RSI VWAP H10 UTC reset + spread cap,
3 Way Gold H9 restart state). OLD = before-audit package EX5, NEW = current package EX5, same inputs, native Model 1, $10k, Exness tester,
2021-10-07 -> 2026-10-06 (the profile's 5-year window). python audit_parity.py run | report"""
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'; OLD = L / 'Best 1-Step/before-audit-Packages-Best1Step'
START, END = '2021-10-07', '2026-10-06'; KEYS = ['ema3', 'xau-rsi-vwap', '3-way-gold']
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native-audit'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entries(p): return {e['key']: e for e in json.loads((p / 'Package.json').read_text(encoding='utf-8-sig'))['entries']}


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxAudit'; dest.mkdir(parents=True, exist_ok=True)
    new, old = entries(PKG), entries(OLD)
    for k in KEYS:
        for tag, pk, ents in (('NEW', PKG, new), ('OLD', OLD, old)):
            e = ents[k]; name = f'au-{tag}-{k}'; ex5 = name + '.ex5'; shutil.copy2(pk / e['expert'], dest / ex5)
            if (H / 'native-audit' / f'nw-{name}' / 'trades.json.gz').exists(): continue
            inp = dict(new[k]['inputs'], InpPortfolioPercent='0.5', InpPortfolioRiskMode='0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                            timeout_seconds=7200, period=TF[int(e['period'])], expert_dir='CalyxAudit', expert_file=ex5, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
            try: b.run_case(e['canonical'], name, 'p')
            except Exception as x: print('FAIL', name, x, flush=True)
            print('DONE', name, flush=True)


def report():
    out = {}
    for k in KEYS:
        r = {}
        for tag in ('OLD', 'NEW'):
            d = H / 'native-audit' / f'nw-XAUUSD-au-{tag}-{k}-p'
            t = json.loads(gzip.open(d / 'trades.json.gz').read()); res = json.loads((d / 'results.json').read_text()) if (d / 'results.json').exists() else {}
            r[tag] = dict(trades=len(t), net=round(sum(x['net_profit'] for x in t), 2), opens=[(x['open_time'], x['close_time'], x['side'], x['volume'], x['open_price'], x['close_price'], round(x['net_profit'], 2)) for x in t])
        out[k] = dict(old_trades=r['OLD']['trades'], new_trades=r['NEW']['trades'], identical=r['OLD']['opens'] == r['NEW']['opens'], old_net=r['OLD']['net'], new_net=r['NEW']['net'])
        print(k, out[k], flush=True)
    (H / 'AUDIT_PARITY.json').write_text(json.dumps(dict(window=[START, END], model=1, deposit=10000, risk='0.5% of balance', results=out), indent=1), encoding='utf-8')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
