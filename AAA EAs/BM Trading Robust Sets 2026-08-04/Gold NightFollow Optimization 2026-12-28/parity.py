import gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import engine as E
H = Path(__file__).parent; D = E.Data(); tr = E.run(D, E.RAW); N = H.parent / 'Gold NightFollow Raw 2026-12-28/native'
T = [t for t in json.loads(gzip.open(N / 'nw-XAUUSD.ftm2-MAIN-all/trades.json.gz').read()) if not t['open_time'].startswith('2021')] + json.loads(gzip.open(N / 'nw-XAUUSD.d21-MAIN-all/trades.json.gz').read())
nr = sum((t['net_profit'] - 6 * t['volume']) / (0.01 * t['open_price'] * 100 * t['volume']) for t in T); er = float(tr['r'].sum())
from datetime import datetime, timezone
nd = {(t['open_time'][:10], t['side'][0]) for t in T}; ed = {(datetime.fromtimestamp(int(o), timezone.utc).strftime('%Y-%m-%d'), 'L' if s > 0 else 'S') for o, s in zip(tr['op'], tr['side'])}
out = dict(native_trades=len(T), engine_trades=int(len(tr['r'])), native_R=round(nr, 2), engine_R=round(er, 2), same_day_side=len(nd & ed), only_native=sorted(nd - ed)[:12], only_engine=sorted(ed - nd)[:12],
           passes=bool(abs(len(tr['r']) - len(T)) <= 0.02 * len(T) and abs(er - nr) <= 0.05 * abs(nr)))
(H / 'PARITY.json').write_text(json.dumps(out, indent=1)); print(out)
