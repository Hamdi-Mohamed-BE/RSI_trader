"""Trend Grid 3K raw (RULES.md frozen 2026-12-04). Run from AAA EAs/EA store: uv run python "<this>" ea | native [variants] [symbols] [model] | report | buyhold"""
import gzip, importlib.util, json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; PACKAGE = H.parent; sys.path.insert(0, str(PACKAGE.parent / 'Calyx Research Pipeline'))
import buy_hold  # noqa: E402
SRC = H / 'EA/Trend Grid Research EA.mq5'; EX5 = SRC.with_suffix('.ex5'); DEP = 3000; END = '2026-11-28'
SYMS = ['USTEC', 'BTCUSD', 'XAUUSD']
STD = {'6m': '2026-05-28', '1y': '2025-11-28', '3y': '2023-11-28', '5y': '2021-11-28', 'all': '2019-07-16'}
V = {'TREND': {}, 'LONG': dict(InpDirMode='1'), 'RANDDIR': dict(InpDirMode='2', InpSeed='1'), 'CAP5': dict(InpMaxLegs='5', InpBasketStopPct='20')}
dot = lambda s: s.replace('-', '.')  # noqa: E731


def harness():
    s = importlib.util.spec_from_file_location('nw', PACKAGE / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def ea():
    editor = harness().TESTER / 'MetaEditor64.exe'; log = SRC.with_suffix('.compile.log'); t = time.time()
    subprocess.run(f'"{editor}" /portable /compile:"{SRC}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    r = log.read_bytes(); txt = r.decode('utf-16' if r.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'); print(txt[-400:])
    assert '0 errors, 0 warnings' in txt and EX5.stat().st_mtime >= t - 2; print('COMPILED')


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxTrendGrid'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'trendgrid.ex5')
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else list(V); syms = sys.argv[3].split(',') if len(sys.argv) > 3 else SYMS
    model = int(sys.argv[4]) if len(sys.argv) > 4 else 1; wins = sys.argv[5].split(',') if len(sys.argv) > 5 else list(STD)
    for k in only:
        name = k if model == 1 else f'{k}_M{model}'
        b.CONFIG.update(model=model, end_date=dot(END), periods={w: dot(STD[w]) for w in wins}, deposit=DEP, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=14400, period='M15', expert_dir='CalyxTrendGrid', expert_file='trendgrid.ex5', controls={}, common_inputs={}, variants={name: {'label': name, 'inputs': V[k]}})
        for s in syms:
            for w in wins:
                for attempt in range(2):
                    try: b.run_case(s, name, w); break
                    except SystemExit: print('RETRY' if attempt < 1 else 'CASE FAILED', k, s, w, flush=True); time.sleep(30)
    print('NATIVE DONE', flush=True)


def gridsum(d):
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); m = re.findall(r'GRIDSUM (\S.*)', j)
    if not m: return None
    out = {}
    so = re.search(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+position stop out triggered', j)
    out['journal_stopout'] = so.group(1) if so else ''
    for kv in m[-1].strip().split('|'):
        k, _, v = kv.partition('='); v = v.strip()
        try: out[k] = float(v) if re.fullmatch(r'-?[\d.]+', v) else v
        except ValueError: out[k] = v
    return out


def case(s, k, w):
    d = H / 'native' / f'nw-{s}-{k}-{w}'
    if not (d / 'trades.json.gz').exists(): return None
    T = json.loads(gzip.open(d / 'trades.json.gz').read()); g = gridsum(d) or {}; a = STD[w]
    end = g.get('first_stopout') or g.get('journal_stopout') or END; t0 = datetime.fromisoformat(a); t1 = datetime.fromisoformat(str(end)[:10].replace('.', '-'))
    days = max(1, (t1 - t0).days); mo = days / 30.4375; n = len(T)
    net = sum(t['net_profit'] for t in T); W = [t for t in T if t['net_profit'] > 0]
    gw = sum(t['net_profit'] for t in W); gl = -sum(t['net_profit'] for t in T if t['net_profit'] <= 0)
    so = bool(g.get('first_stopout') or g.get('journal_stopout'))
    return dict(final_balance=round(g.get('final_balance', DEP + net), 2), account_left=round(max(0.0, g.get('final_balance', DEP + net)), 2), net=round(net, 2), return_pct=round(net / DEP * 100, 1), trades=n, per_month=round(n / mo, 1), per_day=round(n / days, 2),
                win=round(100 * len(W) / n, 1) if n else None, pf=round(gw / gl, 2) if gl else None, baskets=int(g.get('baskets', 0)), buy_baskets=int(g.get('buy_baskets', 0)), sell_baskets=int(g.get('sell_baskets', 0)),
                basket_stops=int(g.get('basket_stops', 0)), max_legs=int(g.get('max_legs', 0)), max_lots=g.get('max_lots'), start_lot=g.get('start_lot'), max_dd_pct=round(g.get('max_dd_pct', 0), 1),
                max_equity=g.get('max_equity'), stopped_out=so, stopout=g.get('first_stopout') or g.get('journal_stopout') or '', days_run=days, first_flat_6k=g.get('first_flat_6k') or '', blocked=int(g.get('blocked', 0)),
                open_legs_end=int(g.get('open_legs', 0)), costs=round(sum(t.get('total_costs', 0) for t in T), 2))


def report():
    out = dict(rules='RULES.md', end=END, deposit=DEP, cases={}, missing=[])
    for k in list(V) + [f'{k}_M4' for k in V]:
        for s in SYMS:
            for w in STD:
                r = case(s, k, w)
                if r: out['cases'][f'{s}|{k}|{w}'] = r
                elif not k.endswith('_M4'): out['missing'].append(f'{s}|{k}|{w}')
    try: out['buy_hold'] = {s: {w: {x: buy_hold.load(H, s, w)[x] for x in ('return_pct', 'max_dd_pct')} for w in STD} for s in SYMS}
    except Exception as e: out['buy_hold'] = f'not available: {e}'
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for key, r in out['cases'].items():
        print(f"{key:24s} bal {r['final_balance']:>10} ret {r['return_pct']:>7}% n {r['trades']:>5} {r['per_month']:>6}/mo win {r['win']} PF {r['pf']} bsk {r['baskets']} (B{r['buy_baskets']}/S{r['sell_baskets']}) legs {r['max_legs']} lots {r['max_lots']} DD {r['max_dd_pct']}% SO {r['stopout'] or '-'} 6k {r['first_flat_6k'] or '-'}")
    print('missing', out['missing'])


def buyhold():
    for s in SYMS: buy_hold.run(H, s, {w: (a, END) for w, a in STD.items()})
    print('BUYHOLD DONE')


if __name__ == '__main__':
    {'ea': ea, 'native': native, 'report': report, 'buyhold': buyhold}[sys.argv[1]]()
