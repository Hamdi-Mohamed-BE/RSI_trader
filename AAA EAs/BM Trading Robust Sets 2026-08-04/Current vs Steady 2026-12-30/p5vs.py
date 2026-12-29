"""P5 build vs installed Steady: blocked R + R changes per EA (from P3_DETAIL / P5_DETAIL, 2022 path and 2026 path) -> P5_VS_STEADY.png / .json"""
import json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d0 = json.load(open('P3_DETAIL.json'))['paths']['P0 installed']; d5 = json.load(open('P5_DETAIL.json'))['paths']['P5 close lower-ranked winners > 0.5R']
NAME = {'viewer-ndq-nx': 'NEB', 'overnight-bias-orb': 'ONB', 'twin-mom': 'Morning Mom', 'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'nq-box-b2': 'NQ Box B2',
        'orb-volume-profile-volume-confirmed': 'ORB VP VC', 'us100-selective-orb-v3': 'Selective V3', 'range-breakout-gold': 'Range Breakout', 'donchian-scalper-xau': 'Donchian',
        'xau-rsi-vwap': 'RSI VWAP', 'usdjpy-london-open-momentum': 'USDJPY London', 'gold-breakout-ql-a': 'Gold Breakout', 'btc-gold-breakout-ql': 'BTC Breakout', 'usdjpy-gotobi': 'Gotobi'}
out = {}
fig, ax = plt.subplots(2, 2, figsize=(16, 11))
for col, p in enumerate(('from2022', 'from2026')):
    b0, b5, pr = d0[p]['blocked']['per_ea'], d5[p]['blocked']['per_ea'], d5[p]['prio']
    eas = sorted(set(b0) | set(b5) | set(pr['closed_by_ea']) | set(pr['new_entries_by_ea']), key=lambda e: -b0.get(e, {}).get('R', 0))
    rows = []
    for e in eas:
        c = pr['closed_by_ea'].get(e, {}); n = pr['new_entries_by_ea'].get(e, {})
        rows.append(dict(ea=NAME.get(e, e), blocked_P0=b0.get(e, {}).get('blocked', 0), blocked_R_P0=round(b0.get(e, {}).get('R', 0), 1), blocked_P5=b5.get(e, {}).get('blocked', 0),
                         blocked_R_P5=round(b5.get(e, {}).get('R', 0), 1), closed_early=c.get('closed', 0), R_at_close=round(c.get('R_at_close', 0), 1), R_if_held=round(c.get('R_if_held', 0), 1),
                         R_given_up=round(c.get('R_if_held', 0) - c.get('R_at_close', 0), 1), new_trades=n.get('entries', 0), new_R=round(n.get('R', 0), 1)))
    out[p] = dict(rows=rows, P0=d0[p]['trade_stats'], P5=d5[p]['trade_stats'], P0_net=d0[p]['net'], P5_net=d5[p]['net'], P0_blocked=d0[p]['blocked'], P5_blocked={k: v for k, v in d5[p]['blocked'].items() if k != 'per_ea'},
                  given_up=round(sum(r['R_given_up'] for r in rows), 1), new_R=round(sum(r['new_R'] for r in rows), 1))
    out[p]['P0_blocked'] = {k: v for k, v in out[p]['P0_blocked'].items() if k != 'per_ea'}
    y = range(len(rows)); lab = [r['ea'] for r in rows]; h = 0.4
    a = ax[0][col]; a.barh([i - h / 2 for i in y], [r['blocked_R_P0'] for r in rows], h, color='#9aa4b1', label='Steady installed')
    a.barh([i + h / 2 for i in y], [r['blocked_R_P5'] for r in rows], h, color='#2a6fdb', label='P5')
    for i, r in enumerate(rows): a.text(max(r['blocked_R_P0'], r['blocked_R_P5'], 0) + 1, i, f"{r['blocked_P0']} -> {r['blocked_P5']} trades", va='center', fontsize=8, color='#444')
    a.set_yticks(list(y)); a.set_yticklabels(lab); a.invert_yaxis(); a.axvline(0, color='#333', lw=0.8); a.legend(loc='lower right', frameon=False)
    a.set_title(f"{'Path from 2022' if col == 0 else '2026 path'}: R of BLOCKED signals (what they would have made)\nSteady {out[p]['P0_blocked']['total']} blocked {out[p]['P0_blocked']['R']:+.1f}R  ->  P5 {out[p]['P5_blocked']['total']} blocked {out[p]['P5_blocked']['R']:+.1f}R", fontsize=10)
    a.set_xlabel('R')
    a = ax[1][col]; a.barh([i - h / 2 for i in y], [r['new_R'] for r in rows], h, color='#1e9e6a', label='R made by the new trades P5 let in')
    a.barh([i + h / 2 for i in y], [-r['R_given_up'] for r in rows], h, color='#d64545', label='R given up by trades P5 closed early')
    for i, r in enumerate(rows):
        if r['new_trades'] or r['closed_early']: a.text(max(r['new_R'], 0) + 1, i, f"{r['new_trades']} new / {r['closed_early']} closed", va='center', fontsize=8, color='#444')
    a.set_yticks(list(y)); a.set_yticklabels(lab); a.invert_yaxis(); a.axvline(0, color='#333', lw=0.8); a.legend(loc='upper left', bbox_to_anchor=(0, -0.08), ncol=2, frameon=False, fontsize=8)
    s0, s5 = out[p]['P0'], out[p]['P5']
    a.set_title(f"R changes with P5: new trades {out[p]['new_R']:+.1f}R, early closes gave up {out[p]['given_up']:.1f}R\nall trades Steady {s0['trades']} {s0['R']:+.1f}R PF {s0['PF']} -> P5 {s5['trades']} {s5['R']:+.1f}R PF {s5['PF']}; net \\${out[p]["P0_net"]/1e3:.1f}k -> \\${out[p]["P5_net"]/1e3:.1f}k", fontsize=10)
    a.set_xlabel('R')
fig.suptitle('Steady 12 installed vs P5 priority build (guarded FTMO 1-Step $100k 0.5%, FTMO prices, simulation)', fontsize=13); fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig('P5_VS_STEADY.png', dpi=110); json.dump(out, open('P5_VS_STEADY.json', 'w'), indent=1)
for p in out: print(p, out[p]['given_up'], out[p]['new_R'])
