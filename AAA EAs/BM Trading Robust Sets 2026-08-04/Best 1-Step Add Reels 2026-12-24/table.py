"""Results table for Best 1-Step Add Reels 2026-12-24 (CUR row = the frozen numbers of Best 1-Step Add US100 TT 2026-12-24 / Add Donchian S_3WG). Rule in study.py docstring."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; S = json.loads((H / 'STREAMS.json').read_text(encoding='utf-8'))
CUR = dict(p=(17.9, 49.1, 70.5, 90.1), lost=7.1, med=57, inc=4319, tot=103.9, e12=27.8, e36=66.5, ng=(80.2, 19.2))
NAME = dict(ADD_FX='+ EURJPY Monday (1 ATR stop)', ADD_M9='+ gold first M5 candle (1 ATR stop)', ADD_BOX='+ gold London box', ADD_FXM9='+ EURJPY Monday + gold M5', ADD_ALL='+ all three')
rows = ['| | Trades (/month, /day) | R | PF | Closed DD R | Worst day R | Pass <=30/60/90/180 d | Lost | Median d | Funded / 30 d | 3 y median | Ended 12 / 36 m | No guard pass / lost | Rule |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
c = S['profiles']['CUR']
rows.append(f"| CUR (installed 12 EAs) | {c['trades']:,} ({c['per_month']}, {c['per_day']}) | +{c['total_r']}R | {c['pf']} | {c['closed_dd_r']} | {c['worst_day_r']} | {' / '.join(map(str, CUR['p']))}% | {CUR['lost']}% | {CUR['med']} | ${CUR['inc']:,} | ${CUR['tot']}k | {CUR['e12']} / {CUR['e36']}% | {CUR['ng'][0]} / {CUR['ng'][1]}% | - |")
out = {}
for n, lab in NAME.items():
    pf, ff, ng = H / f'F1P-{n}-0.50.json', H / f'F1F-{n}-0.50-REINSTALL.json', H / f'F1P-{n}NG-0.50.json'
    if not (pf.exists() and ff.exists() and ng.exists()): rows.append(f'| {lab} | (sims not finished) |'); continue
    m = json.loads(pf.read_text())['mc']; f = json.loads(ff.read_text())['mc']; g = json.loads(ng.read_text())['mc']; p = S['profiles'][n]
    ok = m['pass_180'] * 100 >= CUR['p'][3] - 1 and m['breach'] * 100 <= CUR['lost'] + 1 and f['income_total_median'] / 1000 > CUR['tot'] * 1.05
    out[n] = dict(pass_180=m['pass_180'], lost=m['breach'], funded_3y_median=f['income_total_median'], passes_rule=ok)
    rows.append(f"| {lab} | {p['trades']:,} ({p['per_month']}, {p['per_day']}) | +{p['total_r']}R | {p['pf']} | {p['closed_dd_r']} | {p['worst_day_r']} | {m['pass_30']*100:.1f} / {m['pass_60']*100:.1f} / {m['pass_90']*100:.1f} / {m['pass_180']*100:.1f}% | "
                f"{m['breach']*100:.1f}% | {m['median_days']:.0f} | ${f['monthly_income_while_alive_median']:,.0f} | ${f['income_total_median']/1000:.1f}k | {f['ended_by_12m']*100:.1f} / {f['ended_by_36m']*100:.1f}% | "
                f"{g['pass_180']*100:.1f} / {g['breach']*100:.1f}% | {'PASS' if ok else 'fail'} |")
L = ['', '| Lane | Trades (/month) | R | PF | Closed DD R | Dev R/DD | Stop-out median R | Daily corr with profile |', '|---|---|---|---|---|---|---|---|']
for k, v in S['lanes'].items(): L.append(f"| {k} | {v['trades']} ({v['per_month']}) | +{v['total_r']}R | {v['pf']} | {v['closed_dd_r']} | {v['dev_r_per_dd']} | {v['stop_median']} | {v['daily_corr_with_profile']} |")
txt = '\n'.join(rows + L) + f"\n\nPicks (frozen dev R/DD rule): {S['picks']}; corr GBPJPY/EURJPY {S['corr_gbpjpy_eurjpy']}, gold M5 / box {S['corr_m9_box']}.\n"
(H / 'TABLE.md').write_text(txt, encoding='utf-8'); (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(txt)
