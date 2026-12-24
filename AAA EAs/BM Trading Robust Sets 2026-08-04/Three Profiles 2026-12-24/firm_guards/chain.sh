#!/bin/bash
# waits for the main search to finish PC, then re-runs T5_HS for CUR/PA (new rules) and the final sims
cd "/c/Users/hama101/Desktop/geek/ai trader/AAA EAs/EA store"
G="../BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards"
until grep -q "^PC FN_2S25" "$G/search.log"; do sleep 60; done
for p in CUR PA; do uv run --with numpy --with numba python "$G/search.py" $p T5_HS; done
for p in CUR PA PB PC; do uv run --with numpy --with numba python "$G/final.py" $p; done
echo CHAIN DONE
