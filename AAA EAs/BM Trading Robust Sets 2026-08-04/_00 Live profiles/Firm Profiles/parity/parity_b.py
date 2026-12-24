"""Profile B native parity (2026-12-24): deployable no-guard EX5s vs the research runs the simulation lanes came from (same symbol, model, period; USDJPY / FOMC on a recent Model 4 window,
compared on the reference trades inside that window). Gold Breakout QL / Relative Strength = unchanged Best 1-Step code (parity there: Best 1-Step/parity). python parity_b.py run | report"""
import gzip, importlib.util, json, os, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; LIVE = H.parents[1]; B = LIVE.parent; NG = LIVE / 'Packages/ProfileB'
SC = importlib.util.spec_from_file_location('sc', LIVE / 'Best 1-Step/parity/step-checks/step_checks.py'); SCm = importlib.util.module_from_spec(SC); SC.loader.exec_module(SCm)
RUNS = {'pb-dax': ('DE30.exm1', 'dax-5am-box', 'M1', '2020.01.01', '2026.12.19', 1, B / 'DAX 5am Box Raw 2026-12-23/native/nw-DE30.exm1-MAIN-all'),
        'pb-nqa1': ('USTEC.dkm1', 'nq-box-a1', 'M1', '2020.01.01', '2026.12.19', 1, B / 'NQ Box Optimization 2026-12-23/native-dkm1/nw-USTEC.dkm1-A1-all'),
        'pb-ujd': ('USDJPY', 'usdjpy-breakout-daily', 'M1', '2026.06.01', '2026.12.19', 4, B / 'USDJPY Range Breakouts Raw 2026-12-20/native/nw-USDJPY-G8_MAIN-all'),
        'pb-fomc': ('XAUUSD', 'fomc-gold', 'M1', '2025.01.01', '2026.12.15', 4, B / 'Best 1-Step Since 2019 2026-12-15/native/fomc-gold')}


def run():
    b = SCm.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    for name, (sym, slug, tf, a, e, model, _) in RUNS.items():
        if len(sys.argv) > 2 and name not in sys.argv[2].split(','): continue
        SCm.one(b, sym, name, NG / 'Experts' / f'Calyx ProfileB - {slug}.ex5', tf, a, e, model, SCm.sets(NG / 'Sets' / f'{slug}.set'))


def trades(path): return sorted(json.loads(gzip.open(path, 'rt').read()), key=lambda t: t['open_time'])


def report():
    out = {}
    for name, (sym, slug, tf, a, e, model, ref) in RUNS.items():
        mine = list((H / 'native').glob(f'nw-{sym}-{name}-p/trades.json.gz'))
        if not mine: out[name] = 'not run'; continue
        T = trades(mine[0]); lo, hi = a.replace('.', '-'), e.replace('.', '-')
        R = [x for x in trades(ref / 'trades.json.gz') if lo <= x['open_time'][:10] < hi]
        key = lambda x: (x['open_time'][:16], x['side'], x['close_time'][:16])  # noqa: E731
        sgn = lambda x: 1 if str(x['side']).lower() in ('buy', 'long') else -1  # noqa: E731
        pts = lambda L: round(sum((x['close_price'] - x['open_price']) * sgn(x) for x in L), 2)  # noqa: E731
        kt, kr = {key(x) for x in T}, {key(x) for x in R}
        out[name] = dict(window=f'{a}..{e}', model=model, native=len(T), reference=len(R), same_open_side_close=len(kt & kr), same_open_side=len({k[:2] for k in kt} & {k[:2] for k in kr}),
                         points_native=pts(T), points_reference=pts(R), only_native=sorted(kt - kr)[:8], only_reference=sorted(kr - kt)[:8])
    print(json.dumps(out, indent=1)); (H / 'PARITY_B.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
