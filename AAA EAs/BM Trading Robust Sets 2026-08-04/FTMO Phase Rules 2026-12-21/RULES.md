# FTMO rules by phase (FTMO's own pages, read 2026-12-21 via fetch; quotes are short)

| Rule | Challenge (1-Step / 2-Step) | Funded FTMO Account (Standard) | Source |
|---|---|---|---|
| Weekend / >2 h break holding | allowed ("do not apply during the Evaluation Process") | must close before breaks > 2 h | ftmo.com/en/faq/can-i-hold-positions-overnight-or-over-the-weekend/ |
| News 2 min before / after | allowed | restricted on affected symbols (incl. SL / TP / pending fills); may terminate the account | ftmo.com/en/faq/can-i-trade-news/ |
| Daily loss | 1-Step 3%, 2-Step 5% (00:00 CE(S)T balance, tested on equity) | same | ftmo.com/en/trading-objectives/ |
| Max loss | 1-Step 10% EOD trailing; 2-Step 10% static | same | same |
| Best day | 1-Step 50% (reward eligibility, not a breach) | same | same |
| Profit target / min days | 10% (2-Step 10% + 5%, 4 days) | none | same |
| Forbidden practices (both phases) | hyperactive EAs (> 2,000 requests a day), third-party / copy access, hedging to game consistency, over-leverage, "gap trading": opening trades when major news is scheduled or <= 2 h before a market closes for >= 2 h | same | ftmo.com/en/forbidden-trading-practices/ |
| Swing account | 2-Step only (not 1-Step): no news / weekend limits | | ftmo.com/en/1-step-challenge/ |
Not confirmed: the forbidden-practices FAQ page itself (fetch refused), lock point of the 1-Step trailing max loss.
Already phase-aware in Best 1-Step (Ready for FTMO): news guard OFF in the challenge, +-2 min funded. Weekend / holiday flat is ON in BOTH phases (the only flat-related difference left).

## Same-account opposite positions (deep check 2026-12-21)
Forbidden practices ban "simultaneously entering into opposite positions (with the exception of entering into such positions on a single simulated account)":
buy + sell on one symbol inside ONE account is allowed in both phases; opposite positions across accounts (own or others', "connected accounts") are forbidden in both;
hedging to spread profit and get around the best-day rule is forbidden in both. Not stated outright on a page -> confirm with FTMO support.

## Result: challenge weekend holding (study.py, guarded 1-Step $100k 0.5%, MC 2,000; stream +1,016.7R vs +983.5R)
| | <=30 d | <=60 d | <=90 d | <=180 d | lost | median d | last 2 y (hist) |
|---|---|---|---|---|---|---|---|
| CUR (weekend flat) | 20.0% | 48.6% | 69.6% | 88.7% | 7.9% | 54 | 100% / 0% |
| HOLD (no weekend flat) | 16.3% | 46.5% | 65.5% | 87.0% | 8.9% | 58 | 100% / 0% |
Holding is WORSE for passing (weekend gaps hit the 3% daily / trailing limits) -> challenge keeps weekend flat ON. No-guard HOLDNG run not done (stopped by the owner).
