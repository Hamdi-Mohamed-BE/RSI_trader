"""Read-only: Exness USTEC M1 bars 2026-09-01 -> now from the RUNNING normal MT5 (no orders, no settings) -> Common/Files/CalyxDuka/USTEC_M1_S7.bin, times shifted 7 days earlier."""
import struct, sys
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5
assert mt5.initialize(), mt5.last_error()
r = mt5.copy_rates_range('USTEC', mt5.TIMEFRAME_M1, datetime(2026, 9, 1, tzinfo=timezone.utc), datetime(2026, 12, 26, tzinfo=timezone.utc)); mt5.shutdown()
out = Path(r'C:\Users\hama101\AppData\Roaming\MetaQuotes\Terminal\Common\Files\CalyxDuka\USTEC_M1_S7.bin')
with out.open('wb') as f:
    for x in r: f.write(struct.pack('<qddddi', int(x['time']) - 7 * 86400, float(x['open']), float(x['high']), float(x['low']), float(x['close']), int(x['spread'])))
print(len(r), datetime.fromtimestamp(int(r[0]['time']), timezone.utc), '->', datetime.fromtimestamp(int(r[-1]['time']), timezone.utc))
