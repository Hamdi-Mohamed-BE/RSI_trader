#!/bin/bash
# no-guard reference (Multi Firm sim_crb.py): days, run, run 0.05 for B1S12_RS (B1S12 base done in the Noise Area study)
cd "$(dirname "$0")/../Multi Firm Funded 2026-11-17"
for a in "days" "run" "run 0.05"; do VARIANT=_B1S12_RS uv run --with numba --with numpy --with pandas python sim_crb.py $a > /dev/null || echo FAIL $a; done; echo SIM DONE B1S12_RS
