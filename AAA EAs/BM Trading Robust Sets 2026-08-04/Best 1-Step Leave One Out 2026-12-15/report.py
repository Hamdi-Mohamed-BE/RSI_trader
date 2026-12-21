"""Collect the leave-one-out FTMO sims (RULES.md) into LOO.json and print the table. Baseline = Best 1-Step 13 Since 2019 2026-12-15 F1P-C13 / F1F-C13."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; S13 = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15'
import loo  # noqa: E402  (NAMES; importing also loads the frozen engines module, harmless)
EXTRA = json.loads((H / 'COMBOS.json').read_text()) if (H / 'COMBOS.json').exists() else {}   # name -> list of removed EAs


def load(d, n):
    ch, fu = d / f'F1P-{n}-0.50.json', d / f'F1F-{n}-0.50-REINSTALL.json'
    if not ch.exists() or not fu.exists(): return None
    ch, fu = json.loads(ch.read_text()), json.loads(fu.read_text()); m, h, f = ch['mc'], ch['hist'], fu['mc']
    return dict(ch_mc={k: m[k] for k in ('pass_30', 'pass_60', 'pass_90', 'pass_180', 'breach', 'median_days')},
                ch_hist={s: dict(pass_180=h[s]['pass_180'], breach=h[s]['breach'], n=h[s]['n']) for s in ('all', 'dev', 'val', 'oos')},
                fu_mc={k: f[k] for k in ('monthly_income_while_alive_median', 'income_total_median', 'income_total_mean', 'ended_by_12m', 'ended_by_36m',
                                         'median_days_to_end', 'trades_per_month_alive_median')},
                fu_hist={k: fu['hist'][k] for k in ('monthly_income_while_alive_median', 'income_total_median', 'ended_by_12m')})


def verdict(b, x):
    c = [x['ch_mc']['pass_180'] >= b['ch_mc']['pass_180'] - 0.005, x['ch_mc']['breach'] <= b['ch_mc']['breach'] + 0.005,
         x['fu_mc']['income_total_median'] > b['fu_mc']['income_total_median'], x['fu_mc']['ended_by_12m'] <= b['fu_mc']['ended_by_12m']]
    c += [x['ch_hist'][s]['pass_180'] >= b['ch_hist'][s]['pass_180'] - 0.02 for s in ('all', 'dev', 'oos')]
    return all(c), c


base = load(S13, 'C13'); out = {'baseline': base, 'remove': {}, 'combos': {}}
chk = H / 'F1P-B00-0.50.json'
if chk.exists(): out['baseline_reproduced'] = json.loads(chk.read_text())['mc'] == json.loads((S13 / 'F1P-C13-0.50.json').read_text())['mc']
for n, ea in loo.NAMES.items():
    x = load(H, n)
    if x: ok, c = verdict(base, x); out['remove'][ea] = dict(job=n, ok=ok, checks=c, **x)
for n, eas in EXTRA.items():
    x = load(H, n)
    if x: ok, c = verdict(base, x); out['combos'][n] = dict(removed=eas, ok=ok, checks=c, **x)
(H / 'LOO.json').write_text(json.dumps(out, indent=1))
pc = lambda v: f'{100 * v:5.1f}'
print('baseline reproduced:', out.get('baseline_reproduced'))
print(f"{'without':38s} {'<=60':>5} {'<=180':>5} {'lost':>5} {'med d':>5} | hist180 all/dev/oos | $/mo  3y med  3y mean lost12m | ok")
for lab, x in [('(none = current 12)', base)] + [(k, v) for k, v in out['remove'].items()] + [(k, v) for k, v in out['combos'].items()]:
    m, h, f = x['ch_mc'], x['ch_hist'], x['fu_mc']
    print(f"{lab:38s} {pc(m['pass_60'])} {pc(m['pass_180'])} {pc(m['breach'])} {m['median_days']:5.0f} | {pc(h['all']['pass_180'])} {pc(h['dev']['pass_180'])} {pc(h['oos']['pass_180'])} | "
          f"{f['monthly_income_while_alive_median']:5.0f} {f['income_total_median']:7.0f} {f['income_total_mean']:7.0f} {pc(f['ended_by_12m'])} | {x.get('ok', '')}")
