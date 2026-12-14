"""CoTrader audit 2026-12-11 steps 2 / 3 / 6: profile streams after the fixes.
Source = Best 1-Step Final 13 2026-12-08/INPUTS-F14.json (the stream the FTMO sims used; Nasdaq 5M R consistent).
The report stream INPUTS_PROFILE_F14.json had every Nasdaq 5M P&L x 4/3 (C3) -> not used any more.
  INPUTS-A12.json  challenge roster: - asia-breakout (C2: fails on the documented UTC session) - rel-strength (H8: funded only)
  INPUTS-A13.json  funded roster:    - asia-breakout (13 EAs incl. Relative Strength)
  INPUTS_PROFILE_A13.json = INPUTS-A13 (report stream)
Check (C3): every EA's median full stop-out must sit in [-1.05R, -0.98R]; Gotobi is reported separately (see CHECK.json)."""
import json, statistics as st
from collections import defaultdict
from pathlib import Path
H = Path(__file__).resolve().parent; F = H.parent / 'Best 1-Step Final 13 2026-12-08'


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def summary(c):
    rs = [R(x) for x in c]; gw = sum(r for r in rs if r > 0); gl = -sum(r for r in rs if r < 0)
    return dict(trades=len(rs), R=round(sum(rs), 1), PF=round(gw / gl, 3))


def stopout_check(c):
    by = defaultdict(list)
    for t in c:
        if t.get('cl') and t.get('sl') is not None and t.get('close_price') is not None and abs(t['close_price'] - t['sl']) <= 1e-5 * abs(t['sl']): by[t['ea']].append(R(t))
    return {k: dict(median_stopout_R=round(st.median(v), 3), n=len(v), ok=-1.05 <= st.median(v) <= -0.98) for k, v in sorted(by.items())}


if __name__ == '__main__':
    src = json.loads((F / 'INPUTS-F14.json').read_text()); meta = {k: v for k, v in src.items() if k != 'candidates'}; cs = src['candidates']
    a13 = [c for c in cs if c['ea'] != 'asia-breakout']; a12 = [c for c in a13 if c['ea'] != 'rel-strength']
    for name, c, note in (('A12', a12, 'challenge roster: F14 - asia-breakout - rel-strength'), ('A13', a13, 'funded roster: F14 - asia-breakout')):
        (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(meta, candidates=c, _note='CoTrader audit 2026-12-11 ' + note), separators=(',', ':')), encoding='utf-8')
    (H / 'INPUTS_PROFILE_A13.json').write_text(json.dumps(dict(meta, candidates=a13, _note='Book stream after the CoTrader audit: INPUTS-F14 minus Asia Breakout; Nasdaq 5M NOT rescaled (C3)'), separators=(',', ':')), encoding='utf-8')
    old = json.loads((F / 'INPUTS_PROFILE_F14.json').read_text())['candidates']
    per = lambda c: {ea: summary([x for x in c if x['ea'] == ea]) for ea in sorted({x['ea'] for x in c})}
    chk = stopout_check(a13)
    out = dict(old_report_stream_13_challenge=summary([c for c in old if c['ea'] != 'rel-strength']), corrected_13_challenge_with_asia=summary([c for c in cs if c['ea'] != 'rel-strength']),
               nasdaq_old_report=summary([c for c in old if c['ea'].startswith('nasdaq-5m')]), nasdaq_corrected=summary([c for c in cs if c['ea'].startswith('nasdaq-5m')]),
               challenge_A12=summary(a12), funded_A13=summary(a13), per_ea_A13=per(a13), stopout_check=chk,
               stopout_fail=[k for k, v in chk.items() if not v['ok']])
    (H / 'CHECK.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({k: v for k, v in out.items() if k != 'per_ea_A13'}, indent=1))
