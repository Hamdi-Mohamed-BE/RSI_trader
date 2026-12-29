# 2025-2026 in detail: old vs new (XAU RSI VWAP + US100 Selective ORB V3 out, Gold NightFollow B in)

0.5% risk per trade, 1R = the initial stop, closed trades by close date, weekend / holiday flat. Best Plus 16 = Exness-price stream; Current / Steady = FTMO prices. Data end 2026-12-15 (Dec 2026 partial).

## Best Plus 16

Old: 3145 trades, +494.0R, DD 28.6R, green months 20/24. New: 3540 trades (151/month, 6.9/day), +512.1R, DD 32.7R, green months 20/24, best 2025-05 +57.7R, worst 2025-07 -9.4R.

| Month | Old R | New R | New trades |
|---|---|---|---|
| 2025-01 | -2.0 | -0.4 | 158 |
| 2025-02 | +28.2 | +27.2 | 153 |
| 2025-03 | +10.4 | +9.7 | 148 |
| 2025-04 | +17.7 | +18.6 | 157 |
| 2025-05 | +54.2 | +57.7 | 156 |
| 2025-06 | +7.3 | +6.4 | 131 |
| 2025-07 | -6.5 | -9.4 | 162 |
| 2025-08 | +31.9 | +28.4 | 168 |
| 2025-09 | +20.7 | +21.7 | 164 |
| 2025-10 | +17.9 | +27.7 | 161 |
| 2025-11 | +24.9 | +21.7 | 153 |
| 2025-12 | +16.0 | +18.0 | 130 |
| 2026-01 | -4.8 | -5.0 | 159 |
| 2026-02 | +32.3 | +34.9 | 135 |
| 2026-03 | +18.6 | +26.8 | 145 |
| 2026-04 | +16.3 | +17.7 | 145 |
| 2026-05 | -1.8 | -5.5 | 153 |
| 2026-06 | +6.5 | +10.0 | 155 |
| 2026-07 | +21.6 | +21.8 | 162 |
| 2026-08 | +46.3 | +51.5 | 141 |
| 2026-09 | +56.1 | +54.1 | 143 |
| 2026-10 | +30.9 | +29.2 | 150 |
| 2026-11 | +41.2 | +40.7 | 143 |
| 2026-12 | +10.1 | +8.3 | 68 |
| **2025** | **+220.7** | **+227.3** | **1841** |
| **2026** | **+273.3** | **+284.5** | **1699** |

| EA | 2025 R (trades) | 2026 R (trades) | 2025-26 R |
|---|---|---|---|
| Nasdaq 5M Momentum | +27.5 (192) | +47.8 (167) | +75.3 |
| USDJPY Breakout NYC | +56.7 (250) | +15.8 (237) | +72.5 |
| Nasdaq Efficiency Breakout | +19.6 (136) | +37.5 (134) | +57.1 |
| USDJPY Breakout Daily | +31.3 (210) | +15.1 (212) | +46.4 |
| Morning Momentum | +7.6 (40) | +38.7 (33) | +46.3 |
| Overnight Bias ORB | +9.3 (102) | +25.8 (99) | +35.1 |
| Gold NightFollow B (new) | +14.6 (256) | +18.1 (245) | +32.7 |
| USDJPY Gotobi | +20.8 (69) | +8.6 (67) | +29.4 |
| Gold Channel Breakout | +17.1 (162) | +11.1 (126) | +28.2 |
| USDJPY London Open | +8.8 (99) | +17.3 (81) | +26.1 |
| Gold ORB VP Volume Confirmed | +8.4 (23) | +15.8 (25) | +24.2 |
| BTC Channel Breakout | +4.6 (153) | +8.5 (141) | +13.1 |
| XAU RSI VWAP (removed) | +5.8 (39) | +5.2 (58) | +11.0 |
| Gold EMA3 Trend | +3.6 (49) | +6.2 (43) | +9.8 |
| Gold Donchian Scalper | +7.5 (30) | +2.2 (31) | +9.7 |
| NQ Box B2 | -9.9 (70) | +16.1 (58) | +6.2 |
| US100 Selective ORB V3 (removed) | +2.0 (4) | +1.6 (5) | +3.6 |

