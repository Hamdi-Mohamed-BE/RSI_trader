# 2026-12-30: copy of Best 1-Step Last Week 2026-12-20/export_bars.py (+ BTCUSD, Dec 2026)
"""Read-only M1 export from the ISOLATED research tester (method of Best 1-Step Add NB TT 2026-12-01/export_bars.py); closes that terminal again.
Owner 2026-12-15: PDF data since the start of 2019. Bars give the 5-minute floating marks of the rebuilt Best 1-Step stream."""
import subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; T = H.parent / '_Backtests/MT5-DMC-20260811/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=90000), mt5.last_error()
try:
    for s in ('XAUUSD', 'USTEC', 'USDJPY', 'BTCUSD'):
        mt5.symbol_select(s, True); r = None
        for _ in range(30):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2026, 11, 25, tzinfo=timezone.utc), datetime(2026, 12, 31, tzinfo=timezone.utc))
            if r is not None and len(r) > 100: break
            time.sleep(3)
        np.save(H / 'bars' / f'{s}_m1.npy', np.stack([r['time'].astype(float), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float)], 1))
        print(s, len(r), datetime.fromtimestamp(int(r['time'][0]), timezone.utc), datetime.fromtimestamp(int(r['time'][-1]), timezone.utc), flush=True)
finally:
    mt5.shutdown(); time.sleep(3)
    ps = f"Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -eq '{T}' }} | Stop-Process"
    subprocess.run(['powershell', '-NoProfile', '-Command', ps.replace('/', chr(92))])
