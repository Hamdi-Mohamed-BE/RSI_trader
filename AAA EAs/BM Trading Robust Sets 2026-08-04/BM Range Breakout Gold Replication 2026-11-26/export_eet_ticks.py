"""READ-ONLY: FTMO XAUUSD real ticks 2026-09-21 -> 2026-11-27 on the SERVER clock -> Common\Files\CalyxFTMO\XAUEET_ticks.bin (int64 ms, bid, ask).
The tester only gives a custom symbol a tick value once it has real ticks (bars-only XAUEET had tick value 0)."""
import os, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO'
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=60000); assert mt5.account_info().server.startswith('FTMO')
total = 0; prev = None
try:
    with open(OUT / 'XAUEET_ticks.bin', 'wb') as f:
        d = datetime(2026, 9, 21, tzinfo=timezone.utc)
        while d < datetime(2026, 11, 27, tzinfo=timezone.utc):
            t = None
            for _ in range(10):
                t = mt5.copy_ticks_range('XAUUSD', d, d + timedelta(days=1), mt5.COPY_TICKS_ALL)
                if t is not None: break
                time.sleep(1)
            if t is not None and len(t):
                k = (t['bid'] > 0) & (t['ask'] > 0); ms, b, a = t['time_msc'][k].astype(np.int64), t['bid'][k], t['ask'][k]
                keep = np.ones(len(b), bool); keep[1:] = (b[1:] != b[:-1]) | (a[1:] != a[:-1])
                if prev is not None and len(keep): keep[0] = (b[0], a[0]) != prev
                rec = np.zeros(int(keep.sum()), dtype=[('t', '<i8'), ('b', '<f8'), ('a', '<f8')]); rec['t'], rec['b'], rec['a'] = ms[keep], b[keep], a[keep]
                f.write(rec.tobytes()); total += len(rec)
                if len(rec): prev = (rec['b'][-1], rec['a'][-1])
            d += timedelta(days=1)
    print('XAUEET ticks', total)
finally:
    mt5.shutdown()
