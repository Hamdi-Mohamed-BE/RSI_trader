# Firm rules check 2026-12-24 (official pages, read today)

What the sims (`common.py` FIRMS) assume vs what the firm pages say now. ✅ = matches, ❌ = model wrong, ❓ = not stated / ask.

## FTMO (ftmo.com trading-objectives, 1-step page, FAQ; page dated 2026-12-22)
| Item | Model | Official | |
|---|---|---|---|
| 2-Step targets | 10% / 5% | 10% / 5% (Swing accounts bought from 17/12/26 in "selected countries": 10% / 6%, daily 3%) | ✅ / ❓ which countries |
| 2-Step daily | 5% of initial, balance at 00:00 CE(S)T | same | ✅ |
| 2-Step max loss | 10% static | 10% static | ✅ |
| Min trading days | 4 | 4 (challenge phases only) | ✅ |
| Fee refund | with 1st reward | 2-Step refunded at first reward; 1-Step not refundable | ✅ |
| Split | 80% | 2-Step 80% (90% with scaling), 1-Step 90% | ✅ |
| First payout | 30 d (our rule) | from day 14 after the first trade; must be flat | ✅ (stricter) |
| Funded news | ±2 min (guard) | ±2 min on affected symbols, funded Standard only | ✅ |
| Funded weekend | flat (helper) | no holding through breaks > 2 h, funded Standard only | ✅ |
| Allocation | — | $400k per trader OR per strategy | ✅ |
| Same strategy on several FTMO accounts | — | "identical or substantially similar trading ... across multiple FTMO accounts" may be suspended | ❓ ask |

## The5ers High Stakes (the5ers.com/high-stakes, $100k tab)
| Item | Model (T5_HS) | Official | |
|---|---|---|---|
| Daily loss | 5% | **4%** on $100k ($25k and below: 5%) | ❌ |
| Max loss | 10% | **8%** on $100k ($25k: 10%) | ❌ |
| Targets | 10% / 5% | NEW 10% / 5% ($405); Classic 8% / 5% ($455) | ✅ NEW / fee ❌ (495) |
| Daily basis | higher of balance / equity | "highest between" start-of-day equity and balance, MT5 server time | ✅ |
| Min profitable days | 3 | 3 (≥ 0.5% of initial, min(midnight balance, equity) − prior balance) | ✅ |
| Payout cap / min | none | Pro Trader column: **cap $4,000**, min withdrawal $500 | ❌ / ❓ per payout? |
| Payout timing | 30 d | not stated on page | ❓ |
| Max loss static/trailing | static | not stated | ❓ |
| News | — | no moves ±2 min around high-impact news | guard needed |
| Overnight / weekend | allowed | allowed | ✅ |
| Accounts | 1 | 1x $50k OR $100k per trader | ✅ |
| Prohibited | — | copy trading / coordinated trading across accounts; opposite positions across providers; "bulk trading, multiple trades open simultaneously" | ❓ ask (we run ~12 EAs) |

## FundingPips (help.fundingpips.com, articles updated 2026-12-17..21)
| Item | Model | Official | |
|---|---|---|---|
| Std targets / days | 8% / 5%, 3 days | same (no min days with the 3% DLL option) | ✅ |
| Std daily / max | 5%, higher of bal/eq, 10% static | same, reset 00:00 platform time | ✅ |
| Pro | 6% / 6%, 3% daily, 6% static, 0 days | same | ✅ |
| Price $100k | Std 605, Pro 513 | Std **$652**, Pro **$466** (site today) | ❌ |
| Split / cycle | 80%, 30 d | Std: weekly 60% / bi-weekly 80% / on demand 100% (35% consistency); Pro: weekly 80% | ✅ (bi-weekly 80%) |
| Min reward | 1% | 1% of account size | ✅ |
| Fee refund | 0 | Std refunded at the **4th** reward | ✅ (conservative) |
| Master overnight / weekend | allowed | **auto-closed daily unless Swing add-on** (Swing: commission $10/lot FX & metals, leverage metals 1:5, indices 1:5) | ❌ need Swing; price ❓ |
| News (Master) | — | ±5 min, soft breach (profit removed); trades opened ≥ 5 h before excluded | guard needed |
| EAs | own EA | own EA full automation with proof (source, version history) | ✅ |
| **VPN / VPS** | — | **"Using a VPN / VPS is not permitted"** | ❌ ask (our EAs run on a VPS) |
| Forbidden | — | hedging, opposite account trading, gap trading, HFT | no-opposite ON; gap trading ❓ |
| Trade idea | — | same instrument + same direction trades counted together, 1% guideline | ❓ |
| Allocation | — | $400k shared | ✅ |

