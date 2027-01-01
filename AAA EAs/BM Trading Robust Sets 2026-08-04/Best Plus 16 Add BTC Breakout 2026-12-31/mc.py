"""Owner 2027-01-01: "what is the monte carlo run on the profile". Pipeline stage-6 three-way Monte Carlo (robustness.three_monte_carlo, 1,000 runs, seed 20261104)
on Best Plus 16 as built (SWAP_LONG streams, FTMO prices, 2020-01-01 -> 2026-12-15; 2020-21 part from the OOS stream), every EA at 1R, no guard, trades in close order.
Full sample + one-year horizon (= average trades per year). -> MC.json"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; O = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'; sys.path.insert(0, str(H.parents[1] / 'Calyx Research Pipeline')); import robustness as RB
S0 = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp(); IN = json.loads((O / 'INPUTS-CMP_BP18_IN_SWAP_LONG.json').read_text()); CUT = IN['year_begin_epoch']
C = [c for c in json.loads((O / 'INPUTS-CMP_BP18_OOS_SWAP_LONG.json').read_text())['candidates'] if S0 <= c['op'] < CUT] + IN['candidates']
v = [(c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk'] for c in sorted(C, key=lambda c: c['cl'])]
yrs = (max(c['cl'] for c in C) - S0) / 86400 / 365.25; per_year = round(len(v) / yrs)
out = dict(trades=len(v), per_month=round(len(v) / yrs / 12, 1), per_day=round(len(v) / yrs / 365.25, 2), R=round(sum(v), 1),
           full=RB.three_monte_carlo(v), one_year=RB.three_monte_carlo(v, horizon=per_year), one_year_trades=per_year)
(H / 'MC.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:6000])
