"""Read-only M1 export + symbol specs from the ISOLATED research terminal (server = UTC). Writes bars/<SYM>_m1.npy and bars/specs.json. Closes the terminal by its verified path."""
import json, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; T = H.parent / '_Backtests/MT5-DMC-20260811/terminal64.exe'; OUT = H / 'bars'; OUT.mkdir(exist_ok=True)
assert mt5.initialize(path=str(T), portable=True, timeout=90000), mt5.last_error()
spec = {}
try:
    for s in ('USTEC', 'US500', 'US30'):
        mt5.symbol_select(s, True); r = None
        for _ in range(20):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2019, 1, 1, tzinfo=timezone.utc), datetime(2026, 11, 29, tzinfo=timezone.utc))
            if r is not None and len(r) > 1000: break
            time.sleep(3)
        np.save(OUT / f'{s}_m1.npy', np.stack([r['time'].astype(float), r['open'], r['high'], r['low'], r['close'], r['tick_volume'].astype(float), r['spread'].astype(float)], 1))
        i = mt5.symbol_info(s)
        spec[s] = dict(point=i.point, digits=i.digits, contract=i.trade_contract_size, tick_value=i.trade_tick_value, tick_size=i.trade_tick_size, swap_mode=i.swap_mode,
                       swap_long=i.swap_long, swap_short=i.swap_short, swap_rollover3days=i.swap_rollover3days, vol_min=i.volume_min, vol_step=i.volume_step, currency_profit=i.currency_profit)
        print(s, len(r), datetime.fromtimestamp(int(r['time'][0]), timezone.utc), datetime.fromtimestamp(int(r['time'][-1]), timezone.utc), spec[s], flush=True)
    (OUT / 'specs.json').write_text(json.dumps(spec, indent=1), encoding='utf-8')
finally:
    mt5.shutdown(); time.sleep(3)
    ps = f"Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -eq '{T}' }} | Stop-Process"
    subprocess.run(['powershell', '-NoProfile', '-Command', ps.replace('/', chr(92))])
