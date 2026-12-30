import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open('DET3_2026.json')); a0, a3 = d['Steady installed'], d['P5 three only']
eas = sorted(a0['rows'], key=lambda e: -(a3['rows'][e]['R'] - a0['rows'][e]['R'])); y = range(len(eas)); h = 0.4
fig, ax = plt.subplots(1, 2, figsize=(17, 8), gridspec_kw=dict(width_ratios=[1.25, 1]))
a = ax[0]; a.barh([i - h / 2 for i in y], [a0['rows'][e]['R'] for e in eas], h, color='#9aa4b1', label='Steady installed')
a.barh([i + h / 2 for i in y], [a3['rows'][e]['R'] for e in eas], h, color='#1e9e6a', label='P5 three only')
for i, e in enumerate(eas):
    x0, x3 = a0['rows'][e], a3['rows'][e]; dlt = x3['R'] - x0['R']
    note = f"{dlt:+.1f}R | trades {x0['taken']}->{x3['taken']}, blocked {x0['blocked']}->{x3['blocked']}"
    if x3['closed_early']: note += f", closed early {x3['closed_early']}"
    a.text(max(x0['R'], x3['R'], 0) + 1, i, note, va='center', fontsize=8.5, color='#1e7a52' if dlt > 0 else '#b03030')
a.set_yticks(list(y)); a.set_yticklabels(eas); a.invert_yaxis(); a.axvline(0, color='#333', lw=0.8); a.legend(loc='upper right', frameon=False); a.set_xlim(-5, 105)
a.set_xlabel('R in 2026 (closed trades)'); a.set_title('R per EA, 2026 path (sorted by change)', fontsize=11)
a = ax[1]; a.axis('off'); t0, t3 = a0['totals'], a3['totals']
ev = lambda v: '; '.join(f"{e['kind']} {e['start']} -> {e['end'] or 'open'} {e['result']}" for e in v['events'])
rows = [('', 'Steady installed', 'P5 three only'), ('Trades', f"{t0['trades']}", f"{t3['trades']}"), ('Per month / day', f"{t0['per_month']} / {t0['per_day']}", f"{t3['per_month']} / {t3['per_day']}"),
        ('R', f"{t0['R']:+.1f}", f"{t3['R']:+.1f}"), ('Win / PF', f"{t0['win']}% / {t0['PF']}", f"{t3['win']}% / {t3['PF']}"),
        ('Blocked signals (R)', f"{a0['blocked']} ({a0['blocked_R']:+.1f}R)", f"{a3['blocked']} ({a3['blocked_R']:+.1f}R)"), ('Priority closes', '0', f"{a3['closes']}"),
        ('Challenge passed', a0['events'][0]['end'], a3['events'][0]['end']), ('Payouts / paid', f"{a0['payouts']} / \\${a0['paid']:,}", f"{a3['payouts']} / \\${a3['paid']:,}"),
        ('Net after fee', f"\\${a0['net']:,}", f"\\${a3['net']:,}")]
tb = a.table(cellText=[r[1:] for r in rows[1:]], rowLabels=[r[0] for r in rows[1:]], colLabels=rows[0][1:], loc='upper center', cellLoc='center'); tb.auto_set_font_size(False); tb.set_fontsize(10); tb.scale(1, 1.9)
a.set_title('One FTMO 1-Step \\$100k account in 2026 (0.5%, guarded)', fontsize=11)
fig.suptitle('Steady 12 in 2026: installed vs P5 priority for Morning Momentum, ONB, NEB only (simulation, FTMO prices)', fontsize=13); fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig('DET3_2026.png', dpi=110)
