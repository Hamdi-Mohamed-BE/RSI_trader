#!/bin/bash
# 2026-12-21 owner "sleep when done": wait for the ATR controls + the RSI VWAP and Donchian profile sims, write the tables, then sleep the PC 10 minutes later.
R="/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/BM Trading Robust Sets 2026-08-04"; A="$R/XAU ATR Candle Breakout Raw 2026-12-21"; N="$R/Best 1-Step No RSI VWAP 2026-12-21"; P="$R/Best 1-Step Add Donchian 2026-12-21"
w() { local n=0; until grep -q "$2\|Traceback" "$1" 2>/dev/null || [ $n -ge 360 ]; do sleep 60; n=$((n+1)); done; echo "$(date) $1: $(tail -n 1 "$1")"; }
cd "$R/../EA store"
w "$A/native.log" "NATIVE DONE"; uv run --with numpy python "$A/analyze.py" > "$A/analyze.log" 2>&1; uv run --with numpy --with matplotlib python "$A/finish.py" > "$A/finish.log" 2>&1
w "$N/sims.log" "ALL DONE"; uv run python "$N/table.py" > "$N/table.log" 2>&1
w "$P/sims.log" "ALL DONE"; uv run python "$P/table.py" > "$P/table.log" 2>&1
echo "chain done $(date)"
