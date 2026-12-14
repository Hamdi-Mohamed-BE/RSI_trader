"""READ-ONLY: tick-history depth of Ava gold futures on the ISOLATED Ava copy, one 10-minute window per release (2024 ->). No orders."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import MetaTrader5 as mt5
H = Path(__file__).resolve().parent
T = H.parents[1] / '_Backtests/MT5-Ava-Futures-20260909/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=120000), mt5.last_error()
assert 'MT5-Ava-Futures-20260909' in mt5.terminal_info().path
ev = [e for e in json.loads((H.parent / 'calendar.json').read_text(encoding='utf-8'))['events'] if e['release_utc'] >= '2024-01']
res = {}
for s in ('GCEc1', 'GCEG27', 'MGCG27'):
    mt5.symbol_select(s, True); row = []
    for e in ev:
        r = datetime.fromisoformat(e['release_utc'])
        tk = mt5.copy_ticks_range(s, r - timedelta(minutes=5), r + timedelta(minutes=5), mt5.COPY_TICKS_ALL)
        row.append((e['kind'], e['release_utc'][:10], 0 if tk is None else len(tk)))
    res[s] = row; got = [x for x in row if x[2] > 0]
    print(s, 'releases with ticks', len(got), 'of', len(row), 'first', got[0][:2] if got else None, 'last', got[-1][:2] if got else None)
(H / 'DEPTH.json').write_text(json.dumps(res, indent=0)); mt5.shutdown()
