"""READ-ONLY export from the ISOLATED Ava tester copy (never the live Ava terminal PID 20816): ENQc1 spec + M1 bars. No orders. Run: uv run --with MetaTrader5 --with numpy python export.py"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
T = H.parent / '_Backtests/MT5-Ava-Futures-20260909/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=120000), mt5.last_error()
ti = mt5.terminal_info(); assert 'MT5-Ava-Futures-20260909' in ti.path, ti.path
out = {}
for s in ('ENQc1', 'MNQZ26', 'MNQH27', 'NQZ26'):
    i = mt5.symbol_info(s)
    if i is None: out[s] = None; continue
    out[s] = {k: getattr(i, k) for k in ('description', 'path', 'trade_contract_size', 'trade_tick_size', 'trade_tick_value', 'volume_min', 'volume_step', 'margin_initial', 'currency_profit', 'expiration_time', 'trade_mode', 'digits', 'spread')}
mt5.symbol_select('ENQc1', True)
parts = []
for y in range(2021, 2027):
    for m in range(1, 13):
        a0 = datetime(y, m, 1); a1 = datetime(y + (m == 12), m % 12 + 1, 1)
        x = mt5.copy_rates_range('ENQc1', mt5.TIMEFRAME_M1, a0, a1)
        print(y, m, None if x is None else len(x), mt5.last_error() if x is None else '', flush=True)
        if x is not None and len(x): parts.append(x)
r = np.concatenate(parts) if parts else None
if r is not None and len(r):
    a = np.stack([r['time'].astype(np.int64), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float), r['real_volume'].astype(float)], 1)
    np.save(H / 'bars/ENQc1_m1_server.npy', a)
    out['bars'] = dict(n=len(a), first=str(datetime.fromtimestamp(int(a[0, 0]), timezone.utc)), last=str(datetime.fromtimestamp(int(a[-1, 0]), timezone.utc)))
out['server_time_now'] = str(datetime.fromtimestamp(mt5.symbol_info_tick('ENQc1').time, timezone.utc)) if mt5.symbol_info_tick('ENQc1') else None
out['utc_now'] = str(datetime.now(timezone.utc)); out['terminal'] = ti.path; out['connected'] = ti.connected
(H / 'SPEC.json').write_text(json.dumps(out, indent=1, default=str)); print(json.dumps(out, indent=1, default=str))
mt5.shutdown()
