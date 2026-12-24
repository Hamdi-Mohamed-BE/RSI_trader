# Morning Momentum
USTEC · M10 logic · magic 26120401 (trades 26120402) · Chicago morning

## How it works
It enters on a strong cross of a volatility-normalised oscillator in the first US hour, and holds to the afternoon.

## Rules as coded (momentum part only [InpSwing=false, InpMomentum=true])
1. 10-minute bars. Oscillator = 3-bar EMA of (close − EMA21) / (3 × ATR14) × 100.
2. A cross above +100 = buy, below −100 = sell, on a closed M10 bar ending 08:40-09:30 Chicago time; market order immediately after.
3. First cross only; one momentum trade per session.
4. Stop 75 index points [InpMomStopPts=75]; no target.
5. Exit at 14:50 Chicago time.
6. Risk to the stop [InpSizeMode=1, InpRiskPercent=0.5] % of balance (the swing part's InpTargetATR / InpRangeMult inputs are not used).

## In this profile
- 0.5% risk.

## Known weaknesses
- Only about 3 trades a month. A fixed 75-point stop is about 0.8% of price in early 2020 but about 0.3% now, so risk per point changed over time. The validation year had only 34 trades.