FTMO 1-Step $100k, 0.5%, fee $463, payout every 30 d at 90%, new challenge after a loss:

**as built, guard, 2025 start:** 2 challenge(s), 0 failed, 1 funded lost, 8 payouts $81,444, net $80,518

    challenge 2025-01-01 -> PASSED 2025-04-10
      payout 2025-05-13 $12,074
      payout 2025-06-13 $6,946
      payout 2025-10-02 $20,719
      payout 2025-12-04 $10,494
      payout 2026-01-06 $4,941
      funded 2025-04-13 -> LOST 2026-06-23
    challenge 2026-06-24 -> PASSED 2026-09-03
      payout 2026-10-07 $11,417
      payout 2026-11-07 $5,085
      payout 2026-12-07 $9,768
      funded 2026-09-06 -> alive at data end

**as built, guard, 2026 start:** 2 challenge(s), 1 failed, 0 funded lost, 3 payouts $26,270, net $25,344

    challenge 2026-01-01 -> breach 2026-06-23
    challenge 2026-06-24 -> PASSED 2026-09-03
      payout 2026-10-07 $11,417
      payout 2026-11-07 $5,085
      payout 2026-12-07 $9,768
      funded 2026-09-06 -> alive at data end

**as built, no guard, 2025 start:** 9 challenge(s), 5 failed, 3 funded lost, 10 payouts $163,247, net $159,080

    challenge 2025-01-01 -> PASSED 2025-03-14
      payout 2025-04-26 $16,051
      payout 2025-05-26 $20,457
      funded 2025-03-17 -> LOST 2025-07-09
    challenge 2025-07-10 -> breach 2025-07-29
    challenge 2025-07-30 -> breach 2025-08-22
    challenge 2025-08-23 -> breach 2025-09-17
    challenge 2025-09-18 -> PASSED 2025-09-26
      payout 2025-10-30 $12,202
      payout 2025-11-29 $10,342
      payout 2025-12-29 $8,603
      payout 2026-03-07 $12,276
      payout 2026-04-18 $15,688
      funded 2025-09-29 -> LOST 2026-05-26
    challenge 2026-05-27 -> breach 2026-05-29
    challenge 2026-05-30 -> breach 2026-07-17
    challenge 2026-07-18 -> PASSED 2026-08-07
      payout 2026-09-09 $21,562
      payout 2026-10-17 $25,973
      payout 2026-11-16 $20,092
      funded 2026-08-10 -> LOST 2026-11-25
    challenge 2026-11-26 -> open

**as built, no guard, 2026 start:** 6 challenge(s), 1 failed, 4 funded lost, 3 payouts $67,627, net $64,849

    challenge 2026-01-01 -> PASSED 2026-02-27
      funded 2026-03-02 -> LOST 2026-03-17
    challenge 2026-03-18 -> PASSED 2026-04-01
      funded 2026-04-04 -> LOST 2026-04-23
    challenge 2026-04-24 -> PASSED 2026-05-08
      funded 2026-05-11 -> LOST 2026-05-29
    challenge 2026-05-30 -> breach 2026-07-17
    challenge 2026-07-18 -> PASSED 2026-08-07
      payout 2026-09-09 $21,562
      payout 2026-10-17 $25,973
      payout 2026-11-16 $20,092
      funded 2026-08-10 -> LOST 2026-11-25
    challenge 2026-11-26 -> open

**new, guard, 2025 start:** 4 challenge(s), 2 failed, 1 funded lost, 7 payouts $77,838, net $75,986

    challenge 2025-01-01 -> PASSED 2025-04-10
      payout 2025-05-13 $14,012
      payout 2025-06-13 $6,690
      payout 2025-07-15 $3,249
      payout 2025-11-15 $16,850
      payout 2025-12-15 $12,505
      funded 2025-04-13 -> LOST 2026-03-12
    challenge 2026-03-13 -> breach 2026-05-18
    challenge 2026-05-19 -> breach 2026-06-24
    challenge 2026-06-25 -> PASSED 2026-08-28
      payout 2026-09-30 $16,368
      payout 2026-12-02 $8,165
      funded 2026-08-31 -> alive at data end

