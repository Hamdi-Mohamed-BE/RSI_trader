"""2026-12-09 owner: "why the account is risking only 111$ while the account has 100k" -> risk check of EVERY EA in the
current no-guard package (Packages/Best1Step, InpPortfolioPercent 0.5 = selected risk) on a $104k account.
Native Model 1, Exness tester, 2026-11-01 -> 2026-11-28. Expected loss at the initial stop ~= $520 per trade (0.5% of balance;
broker minimum lot / rounding can differ). python risk_all.py run | report"""
import gzip, importlib.util, json, os, re, shutil, sys, html
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; L = H.parents[1]; B = L.parent; PKG = L / 'Packages/Best1Step'
START, END = '2026-11-01', '2026-11-28'
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native-riskall'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entries(): return json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']


def run():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxRiskAll'; dest.mkdir(parents=True, exist_ok=True)
    for e in entries():
        ex5 = f"ra-{e['key']}.ex5"; shutil.copy2(PKG / e['expert'], dest / ex5)
        name = f"ra-{e['key']}"; final = H / 'native-riskall' / f'nw-{name}'
        if (final / 'trades.json.gz').exists(): continue
        inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpPortfolioRiskMode='0', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'p': START.replace('-', '.')}, deposit=104000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period=TF[int(e['period'])], expert_dir='CalyxRiskAll', expert_file=ex5, controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': inp}})
        try: b.run_case(e['canonical'], name, 'p')
        except SystemExit as x: print('run_case exit', x)
        src = H / 'native-riskall' / f"nw-{e['canonical']}-{name}-p"
        if src.exists(): shutil.move(str(src), str(final))
        print('DONE', name, flush=True)


def orders(htm):
    t = html.unescape(re.sub(r'<[^>]+>', '|', htm)); rows = []
    for m in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\|+(\d+)\|+([A-Z0-9.]+)\|+(buy|sell)(?: (stop|limit))?\|+([\d.]+) / ([\d.]+)\|+([\d.]*)\|+([\d.]*)\|+([\d.]*)\|+(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\|+(filled|canceled|cancelled|expired|rejected)', t):
        rows.append(dict(time=m[1], sym=m[3], side=m[4], kind=m[5] or 'market', vol=float(m[7] or m[6]), price=float(m[8] or 0), sl=float(m[9] or 0), state=m[12]))
    return rows


def report():
    import MetaTrader5 as mt5
    mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")   # read-only: order_calc_profit for USD value of the stop distance
    out = {}
    for e in entries():
        d = H / 'native-riskall' / f"nw-ra-{e['key']}"; hz = list(d.glob('*.htm.gz'))
        if not hz: out[e['key']] = 'no report'; continue
        tr = json.loads(gzip.open(d / 'trades.json.gz').read()); od = orders(gzip.open(hz[0]).read().decode('utf-16-le', errors='replace') if gzip.open(hz[0]).read()[:2] == b'\xff\xfe' else gzip.open(hz[0]).read().decode('utf-8', errors='replace'))
        risks = []
        for t in tr:
            o = next((o for o in od if o['state'] == 'filled' and o['sl'] > 0 and o['time'][:16] <= t['open_time'][:16].replace('-', '.') .replace('T', ' ') and abs(o['vol'] - t['volume']) < 1e-9 and o['time'][:10] == t['open_time'][:10].replace('-', '.')), None)
            if not o: risks.append(None); continue
            sym = 'USTEC' if 'USTEC' in o['sym'] else o['sym']; typ = mt5.ORDER_TYPE_BUY if t['side'].lower().startswith(('long', 'buy')) else mt5.ORDER_TYPE_SELL
            r = mt5.order_calc_profit(typ, sym, t['volume'], t['open_price'], o['sl']); risks.append(None if r is None else round(-r, 2))
        ok = [r for r in risks if r is not None]
        out[e['key']] = dict(trades=len(tr), with_sl=len(ok), risk_min=min(ok) if ok else None, risk_median=sorted(ok)[len(ok) // 2] if ok else None, risk_max=max(ok) if ok else None, lots=[t['volume'] for t in tr][:8])
        print(e['key'], out[e['key']])
    mt5.shutdown(); (H / 'RISK_ALL_104K.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    {'run': run, 'report': report}[sys.argv[1]]()
