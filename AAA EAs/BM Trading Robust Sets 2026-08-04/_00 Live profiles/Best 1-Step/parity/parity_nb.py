"""2026-12-24: native parity of the Best 1-Step NO-GUARD Nasdaq Noise Band wrapper vs the tested research run NQ_MAIN (Noise Band QL2 Raw 2026-12-24).
Same symbol / dates / model (USTEC.exm1, Model 1, 2020-01-01 -> 2026-12-19, $10k); wrapper risk = RiskSupport 1% of the balance (research: 1% rounded UP, wrapper rounds DOWN),
so entry time / side / price must match and volume may differ by one lot step. Run from AAA EAs/EA store: uv run --with numpy python parity_nb.py"""
import gzip, importlib.util, json, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parents[2]; LIVE = H.parents[1]
s = importlib.util.spec_from_file_location('st', B / 'Noise Band QL2 Raw 2026-12-24/study.py'); ST = importlib.util.module_from_spec(s); s.loader.exec_module(ST)
pkg = json.loads((LIVE / 'Packages/Best1Step/Package.json').read_text(encoding='utf-8-sig')); e = next(x for x in pkg['entries'] if x['key'] == 'noise-band-nasdaq')
b = ST.N.harness(); b.ROOT = H; b.OUT = H / 'native-nb'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
dest = b.TESTER / 'MQL5/Experts/CalyxNB2'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(LIVE / 'Packages/Best1Step' / e['expert'], dest / 'nbng.ex5')
inp = dict(e['inputs'], InpPortfolioPercent='1.0')
if not (b.OUT / 'NG' / 'trades.json.gz').exists():
    b.CONFIG.update(model=1, end_date=ST.END.replace('-', '.'), periods={'p': ST.START.replace('-', '.')}, deposit=10000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=21600, period='H1', expert_dir='CalyxNB2', expert_file='nbng.ex5', controls={}, common_inputs={}, variants={'NG': {'label': 'NG', 'inputs': {k: str(v) for k, v in inp.items()}}})
    try: b.run_case('USTEC.exm1', 'NG', 'p')
    except SystemExit as x: print('run_case exit', x)
    src = b.OUT / 'nw-USTEC.exm1-NG-p'
    if src.exists(): shutil.move(str(src), str(b.OUT / 'NG'))
A = json.loads(gzip.open(B / 'Noise Band QL2 Raw 2026-12-24/native/NQ_MAIN/trades.json.gz').read()); Bt = json.loads(gzip.open(b.OUT / 'NG/trades.json.gz').read())
ka = [(x['open_time'], x['side'], round(x['open_price'], 2)) for x in A]; kb = [(x['open_time'], x['side'], round(x['open_price'], 2)) for x in Bt]
same = len(set(ka) & set(kb)); dv = max((abs(x['volume'] - y['volume']) for x, y in zip(A, Bt)), default=0)
out = dict(research=len(ka), wrapper=len(kb), same_entry=same, identical_entries=ka == kb, max_volume_diff=dv,
           exits_same=[(x['close_time'], x['close_price']) for x in A] == [(y['close_time'], y['close_price']) for y in Bt],
           research_net=round(sum(x['net_profit'] for x in A), 2), wrapper_net=round(sum(x['net_profit'] for x in Bt), 2), verdict='PASS' if ka == kb else 'CHECK')
(H / 'PARITY_NOISEBAND.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(out)