**new, guard, 2026 start:** 4 challenge(s), 3 failed, 0 funded lost, 2 payouts $24,533, net $22,681

    challenge 2026-01-01 -> breach 2026-03-16
    challenge 2026-03-17 -> breach 2026-05-18
    challenge 2026-05-19 -> breach 2026-06-24
    challenge 2026-06-25 -> PASSED 2026-08-28
      payout 2026-09-30 $16,368
      payout 2026-12-02 $8,165
      funded 2026-08-31 -> alive at data end

**new, no guard, 2025 start:** 9 challenge(s), 5 failed, 3 funded lost, 10 payouts $171,017, net $166,850

    challenge 2025-01-01 -> PASSED 2025-03-14
      payout 2025-04-26 $15,905
      payout 2025-05-26 $23,126
      funded 2025-03-17 -> LOST 2025-07-09
    challenge 2025-07-10 -> breach 2025-07-29
    challenge 2025-07-30 -> breach 2025-08-22
    challenge 2025-08-23 -> breach 2025-09-17
    challenge 2025-09-18 -> PASSED 2025-09-26
      payout 2025-10-30 $17,546
      payout 2025-12-02 $8,304
      payout 2026-01-01 $8,247
      payout 2026-02-28 $14,036
      payout 2026-04-18 $21,243
      funded 2025-09-29 -> LOST 2026-05-22
    challenge 2026-05-23 -> breach 2026-05-29
    challenge 2026-05-30 -> breach 2026-07-30
    challenge 2026-07-31 -> PASSED 2026-08-14
      payout 2026-09-17 $18,029
      payout 2026-10-17 $24,307
      payout 2026-11-16 $20,273
      funded 2026-08-17 -> LOST 2026-11-25
    challenge 2026-11-26 -> open

**new, no guard, 2026 start:** 5 challenge(s), 2 failed, 2 funded lost, 4 payouts $83,852, net $81,537

    challenge 2026-01-01 -> PASSED 2026-02-27
      payout 2026-04-18 $21,243
      funded 2026-03-02 -> LOST 2026-05-22
    challenge 2026-05-23 -> breach 2026-05-29
    challenge 2026-05-30 -> breach 2026-07-30
    challenge 2026-07-31 -> PASSED 2026-08-14
      payout 2026-09-17 $18,029
      payout 2026-10-17 $24,307
      payout 2026-11-16 $20,273
      funded 2026-08-17 -> LOST 2026-11-25
    challenge 2026-11-26 -> open

## Current 12

Old: 2234 trades, +387.0R, DD 22.3R, green months 20/24. New: 2605 trades (111/month, 5.1/day), +403.9R, DD 28.8R, green months 19/24, best 2026-11 +47.9R, worst 2025-06 -11.9R.

| Month | Old R | New R | New trades |
|---|---|---|---|
| 2025-01 | -4.2 | -1.7 | 112 |
| 2025-02 | +31.7 | +30.7 | 114 |
| 2025-03 | +12.3 | +11.2 | 118 |
| 2025-04 | +22.8 | +21.7 | 113 |
| 2025-05 | +33.4 | +36.0 | 109 |
| 2025-06 | -9.6 | -11.9 | 105 |
| 2025-07 | +0.8 | -2.6 | 118 |
| 2025-08 | +19.6 | +16.2 | 118 |
| 2025-09 | +1.2 | +2.1 | 116 |
| 2025-10 | +26.9 | +35.4 | 117 |
| 2025-11 | +7.7 | +4.5 | 114 |
| 2025-12 | +6.2 | +9.3 | 98 |
| 2026-01 | +1.1 | +0.8 | 119 |
| 2026-02 | +35.5 | +38.1 | 98 |
| 2026-03 | +25.4 | +32.8 | 110 |
| 2026-04 | +20.3 | +21.7 | 111 |
| 2026-05 | +11.1 | +8.3 | 116 |
| 2026-06 | +12.9 | +16.4 | 106 |
| 2026-07 | -1.0 | -1.2 | 118 |
| 2026-08 | +38.9 | +43.5 | 100 |
| 2026-09 | +21.4 | +20.9 | 103 |
| 2026-10 | +28.0 | +28.3 | 112 |
| 2026-11 | +47.9 | +47.9 | 109 |
| 2026-12 | -2.9 | -4.7 | 51 |
| **2025** | **+148.8** | **+150.9** | **1352** |
| **2026** | **+238.6** | **+252.8** | **1253** |

