# Nasdaq 5M vs QuantLab "only strategy you need for 2027" (video temr6JieTJA, transcript read 2026-12-24) - frozen before any run
Video rule (QuantLab, Gao/Han/Li/Zhou 2018 intraday momentum): first 5-min candle 09:30-09:35 NY closes above EMA12 -> buy, below -> sell; one trade a day; stop 8 x ATR(14) (M5);
no target; trail: once +0.5R the stop follows the 120 EMA; exit A = trail only (holds overnight / weekends); exit B = same + close 5 min before the cash close (15:55 NY);
adaptive risk 0.5x-2x by "how much the Nasdaq moves now vs normal" (formula not given).
Tested with the INSTALLED Best 1-Step no-guard EX5 (Packages/Best1Step, Nasdaq 5M wrapper of production fb411b8b24b1), input changes only:
  CUR       installed: DI ON, stop 6 ATR, ATR 6 trail from +1R, no session close, REPLACE carry
  CUR_DIOFF installed with DI OFF
  VT        video trail: DI OFF, stop 8 ATR, ATR trail OFF, EMA120 (M5) trail from +0.5R, no session close
  VC        video close: VT + close 15:55 NY
  VT_DION / VC_DION  same with our DI filter ON
ASSUMPTIONS: carry mode stays REPLACE (video silent on a new signal while still holding); EMA120 on the M5 signal timeframe (the EA's MA trail uses the signal TF).
Native MT5 Model 1, USTEC.exm1 (24 h copy of Exness M1 bars; avoids the Christmas session table), $100k, 0.5% of balance, 150 ms, 2020-01-01 -> 2026-12-19; commission $0.625 / lot added.
Adaptive risk: NOT TESTED for now (owner 2026-12-24: "risk only the same always, no adaptive risk for now, later we will test it"). Planned later: (replay on the R ledgers, no EA change): factor = clip(initial stop distance / median stop distance of the previous 60 trades, 0.5, 2) (stop = 8 or 6 x ATR, so this is ATR now vs normal);
trade R x factor. Fixed vs adaptive compared on R, PF, DD and R/DD.
Split (data_split convention): dev 2020-01-01 -> 2023-12-19, val -> 2024-12-19, OOS -> 2026-12-19. Every table shows trades, trades/month, trades/day.
Second data source (decided before the runs): CUR / VT / VC also on USTEC.dkm1 (Dukascopy M1 bars, 24 h custom symbol) to check the result is not Exness-data specific.
ADDENDUM 1 (owner 2026-12-24: "now test adaptive risk on the current version and their versions"), fixed before running: replay on the native R ledgers above (same trades, no EA change).
  ADAPT: risk factor f = clip(this trade's initial stop distance / median initial stop distance of the previous 60 trades of the same version, 0.5, 2.0); stop = k x ATR14 M5 at the signal,
         so f = "Nasdaq moving now vs normal" (more volatile -> up to 2x, quiet -> 0.5x), as the video describes. First 60 trades f = 1. Trade result = f x R (R in units of the 0.5% base risk).
  INV (diagnostic control): f = clip(median / this distance, 0.5, 2) = classic volatility targeting (less risk when volatile).
  Compared on R, PF, closed DD R, R/DD (scale-free), mean f, max f, and dev / val / OOS / 2023. % = R x 0.5 (non-compounding, $100k base).
ADDENDUM 1b (sensitivity, after seeing ADAPT): CUR / VC_DION with lookback 20 / 120 / 250 trades and caps [0.67,1.5] / [0.33,3]; ADAPT normalised to the same average risk (R / mean f).
ADDENDUM 2 (owner 2026-12-24: "for nasdaq 5m try our version and change only the trail settings and when to trail"), fixed before running:
  Base = CUR (DI ON, 6 ATR stop, no target, REPLACE, no session close, 0.5% fixed). Only the trail changes:
  ATR trail (distance x ATR14 M5 behind the best price since entry) distance {2, 3, 4, 5, 6, 8} x start {0 = immediately, 0.5R, 1R, 1.5R, 2R}  (6 ATR / 1R = CUR)
  EMA trail (M5 EMA, closed bar) period {20, 50, 120, 200} x start {0.5R, 1R}; NOTRAIL (stop only).
  Same split (dev / val / OOS). The best version is picked on dev R/DD; val / OOS shown next to it. In-sample grid on one EA: disclosed as selection.
