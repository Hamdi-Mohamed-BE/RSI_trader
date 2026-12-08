r"""READ-ONLY: measure FTMO commission per lot per side from the owner's FTMO deals (history_deals_get only; no orders, no settings, no account data saved).
Refuses unless the normal MT5 (C:\Program Files\MetaTrader 5) is already running and logged in to an FTMO server."""
import json, statistics, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5
TERM = r'C:\Program Files\MetaTrader 5\terminal64.exe'
running = subprocess.run(['powershell', '-NoProfile', '-Command', "(Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq '" + TERM + "' }).Count"], capture_output=True, text=True).stdout.strip()
if running in ('', '0'): sys.exit('normal MT5 is not running: refusing (would launch it)')
assert mt5.initialize(path=TERM, timeout=60000), mt5.last_error()
try:
    a = mt5.account_info(); assert a and a.server.startswith('FTMO'), 'not an FTMO account: refusing'
    deals = mt5.history_deals_get(datetime(2025, 1, 1, tzinfo=timezone.utc), datetime.now(timezone.utc)) or ()
    out = {}
    for d in deals:
        if d.type not in (0, 1) or d.volume <= 0: continue
        sym = d.symbol.upper(); key = 'USDJPY' if sym.startswith('USDJPY') else 'XAUUSD' if sym.startswith('XAUUSD') else 'US100' if sym.startswith('US100') else 'other'
        o = out.setdefault(key, dict(deals=0, per_lot_side=[]))
        o['deals'] += 1; o['per_lot_side'].append(round(-d.commission / d.volume, 4))
    res = {k: dict(deals=v['deals'], median_per_lot_per_side=statistics.median(v['per_lot_side']), min=min(v['per_lot_side']), max=max(v['per_lot_side']),
                   share_zero=round(sum(x == 0 for x in v['per_lot_side']) / len(v['per_lot_side']), 3)) for k, v in out.items() if v['per_lot_side']}
    res['_note'] = 'FTMO account deals 2025-01-01 -> now, entry and exit deals; commission / volume (account currency). No login / balance stored.'
    res['_account_currency'] = a.currency
    (Path(__file__).parent / 'COMMISSION.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1))
finally:
    mt5.shutdown()
