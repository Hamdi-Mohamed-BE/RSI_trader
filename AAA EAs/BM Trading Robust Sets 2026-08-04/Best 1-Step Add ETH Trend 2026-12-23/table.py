"""Results table + pick rule (frozen in study.py). CUR row = Best 1-Step Core 7 Plus Stop 2026-12-22 README (same engines / window)."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; S = json.loads((H / 'STREAMS.json').read_text())
CUR = dict(p=(17.9, 49.1, 70.5, 90.1), lost=7.1, med=57, dev=(82.7, 9.4), fm=4304, f3=105.4, l12=27.5, l36=65.3, ng=(83.4, 16.2))
rows = [('CUR', CUR)]
for k in ('ELF3', 'ELS3', 'ELF2', 'ELF4', 'ESW3'):
    try:
        c = json.loads((H / f'F1P-{k}-0.50.json').read_text()); m = c['mc']; d = c['hist']['dev']
        f = json.loads((H / f'F1F-{k}-0.50-REINSTALL.json').read_text())['mc']; n = json.loads((H / f'F1P-{k}NG-0.50.json').read_text())['mc']
    except FileNotFoundError: print(k, 'missing'); continue
    rows.append((k, dict(p=tuple(round(100 * m[x], 1) for x in ('pass_30', 'pass_60', 'pass_90', 'pass_180')), lost=round(100 * m['breach'], 1), med=m['median_days'],
                         dev=(round(100 * d['pass_180'], 1), round(100 * d['breach'], 1)), fm=round(f['monthly_income_while_alive_median']), f3=round(f['income_total_median'] / 1000, 1),
                         l12=round(100 * f['ended_by_12m'], 1), l36=round(100 * f['ended_by_36m'], 1), ng=(round(100 * n['pass_180'], 1), round(100 * n['breach'], 1)))))
L = ['| Profile | R | /month | /day | Closed DD R | Worst day R | Pass <=30/60/90/180 d | Lost | Median d | Dev starts pass / lost | Funded $/mo | 3 y median | Lost 12 / 36 m | No guard pass / lost |', '|' + '---|' * 14]
for k, r in rows:
    a = S['profiles'][k]['all']
    L.append(f"| {k} | {a['total_r']:+.1f} | {a['per_month']} | {a['per_day']} | {a['closed_dd_r']} | {a['worst_day_r']} | {'/'.join(map(str, r['p']))} | {r['lost']}% | {r['med']} | {r['dev'][0]} / {r['dev'][1]}% | ${r['fm']:,} | ${r['f3']}k | {r['l12']} / {r['l36']}% | {r['ng'][0]} / {r['ng'][1]}% |")
ok = [(r['f3'], k) for k, r in rows[1:] if r['p'][3] >= CUR['p'][3] - 1 and r['lost'] <= CUR['lost'] + 0.5]
L.append(''); L.append('Pick rule: ' + (f'qualifying {sorted(ok, reverse=True)} -> pick {max(ok)[1]}' if ok else 'none qualifies -> not worth adding'))
print('\n'.join(L)); (H / 'TABLE.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
