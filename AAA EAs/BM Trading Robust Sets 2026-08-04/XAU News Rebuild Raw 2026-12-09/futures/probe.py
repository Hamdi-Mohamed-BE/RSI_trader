"""READ-ONLY probe of the ISOLATED Ava tester copy (_Backtests/MT5-Ava-Futures-20260909): gold futures specs + real ticks around a few releases. No orders."""
import json, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
T = H.parents[1] / '_Backtests/MT5-Ava-Futures-20260909/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=120000), mt5.last_error()
ti = mt5.terminal_info(); assert 'MT5-Ava-Futures-20260909' in ti.path, ti.path
ai = mt5.account_info(); print('terminal', ti.path, 'connected', ti.connected, 'server', ai.server if ai else None)
syms = [s.name for s in (mt5.symbols_get() or []) if any(k in s.name.upper() for k in ('GC', 'MGC', 'GOLD', 'XAU'))]
print('gold symbols', syms[:40])
out = {}
for s in [x for x in syms if x.startswith(('GCE', 'MGC', 'GC'))][:12]:
    i = mt5.symbol_info(s)
    out[s] = {k: getattr(i, k) for k in ('description', 'path', 'trade_contract_size', 'trade_tick_size', 'trade_tick_value', 'volume_min', 'expiration_time', 'trade_mode', 'digits')}
print(json.dumps(out, indent=0, default=str)[:3000])
for s in ('GCEc1',):
    mt5.symbol_select(s, True)
    for rel in ('2026-12-04T13:30:00', '2026-10-28T18:00:00', '2025-12-05T13:30:00', '2024-12-06T13:30:00', '2024-06-12T12:30:00'):
        r = datetime.fromisoformat(rel).replace(tzinfo=timezone.utc)
        tk = mt5.copy_ticks_range(s, r - timedelta(minutes=2), r + timedelta(minutes=2), mt5.COPY_TICKS_ALL)
        if tk is None or not len(tk): print(s, rel, 'NO TICKS', mt5.last_error()); continue
        t = tk['time_msc']; b = tk['bid']; a = tk['ask']; l = tk['last']; f = tk['flags']
        print(s, rel, 'ticks', len(tk), 'first', datetime.fromtimestamp(t[0] / 1000, timezone.utc), 'bid>0', int((b > 0).sum()), 'last>0', int((l > 0).sum()),
              'median spread', float(np.median((a - b)[(a > 0) & (b > 0)])) if ((a > 0) & (b > 0)).any() else None)
        rm = int(r.timestamp() * 1000); k = np.searchsorted(t, rm)
        for j in range(max(k - 3, 0), min(k + 12, len(t))): print('   ', round((t[j] - rm) / 1000, 3), 'bid', b[j], 'ask', a[j], 'last', l[j], 'vol', tk['volume'][j], 'flags', f[j])
mt5.shutdown()
