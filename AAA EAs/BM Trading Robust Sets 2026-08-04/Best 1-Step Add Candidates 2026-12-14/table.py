"""Tables for study.py: each lane added alone to BASE (current minus Selective) vs CUR (current) and BASE, guarded FTMO 1-Step challenge 0.5%. Writes TABLE.json / TABLE.md."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
J = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))  # noqa: E731
lanes = J(H / 'LANES.json'); names = lanes['names']


def ch(p):
    d = J(p); m = d['mc']; a = d['hist']['all']
    return dict(p30=m['pass_30'], p60=m['pass_60'], p90=m['pass_90'], p180=m['pass_180'], lost=m['breach'], med=m['median_days'],
                h60=a['pass_60'], h180=a['pass_180'], hlost=a['breach'], dev180=d['hist']['dev']['pass_180'], oos180=d['hist']['oos']['pass_180'])


rows = {'CURRENT (12, as installed)': ch(B / 'Best 1-Step Audit Fixes 2026-12-11/F1P-A12-0.50.json'),
        'BASE = current minus Selective (11)': ch(B / 'Best 1-Step Roster Cut 2026-12-14/F1P-C11-0.50.json')}
if (H / 'F1P-ADD3-0.50.json').exists(): rows['BASE + FOMC gold + Turnaround Tue + ORB VP (14)'] = ch(H / 'F1P-ADD3-0.50.json')
base = rows['BASE = current minus Selective (11)']; cand = []
for p in sorted(H.glob('F1P-X_*-0.50.json')):
    k = p.name[len('F1P-X_'):-len('-0.50.json')]; ea = names.get(k, k); r = ch(p); r.update(lanes['lanes'][ea])
    r['d180'] = round(100 * (r['p180'] - base['p180']), 1); r['d60'] = round(100 * (r['p60'] - base['p60']), 1); r['dlost'] = round(100 * (r['lost'] - base['lost']), 1)
    r['candidate'] = r['d180'] >= -1.0 and r['dlost'] <= 1.0 and r['d60'] >= 0
    rows['+ ' + ea] = r; cand.append(ea) if r['candidate'] else None
(H / 'TABLE.json').write_text(json.dumps(dict(rows=rows, candidates=cand), indent=1), encoding='utf-8')
pc = lambda v: f'{100 * v:.1f}%' if isinstance(v, (int, float)) else '-'  # noqa: E731
L = ['| Version | Trades/month (lane) | Lane R 5y | Lane PF | MC pass <=30 / 60 / 90 / 180 d | MC lost | MC median days | History pass <=180 d | vs BASE 60 / 180 / lost | Candidate |',
     '|---|---|---|---|---|---|---|---|---|---|']
for k, r in sorted(rows.items(), key=lambda kv: (not kv[0].startswith(('CUR', 'BASE')), -kv[1].get('d180', 99), -kv[1].get('d60', 0))):
    L.append(f"| {k} | {r.get('per_month', '')} | {r.get('r', '')} | {r.get('pf', '')} | {pc(r['p30'])} / {pc(r['p60'])} / {pc(r['p90'])} / {pc(r['p180'])} | {pc(r['lost'])} | "
             f"{r['med']} | {pc(r['h180'])} | {r.get('d60', '')} / {r.get('d180', '')} / {r.get('dlost', '')} | {'YES' if r.get('candidate') else ''} |")
(H / 'TABLE.md').write_text('\n'.join(L) + '\n', encoding='utf-8'); print('\n'.join(L)); print('candidates', cand)