| EA | 2025 R (trades) | 2026 R (trades) | 2025-26 R |
|---|---|---|---|
| Nasdaq 5M Momentum | +27.6 (192) | +45.3 (168) | +72.9 |
| Gold Range Breakout | +16.0 (250) | +45.3 (238) | +61.3 |
| Nasdaq Efficiency Breakout | +24.8 (134) | +35.8 (134) | +60.6 |
| Morning Momentum | +8.3 (40) | +39.3 (34) | +47.6 |
| Overnight Bias ORB | +10.7 (101) | +25.2 (101) | +35.9 |
| Gold NightFollow B (new) | +14.6 (256) | +18.1 (245) | +32.7 |
| Gold Channel Breakout | +15.2 (168) | +12.9 (125) | +28.1 |
| USDJPY Gotobi | +18.2 (69) | +3.2 (67) | +21.4 |
| USDJPY London Open | +7.3 (98) | +12.9 (80) | +20.2 |
| Gold ORB VP Volume Confirmed | +4.2 (14) | +11.2 (30) | +15.4 |
| XAU RSI VWAP (removed) | +7.9 (43) | +0.4 (57) | +8.3 |
| Gold Donchian Scalper | +4.0 (30) | +3.7 (31) | +7.7 |
| US100 Selective ORB V3 (removed) | +4.4 (20) | +3.2 (10) | +7.6 |

FTMO 1-Step $100k, 0.5%, fee $463, payout every 30 d at 90%, new challenge after a loss:

**as built, guard, 2025 start:** 2 challenge(s), 0 failed, 1 funded lost, 12 payouts $143,366, net $142,440

    challenge 2025-01-01 -> PASSED 2025-02-25
      payout 2025-04-26 $13,480
      payout 2025-05-26 $11,058
      funded 2025-02-28 -> LOST 2025-07-29
    challenge 2025-07-30 -> PASSED 2025-08-15
      payout 2025-10-22 $8,733
      payout 2025-11-26 $4,026
      payout 2026-02-05 $14,160
      payout 2026-03-07 $5,643
      payout 2026-04-07 $12,555
      payout 2026-05-07 $8,770
      payout 2026-08-06 $16,973
      payout 2026-09-05 $9,205
      payout 2026-10-16 $13,751
      payout 2026-11-15 $25,012
      funded 2025-08-18 -> alive at data end

**as built, guard, 2026 start:** 1 challenge(s), 0 failed, 0 funded lost, 6 payouts $87,167, net $86,704

    challenge 2026-01-01 -> PASSED 2026-02-27
      payout 2026-04-02 $13,517
      payout 2026-05-02 $5,468
      payout 2026-08-06 $20,214
      payout 2026-09-05 $9,205
      payout 2026-10-16 $13,751
      payout 2026-11-15 $25,012
      funded 2026-03-02 -> alive at data end

**as built, no guard, 2025 start:** 2 challenge(s), 0 failed, 1 funded lost, 12 payouts $164,540, net $163,614

    challenge 2025-01-01 -> PASSED 2025-02-28
      payout 2025-04-23 $10,276
      payout 2025-05-23 $19,394
      funded 2025-03-03 -> LOST 2025-06-24
    challenge 2025-06-25 -> PASSED 2025-08-05
      payout 2025-10-11 $7,114
      payout 2025-11-10 $12,088
      payout 2026-02-14 $17,244
      payout 2026-03-16 $5,801
      payout 2026-04-17 $16,779
      payout 2026-05-17 $9,188
      payout 2026-08-07 $15,276
      payout 2026-09-06 $9,688
      payout 2026-10-16 $13,171
      payout 2026-11-15 $28,520
      funded 2025-08-08 -> alive at data end

