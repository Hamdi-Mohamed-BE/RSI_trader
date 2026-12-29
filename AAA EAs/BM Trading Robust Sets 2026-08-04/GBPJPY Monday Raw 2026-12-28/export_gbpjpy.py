"""READ-ONLY FTMO GBPJPY M1 export (copy_rates_range + symbol_info only) from the normal MT5 logged in to FTMO, same method as FTMO vs Exness All EAs/export2.py
(server clock -> UTC with export_ftmo.to_utc). -> Common\\Files\\CalyxFTMO2\\GBPJPY_m1.uscl.bin (before the clock check), FTMO_SPEC.json (swaps, digits, contract)."""
import importlib.util, json, os, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('ef', B / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
assert mt5.initialize(path=E.TERM, timeout=60000), mt5.last_error(); a = mt5.account_info(); assert a.server.startswith('FTMO'), a.server
try:
    s = 'GBPJPY'; assert mt5.symbol_select(s, True); i = mt5.symbol_info(s)
    (H / 'FTMO_SPEC.json').write_text(json.dumps(dict(symbol=s, digits=i.digits, point=i.point, contract=i.trade_contract_size, swap_mode=i.swap_mode, swap_long=i.swap_long,
                                                      swap_short=i.swap_short, swap_3days=i.swap_rollover3days, spread_now=i.spread), indent=1))
    r = None
    for _ in range(15):
        r = mt5.copy_rates_range(s, mt5.TIMEFRAME_M1, datetime(2019, 11, 1, tzinfo=timezone.utc), datetime(2026, 12, 29, tzinfo=timezone.utc))
        if r is not None and len(r): break
        time.sleep(2)
    tu = E.to_utc(r['time'].astype(np.int64)); o = np.argsort(tu, kind='stable'); tu = tu[o]; r = r[o]; k = np.ones(len(tu), bool); k[1:] = tu[1:] != tu[:-1]
    rec = np.zeros(int(k.sum()), dtype=[('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
    rec['t'] = tu[k]; rec['o'] = r['open'][k]; rec['h'] = r['high'][k]; rec['l'] = r['low'][k]; rec['c'] = r['close'][k]; rec['v'] = np.maximum(r['tick_volume'][k], 20); rec['s'] = r['spread'][k]
    (OUT / 'GBPJPY_m1.uscl.bin').write_bytes(rec.tobytes())
    print('GBPJPY', len(rec), datetime.fromtimestamp(int(rec['t'][0]), timezone.utc), '->', datetime.fromtimestamp(int(rec['t'][-1]), timezone.utc), json.loads((H / 'FTMO_SPEC.json').read_text()))
finally: mt5.shutdown()
