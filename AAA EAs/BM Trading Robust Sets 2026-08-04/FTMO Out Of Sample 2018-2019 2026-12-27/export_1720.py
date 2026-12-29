"""Owner 2026-12-27: "show me 2018-2019-2020 run for these profiles ... ultimate out of sample test" + "use the python runner and data for these years and use the ftmo costs and slippage".
READ-ONLY M1 bar export from the normal MT5 logged in to FTMO (copy_rates_range only; no orders, no settings): XAUUSD, USDJPY, BTCUSD 2016-11-01 -> 2021-01-10 (2026-12-27 extension "do 2017 start to 2020 end"; FTMO history begins 2017-01)
(FTMO has no US100 history before 2021-01 -> US100 comes from Dukascopy ticks, make_bars.py). Server clock -> UTC with the US-DST rule (FTMO vs Exness 2026-11-24/export_ftmo.py);
clock_oos.py then checks every week against Dukascopy and fixes 60-min weeks (the server followed EU DST dates before 2021). tick_volume floored at 20 (custom-symbol rule).
Output: Common\\Files\\CalyxOOS\\<NAME>_ftmo_m1.uscl.bin (60-byte records: int64 t_utc, double o,h,l,c, int64 tick_volume, int32 spread)."""
import importlib.util, os, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ef', H.parent / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxOOS'; OUT.mkdir(parents=True, exist_ok=True)
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
assert mt5.initialize(path=E.TERM, timeout=60000), mt5.last_error(); a = mt5.account_info(); assert a.server.startswith('FTMO'), 'not the FTMO terminal'
try:
    for s in ('XAUUSD', 'USDJPY', 'BTCUSD'):
        mt5.symbol_select(s, True); r = None; info = mt5.symbol_info(s)
        for _ in range(20):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2016, 11, 1, tzinfo=timezone.utc), datetime(2021, 1, 10, tzinfo=timezone.utc))
            if r is not None and len(r): break
            time.sleep(3)
        tu = E.to_utc(r['time'].astype(np.int64)); o = np.argsort(tu, kind='stable'); tu = tu[o]; r = r[o]; k = np.ones(len(tu), bool); k[1:] = tu[1:] != tu[:-1]
        rec = np.zeros(int(k.sum()), dtype=DT)
        rec['t'] = tu[k]; rec['o'] = r['open'][k]; rec['h'] = r['high'][k]; rec['l'] = r['low'][k]; rec['c'] = r['close'][k]; rec['v'] = np.maximum(r['tick_volume'][k], 20); rec['s'] = r['spread'][k]
        rec.tofile(OUT / f'{s}_ftmo1720_m1.uscl.bin')
        print(s, 'digits', info.digits, 'bars', len(rec), datetime.fromtimestamp(int(rec['t'][0]), timezone.utc), '->', datetime.fromtimestamp(int(rec['t'][-1]), timezone.utc),
              'median spread pts', int(np.median(rec['s'])), 'dupes', int((~k).sum()), flush=True)
finally: mt5.shutdown()
