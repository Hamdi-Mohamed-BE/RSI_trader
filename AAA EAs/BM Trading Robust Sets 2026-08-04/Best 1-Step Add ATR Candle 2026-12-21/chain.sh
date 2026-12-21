#!/bin/bash
# waits for the first chain (ATR controls, RSI VWAP and Donchian sims), then runs the ATR Candle profile sims and their table.
R="/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/BM Trading Robust Sets 2026-08-04"; D="$R/Best 1-Step Add ATR Candle 2026-12-21"
until grep -q "chain done" "$R/XAU ATR Candle Breakout Raw 2026-12-21/chain.log" 2>/dev/null; do sleep 60; done
cd "$R/../EA store"; uv run --with numpy --with pandas python "$D/study.py" sims 9 > "$D/sims.log" 2>&1; uv run python "$D/table.py" > "$D/table.log" 2>&1; echo "chain done $(date)"
