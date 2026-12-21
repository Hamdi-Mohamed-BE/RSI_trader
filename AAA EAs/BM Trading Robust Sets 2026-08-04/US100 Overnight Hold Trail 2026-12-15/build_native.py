"""Profile streams with the NATIVE MT5 ONB overnight run (native/NEW) replacing the installed ONB lane; every other EA unchanged.
The lane is built exactly as Best 1-Step 13 Since 2019 2026-12-15/build.py builds every lane (report deals, 1R = the entry order's SL, 5-minute marks,
profile weekend / holiday flat). Writes INPUTS-F13N.json (funded 13), INPUTS-C13N.json (challenge 12), INPUTS-C13NNG.json, LANE_NATIVE.json
(per trade R + cost R for robust.py mc) and a replay-vs-native comparison.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import importlib.util, json, sys
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def main():
    M = load('b13', S13 / 'build.py'); M.H = H; M.NAME['NEW'] = 'overnight-bias-orb'
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = M.bars()
    lane, st, med = M.lane('NEW', W, BR)
    d = json.loads((S13 / 'INPUTS-F13.json').read_text(encoding='utf-8'))
    old = [c for c in d['candidates'] if c['ea'] == 'overnight-bias-orb']
    out = sorted([c for c in d['candidates'] if c['ea'] != 'overnight-bias-orb'] + lane, key=lambda c: (c['op'], c['ea']))
    R = M.R; seg = [('dev', '2019-07-16', '2023-12-15'), ('val', '2023-12-15', '2024-12-15'), ('oos', '2024-12-15', '2026-12-16')]
    from datetime import datetime, timezone
    def ep(s): return datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()
    def summ(cs):
        r = [R(c) for c in cs]; o = dict(trades=len(r), R=round(sum(r), 1), PF=round(sum(x for x in r if x > 0) / -sum(x for x in r if x < 0), 3),
                                         win=round(100 * sum(x > 0 for x in r) / len(r), 1))
        for n, a, b in seg:
            x = [R(c) for c in cs if ep(a) <= c['op'] < ep(b)]; o[n] = dict(trades=len(x), R=round(sum(x), 1))
        o['held_overnight'] = sum(1 for c in cs if c['cl'] and c['cl'] // 86400 > c['op'] // 86400); return o
    cmp = dict(installed=summ(old), native_overnight=summ(lane), transform=st)
    rep = json.loads((H / 'PICK.json').read_text())['ONB']['best']; cmp['replay_pick'] = {n: rep[n] for n in ('dev', 'val', 'oos')}
    print(json.dumps(cmp, indent=1))
    trades = [dict(op=c['op'], cl=c['cl'], R=R(c), cost_R=-(c['unit_commission'] + c['unit_swap']) / c['unit_risk']) for c in lane]
    (H / 'LANE_NATIVE.json').write_text(json.dumps(dict(compare=cmp, first_op=min(c['op'] for c in lane), last_op=max(c['op'] for c in lane), trades=trades), indent=1))
    meta = {k: v for k, v in d.items() if k != 'candidates'}; meta['_note'] = d['_note'] + '; ONB = native overnight run (US100 Overnight Hold Trail 2026-12-15/native/NEW)'
    fo = [c for c in out if c['ea'] != 'rel-strength']
    for name, cs in (('F13N', out), ('C13N', fo), ('C13NNG', fo)):
        (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(meta, candidates=cs), separators=(',', ':')), encoding='utf-8')


if __name__ == '__main__': main()
