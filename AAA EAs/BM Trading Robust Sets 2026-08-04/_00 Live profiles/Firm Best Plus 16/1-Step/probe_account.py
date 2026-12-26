"""Read-only snapshot for the already-running terminal chosen by the user."""
import argparse
import json
import time

import MetaTrader5 as mt5


def prague_offset(utc):   # CET / CEST (last Sunday of March / October, 01:00 UTC)
    import datetime as dt
    def last_sunday(y, m):
        d = dt.datetime(y, m, 31, 1, tzinfo=dt.timezone.utc)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    return 7200 if last_sunday(utc.year, 3) <= utc < last_sunday(utc.year, 10) else 3600


def history_summary():
    """H2 2026-12-11: read-only summary of the account's deal history: trade deals, first deposit, highest Prague end-of-day balance, best day.
    Deal times are server time; converted with today's server offset (rounded to 15 min), so a DST change can move a day boundary by one hour."""
    import datetime as dt
    deals = mt5.history_deals_get(dt.datetime(2000, 1, 1), dt.datetime.now() + dt.timedelta(days=2))
    if deals is None: return dict(ok=False)
    tick = None
    for s in (mt5.positions_get() or []): tick = mt5.symbol_info_tick(s.symbol); break
    if tick is None:
        for name in ('EURUSD', 'XAUUSD', 'USDJPY'):
            if mt5.symbol_select(name, True) and mt5.symbol_info_tick(name): tick = mt5.symbol_info_tick(name); break
    off = round((tick.time - time.time()) / 900) * 900 if tick and abs(tick.time - time.time()) < 14 * 3600 + 600 else 0
    bal = 0.0; first = 0.0; trades = 0; days = {}; order = []
    for d in sorted(deals, key=lambda x: (x.time_msc, x.ticket)):
        net = d.profit + d.commission + d.swap + d.fee
        if d.type in (0, 1): trades += 1
        elif first == 0.0 and net > 0: first = net
        u = dt.datetime.fromtimestamp(d.time - off, dt.timezone.utc); day = (u + dt.timedelta(seconds=prague_offset(u))).date()
        if day not in days: days[day] = [bal, 0.0]; order.append(day)
        bal += net
        if d.type in (0, 1): days[day][1] += net
    eod = []; b = 0.0
    for i, day in enumerate(order):
        b = days[order[i + 1]][0] if i + 1 < len(order) else bal
        if i + 1 < len(order) or day < (dt.datetime.utcnow() + dt.timedelta(seconds=3600)).date(): eod.append(b)
    return dict(ok=True, trade_deals=trades, first_deposit=round(first, 2), high_water_eod=round(max(eod) if eod else first, 2),
                best_day=round(max([v[1] for v in days.values()] + [0.0]), 2), server_offset_seconds=off)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--terminal', required=True)
    args = parser.parse_args()
    if not mt5.initialize(path=args.terminal, timeout=15000):
        raise RuntimeError('Cannot attach to selected terminal: '+str(mt5.last_error()))
    try:
        a, t = mt5.account_info(), mt5.terminal_info()
        positions, orders, symbols = mt5.positions_get(), mt5.orders_get(), mt5.symbols_get()
        if any(v is None for v in (a, t, positions, orders, symbols)):
            raise RuntimeError('Incomplete account/exposure/symbol snapshot')
        print(json.dumps(dict(
            ok=True, snapshot_utc=int(time.time()),
            account={k: getattr(a, k) for k in ('login', 'server', 'company', 'currency', 'balance', 'equity',
                       'leverage', 'margin_mode', 'trade_allowed', 'trade_expert')},
            terminal={k: getattr(t, k) for k in ('path', 'data_path', 'connected', 'trade_allowed')},
            positions=len(positions), orders=len(orders), history=history_summary(),   # H2 CoTrader audit 2026-12-11 (read-only)
            symbols=[{k: getattr(s, k) for k in ('name', 'path', 'visible', 'trade_mode', 'volume_min',
                      'volume_max', 'volume_step', 'trade_contract_size')} for s in symbols],
        )))
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