**as built, no guard, 2026 start:** 2 challenge(s), 0 failed, 1 funded lost, 5 payouts $77,343, net $76,417

    challenge 2026-01-01 -> PASSED 2026-02-27
      payout 2026-04-02 $12,008
      funded 2026-03-02 -> LOST 2026-04-23
    challenge 2026-04-24 -> PASSED 2026-05-08
      payout 2026-08-08 $14,892
      payout 2026-09-07 $8,751
      payout 2026-10-16 $13,171
      payout 2026-11-15 $28,520
      funded 2026-05-11 -> alive at data end

**new, guard, 2025 start:** 2 challenge(s), 0 failed, 1 funded lost, 13 payouts $132,215, net $131,289

    challenge 2025-01-01 -> PASSED 2025-02-25
      payout 2025-04-26 $10,563
      payout 2025-05-26 $12,245
      funded 2025-02-28 -> LOST 2025-07-18
    challenge 2025-07-19 -> PASSED 2025-09-25
      payout 2025-10-28 $9,879
      payout 2025-11-28 $3,173
      payout 2026-01-01 $6,195
      payout 2026-02-17 $9,575
      payout 2026-03-19 $9,538
      payout 2026-04-19 $13,551
      payout 2026-05-19 $7,075
      payout 2026-08-19 $16,017
      payout 2026-10-07 $9,229
      payout 2026-11-07 $17,796
      payout 2026-12-07 $7,377
      funded 2025-09-28 -> alive at data end

**new, guard, 2026 start:** 1 challenge(s), 0 failed, 0 funded lost, 7 payouts $80,605, net $80,142

    challenge 2026-01-01 -> PASSED 2026-02-13
      payout 2026-03-19 $9,560
      payout 2026-04-19 $13,551
      payout 2026-05-19 $7,075
      payout 2026-08-19 $16,017
      payout 2026-10-07 $9,229
      payout 2026-11-07 $17,796
      payout 2026-12-07 $7,377
      funded 2026-02-16 -> alive at data end

**new, no guard, 2025 start:** 3 challenge(s), 1 failed, 1 funded lost, 11 payouts $169,444, net $168,055

    challenge 2025-01-01 -> PASSED 2025-02-27
      payout 2025-04-26 $16,138
      payout 2025-05-26 $15,084
      funded 2025-03-02 -> LOST 2025-06-23
    challenge 2025-06-24 -> breach 2025-07-09
    challenge 2025-07-10 -> PASSED 2025-10-10
      payout 2025-11-12 $15,829
      payout 2026-02-14 $16,451
      payout 2026-03-16 $8,797
      payout 2026-04-17 $18,058
      payout 2026-05-17 $10,354
      payout 2026-08-06 $16,507
      payout 2026-09-05 $11,650
      payout 2026-10-17 $17,613
      payout 2026-11-16 $22,964
      funded 2025-10-13 -> alive at data end

**new, no guard, 2026 start:** 1 challenge(s), 0 failed, 0 funded lost, 6 payouts $102,677, net $102,214

    challenge 2026-01-01 -> PASSED 2026-02-26
      payout 2026-04-02 $16,723
      payout 2026-05-02 $8,965
      payout 2026-08-06 $24,762
      payout 2026-09-05 $11,650
      payout 2026-10-17 $17,613
      payout 2026-11-16 $22,964
      funded 2026-03-01 -> alive at data end

## Steady 12

Old: 2293 trades, +329.8R, DD 21.7R, green months 19/24. New: 2664 trades (113/month, 5.2/day), +346.6R, DD 25.3R, green months 18/24, best 2026-08 +51.5R, worst 2026-07 -9.1R.

