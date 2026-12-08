# Profile together vs each EA alone on its own FTMO account, 2026-12-08

Owner: "is it better to run these EAs on the profile together or run each one alone on prop ftmo account by itself? and risk 1-1.5%".

## Method (`study.py`, `table.py`; full tables in `TABLES.md`, `RESULTS.json`)
- **Stream:** Best 1-Step, 13 EAs, 4,461 trades from 2021-10-07 to 2026-10-06, with the weekend / holiday flat. Nasdaq 5M is at 1.0x (as Ready for FTMO installs it now).
- **Engine:** Multi Firm `sim_crb.py`. No guard, fixed % risk per trade, 5-minute marks for the floor and daily checks.
  - FTMO 1-Step $100k (+10%, 3% daily, 10% trailing, best day <= 50%, 90% split, EUR 499).
  - FTMO 2-Step $100k for reference.
  - A breached account is re-bought. Payouts every 14 days. 36 months. Monte Carlo 1,000 paths of 28-day blocks.
- **Profile:** all 13 EAs on one account at 0.5 / 0.75 / 1 / 1.5%. **Single:** each EA alone on its own account at 1 / 1.25 / 1.5%.
- **Caveats:**
  - In-sample. No guard is modelled (the installed guard stops entries near the limits, so live it trades less and breaches less).
  - Net $/month = payouts minus fees, median over 36 months.

## FTMO 1-Step $100k, Monte Carlo

**The whole profile on one account:**

| Risk | Funded <= 60 d | <= 180 d | Median days | Attempts | Net $/month (median) | 36 m total p10 | Lose money in 36 m | Funded breaches |
|---|---|---|---|---|---|---|---|---|
| 0.5% | 58.4% | 98.9% | 54 | 1.06 | $4,388 | $118,858 | 0.0% | 1.01 |
| 0.75% | 74.4% | 99.0% | 40 | 1.63 | $4,051 | $84,136 | 0.0% | 8.76 |
| 1% | 78.6% | 99.4% | 36 | 2.73 | $2,099 | $18,851 | 2.6% | 16.32 |
| 1.5% | 74.1% | 99.5% | 37 | 6.88 | $-1,648 | $-86,305 | 96.1% | 20.07 |

**Each EA alone on its own account** (net $/month median; funded <= 180 d; median days to funded; lose money over 36 m):

| EA | Trades | /month | /day | R (5y) | 1% $/mo | 1% <=180 d | 1% days | 1% lose | 1.5% $/mo | 1.5% <=180 d | 1.5% days | 1.5% lose | Best risk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| overnight-bias-orb | 542 | 9.0 | 0.30 | 94 | $1,147 | 56.4% | 162 | 0.8% | $1,741 | 78.2% | 101 | 0.3% | 1.5% ($1,741) |
| usdjpy-london-open-momentum | 461 | 7.7 | 0.25 | 94 | $954 | 38.5% | 222 | 2.3% | $1,466 | 53.5% | 172 | 1.9% | 1.5% ($1,466) |
| twin-mom | 189 | 3.1 | 0.10 | 87 | $901 | 41.3% | 225 | 3.9% | $1,376 | 55.0% | 166 | 3.3% | 1.5% ($1,376) |
| usdjpy-gotobi | 349 | 5.8 | 0.19 | 78 | $839 | 45.1% | 201 | 3.1% | $1,300 | 61.9% | 137 | 1.6% | 1.5% ($1,300) |
| nasdaq-5m-candle-momentum | 1286 | 21.4 | 0.70 | 100 | $1,076 | 84.8% | 85 | 3.6% | $91 | 86.0% | 73 | 44.7% | 1% ($1,076) |
| gold-breakout-ql-a | 424 | 7.1 | 0.23 | 41 | $301 | 2.6% | 436 | 4.7% | $581 | 19.7% | 292 | 1.3% | 1.5% ($581) |
| orb-volume-profile-volume-confirmed | 119 | 2.0 | 0.07 | 32 | $150 | 5.9% | 467 | 27.8% | $410 | 22.0% | 313 | 15.9% | 1.5% ($410) |
| asia-breakout | 189 | 3.1 | 0.10 | 34 | $224 | 16.0% | 380 | 28.1% | $381 | 36.4% | 248 | 19.0% | 1.5% ($381) |
| 3-way-gold#930930101 | 278 | 4.6 | 0.15 | 27 | $170 | 8.6% | 474 | 27.5% | $338 | 25.2% | 304 | 13.8% | 1.5% ($338) |
| uk100-monday-dip | 124 | 2.1 | 0.07 | 22 | $73 | 3.9% | 506 | 47.7% | $207 | 18.7% | 366 | 31.1% | 1.5% ($207) |
| xau-rsi-vwap | 259 | 4.3 | 0.14 | 21 | $81 | 0.2% | 561 | 33.1% | $155 | 11.0% | 396 | 25.6% | 1.25% ($163) |
| ema3 | 207 | 3.5 | 0.11 | 16 | $-16 | 1.9% | 585 | 56.7% | $130 | 11.9% | 410 | 36.1% | 1.5% ($130) |
| us100-selective-orb-v3 | 34 | 0.6 | 0.02 | 11 | $-16 | 0.0% | 1012 | 97.6% | $-16 | 0.0% | 848 | 68.9% | 1% ($-16) |

Sum of all 13 single accounts, each at its best risk: $9,153/month. That needs 13 accounts = $1.3M of FTMO capital (FTMO caps one client at $400k) and 13 fees.
Best 4 single accounts ($400k): $5,883/month.

Profile stream: 4,461 trades, 74.4 / month, 2.44 / day, +658R.

## Verdict
- **Together on one account is clearly better per account.** The profile at 0.5% earns $4,388/month median, is funded in a median 54 days (58% within 60 days) and lost money over 36 months in 0% of paths.
  - The best single EA (Overnight Bias ORB at 1.5%) earns $1,741/month and needs a median 101 days.
  - Most single EAs trade too rarely to pass the +10% target within a year.
- **For the profile, 1-1.5% is too much:**
  - At 1%, income halves to $2,099/month and it breaches about 16 funded accounts in 36 months.
  - At 1.5% it loses money in 96% of paths: too many EAs open together, so the 3% daily limit breaks.
  - The best profile risk is 0.5% on FTMO 1-Step (0.75% gives $4,051 with 9 funded breaches).
- **For single EAs, 1.5% is the best of 1-1.5%**, except Nasdaq 5M: best at 1% ($1,076); at 1.5% it loses money in 45% of paths.
- **Only 6 EAs make sense alone:** Overnight Bias ORB, USDJPY London, Morning Momentum, Gotobi, Nasdaq 5M, and maybe Gold Breakout QL. The others earn under $420/month or lose money alone (Selective V3, EMA3, RSI VWAP, UK100).
- **Under FTMO's $400k cap,** the best four single accounts give about $5,900/month, against $4,388 from one $100k profile account.
  - The single-account sum adds medians of separate paths. In reality these EAs are correlated on bad days, so the real spread is wider.
- FTMO 2-Step: the profile at 1% earns $6,789/month (0.5% $3,889). The singles are worse there too.
