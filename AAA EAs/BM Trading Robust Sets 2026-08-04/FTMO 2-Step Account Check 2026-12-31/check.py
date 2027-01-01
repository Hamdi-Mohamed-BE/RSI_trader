"""Owner 2026-12-31: "connected the new 2-Step account to MT5, double check prices, spreads etc; do our 1-Step numbers make sense with it".
READ-ONLY (account_info, symbol_info, copy_ticks_range, history_deals; no orders). Terminal = the running normal MT5 (2-Step $25k, FTMO-Server4).
1) specs + swaps vs FTMO_SWAPS.json (1-Step export); 2) commission per lot from this account's deals; 3) ticks 2026-12-15 -> now from this server vs the 1-Step tick
export (CalyxFTMO2/*_ticks.bin, to 2026-12-24): same-second bid difference + spread by UTC hour. -> CHECK.json"""
import importlib.util, json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import MetaTrader5 as mt5, numpy as np
H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('ef', B / 'FTMO vs Exness 2026-11-24/export_ftmo.py'); E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
T1 = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
SYMS = {'US100.cash': 'US100', 'XAUUSD': 'XAUUSD', 'USDJPY': 'USDJPY', 'BTCUSD': 'BTCUSD'}
OLD = json.loads((B / 'FTMO vs Exness All EAs 2026-12-26/FTMO_SWAPS.json').read_text())
assert mt5.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=60000), mt5.last_error()
ai = mt5.account_info(); assert ai.server.startswith('FTMO'), ai.server
out = dict(account=dict(name=ai.name, server=ai.server, leverage=ai.leverage, currency=ai.currency, hedging=ai.margin_mode == 2), symbols={})
try:
    for s, n in SYMS.items():
        si = mt5.symbol_info(s); o = OLD.get(s, {}); r = {}
        for k in ('digits', 'trade_contract_size', 'trade_tick_size', 'volume_min', 'volume_step', 'swap_mode', 'swap_long', 'swap_short', 'swap_rollover3days', 'currency_profit'):
            r[k] = [getattr(si, k), o.get(k)]
        d0 = datetime(2026, 12, 15, tzinfo=timezone.utc); d1 = datetime(2027, 1, 1, tzinfo=timezone.utc); t = mt5.copy_ticks_range(s, d0, d1, mt5.COPY_TICKS_INFO)
        if t is None or not len(t): r['ticks'] = 'none'; out['symbols'][n] = r; continue
        ms = t['time_msc'].astype(np.int64); sec = ms // 1000; ms = ms + (E.to_utc(sec) - sec) * 1000
        k = (t['bid'] > 0) & (t['ask'] >= t['bid']); ms, b, a = ms[k], t['bid'][k], t['ask'][k]; sp = a - b
        hrs = (ms // 3600000) % 24; wd = ((ms // 86400000) + 3) % 7  # 0 = Monday
        byh = {int(h): round(float(np.median(sp[(hrs == h) & (wd < 5)])), 3) for h in range(24) if ((hrs == h) & (wd < 5)).any()}
        r['ticks_2step'] = dict(n=int(len(ms)), first=datetime.fromtimestamp(ms[0] / 1000, timezone.utc).isoformat(), last=datetime.fromtimestamp(ms[-1] / 1000, timezone.utc).isoformat(),
                                spread_median=round(float(np.median(sp)), 3), spread_p90=round(float(np.quantile(sp, .9)), 3), spread_by_utc_hour_weekdays=byh)
        f = T1 / f'{n}_ticks.bin'
        if f.exists():
            old = np.frombuffer(f.read_bytes(), dtype=[('ms', '<i8'), ('b', '<f8'), ('a', '<f8')]); old = old[old['ms'] >= ms[0]]
            if len(old):
                # last quote of each UTC second on both servers, overlapping seconds only
                def last_per_sec(m, x): s_ = m // 1000; i = np.r_[np.nonzero(np.diff(s_))[0], len(s_) - 1]; return s_[i], x[i]
                s2, b2 = last_per_sec(ms, b); s1, b1 = last_per_sec(old['ms'], old['b']); _, a1 = last_per_sec(old['ms'], old['a'])
                c, i2, i1 = np.intersect1d(s2, s1, return_indices=True); d = b2[i2] - b1[i1]
                sp1 = old['a'] - old['b']; h1 = (old['ms'] // 3600000) % 24; w1 = ((old['ms'] // 86400000) + 3) % 7
                r['vs_1step'] = dict(overlap_seconds=int(len(c)), same_bid_pct=round(100 * float(np.mean(np.abs(d) < 1e-9)), 2), bid_diff_median=round(float(np.median(np.abs(d))), 4),
                                     bid_diff_p99=round(float(np.quantile(np.abs(d), .99)), 4), spread_median_1step_same_dates=round(float(np.median(sp1)), 3),
                                     spread_by_utc_hour_weekdays_1step={int(h): round(float(np.median(sp1[(h1 == h) & (w1 < 5)])), 3) for h in range(24) if ((h1 == h) & (w1 < 5)).any()})
        out['symbols'][n] = r
    deals = mt5.history_deals_get(datetime(2026, 12, 1, tzinfo=timezone.utc), datetime(2027, 1, 2, tzinfo=timezone.utc)) or []
    com = {}
    for d in deals:
        if d.volume > 0 and d.symbol: com.setdefault(d.symbol, []).append(dict(vol=d.volume, price=d.price, commission=d.commission, per_lot=round(-d.commission / d.volume, 2),
                                                                             pct_notional=round(-d.commission / (d.volume * d.price * (100 if d.symbol == 'XAUUSD' else 1 if d.symbol != 'USDJPY' else 1e5 / d.price)) * 100, 5)))
    out['commission_this_account'] = com
finally: mt5.shutdown()
(H / 'CHECK.json').write_text(json.dumps(out, indent=1, default=str)); print(json.dumps(out, indent=1, default=str))
