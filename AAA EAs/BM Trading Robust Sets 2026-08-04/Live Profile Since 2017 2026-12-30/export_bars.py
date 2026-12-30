"""Read-only M1 export from the ISOLATED research tester (method of Best 1-Step Since 2019 export_bars.py): XAUUSD.ex17 / USDJPY.ex17 (Exness's own bars, 2016-12 -> 2020-01,
custom copies made by ImportBroker17_*.mq5) and US100.o17 (Dukascopy US100, FTMO Out Of Sample 2018-2019), for the 5-minute marks / weekend-flat prices of the 2017-2019 lanes."""
import subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; T = H.parent / '_Backtests/MT5-DMC-20260811/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=90000), mt5.last_error()
try:
    for s, n in (('XAUUSD.ex17', 'XAUUSD'), ('USDJPY.ex17', 'USDJPY'), ('US100.o17', 'USTEC'), ('USTEC.exm1', 'USTEC_exm1'), ('DE30.exm1', 'DE30_exm1'), ('US500.exm1', 'US500_exm1')):
        mt5.symbol_select(s, True); r = None
        for _ in range(30):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2016, 12, 1, tzinfo=timezone.utc), datetime(2020, 1, 10, tzinfo=timezone.utc))
            if r is not None and len(r) > 1000: break
            time.sleep(3)
        np.save(H / 'bars' / f'{n}_m1.npy', np.stack([r['time'].astype(float), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float)], 1))
        print(s, len(r), datetime.fromtimestamp(int(r['time'][0]), timezone.utc), datetime.fromtimestamp(int(r['time'][-1]), timezone.utc), flush=True)
finally:
    mt5.shutdown(); time.sleep(3)
    ps = f"Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -eq '{T}' }} | Stop-Process"
    subprocess.run(['powershell', '-NoProfile', '-Command', ps.replace('/', chr(92))])
