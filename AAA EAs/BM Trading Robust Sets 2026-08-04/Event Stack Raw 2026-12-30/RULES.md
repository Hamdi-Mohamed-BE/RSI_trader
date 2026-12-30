# Event Stack (Matteo Conti reel Dhikxh8gs9Y) - reconstruction, RAW (frozen 2026-12-30, before any result)

Reel (transcript via saveto.ai): "Event Stack. 5 market events stacked into one front. The night before the Fed decision. Options expiry Friday.
Day session after the expiry. Monday's trading activity. The rebound after a weak close. Profit factor 1.7. Win rate 68%. 7 profitable years out of 7.
After cost." Title card: "+$39,000 per year per contract" (NQ, #nasdaq). Built "on the back of 5 research papers". His exact rules are in his paid
"institutional protocol" and were NOT found publicly -> every rule below is OUR reading of the 5 events and of the papers we could match.

## Papers matched to the 5 events (our reading)
1. Night before the Fed decision -> Lucca & Moench (2015, J. Finance) "The Pre-FOMC Announcement Drift" (equities rise in the ~24 h before scheduled FOMC
   statements; BIS WP 1079: after 2011 the drift moved earlier and shrank).
2. Options expiry Friday -> Stivers & Sun (2013, J. Banking & Finance) "Returns and option activity over the option-expiration week" (high index / large-cap
   returns into monthly expiration).
3. Day session after the expiry -> Garcia-Ares & Muravyev (2025) expiration-rollover returns over expiration Friday / post-expiration Monday; Stivers & Sun's
   week-after weakness (stock level). Direction not settled by the papers -> we test LONG like the other legs (ASSUMPTION; the reel says "one front").
4. Monday's trading activity -> weekend / Monday effect (French 1980; Abraham & Ikenberry 1994: Monday follows Friday's direction).
5. The rebound after a weak close -> short-term (weekly) reversal (Lehmann 1990) / Abraham & Ikenberry's weak-Friday Monday.

## Rules (US100, every leg LONG, $100,000 notional per leg, legs stack = separate positions)
- E1 PRE-FOMC: buy 15:55 New York on the trading day before a scheduled FOMC statement day (FomcDates.mqh list, 2020 -> 2026), sell 13:55 NY on the statement day.
- E2 OPEX: monthly expiry day = 3rd Friday (Thursday if that Friday has no session). Buy 15:55 NY the trading day before, sell 15:55 NY on the expiry day.
- E3 POST-OPEX DAY: the next trading day after the expiry day, buy 09:30 NY, sell 15:55 NY.
- E4 MONDAY: first trading day of every week, buy 09:30 NY, sell 15:55 NY.
- E5 WEAK-CLOSE REBOUND: on the last trading day of the week, if its 15:55 NY price is below the previous week's last 15:55 NY price, buy 15:55 NY and sell 15:55 NY
  on the next trading day.
- No stops, no targets (none were mentioned). 1R = 1% of the entry price on the notional ($1,000 at entry).
## Data / costs (owner rules: one run 2020-01-01 -> latest, MAIN results only)
US100 M1 bid bars = US100.h20 stitch (Dukascopy shifted to the FTMO level until 2021-09-20, FTMO after; CalyxOOS/US100_hyb2020_m1.bin). Entry at the bar open of the
entry minute + that bar's spread (ask); exit at the bar open (bid). FTMO US100 long swap -7.10 $ per 1-point lot per night (average of the native FTMO runs), Friday night x3;
commission 0 (FTMO US100). The NQ comparison ($ per contract per year) = price points captured net of spread x $20 (no swap; futures have none).
Python replay on M1 bars, not a native MT5 run.
