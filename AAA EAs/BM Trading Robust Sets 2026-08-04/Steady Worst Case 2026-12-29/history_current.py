"""CURRENT 12 copy of history.py (stream CUR_NEW, 7/3 ON) -> HISTORY_CUR.json
Real FTMO-price history of the CURRENT Steady (STD_OLD_NAS, 7/3 off), 2022-01-03 -> 2026-12-15.
(1) raw stream at a flat 0.5% = $500 per 1R on $100k (no guard): per year, worst day / week / month, max drawdown and how long, losing streaks;
(2) the guarded FTMO 1-Step $100k account path from 2022-01-03 (challenge -> funded 3 days later -> payout every 30 d; new challenge after a loss): same extremes on the real account.
-> HISTORY.json"""
import json, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; FPD = H.parent / 'Fast Pass 30 Days 2026-12-29'; sys.path.insert(0, str(FPD)); import search as S
UTC = timezone.utc
def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
def extremes(rows, unit):   # rows: (close_ts, usd)
    d = defaultdict(float); w = defaultdict(float); m = defaultdict(float); y = defaultdict(float)
    for t, v in rows:
        x = datetime.fromtimestamp(t, UTC).date(); d[x] += v; w[x - timedelta(days=x.weekday())] += v; m[x.strftime('%Y-%m')] += v; y[x.year] += v
    eq = pk = 0.0; dd = 0.0; dd_start = dd_from = None; long_uw = 0; uw_from = None; worst_dd_dates = None
    for x in sorted(d):
        eq += d[x]
        if eq >= pk: pk = eq; uw_from = None
        else:
            uw_from = uw_from or x; long_uw = max(long_uw, (x - uw_from).days)
            if pk - eq > dd: dd = pk - eq; worst_dd_dates = (str(uw_from), str(x))
    streak = best = 0
    for x in sorted(d):
        streak = streak + 1 if d[x] < 0 else 0; best = max(best, streak)
    f = lambda D, k: [dict(when=str(a), usd=round(b, 0), R=round(b / unit, 1)) for a, b in sorted(D.items(), key=lambda z: z[1])[:k]]
    g = lambda D, k: [dict(when=str(a), usd=round(b, 0), R=round(b / unit, 1)) for a, b in sorted(D.items(), key=lambda z: -z[1])[:k]]
    return dict(worst_days=f(d, 5), best_days=g(d, 3), worst_weeks=f(w, 5), best_weeks=g(w, 3), worst_months=f(m, 5), best_months=g(m, 3),
                max_drawdown_usd=round(dd), max_drawdown_R=round(dd / unit, 1), max_drawdown_dates=worst_dd_dates, longest_under_water_days=long_uw,
                longest_losing_day_streak=best, red_months=sum(1 for v in m.values() if v < 0), months=len(m), red_weeks=sum(1 for v in w.values() if v < 0), weeks=len(w),
                years={k: dict(usd=round(v), R=round(v / unit, 1)) for k, v in sorted(y.items())})
if __name__ == '__main__':
    cs = json.loads((S.SW / 'INPUTS-CUR_NEW.json').read_text())['candidates']; months = (date(2026, 12, 15) - date(2022, 1, 3)).days / 30.4375
    rs = [R(c) for c in cs]; out = dict(raw=dict(trades=len(cs), per_month=round(len(cs) / months, 1), per_day=round(len(cs) / (months * 21.74), 2), R=round(sum(rs), 1),
         PF=round(sum(r for r in rs if r > 0) / -sum(r for r in rs if r < 0), 3), win=round(100 * sum(r > 0 for r in rs) / len(rs), 1),
         worst_trade_R=round(min(rs), 2), losing_trade_streak=max(len(s) for s in ''.join('L' if r < 0 else 'W' for r in rs).split('W')), **extremes([(c['cl'], 500 * R(c)) for c in cs], 500)))
    S.RP.append(("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                 "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['ea'], CURRISK)); bal += net;"))
    import shutil; shutil.copy(S.SW / 'INPUTS-CUR_NEW.json', S.H / 'INPUTS-CUR_NEW.json'); name = 'CUR_NEW'; S.init(name, 0.005, 0.025, 0.025, 0.025, True); FP = S.F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = S.F.VARS['NEW_US2']
    C = 100000; END = FP.pts(date(2026, 12, 15)); FP.TR = []; t = FP.pts(date(2022, 1, 3)); ev = []; pays = []; lows = []
    while t < END:
        k0 = len(FP.TR); FP.PAYS = []; ch = FP.phase(C, True, t, False, END); d = FP.pday(ch['t']) if ch.get('t') else None; ev.append(f"challenge {datetime.fromtimestamp(t, UTC).date()} -> {ch['status']} {d or ''}")
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(d + timedelta(days=1)); continue
        tf = FP.pts(d + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(C, True, tf, True, END); pays += [(str(datetime.fromtimestamp(x, UTC).date()), p) for x, p in FP.PAYS]
        fd = FP.pday(fu['t']) if fu.get('t') else None; ev.append(f"funded {d + timedelta(days=3)} -> {fu['status']} {fd or ''}")
        if fu['status'] != 'breach': break
        t = FP.pts(fd + timedelta(days=1))
    out['guarded_account'] = dict(events=ev, payouts=len(pays), paid=round(sum(p for _, p in pays)), smallest_payout=round(min(p for _, p in pays)) if pays else None,
                                  months_without_payout=None, trades=len(FP.TR), **extremes([(x[0], x[1]) for x in FP.TR], 500))
    pm = {p[0][:7] for p in pays}; allm = sorted({datetime.fromtimestamp(x[0], UTC).strftime('%Y-%m') for x in FP.TR})
    out['guarded_account']['months_without_payout'] = [m for m in allm if m not in pm]
    (H / 'HISTORY_CUR.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
