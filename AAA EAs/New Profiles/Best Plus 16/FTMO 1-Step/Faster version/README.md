# Best Plus 16 - FTMO 1-Step - Faster version

Same 18 EAs and guard rules as the normal one-click BAT. The only change is that the BAT shows the tested stats for each risk level and asks which one to use (Enter = 0.25%).

On the 1-Step, more risk does NOT pass faster. FTMO's 3% daily limit, the 2.5% daily reserve and the best-day rule block the extra trades. A looser open-risk cap was also tested and changed nothing (`FAST1S_OPEN.json`). So 0.25% stays the recommended setting.

Funded: use the normal `..\Best Plus 16 - FTMO FUNDED 0.20 (one click).bat`.

The stats come from `BM Trading Robust Sets 2026-08-04/Best Plus 16 Out Of Sample 2026-12-30/FAST1S.json` (`fast1s.py`).
