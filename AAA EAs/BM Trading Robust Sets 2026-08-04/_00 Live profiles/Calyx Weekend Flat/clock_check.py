"""Read-only clock check printed by the Calyx installers after the risk table (owner 2026-12-31: "make the bats print the NY time so I can double check").
Same method as Calyx Weekend Flat v1.20: the broker's server-to-UTC offset is read from its own weekend closes in the H1 history (FX / metals close every
Friday 17:00 New York); New York time follows the US DST rules. The PC clock is only used to show how far it differs. Prints plain text; never trades."""
import argparse
import datetime as dt
import time

import MetaTrader5 as mt5

UTC = dt.timezone.utc


def nth_sunday(y, m, n):
    d = dt.datetime(y, m, 1, tzinfo=UTC)
    return d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))


def last_sunday(y, m):
    d = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() + 1) % 7)


def ny_dst(u):
    return nth_sunday(u.year, 3, 2) + dt.timedelta(hours=7) <= u < nth_sunday(u.year, 11, 1) + dt.timedelta(hours=6)


def eu_dst(u):
    return last_sunday(u.year, 3) + dt.timedelta(hours=1) <= u < last_sunday(u.year, 10) + dt.timedelta(hours=1)


def flag(mode, u):
    return (1 if ny_dst(u) else 0) if mode == 1 else ((1 if eu_dst(u) else 0) if mode == 2 else 0)


def detect(sym):
    r = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 12000)
    if r is None or len(r) < 500: return None
    rows = []
    for i in range(1, len(r)):
        if int(r['time'][i]) - int(r['time'][i - 1]) < 30 * 3600: continue
        close = int(r['time'][i - 1]) + 3600
        for o in range(-24, 29):
            w = dt.datetime.fromtimestamp(close - o * 1800, UTC)
            if w.weekday() == 4 and w.hour == 17 and w.minute == 0:
                u = w + dt.timedelta(hours=5); nyo = 4 if ny_dst(u) else 5
                rows.append((o * 1800 - nyo * 3600, 1 if ny_dst(u) else 0, 1 if eu_dst(u) else 0)); break
    if len(rows) < 8: return None
    best = None
    for mode in range(3):
        for sk, fu, fe in rows:
            base = sk - (fu if mode == 1 else fe if mode == 2 else 0) * 3600
            hits = sum(1 for s2, u2, e2 in rows if s2 - (u2 if mode == 1 else e2 if mode == 2 else 0) * 3600 == base)
            if best is None or hits > best[0]: best = (hits, base, mode)
    if best[0] < 0.7 * len(rows): return None
    return dict(symbol=sym, hits=best[0], weekends=len(rows), base=best[1], mode=best[2])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--terminal', required=True); a = ap.parse_args()
    if not mt5.initialize(path=a.terminal, timeout=15000): print('Clock check: cannot attach to the terminal'); return
    try:
        syms = [s.name for s in (mt5.symbols_get() or []) if s.visible]
        order = [s for s in syms if any(k in s.upper() for k in ('EURUSD', 'USDJPY', 'GBPUSD'))] + [s for s in syms if 'XAU' in s.upper()]   # FX / gold only (index closes differ)
        c = None
        for s in order[:12]:
            c = detect(s)
            if c: break
        srv = None
        for s in order[:12] + syms[:12]:
            t = mt5.symbol_info_tick(s)
            if t and t.time: srv = max(srv or 0, int(t.time))
        if srv is None: print('Clock check: no live quote'); return
        if c:
            off = c['base'] + flag(c['mode'], dt.datetime.fromtimestamp(srv - c['base'], UTC)) * 3600
            off = c['base'] + flag(c['mode'], dt.datetime.fromtimestamp(srv - off, UTC)) * 3600
            src = '{} weekend closes on {} ({}; {}/{} weekends agree)'.format('broker', c['symbol'], ['no DST', 'US DST', 'EU DST'][c['mode']], c['hits'], c['weekends'])
        else:
            off = round((srv - time.time()) / 1800) * 1800; src = 'PC clock fallback (weekend closes not readable)'
        u = dt.datetime.fromtimestamp(srv - off, UTC); nyo = 4 if ny_dst(u) else 5; ny = u - dt.timedelta(hours=nyo)
        s = dt.datetime.fromtimestamp(srv, UTC)
        print('CLOCK CHECK (read from the broker, not the PC): server {}  (UTC{:+.1f})  |  UTC {}  |  New York {} ({})'.format(
            s.strftime('%a %Y-%m-%d %H:%M'), off / 3600, u.strftime('%H:%M'), ny.strftime('%a %Y-%m-%d %H:%M'), 'EDT' if nyo == 4 else 'EST'))
        print('  source: {}. PC clock differs by {:+.0f} s. Weekend / holiday flat and the gap block use this New York time.'.format(src, time.time() - u.timestamp()))
        print('  Dec 24: flat 12:00 NY. Dec 31 / day before Good Friday: flat 30 min before the broker\'s own close that day (gap block 2 h before that close).')
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
