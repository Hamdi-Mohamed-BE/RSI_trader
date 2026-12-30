# READ-ONLY (owner 2026-12-30: "nasdaq 5m stopped out of nowhere then ONB was added, why?"): today's deals / orders / positions on the logged-in FTMO account + US100 M1 bars.
import json
from datetime import datetime, timezone, timedelta
import MetaTrader5 as mt5
UTC = timezone.utc
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe'), mt5.last_error()
a = mt5.account_info(); assert 'FTMO' in a.server
t0 = datetime(2026, 12, 29, 12, tzinfo=UTC); t1 = datetime(2027, 1, 2, tzinfo=UTC)
print('balance', a.balance, 'equity', a.equity)
for x in mt5.history_deals_get(t0, t1) or []:
    print('DEAL', datetime.fromtimestamp(x.time, UTC), x.symbol, ['buy', 'sell'][x.type] if x.type < 2 else x.type, ['in', 'out', 'inout', 'outby'][x.entry], x.volume, x.price, 'pnl', x.profit, 'magic', x.magic, 'pos', x.position_id, 'reason', x.reason, repr(x.comment))
for x in mt5.history_orders_get(t0, t1) or []:
    print('ORDER', datetime.fromtimestamp(x.time_setup, UTC), datetime.fromtimestamp(x.time_done, UTC) if x.time_done else '', x.symbol, x.type, x.state, x.volume_initial, x.price_open, 'sl', x.sl, 'tp', x.tp, 'magic', x.magic, 'pos', x.position_id, 'reason', x.reason, repr(x.comment))
for x in mt5.positions_get() or []:
    print('POS', datetime.fromtimestamp(x.time, UTC), x.symbol, x.type, x.volume, x.price_open, 'sl', x.sl, 'tp', x.tp, 'now', x.price_current, 'pnl', x.profit, 'magic', x.magic, repr(x.comment))
for x in mt5.orders_get() or []:
    print('PEND', datetime.fromtimestamp(x.time_setup, UTC), x.symbol, x.type, x.volume_initial, x.price_open, 'sl', x.sl, 'magic', x.magic, repr(x.comment))
mt5.shutdown()
