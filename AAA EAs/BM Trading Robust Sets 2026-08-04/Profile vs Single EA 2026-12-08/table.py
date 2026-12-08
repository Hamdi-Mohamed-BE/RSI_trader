"""TYPES_*.json -> RESULTS.json + TABLES.md (MC rows). Trades / month and / day from the 2021-10-07 -> 2026-10-06 stream (60 months, 1,826 days)."""
import json, glob
out = {}; lines = []
for f in sorted(glob.glob('TYPES_*.json')):
    n = f[6:-5]; d = json.load(open(f)); days = json.load(open(f'DAYS_{n}.json')); out[n] = dict(trades=days['trades'], total_r=days['total_r'], types=d)
hdr = '| EA | Account @ risk | Trades | /month | /day | R (5y) | Funded <= 60 d | <= 180 d | Median days to funded | Attempts | Net $/month median (36 m) | mean | 36 m total p10 | Lose money over 36 m | Payouts (36 m) | Funded breaches | Never funded |'
lines += [hdr, '|' + '---|' * hdr.count('|')[:-1] if False else '|' + '---|' * (hdr.count('|') - 1)]
for n, v in out.items():
    for k, t in v['types'].items():
        m = t['mc']; lines.append(f"| {n} | {k} | {v['trades']} | {v['trades']/60:.1f} | {v['trades']/1826:.2f} | {v['total_r']:.0f} | {m['funded_within']['60']}% | {m['funded_within']['180']}% | {m['first_funded_day_median']} | {m['attempts_to_first_funded_mean']} | {m['monthly_median']:,.0f} | {m['monthly_mean']:,.0f} | {m['total_p10']:,.0f} | {m['loss_36m']}% | {m['payouts_mean']} | {m['breaches_funded_mean']} | {m['never_funded']}% |")
open('TABLES.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n'); json.dump(out, open('RESULTS.json', 'w'), indent=1); print(len(lines))
