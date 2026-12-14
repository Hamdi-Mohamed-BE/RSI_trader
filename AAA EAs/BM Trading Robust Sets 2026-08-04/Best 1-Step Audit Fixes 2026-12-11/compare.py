"""CoTrader audit 2026-12-11 step 8: old (Best 1-Step Final 13 2026-12-08: F13 challenge / F14 funded, Asia in) vs new (A12 challenge / A13 funded, Asia out)
FTMO 1-Step sims, $100k, 0.5%, same engines. Writes RESULTS.json. In-sample."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; F = B / 'Best 1-Step Final 13 2026-12-08'; M = B / 'Multi Firm Funded 2026-11-17'
J = lambda p: json.loads(Path(p).read_text())
def ch(d, w): x = d['mc'] if w == 'mc' else d['hist'][w]; return {k: x[k] for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days', 'median_trades')}
def fu(d, w): x = d[w]; return {k: x.get(k) for k in ('ended_by_12m', 'ended_by_36m', 'median_days_to_end', 'monthly_income_while_alive_median', 'income_total_median', 'income_total_mean')} | {'breach_ends': x['ends'].get('breach', 0), 'n': x['n']}
out = dict(guarded_challenge={}, guarded_funded={}, noguard={})
for lab, f in (('old 13 (Asia in)', F / 'F1P-F13-0.50.json'), ('new 12 (Asia out)', H / 'F1P-A12-0.50.json'), ('new 13 incl. RS', H / 'F1P-A13-0.50.json')):
    d = J(f); out['guarded_challenge'][lab] = {w: ch(d, w) for w in ('mc', 'all', 'dev', 'val', 'oos')}
for lab, f in (('old 14 (Asia in, + RS)', F / 'F1F-F14-0.50-REINSTALL.json'), ('new 13 (Asia out, + RS)', H / 'F1F-A13-0.50-REINSTALL.json'), ('new 12 (no RS)', H / 'F1F-A12-0.50-REINSTALL.json')):
    d = J(f); out['guarded_funded'][lab] = {w: fu(d, w) for w in ('mc', 'hist')}
for lab, f in (('old 13', M / 'TYPES_B1F13.json'), ('new 12', M / 'TYPES_B1A12.json'), ('old 13 +0.05R', M / 'TYPES_B1F13_cost0.05.json'), ('new 12 +0.05R', M / 'TYPES_B1A12_cost0.05.json')):
    d = J(f); out['noguard'][lab] = {k: {w: {kk: d[k][w][kk] for kk in ('monthly_median', 'monthly_mean', 'buys_mean', 'breaches_funded_mean', 'breaches_challenge_mean', 'loss_36m')} for w in ('mc', 'hist')} for k in ('FTMO_1S@0.25', 'FTMO_1S@0.4', 'FTMO_1S@0.5', 'FTMO_2S@0.5', 'FTMO_2S@0.75')}
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