| Month | Old R | New R | New trades |
|---|---|---|---|
| 2025-01 | -5.6 | -3.0 | 120 |
| 2025-02 | +23.0 | +22.0 | 116 |
| 2025-03 | +10.5 | +9.4 | 109 |
| 2025-04 | +25.8 | +24.7 | 116 |
| 2025-05 | +30.7 | +33.3 | 115 |
| 2025-06 | +2.0 | -0.2 | 101 |
| 2025-07 | +4.5 | +1.1 | 118 |
| 2025-08 | +8.3 | +4.8 | 121 |
| 2025-09 | -1.9 | -1.0 | 129 |
| 2025-10 | +21.8 | +30.3 | 116 |
| 2025-11 | +0.5 | -2.7 | 120 |
| 2025-12 | -1.3 | +1.8 | 98 |
| 2026-01 | +1.7 | +1.5 | 119 |
| 2026-02 | +37.1 | +39.8 | 98 |
| 2026-03 | +20.7 | +28.1 | 109 |
| 2026-04 | +7.3 | +8.7 | 115 |
| 2026-05 | +8.1 | +5.4 | 125 |
| 2026-06 | +13.3 | +16.8 | 115 |
| 2026-07 | -8.9 | -9.1 | 119 |
| 2026-08 | +46.9 | +51.5 | 106 |
| 2026-09 | +28.9 | +28.4 | 108 |
| 2026-10 | +16.9 | +17.2 | 109 |
| 2026-11 | +41.2 | +41.3 | 113 |
| 2026-12 | -1.7 | -3.5 | 49 |
| **2025** | **+118.3** | **+120.5** | **1379** |
| **2026** | **+211.5** | **+226.1** | **1285** |

| EA | 2025 R (trades) | 2026 R (trades) | 2025-26 R |
|---|---|---|---|
| Gold Range Breakout | +16.0 (250) | +45.3 (238) | +61.3 |
| Nasdaq Efficiency Breakout | +24.8 (134) | +35.8 (134) | +60.6 |
| Morning Momentum | +8.3 (40) | +39.3 (34) | +47.6 |
| Overnight Bias ORB | +10.7 (101) | +25.2 (101) | +35.9 |
| Gold NightFollow B (new) | +14.6 (256) | +18.1 (245) | +32.7 |
| Gold Channel Breakout | +15.2 (168) | +12.9 (125) | +28.1 |
| USDJPY Gotobi | +18.2 (69) | +3.2 (67) | +21.4 |
| USDJPY London Open | +7.3 (98) | +12.9 (80) | +20.2 |
| Gold ORB VP Volume Confirmed | +4.2 (14) | +11.2 (30) | +15.4 |
| BTC Channel Breakout | +4.3 (148) | +4.9 (145) | +9.2 |
| XAU RSI VWAP (removed) | +7.9 (43) | +0.4 (57) | +8.3 |
| Gold Donchian Scalper | +4.0 (30) | +3.7 (31) | +7.7 |
| US100 Selective ORB V3 (removed) | +4.4 (20) | +3.2 (10) | +7.6 |
| NQ Box B2 | -7.1 (71) | +13.5 (55) | +6.4 |

FTMO 1-Step $100k, 0.5%, fee $463, payout every 30 d at 90%, new challenge after a loss:

**as built, guard, 2025 start:** 1 challenge(s), 0 failed, 0 funded lost, 10 payouts $104,234, net $103,771

    challenge 2025-01-01 -> PASSED 2025-03-31
      payout 2025-05-03 $14,810
      payout 2025-06-02 $8,610
      payout 2025-08-12 $6,779
      payout 2025-11-06 $7,948
      payout 2026-02-10 $14,549
      payout 2026-03-12 $4,399
      payout 2026-04-15 $10,630
      payout 2026-08-06 $13,448
      payout 2026-09-05 $9,464
      payout 2026-11-03 $13,596
      funded 2025-04-03 -> alive at data end

**as built, guard, 2026 start:** 1 challenge(s), 0 failed, 0 funded lost, 5 payouts $54,293, net $53,830

    challenge 2026-01-01 -> PASSED 2026-02-06
      payout 2026-03-11 $7,152
      payout 2026-04-15 $10,632
      payout 2026-08-06 $13,448
      payout 2026-09-05 $9,464
      payout 2026-11-03 $13,596
      funded 2026-02-09 -> alive at data end

