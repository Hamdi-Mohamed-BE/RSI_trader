"""Addendum 6: READ-ONLY export of FTMO BTCUSD M1 bars (copy_rates_range only), converted to UTC with the same FTMO clock rule as export_ftmo.py v2.
Output Common\Files\CalyxFTMO\BTCUSD_m1.bin. python export_btc.py 2021-06-01 2026-11-28"""
import importlib.util, sys
from datetime import datetime, timezone
from pathlib import Path
s = importlib.util.spec_from_file_location('ef', Path(__file__).resolve().parent.parent / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); ef = importlib.util.module_from_spec(s); s.loader.exec_module(ef)
ef.SYMS = {'BTCUSD': 'BTCUSD'}
a = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=timezone.utc); b = datetime.fromisoformat(sys.argv[2]).replace(tzinfo=timezone.utc)
ef.bars(a, b)
