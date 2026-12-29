"""Check A (owner 2026-12-27): READ-ONLY real-tick export from the normal MT5 logged in to FTMO (copy_ticks_range only), 2026-09-21 -> 2026-12-24, server clock -> UTC
(same US-DST rule as export.py). Output Common\\Files\\CalyxFTMO2\\<NAME>_ticks.bin = int64 time_msc (UTC), double bid, double ask (24 bytes); zero / crossed quotes dropped."""
import importlib.util, os, time
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ef', H.parent / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
OUT = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
SYMS = {'US100.cash': 'US100', 'XAUUSD': 'XAUUSD', 'USDJPY': 'USDJPY', 'BTCUSD': 'BTCUSD'}
assert mt5.initialize(path=E.TERM, timeout=60000), mt5.last_error(); assert mt5.account_info().server.startswith('FTMO')
try:
    for s, n in SYMS.items():
        mt5.symbol_select(s, True); parts = []
        for m in ((9, 21, 10, 21), (10, 21, 11, 21), (11, 21, 12, 25)):
            d0 = datetime(2026, m[0], m[1], tzinfo=timezone.utc); d1 = datetime(2026, m[2], m[3], tzinfo=timezone.utc); r = None
            for _ in range(10):
                r = mt5.copy_ticks_range(s, d0, d1, mt5.COPY_TICKS_INFO)
                if r is not None and len(r): break
                time.sleep(3)
            parts.append(r)
        r = np.concatenate([p for p in parts if p is not None and len(p)])
        ms = r['time_msc'].astype(np.int64); sec = ms // 1000; off = E.to_utc(sec) - sec; ms = ms + off * 1000
        k = (r['bid'] > 0) & (r['ask'] >= r['bid']); o = np.argsort(ms[k], kind='stable')
        rec = np.zeros(int(k.sum()), dtype=[('ms', '<i8'), ('b', '<f8'), ('a', '<f8')]); rec['ms'] = ms[k][o]; rec['b'] = r['bid'][k][o]; rec['a'] = r['ask'][k][o]
        (OUT / f'{n}_ticks.bin').write_bytes(rec.tobytes())
        print(n, len(rec), datetime.fromtimestamp(rec['ms'][0] / 1000, timezone.utc), '->', datetime.fromtimestamp(rec['ms'][-1] / 1000, timezone.utc), 'dropped', int((~k).sum()), flush=True)
finally: mt5.shutdown()
