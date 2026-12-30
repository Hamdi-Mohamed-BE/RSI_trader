"""Owner 2026-12-30: "try same profile with daily version added" (USDJPY Breakout Daily = merged USDJPY range EA, G8 slot; with NYC this is the 'mixed' two-chart version
of Aggressive Top EAs). Daily was left out of the Live Profile by the PLAN rule (daily R correlation 0.69 > 0.50 with USDJPY Breakout NYC). Compare 13 vs 14 EAs:
(1) since 2017 on Exness prices (LANES17 + the Daily 2017-2019 Exness run), (2) the Live Profile 10K engine / rules / MC seeds (study3.py: FIX05, FIX1, DDL = installed 1-3%,
FIX3; history from 2020 and 2024; 3-year MC BASE and STRESS). -> DAILY.json"""
import gzip, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; L10 = B / 'Live Profile 10K 2026-12-29'; UTC = timezone.utc
sys.path.insert(0, str(L10)); import study as S, study2 as S2, lanes as LN  # noqa: E402
S2.VARIANTS = [('FIX05', 1.0), ('FIX1', 1.0), ('DDL', 1.0), ('FIX3', 1.0)]
import build as BL  # noqa: E402  (this folder)


def since2017(old17, daily_old, daily_new):
    out = {}
    for tag, extra in (('13 (Live Profile)', []), ('14 (+ USDJPY Breakout Daily)', daily_old + daily_new)):
        cs = sorted([c for k in old17 for c in old17[k] if c['feed'] == 'exness'] + extra, key=lambda c: c['cl'] or c['op'])
        r = np.array([BL.BD.R(c) for c in cs]); eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)); yrs = {}
        for c in cs: y = datetime.fromtimestamp(c['op'], UTC).year; yrs[y] = round(yrs.get(y, 0) + BL.BD.R(c), 1)
        b = 10000.0; peak = b; mdd = 0.0
        for x in r: b += min(0.01 * b, 2500.0) * x; peak = max(peak, b); mdd = max(mdd, 1 - b / peak)
        m = (datetime(2026, 12, 19, tzinfo=UTC) - datetime(2017, 1, 1, tzinfo=UTC)).days / 30.4375
        out[tag] = dict(trades=len(r), per_month=round(len(r) / m, 1), R=round(float(r.sum()), 1), win=round(100 * float((r > 0).mean()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2),
                        maxDD_R=round(dd, 1), R_per_DD=round(float(r.sum()) / dd, 2), end_10k_1pct_cap2500=round(b), maxDD_pct_1pct_cap2500=round(100 * mdd, 1), years=yrs)
    return out


def main():
    # Daily 2017-2019 lane (Exness), built like build.py
    W = BL.BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BL.bars(); pos0 = BL.BD.positions
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = BL.CANON[p['sym']]
        return P
    BL.BD.positions = positions; k = 'usdjpy-breakout-daily-exness'; BL.BD.NAME = {k: k}; cs, st, _ = BL.BD.lane(k, W, BR)
    for c in cs: c['unit_commission'] -= BL.COM[c['symbol']]; c['feed'] = 'exness'; c['ea'] = 'usdjpy-breakout-daily'
    L17 = json.load(gzip.open(H / 'LANES17.json.gz', 'rt')); L = json.loads(gzip.open(L10 / 'lanes.json.gz', 'rt', encoding='utf-8').read())
    new = L['usdjpy-breakout-daily']
    for c in new: c['feed'] = 'exness'
    out = dict(daily_lane=dict(old_2017_19=dict(trades=len(cs), R=round(sum(BL.BD.R(c) for c in cs), 1)), new_2020_26=dict(trades=len(new), R=round(sum(BL.BD.R(c) for c in new), 1))))
    daily_all = sorted(cs + new, key=lambda c: c['cl'] or c['op']); r = np.array([BL.BD.R(c) for c in daily_all]); e = np.cumsum(r)
    yrs = {}
    for c in daily_all: y = datetime.fromtimestamp(c['op'], UTC).year; yrs[y] = round(yrs.get(y, 0) + BL.BD.R(c), 1)
    out['daily_alone'] = dict(trades=len(r), R=round(float(r.sum()), 1), win=round(100 * float((r > 0).mean()), 1), PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2),
                              maxDD_R=round(float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e)), 1), ret_comp_1pct=round(100 * float(np.prod(1 + 0.01 * r) - 1), 1), years=yrs)
    # daily correlation with NYC (Exness, by day)
    def daily(cs):
        d = {}
        for c in cs: k2 = datetime.fromtimestamp(c['cl'] or c['op'], UTC).date(); d[k2] = d.get(k2, 0) + BL.BD.R(c)
        return d
    a, b = daily(daily_all), daily([c for c in L17['usdjpy-breakout-nyc'] if c['feed'] == 'exness']); ks = sorted(set(a) | set(b))
    out['corr_daily_vs_nyc'] = round(float(np.corrcoef([a.get(x, 0) for x in ks], [b.get(x, 0) for x in ks])[0, 1]), 3)
    out['since_2017_exness'] = since2017(L17, cs, new)
    SEL = json.loads((L10 / 'SELECTION.json').read_text()); base = SEL['chosen'] + ['nasdaq-5m-candle-momentum']
    tier = dict(SEL['tier'], **{'nasdaq-5m-candle-momentum': 0.01, 'usdjpy-breakout-daily': 0.01})
    for tag, roster in (('13 (Live Profile)', base), ('14 (+ USDJPY Breakout Daily)', base + ['usdjpy-breakout-daily'])):
        cands = sorted([c for k2 in roster for c in L[k2] if S.T0 <= c['op'] < S.T1], key=lambda c: c['op']); cl = sorted(cands, key=lambda c: c['cl'] or c['op'])
        o = out[tag] = dict(R_2020=LN.stats(cl, S.T0, S.T1), R_2024=LN.stats(cl, S.T24, S.T1), history={}, mc={})
        for t0, ht in ((S.T0, 'from_2020'), (S.T24, 'from_2024')):
            for s, sc in S2.VARIANTS:
                _, rr = S2.hist(cands, tier, t0, s, sc); o['history'][f'{ht} {s}'] = dict(final=round(rr[0]), max_eq_dd=round(rr[1], 4), low_equity=round(rr[2]), max_bal_dd=round(rr[3], 4), trades=rr[4])
        for weeks, stress, key in ((156, False, 'w156 BASE'), (156, True, 'w156 STRESS')):
            o['mc'][key] = S2.mc(cands, tier, weeks, stress, S.SEED + weeks + stress)
        print(tag, 'done', flush=True)
    (H / 'DAILY.json').write_text(json.dumps(out, indent=1, default=str)); print(json.dumps({k: v for k, v in out.items() if k in ('daily_lane', 'daily_alone', 'corr_daily_vs_nyc', 'since_2017_exness')}, indent=1, default=str))


if __name__ == '__main__': main()
