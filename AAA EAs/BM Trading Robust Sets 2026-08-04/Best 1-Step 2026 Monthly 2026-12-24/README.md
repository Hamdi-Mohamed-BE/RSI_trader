# Best 1-Step guarded, 2026 month by month (2026-12-24)
month.py docstring = method. Current installed 12 EAs, guarded replay (week.py run(), installed guard rules, 0.5% of balance), $100k, 2026-01-01 -> 2026-12-15 (native data end 2026-12-14).
Main version = guard_payout: every $ above $100k withdrawn at the first midnight of each month, trailing high re-based (FTMOAcceptWithdrawals). Payouts are gross (before FTMO's 90% split).
Guarded with payouts: 788 trades (68.5/month, 3.2/day), +172.6R, payouts $89.9k, end balance $97.7k on 12-14, no breach, lowest equity $96,294 (12-09).
Guarded continuous (no withdrawals): breaches the 10% trailing limit on 2026-12-09 at $202k (floor = highest EOD balance - $10k). No guard continuous: breaches daily 3% on 2026-05-29.
Full numbers: MONTHLY-100000.json (months, EA by EA, blocked entries by reason).

## Per firm (path_firms.py -> PATH_FIRMS.json, 2026-12-24)
Each profile (Current 12 / A / B) x each firm, one 2026 path from 2026-01-01 (challenge -> funded -> payout every 30 days, rebuy after a failure). FTMO 1-Step = path2026.py
(installed guard, 50% best-day payout rule); other firms = Three Profiles firm_engine with each firm's rules + its searched guard (no best-day payout rule modelled -> payouts every 30 d).
Rules: every profile pair holds opposite same-symbol positions (Current/A 164, Current/B 592, A/B 298 times 2020-26) -> at most ONE profile per firm (FundedNext / FundingPips forbid
cross-account hedging; FTMO forbids opposite copies; The5ers High Stakes 1 x $100k). FTMO allows the same trades on several accounts (<= $400k).
Not modelled: FundingPips Swing add-on (+10% fee, $10/lot FX + metals) and no-VPS rule, FundedNext EA add-on (non-refundable, price at checkout), The5ers payout cap (unconfirmed).
Fee check on ftmo.com 2026-12-24 (Brave, owner): $100k 1-Step EUR 399 (sale -20%, list EUR 499, non-refundable); $100k 2-Step EUR 439 (list EUR 540, refundable). Prices shown in EUR even with
USD selected; at the assumed 1.16 = $463 / $509. PATH_FIRMS.json still uses the list prices (1-Step $579, 2-Step $626): 1-Step net +$116, 2-Step net unchanged (refunded).