**as built, no guard, 2025 start:** 4 challenge(s), 0 failed, 3 funded lost, 6 payouts $75,253, net $73,401

    challenge 2025-01-01 -> PASSED 2025-03-13
      payout 2025-04-23 $11,384
      payout 2025-05-23 $18,231
      payout 2025-07-08 $7,330
      payout 2025-10-21 $8,084
      funded 2025-03-16 -> LOST 2025-12-05
    challenge 2025-12-06 -> PASSED 2026-02-09
      payout 2026-03-20 $9,475
      funded 2026-02-12 -> LOST 2026-04-23
    challenge 2026-04-24 -> PASSED 2026-05-08
      funded 2026-05-11 -> LOST 2026-07-09
    challenge 2026-07-10 -> PASSED 2026-08-17
      payout 2026-11-03 $20,749
      funded 2026-08-20 -> alive at data end

**as built, no guard, 2026 start:** 3 challenge(s), 0 failed, 2 funded lost, 2 payouts $30,224, net $28,835

    challenge 2026-01-01 -> PASSED 2026-02-09
      payout 2026-03-20 $9,475
      funded 2026-02-12 -> LOST 2026-04-23
    challenge 2026-04-24 -> PASSED 2026-05-08
      funded 2026-05-11 -> LOST 2026-07-09
    challenge 2026-07-10 -> PASSED 2026-08-17
      payout 2026-11-03 $20,749
      funded 2026-08-20 -> alive at data end

**new, guard, 2025 start:** 1 challenge(s), 0 failed, 0 funded lost, 10 payouts $103,425, net $102,962

    challenge 2025-01-01 -> PASSED 2025-04-02
      payout 2025-05-05 $12,791
      payout 2025-06-04 $12,600
      payout 2025-10-22 $7,127
      payout 2026-01-21 $5,812
      payout 2026-02-20 $8,235
      payout 2026-03-22 $14,769
      payout 2026-05-09 $8,340
      payout 2026-08-20 $12,774
      payout 2026-11-03 $7,269
      payout 2026-12-04 $13,708
      funded 2025-04-05 -> alive at data end

**new, guard, 2026 start:** 1 challenge(s), 0 failed, 0 funded lost, 5 payouts $48,691, net $48,228

    challenge 2026-01-01 -> PASSED 2026-02-09
      payout 2026-03-14 $7,714
      payout 2026-05-01 $10,728
      payout 2026-08-14 $9,765
      payout 2026-09-24 $7,693
      payout 2026-11-20 $12,790
      funded 2026-02-12 -> alive at data end

**new, no guard, 2025 start:** 4 challenge(s), 0 failed, 3 funded lost, 9 payouts $142,878, net $141,026

    challenge 2025-01-01 -> PASSED 2025-03-13
      payout 2025-04-25 $18,096
      payout 2025-05-25 $13,454
      funded 2025-03-16 -> LOST 2025-07-29
    challenge 2025-07-30 -> PASSED 2025-08-11
      funded 2025-08-14 -> LOST 2025-09-19
    challenge 2025-09-20 -> PASSED 2025-10-10
      payout 2025-11-12 $14,350
      funded 2025-10-13 -> LOST 2025-12-09
    challenge 2025-12-10 -> PASSED 2026-02-06
      payout 2026-03-11 $10,526
      payout 2026-04-16 $12,485
      payout 2026-05-16 $10,146
      payout 2026-08-14 $18,118
      payout 2026-10-10 $21,612
      payout 2026-11-13 $24,090
      funded 2026-02-09 -> alive at data end

**new, no guard, 2026 start:** 2 challenge(s), 0 failed, 1 funded lost, 4 payouts $68,821, net $67,895

    challenge 2026-01-01 -> PASSED 2026-02-09
      payout 2026-03-14 $8,800
      payout 2026-04-18 $14,110
      funded 2026-02-12 -> LOST 2026-07-09
    challenge 2026-07-10 -> PASSED 2026-08-13
      payout 2026-10-10 $21,821
      payout 2026-11-13 $24,090
      funded 2026-08-16 -> alive at data end
