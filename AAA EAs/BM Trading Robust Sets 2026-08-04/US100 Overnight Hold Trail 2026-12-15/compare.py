"""Current 13-EA profile vs the same profile with the RS + Selective V3 trail versions (FTMO 1-Step, $100k, 0.5%, same engines / MC seed). Writes FTMO_COMPARE.json."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; BASE = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
PAIRS = [('Challenge, guard (12 EAs)', BASE / 'F1P-C13-0.50.json', H / 'F1P-C13T-0.50.json'),
         ('Challenge, no guard', BASE / 'F1P-C13NG-0.50.json', H / 'F1P-C13TNG-0.50.json'),
         ('Funded, 13 EAs (with RS)', BASE / 'F1F-F13-0.50-REINSTALL.json', H / 'F1F-F13T-0.50-REINSTALL.json'),
         ('Funded, 12 EAs (no RS)', BASE / 'F1F-C13-0.50-REINSTALL.json', H / 'F1F-C13T-0.50-REINSTALL.json'),
         ('ONB overnight: challenge, guard', BASE / 'F1P-C13-0.50.json', H / 'F1P-C13O-0.50.json'),
         ('ONB overnight: challenge, no guard', BASE / 'F1P-C13NG-0.50.json', H / 'F1P-C13ONG-0.50.json'),
         ('ONB overnight: funded, 13 EAs', BASE / 'F1F-F13-0.50-REINSTALL.json', H / 'F1F-F13O-0.50-REINSTALL.json'),
         ('ONB overnight + MOM A (same day): challenge, guard', BASE / 'F1P-C13-0.50.json', H / 'F1P-C13OM-0.50.json'),
         ('ONB overnight + MOM A (same day): challenge, no guard', BASE / 'F1P-C13NG-0.50.json', H / 'F1P-C13OMNG-0.50.json'),
         ('ONB overnight + MOM A (same day): funded, 13 EAs', BASE / 'F1F-F13-0.50-REINSTALL.json', H / 'F1F-F13OM-0.50-REINSTALL.json'),
         ('ONB overnight + MOM B (overnight): challenge, guard', BASE / 'F1P-C13-0.50.json', H / 'F1P-C13OMN-0.50.json'),
         ('ONB overnight + MOM B (overnight): challenge, no guard', BASE / 'F1P-C13NG-0.50.json', H / 'F1P-C13OMNNG-0.50.json'),
         ('ONB overnight + MOM B (overnight): funded, 13 EAs', BASE / 'F1F-F13-0.50-REINSTALL.json', H / 'F1F-F13OMN-0.50-REINSTALL.json'),
         ('ONB native MT5 overnight: challenge, guard', BASE / 'F1P-C13-0.50.json', H / 'F1P-C13N-0.50.json'),
         ('ONB native MT5 overnight: challenge, no guard', BASE / 'F1P-C13NG-0.50.json', H / 'F1P-C13NNG-0.50.json'),
         ('ONB native MT5 overnight: funded, 13 EAs', BASE / 'F1F-F13-0.50-REINSTALL.json', H / 'F1F-F13N-0.50-REINSTALL.json')]
out = {}
for label, a, b in PAIRS:
    if not b.exists(): print('missing', b.name); continue
    A, Bv = json.loads(a.read_text()), json.loads(b.read_text()); out[label] = {}
    if 'F1P' in a.name:
        keys = ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days', 'median_trades')
        for src in ('mc',) + tuple(f'hist.{s}' for s in ('dev', 'val', 'oos', 'all')):
            x = A['mc'] if src == 'mc' else A['hist'][src.split('.')[1]]; y = Bv['mc'] if src == 'mc' else Bv['hist'][src.split('.')[1]]
            out[label][src] = {k: [x[k], y[k]] for k in keys}
    else:
        keys = ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m', 'median_days_to_end',
                'trades_per_month_alive_median', 'trades_per_weekday_alive_median', 'first_payout_share')
        out[label]['mc'] = {k: [A['mc'].get(k), Bv['mc'].get(k)] for k in keys}
        out[label]['hist'] = {k: [A['hist'].get(k), Bv['hist'].get(k)] for k in keys if k in A['hist']}
    print('==', label)
    for src, d in out[label].items(): print('  ', src, {k: v for k, v in d.items()})
(H / 'FTMO_COMPARE.json').write_text(json.dumps(out, indent=1))
