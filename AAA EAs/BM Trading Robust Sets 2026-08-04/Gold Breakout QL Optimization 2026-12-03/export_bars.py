"""Read-only M1 export of Exness XAUUSD from the ISOLATED research terminal (server clock = UTC) -> bars/XAUUSD_m1.npy (t, o, h, l, c, v, spread points).
The terminal is closed again by its verified path."""
import subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; T = H.parent / '_Backtests/MT5-DMC-20260811/terminal64.exe'; OUT = H / 'bars'; OUT.mkdir(exist_ok=True)
assert mt5.initialize(path=str(T), portable=True, timeout=90000), mt5.last_error()
try:
    s = 'XAUUSD'; mt5.symbol_select(s, True); info = mt5.symbol_info(s)
    print('spec', info.point, info.digits, info.trade_contract_size, info.volume_min, info.volume_step, info.trade_stops_level, flush=True)
    parts = []
    for y in range(2018, 2027):
        r = None
        for _ in range(20):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(y, 1, 1, tzinfo=timezone.utc), datetime(min(y + 1, 2026) if y < 2026 else 2026, 1 if y < 2026 else 11, 1 if y < 2026 else 28, tzinfo=timezone.utc))
            if r is not None and len(r) > 1000: break
            time.sleep(3)
        print(y, None if r is None else len(r), flush=True)
        if r is not None and len(r): parts.append(np.stack([r['time'].astype(float), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float)], 1))
    m = np.concatenate(parts); m = m[np.r_[True, np.diff(m[:, 0]) > 0]]
    np.save(OUT / f'{s}_m1.npy', m); print(s, len(m), datetime.fromtimestamp(int(m[0, 0]), timezone.utc), datetime.fromtimestamp(int(m[-1, 0]), timezone.utc), flush=True)
finally:
    mt5.shutdown(); time.sleep(3)
    ps = f"Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -eq '{T}' }} | Stop-Process"
    subprocess.run(['powershell', '-NoProfile', '-Command', ps.replace('/', chr(92))])
