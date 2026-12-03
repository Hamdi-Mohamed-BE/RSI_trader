"""READ-ONLY export of FTMO XAUUSD M1 bars on the FTMO SERVER clock (EET, no UTC conversion) -> Common\Files\CalyxFTMO\XAUEET_m1.bin (same layout as
export_ftmo.py bars). Used for the BM Range Breakout replication, whose times are broker-server times."""
import os, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO'
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=60000); assert mt5.account_info().server.startswith('FTMO')
try:
    r = None
    for _ in range(10):
        r = mt5.copy_rates_range('XAUUSD', mt5.TIMEFRAME_M1, datetime(2021, 6, 1, tzinfo=timezone.utc), datetime(2026, 11, 28, tzinfo=timezone.utc))
        if r is not None and len(r): break
        time.sleep(2)
    rec = np.zeros(len(r), dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
    for k, src in (('t', 'time'), ('o', 'open'), ('h', 'high'), ('l', 'low'), ('c', 'close'), ('v', 'tick_volume'), ('s', 'spread')): rec[k] = r[src]
    (OUT / 'XAUEET_m1.bin').write_bytes(rec.tobytes())
    print('XAUEET bars', len(rec), datetime.fromtimestamp(int(rec['t'][0]), timezone.utc), '->', datetime.fromtimestamp(int(rec['t'][-1]), timezone.utc), '(server clock)')
finally:
    mt5.shutdown()
