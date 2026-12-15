# Nasdaq 5M Candle Momentum
USTEC · M5 chart · magic 862020 · one trade a day at the New York open

## How it works
One trade at the US cash open, in the direction the first five-minute candle closed against EMA12. No target: a wide ATR stop and an ATR trail let winners run, overnight if needed.

## Rules as coded (installed values in brackets)
1. Signal bar: the closed M5 candle stamped 09:30 New York [InpSignalTimeframe=M5, InpSignalHourNY=9, InpSignalMinuteNY=30]. New York daylight saving and the broker clock are handled automatically [InpAutoServerUtcOffsetLive=true]. Weekends are skipped.
2. Direction: close above EMA(12) = buy, close below = sell [InpEMAPeriod=12, InpAllowLong=true, InpAllowShort=true]. A close equal to the EMA gives no trade.
3. DI filter: ON in this profile since 2026-12-14: longs need +DI(14) > -DI(14) and shorts the reverse. The installers set it at install (question, Enter = ON); the saved setting file still holds the old OFF value, which the installer overrides. The since-2019 backtest uses ON.
4. No other filters: body, EMA-distance, relative-volume and spread filters are all 0 = off.
5. Initial stop: 6 × ATR(14) on M5 from the entry [InpStopMode=0 ATR, InpInitialStopATR=6.0, InpATRPeriod=14].
6. No take profit [InpUseFixedTarget=false]. InpRewardRisk=2.5 is not used while the fixed target is off.
7. Trailing stop: once the trade is +1R, the stop follows the best price at 6 × current ATR(14) and never loosens [InpUseATRTrailing=true, InpTrailingATR=6.0, InpTrailStartR=1.0]. Break-even and MA trailing are OFF.
8. No session close [InpCloseAtSessionEnd=false] and no time limit [InpMaximumHoldingMinutes=0]: trades can stay open overnight. (The Weekend Flat helper closes them before weekends and long breaks.)
9. Yesterday's trade still open at today's check: REPLACE [InpCarryMode=2]. It closes the old trade and takes today's signal. Live, it waits up to 5 s for the close, then retries the entry every 5 s for up to 300 s [InpLiveRetrySeconds=300].
10. Risk [InpRiskPercent=0.5] % of equity; the code caps it at 1%. The guard cuts the lot to the profile budget.

## In this profile
- Risk factor 1 (the same 0.5% as every other EA in both the guarded and the no-guard version).
- The EA's own code caps risk at 1% of equity.

## Known weaknesses
- One trade a day, all on the same opening minute, so its results cluster in a few big trending days.
- The validation year (2023-24) was weak in the pipeline study; it was chosen by the owner, not qualified by the pipeline.

