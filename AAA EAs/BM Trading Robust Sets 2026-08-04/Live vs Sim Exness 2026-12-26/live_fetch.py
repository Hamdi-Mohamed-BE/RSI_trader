"""READ-ONLY (copy of Best 1-Step Last Week live_fetch.py, all history): deals / positions / orders of the RUNNING normal MT5 (no login, no orders). -> LIVE-<login>.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5
H = Path(__file__).resolve().parent
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe'), mt5.last_error()
a = mt5.account_info(); assert a.trade_mode == 0, 'not a demo account'
d = mt5.history_deals_get(datetime(2020, 1, 1, tzinfo=timezone.utc), datetime(2026, 12, 28, tzinfo=timezone.utc)) or []
ords = mt5.history_orders_get(datetime(2020, 1, 1, tzinfo=timezone.utc), datetime(2026, 12, 28, tzinfo=timezone.utc)) or []
out = dict(login=a.login, server=a.server, name=a.name, balance=a.balance, equity=a.equity,
           deals=[x._asdict() for x in d], orders=[x._asdict() for x in ords],
           positions=[x._asdict() for x in (mt5.positions_get() or [])], pending=[x._asdict() for x in (mt5.orders_get() or [])])
mt5.shutdown()
(H / f'LIVE-{a.login}.json').write_text(json.dumps(out, default=str)); print(a.login, len(d), 'deals', len(ords), 'orders', len(out['positions']), 'open', len(out['pending']), 'pending')
