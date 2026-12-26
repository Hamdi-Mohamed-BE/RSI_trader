"""Steady 12 native parity (2026-12-25): the deployable no-guard EX5s of the two new charts vs their references.
std-nqb2   : Packages/Steady12 'Calyx Steady12 - nq-box-b2' on USTEC.dkm1 M1, Model 1, 2020-01-01 -> 2026-12-19 vs NQ Box Optimization 2026-12-23/native-dkm1/nw-USTEC.dkm1-B2-all
std-btc-all: 'Calyx Steady12 - btc-gold-breakout' with InpWeekdaysOnly=false on BTCUSD M30, Model 1, 2020-01-01 -> 2026-12-24 vs Aggressive EAs On BTC 2026-12-25/native/BTCUSD-gold-breakout-ql
std-btc-wd : the same EX5 with the installed InpWeekdaysOnly=true (expect: the reference minus Saturday / Sunday trades)
python parity_std.py run [names] | report"""
import gzip, importlib.util, json, os, sys
from datetime import datetime
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; LIVE = H.parents[1]; B = LIVE.parent; NG = LIVE / 'Packages/Steady12'
SC = importlib.util.spec_from_file_location('sc', LIVE / 'Best 1-Step/parity/step-checks/step_checks.py'); SCm = importlib.util.module_from_spec(SC); SC.loader.exec_module(SCm)
RUNS = {'std-nqb2': ('USTEC.dkm1', 'nq-box-b2', 'M1', '2020.01.01', '2026.12.19', {}),
        'std-btc-all': ('BTCUSD', 'btc-gold-breakout', 'M30', '2020.01.01', '2026.12.24', {'InpWeekdaysOnly': 'false'}),
        'std-btc-wd': ('BTCUSD', 'btc-gold-breakout', 'M30', '2020.01.01', '2026.12.24', {})}
REF = {'std-nqb2': B / 'NQ Box Optimization 2026-12-23/native-dkm1/nw-USTEC.dkm1-B2-all/trades.json.gz',
       'std-btc-all': B / 'Aggressive EAs On BTC 2026-12-25/native/BTCUSD-gold-breakout-ql/trades.json.gz'}
REF['std-btc-wd'] = REF['std-btc-all']


def run():
    b = SCm.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    SCm.H = H
    for name, (sym, slug, tf, a, e, over) in RUNS.items():
        if len(sys.argv) > 2 and name not in sys.argv[2].split(','): continue
        SCm.one(b, sym, name, NG / 'Experts' / f'Calyx Steady12 - {slug}.ex5', tf, a, e, 1, dict(SCm.sets(NG / 'Sets' / f'{slug}.set'), **over))


def trades(p): return sorted(json.loads(gzip.open(p, 'rt').read()), key=lambda t: t['open_time'])


def report():
    out = {}; key = lambda x: (x['open_time'][:16], x['side'], x['close_time'][:16])  # noqa: E731
    for name in RUNS:
        t = list((H / 'native').glob(f'nw-*-{name}-p/trades.json.gz'))
        if not t: continue
        T = trades(t[0]); R = trades(REF[name])
        if name == 'std-btc-wd': R = [x for x in R if datetime.fromisoformat(x['open_time'][:19]).weekday() < 5]
        kt = {key(x) for x in T}; kr = {key(x) for x in R}
        wk = sum(datetime.fromisoformat(x['open_time'][:19]).weekday() >= 5 for x in T)
        out[name] = dict(native=len(T), reference=len(R), same_open_side_close=len(kt & kr), weekend_trades_native=wk,
                         net_native=round(sum(x['net_profit'] for x in T), 2), net_reference=round(sum(x['net_profit'] for x in R), 2),
                         only_native=sorted(kt - kr)[:8], only_reference=sorted(kr - kt)[:8])
    print(json.dumps(out, indent=1)); (H / 'PARITY_STEADY.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
