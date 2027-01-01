# Best Plus 16 + BTC prior-day breakout (2026-12-31, research only, nothing built)
addc.py -> RESULTS.json. Base = Best Plus 16 18 charts with real FTMO BTC commission. $25k, 0.25%. IN starts 2022-01-03 -> 2025-12-15, OOS starts 2020-01-02 -> 2021-06-30.
2-Step (paid 12 m median IN / OOS, challenges lost, funded lost 12 m, 2026 path net):
 CUR $16,792 / $15,933, 0%, 5.2%, $12,360 | SWAP_LONG $17,432 / $17,757, 0%, 5.9%, $15,132 | ADD_LONG $17,388 / $17,603, 0%, 6.2%, $14,869
 ADD_BOTH $16,864 / $16,994, 1.5%, 12.7%, $15,429 | SWAP_BOTH $16,883 / $16,934, 1.5%, 8.3%, $15,582 | ADD_BEST (failed validation) $17,461 / $19,741, 0%, 3.7%, $16,077
1-Step (installed guard P1): every variant pays less than CUR (IN $13,699 vs $5,106-12,370; OOS $12,478 vs $9,548-11,739).
Best balance on the 2-Step: SWAP_LONG (long-only breakout instead of the BTC Gold Breakout chart); long-only chosen after seeing the long / short split.
Not modelled: guard reservation of the new stop orders, news / gap blocks. No guarded wrapper exists for the new EA.
