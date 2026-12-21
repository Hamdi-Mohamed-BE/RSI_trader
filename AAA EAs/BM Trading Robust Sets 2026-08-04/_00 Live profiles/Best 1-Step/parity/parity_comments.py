"""2026-12-20 clear order comments (clear_comments.py): the full rebuild recompiled every no-guard wrapper; only the order comment changes.
Also records each EA's entry comments (must be the new clear name). Copy of parity_nors.py.
Check: each recompiled EX5 (Packages/Best1Step) trades like the EX5 behind the since-2019 data (Best 1-Step 13 Since 2019 2026-12-15/native/<key>).
Native Model 4, same inputs as that study (0.5% of balance, Nasdaq DI ON), 2026-09-01 -> 2026-12-15; compared on trades opened from 2026-09-08
(skips positions the long run carried into September). Writes PARITY_COMMENTS.json. Run from AAA EAs/EA store: uv run python "<this>" """
import gzip, importlib.util, json, os, shutil, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parents[2]; PKG = B / '_00 Live profiles/Packages/Best1Step'; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'
TF = {1: 'M1', 5: 'M5', 10: 'M10', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4'}


def harness():
    spec = importlib.util.spec_from_file_location('baseline', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native-comments'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def key(t): return (t['open_time'], t['close_time'], t['side'], round(t['open_price'], 2), round(t['close_price'], 2))


def main():
    b = harness(); assert not b.isolated_running(), 'Tester is occupied'; dest = b.TESTER / 'MQL5/Experts/CalyxB1Comments'; dest.mkdir(parents=True, exist_ok=True)
    out = {}
    for e in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']:
        final = b.OUT / e['key']
        if not (final / 'trades.json.gz').exists():
            fn = e['key'] + '.ex5'; shutil.copy2(PKG / e['expert'], dest / fn)
            inp = dict(e['inputs'], InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
            if e['key'] == 'nasdaq-5m-candle-momentum': inp['InpRequireDIAgreement'] = 'true'
            b.CONFIG.update(model=4, end_date='2026.12.15', periods={'p': '2026.09.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                            timeout_seconds=7200, period=TF[int(e['period'])], expert_dir='CalyxB1Comments', expert_file=fn, controls={}, common_inputs={},
                            variants={e['key']: {'label': e['key'], 'inputs': {k: str(v) for k, v in inp.items()}}})
            try: b.run_case(e['canonical'], e['key'], 'p')
            except SystemExit as x: print('run_case exit', x, flush=True)
            src = b.OUT / f"nw-{e['canonical']}-{e['key']}-p"
            if src.exists(): shutil.move(str(src), str(final))
        new = [key(t) for t in json.load(gzip.open(final / 'trades.json.gz')) if t['open_time'] >= '2026-09-08']
        old = [key(t) for t in json.load(gzip.open(S13 / 'native' / e['key'] / 'trades.json.gz')) if '2026-09-08' <= t['open_time']]
        cm = sorted({t['entry_comment'] for t in json.load(gzip.open(final / 'trades.json.gz'))})
        out[e['key']] = dict(new=len(new), old=len(old), identical=sum(1 for x in new if x in set(old)), same=set(new) == set(old), entry_comments=cm)
        print(e['key'], out[e['key']], flush=True)
    (H / 'PARITY_COMMENTS.json').write_text(json.dumps(out, indent=1)); print('ALL', all(v['same'] for v in out.values()))


if __name__ == '__main__': main()
