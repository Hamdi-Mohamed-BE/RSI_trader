"""Read-only M1 export (with spread) from the ISOLATED research tester, then closes that terminal (method of Best 1-Step Since 2019/export_bars.py)."""
import json, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; T = H.parent / '_Backtests/MT5-DMC-20260811/terminal64.exe'
assert mt5.initialize(path=str(T), portable=True, timeout=90000), mt5.last_error()
meta = {}
try:
    for s in ('GBPJPY', 'EURJPY', 'XAUUSD'):
        mt5.symbol_select(s, True); r = None
        for _ in range(30):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2019, 12, 1, tzinfo=timezone.utc), datetime(2026, 12, 20, tzinfo=timezone.utc))
            if r is not None and len(r) > 1000: break
            time.sleep(3)
        np.save(H / 'bars' / f'{s}_m1.npy', np.stack([r['time'].astype(float), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float)], 1))
        meta[s] = dict(point=mt5.symbol_info(s).point, bars=len(r), first=str(datetime.fromtimestamp(int(r['time'][0]), timezone.utc)), last=str(datetime.fromtimestamp(int(r['time'][-1]), timezone.utc)))
        print(s, meta[s], flush=True)
finally:
    mt5.shutdown(); time.sleep(3)
    ps = f"Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -eq '{T}' }} | Stop-Process"
    subprocess.run(['powershell', '-NoProfile', '-Command', ps.replace('/', chr(92))])
(H / 'bars/META.json').write_text(json.dumps(meta, indent=1))
