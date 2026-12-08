#!/bin/bash
# 2026-12-08 owner: FTMO results with NO GUARD for the final roster. Nasdaq 5M factor 1 (no-guard always 0.5% of balance). Engine Multi Firm sim_crb.py.
cd "$(dirname "$0")/../Multi Firm Funded 2026-11-17"
for v in _B1F13 _B1F14; do for a in "days" "run" "run 0.05"; do VARIANT=$v uv run --with numba --with numpy --with pandas python sim_crb.py $a > "../Best 1-Step Final 13 2026-12-08/nog$v-${a// /_}.log" 2>&1 || echo FAIL $v $a; done; done; echo SIM DONE
