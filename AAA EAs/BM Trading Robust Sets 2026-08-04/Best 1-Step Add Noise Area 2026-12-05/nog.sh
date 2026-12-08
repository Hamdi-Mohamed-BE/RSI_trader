#!/bin/bash
# no-guard reference (Multi Firm sim_crb.py, as earlier lane studies): days, run, run 0.05 for both streams
cd "$(dirname "$0")/../Multi Firm Funded 2026-11-17"
for v in B1S12 B1S12_NA; do ( for a in "days" "run" "run 0.05"; do VARIANT=_$v uv run --with numba --with numpy --with pandas python sim_crb.py $a > /dev/null || echo FAIL $v $a; done; echo SIM DONE $v ) & done; wait
