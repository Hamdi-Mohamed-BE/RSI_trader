"""2026-12-24 one table for today's guard / Nasdaq trail / Noise Band changes (guarded FTMO 1-Step $100k 0.5%, MC 2,000, sims from 2020-01-01). Prints what exists."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
ROWS = [('Before guard change (installed this morning)', 'Best 1-Step Add Donchian 2026-12-21', 'S_3WG'),
        ('Guard change: only open trades, no per-symbol cap', 'Best 1-Step Active Risk 2026-12-24', 'NOSYM'),
        ('  same, Nasdaq lane from Model 1 data (control)', 'Best 1-Step Nasdaq EMA120 2026-12-24', 'NCUR'),
        ('+ Nasdaq 5M EMA120 trail', 'Best 1-Step Nasdaq EMA120 2026-12-24', 'NE120'),
        ('+ Noise Band replaces Selective ORB (NOW BUILT)', 'Best 1-Step Add Noise Band QL 2026-12-24', 'S_SEL'),
        ('  alt: Noise Band added (13 EAs)', 'Best 1-Step Add Noise Band QL 2026-12-24', 'ADD'),
        ('  alt: instead of Efficiency Breakout', 'Best 1-Step Add Noise Band QL 2026-12-24', 'S_NEB'),
        ('  alt: instead of Morning Momentum', 'Best 1-Step Add Noise Band QL 2026-12-24', 'S_MOM'),
        ('  alt: instead of Overnight Bias ORB', 'Best 1-Step Add Noise Band QL 2026-12-24', 'S_ONB')]
pct = lambda x: f'{100 * x:.1f}%' if x is not None else '-'  # noqa: E731
print('| Version | Pass <=30 d | <=60 d | <=90 d | <=180 d | Failed | Median days | Hist 2020-23 / 2024 / 2025-26 pass <=180 d | No guard pass / failed | Funded $/30 d (median) | First payout day | 3 y total median | Lost by 12 / 36 m |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for lbl, folder, k in ROWS:
    ch = B / folder / f'F1P-{k}-0.50.json'; fu = B / folder / f'F1F-{k}-0.50-REINSTALL.json'; ng = B / folder / f'F1P-{k}NG-0.50.json'
    if not ch.exists(): print(f'| {lbl} | running |'); continue
    c = json.loads(ch.read_text()); m = c['mc']; h = c['hist']
    g = json.loads(ng.read_text())['mc'] if ng.exists() else None
    f = json.loads(fu.read_text())['mc'] if fu.exists() else None
    fs = (f"${f['monthly_income_while_alive_median']:,.0f} | {f['first_payout_day_median']} | ${f['income_total_median'] / 1000:,.1f}k | {pct(f['ended_by_12m'])} / {pct(f['ended_by_36m'])}") if f else 'running | | |'
    print(f"| {lbl} | {pct(m['pass_30'])} | {pct(m['pass_60'])} | {pct(m['pass_90'])} | **{pct(m['pass_180'])}** | {pct(m['breach'])} | {m['median_days']} | {pct(h['dev']['pass_180'])} / {pct(h['val']['pass_180'])} / {pct(h['oos']['pass_180'])} | "
          f"{(pct(g['pass_180']) + ' / ' + pct(g['breach'])) if g else '-'} | {fs} |")
