# Dukascopy real-tick store (2026-12-21)
Purpose (owner): keep real tick data for the profile's main assets so Python tick replays can be compared with MT5 backtests ("is MT5 out of line?").
- Data: `%APPDATA%\MetaQuotes\Terminal\Common\Files\CalyxTicks\<SYMBOL>\<YYYY-MM-DD>.npz` (UTC days, lossless, prices x1000 as integers).
- Symbols: XAUUSD (Dukascopy xauusd), USTEC (Dukascopy usatechidxusd = Nasdaq 100 CFD), USDJPY top-up from 2026-12-05 (older USDJPY: `CalyxDuka\USDJPY_*.bin`, Gotobi study).
- Range: 2020-01-01 (owner rule) -> latest. Re-run `download.py <SYMBOL>` to extend; cached days are skipped. Manifests: MANIFEST_<SYMBOL>.json (sha256 per day).
- Reader: `ticks.py` (load / span). Dukascopy is its own feed: prices / spreads differ from Exness and FTMO; that difference is part of what the comparison measures.
- DE30 (Dukascopy deuidxeur, DAX 40 CFD): Mondays + Tuesdays only so far (WEEKDAYS=0,1), for the Turnaround Tuesday check.
