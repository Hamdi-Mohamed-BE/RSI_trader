import sys, runner, make_ea
c0 = dict(make_ea.B0); c1 = dict(c0, wf=0); c2 = dict(c0, di=0)
r = runner.batch('smoke', [c0, c1, c2], model=1, start='2026-10-01', end='2026-12-15')
for x in r: print(x['index'], len(x['trades']), round(sum(t['R'] for t in x['trades']), 2), x['native']['fail_entry'], x['native']['fail_close'])
