# 2026-12-30 copy of FTMO Live Costs 2026-12-26/fetch.py (owner: why is the FTMO account down 240+). READ-ONLY.
"""READ-ONLY: deals / orders / positions of the FTMO account logged in to the normal MT5 (no login, no orders), plus the live tick spread at every entry (copy_ticks_from) and
symbol specs. -> LIVE-FTMO.json (local only, account data; do not commit)."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import MetaTrader5 as mt5
H = Path(__file__).resolve().parent; UTC = timezone.utc
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe'), mt5.last_error()
a = mt5.account_info(); assert 'FTMO' in a.server, a.server
d = mt5.history_deals_get(datetime(2020, 1, 1, tzinfo=UTC), datetime(2026, 12, 31, tzinfo=UTC)) or []
o = mt5.history_orders_get(datetime(2020, 1, 1, tzinfo=UTC), datetime(2026, 12, 31, tzinfo=UTC)) or []
syms = sorted({x.symbol for x in d if x.symbol}); spec = {}
for s in syms:
    i = mt5.symbol_info(s)
    if i: spec[s] = dict(point=i.point, digits=i.digits, tick_value=i.trade_tick_value, tick_size=i.trade_tick_size, contract=i.trade_contract_size, vmin=i.volume_min, spread_now=i.spread)
srv_off = None
ent = []
for x in d:
    if x.entry != 0 or not x.symbol: continue
    # server time of the deal: x.time is server time in seconds; ticks requested in the same clock
    t = datetime.fromtimestamp(x.time, UTC); tk = mt5.copy_ticks_from(x.symbol, t - timedelta(seconds=30), 400, mt5.COPY_TICKS_INFO)
    sp = None
    if tk is not None and len(tk):
        best = min(tk, key=lambda z: abs(int(z['time_msc']) - x.time_msc)); sp = float(best['ask'] - best['bid']); dt = int(best['time_msc']) - x.time_msc
    ent.append(dict(deal=x.ticket, spread=sp, tick_dt_ms=dt if sp is not None else None))
out = dict(server=a.server, balance=a.balance, equity=a.equity, currency=a.currency, deals=[x._asdict() for x in d], orders=[x._asdict() for x in o],
           positions=[x._asdict() for x in (mt5.positions_get() or [])], pending=[x._asdict() for x in (mt5.orders_get() or [])], spec=spec, entry_spreads=ent)
mt5.shutdown()
(H / 'LIVE-FTMO.json').write_text(json.dumps(out, default=str)); print(len(d), 'deals', len(o), 'orders', syms, 'entries with tick spread', sum(e['spread'] is not None for e in ent), '/', len(ent))
