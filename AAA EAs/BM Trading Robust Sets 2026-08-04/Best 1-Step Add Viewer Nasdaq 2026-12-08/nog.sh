#!/bin/bash
# no-guard reference (Multi Firm sim_crb.py): days, run, run 0.05 for B1S13_NX / B1S13_NM (base = B1S12_GT, identical stream, already run)
cd "$(dirname "$0")/../Multi Firm Funded 2026-11-17"
for v in _B1S13_NX _B1S13_NM; do for a in "days" "run" "run 0.05"; do VARIANT=$v uv run --with numba --with numpy --with pandas python sim_crb.py $a > /dev/null || echo FAIL $v $a; done; done; echo SIM DONE
