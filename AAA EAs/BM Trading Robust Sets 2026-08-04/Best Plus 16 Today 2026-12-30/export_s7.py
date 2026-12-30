r"""READ-ONLY (owner 2026-12-30: "re run today sim based on the data and show what should have happened"): FTMO M1 bars 2026-11-15 -> now from the RUNNING FTMO terminal
(refuses to start one; no orders, no settings) for US100.cash / XAUUSD / USDJPY / BTCUSD / US500.cash, every time SHIFTED 7 DAYS EARLIER (the MT5 tester cannot test the
current day; weekdays stay the same) -> Common\Files\CalyxFTMO2\<NAME>_S7.bin (ImportFTMO2 format) + S7_points.csv (FTMO point per symbol, for the spread rescale) + bars/<NAME>_m1.npy."""
import struct, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import MetaTrader5 as mt5
if 'terminal64.exe' not in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq terminal64.exe'], capture_output=True, text=True).stdout: sys.exit('MT5 not running - not starting it')
H = Path(__file__).resolve().parent; OUT = Path(r'C:\Users\hama101\AppData\Roaming\MetaQuotes\Terminal\Common\Files\CalyxFTMO2'); SH = 7 * 86400 + 2 * 3600   # 7-day shift + FTMO server clock UTC+2 (no US DST in December; checked 2026-12-30: server 20:34 = 18:34 UTC)
SYMS = {'US100': 'US100.cash', 'XAUUSD': 'XAUUSD', 'USDJPY': 'USDJPY', 'BTCUSD': 'BTCUSD', 'US500': 'US500.cash'}
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe'), mt5.last_error(); assert 'FTMO' in mt5.account_info().server
pts = []
for name, s in SYMS.items():
    mt5.symbol_select(s, True); r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2026, 11, 15, tzinfo=timezone.utc), datetime(2027, 1, 2, tzinfo=timezone.utc))
    assert r is not None and len(r) > 1000, (s, mt5.last_error()); pts.append(f'{name},{mt5.symbol_info(s).point}')
    with (OUT / f'{name}_S7.bin').open('wb') as f:
        for x in r: f.write(struct.pack('<qddddqi', int(x['time']) - SH, float(x['open']), float(x['high']), float(x['low']), float(x['close']), max(20, int(x['tick_volume'])), int(x['spread'])))
    np.save(H / 'bars' / f'{name}_m1.npy', np.c_[r['time'].astype(np.float64) - SH, r['open'], r['high'], r['low'], r['close']])
    print(name, len(r), datetime.fromtimestamp(int(r[0]['time']), timezone.utc), '->', datetime.fromtimestamp(int(r[-1]['time']), timezone.utc), 'point', mt5.symbol_info(s).point)
(OUT / 'S7_points.csv').write_text('\n'.join(pts) + '\n'); mt5.shutdown()
