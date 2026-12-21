"""Parity (PLAN.md): research EA case -1 (production SET, weekend flat OFF), native Model 4, 2026-06-01 -> 2026-12-15, vs the production package run behind the
profile data (Best 1-Step 13 Since 2019 2026-12-15/native/nasdaq-5m-candle-momentum, Model 4, DI ON). Compared on entries from 2026-06-08 by open minute, side,
open and close price. Writes PARITY.json."""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import runner, make_ea
H = Path(__file__).resolve().parent
r = runner.batch('parity-m4', [make_ea.B0], model=4, start='2026-06-01', end='2026-12-15', optimize=False, case_value=-1)[0]
cut = datetime(2026, 6, 8, tzinfo=timezone.utc).timestamp()
new = sorted((t['op'] // 60, t['side'], round(t['open_price'], 2), round(t['close_price'], 2)) for t in r['trades'] if t['op'] >= cut)
old = []
for t in json.load(gzip.open(H.parent / 'Best 1-Step 13 Since 2019 2026-12-15/native/nasdaq-5m-candle-momentum/trades.json.gz')):
    op = datetime.fromisoformat(t['open_time']).replace(tzinfo=timezone.utc).timestamp()
    if cut <= op < datetime(2026, 12, 15, tzinfo=timezone.utc).timestamp():
        old.append((int(op) // 60, 1 if t['side'].lower() in ('buy', 'long') else -1, round(t['open_price'], 2), round(t['close_price'], 2)))
old.sort(); same = sum(1 for x in new if x in set(old))
res = dict(new=len(new), old=len(old), identical=same, equal=new == old, first_diffs=[x for x in new if x not in set(old)][:5] + [x for x in old if x not in set(new)][:5])
(H / 'PARITY.json').write_text(json.dumps(res, indent=1)); print(res)
