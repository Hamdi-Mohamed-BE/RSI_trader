"""export2.py (2026-12-27, other profiles): UK100 / GER40 / US500 / ETHUSD, same method. Owner 2026-12-26: "re run all the EAs we have on ftmo account and show difference in graphs, one by one". READ-ONLY bar export from the normal MT5 logged in to FTMO (FTMO-Server2):
copy_rates_range only. Server clock -> UTC with the US-DST rule of FTMO vs Exness 2026-11-24/export_ftmo.py (checked again here by clock.py). Output in Common\\Files\\CalyxFTMO2\\<NAME>_m1.bin
(int64 t_utc, double o,h,l,c, int64 tick_volume, int32 spread; 60 bytes). Older CalyxFTMO bins (Server4, to 2026-11-20) are kept unchanged as evidence of earlier studies."""
import importlib.util, os, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ef', H.parent / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'; OUT.mkdir(parents=True, exist_ok=True)
SYMS = {'UK100.cash': 'UK100', 'GER40.cash': 'DE30', 'US500.cash': 'US500', 'ETHUSD': 'ETHUSD'}
assert mt5.initialize(path=E.TERM, timeout=60000), mt5.last_error(); a = mt5.account_info(); assert a.server.startswith('FTMO'), a.server
try:
    for s, n in SYMS.items():
        if (OUT / f'{n}_m1.bin').exists() and (OUT / f'{n}_m1.bin').stat().st_size > 0 and n != 'ETHUSD': continue   # rerun after the disk-full stop: only ETHUSD missing
        mt5.symbol_select(s, True); r = None
        for _ in range(15):
            r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2019, 1, 1, tzinfo=timezone.utc), datetime(2026, 12, 27, tzinfo=timezone.utc))
            if r is not None and len(r): break
            time.sleep(2)
        tu = E.to_utc(r['time'].astype(np.int64)); o = np.argsort(tu, kind='stable'); tu = tu[o]; r = r[o]; k = np.ones(len(tu), bool); k[1:] = tu[1:] != tu[:-1]
        rec = np.zeros(int(k.sum()), dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
        rec['t'] = tu[k]; rec['o'] = r['open'][k]; rec['h'] = r['high'][k]; rec['l'] = r['low'][k]; rec['c'] = r['close'][k]; rec['v'] = np.maximum(r['tick_volume'][k], 20); rec['s'] = r['spread'][k]
        (OUT / f'{n}_m1.bin').write_bytes(rec.tobytes())
        print(n, len(rec), datetime.fromtimestamp(int(rec['t'][0]), timezone.utc), '->', datetime.fromtimestamp(int(rec['t'][-1]), timezone.utc), 'dupes dropped', int((~k).sum()), flush=True)
finally: mt5.shutdown()