## FundedNext Stellar 2-Step (fundednext.com/cfds/stellar-2-step, help article 8020763 dated 2026-09-08)
| Item | Model (FN_2S25) | Official | |
|---|---|---|---|
| Targets / days | 8% / 5%, 5 days | same | ✅ |
| Daily / max | 5% / 10% static | 5% of initial (+ profit earned that day), reset 00:00 server (GMT+2/+3); 10% static | ✅ (basis ≈) |
| Price $25k | 200 | $199.99 list ($159.99 sale) | ✅ |
| Split / payout | 80%, 30 d | 80%, first reward day 21 then every 14 d, fee refunded with 1st reward | ✅ (refund ❌ model 0) |
| **EA** | allowed | allowed **below $50k only**, with a paid EA add-on (non-refundable); $50k+ must be fully manual | ✅ size / add-on price ❓ |
| Identical trades | — | "Each EA ... distinct strategy, avoiding identical trades across any accounts within FundedNext" → one account per profile | ❌ only 1 account |
| EA strategy cap | — | $300k per EA strategy | ✅ |
| Hedging | — | allowed in one account, prohibited across accounts | ✅ |
| Activity | — | hyperactivity = 200 trades or 2,000 server messages a day; quick strike < 30 s | ✅ (we are far below) |
| News / weekend | — | allowed | ✅ |

## Model changes needed
1. T5_HS $100k → daily 4%, max 8%, fee $405 (NEW), payout cap $4,000 per payout (assumption until answered). Re-run T5 search + sims.
2. FP fees 652 / 466. FP Master needs the Swing add-on: price unknown, commission doubles on FX + metals.
3. FN: one account per profile (no repeat across FN accounts); EA add-on fee unknown.
4. Open questions sent to firms (drafts in EMAILS_2026-12-24.md).

## Email replies (read 2026-12-24)
- FundingPips (AI assistant "Alice", 2026-12-24 00:41 UTC, thread of the 2026-11-17 questions):
  1. VPS: NOT permitted ("does not permit VPN or VPS connections"; only exception: Russia / mainland China static-IP VPN). No exception for own EAs.
     Connecting from a VPS blocks access until disabled (not a breach). -> EAs must run on a home PC / own machine for FundingPips.
  2. Swing add-on (overnight + weekend holding) = +10% of the account price on 2-Step Standard and Pro $100k; checkout only. Swing accounts pay $10 / lot on
     Forex and Metals and have leverage Forex 1:30, Metals / Energies / Indices 1:5, Crypto 1:1. NOT modelled in the firm sims (extra cost + margin).
     Without Swing, open trades are closed automatically at Friday close.
  3. Weekend holding allowed with Swing; "gap trading" not defined in the published terms (unconfirmed).
  4. Striking System (1% per trade idea) only on the On-Demand 100% reward cycle; "trade idea" for two EAs same symbol / direction not defined.
  5. Same EAs at other prop firms: not addressed (unconfirmed).
- FundedNext ("Fredy", 2026-12-24 01:17 UTC): EAs only on MT4 / MT5 accounts below $50k with the paid EA (or VPS & EA) add-on; price shown only at checkout,
  NON-refundable (also not refunded with the first reward). Several own EAs on one account: not prohibited (each EA a distinct strategy, no challenge-passing EA, <= $300k per strategy,
  no HFT / settlement-window / Quick Strike >= 30%). EAs used in the challenge must keep running in the funded account (no switch to manual).
  Two $25k accounts on ONE profile allowed if each runs a different EA set with no identical trades; NO opposite positions across the two accounts (cross-account hedging).
  Profile A vs B check (2020-26 streams): 298 overlapping opposite same-symbol positions on 262 days (USDJPY London vs USDJPY Daily 133, ONB vs Relative Strength 102, ...) ->
  A + B on two FundedNext accounts would need a cross-account no-opposite rule (not built). Same EAs at other firms: not forbidden in the articles; ask tradingethics@fundednext.com.
- FTMO, The5ers (ticket FIR59U): no reply yet.
