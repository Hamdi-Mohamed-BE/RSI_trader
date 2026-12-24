"""Reels Batch 2026-12-23 raw replays on Dukascopy real-tick M1 bid/ask bars (bars.py), 2020-01-01 -> 2026-12-19 (the tester treats Fridays as closed for gold / US indices
this week, so no native runs). Costs: Dukascopy bid/ask spread (entry/exit at ask or bid) + Exness commission (USTEC $0.62 per lot round trip = 0.62 pt, XAUUSD $5.50 per
100 oz) + Exness swap on longs held at the 00:00 UTC rollover (USTEC -$6.20 / lot, XAUUSD -$47.58 / lot; Wednesday night x3; shorts 0), measured from our Exness ledgers.
Stops / targets checked on M1 bars, stop first when both are inside one bar; gaps fill at the bar open.
  NQBOX      reel DfvH89vKJUW: box = high / low 09:00-09:30 NY; first M5 close outside the box 09:35..10:30 -> enter next minute; stop other side of the box, target 3R, close 16:00 NY (13:00 on early-close days; NYSE holidays skipped)
  NQBOX_TR   + 15-minute SMA50 > SMA200 for longs, < for shorts (last closed 15m bar)
  GNIGHT     reel DhDX2sAxKUq: XAUUSD buy 13:30 NY every weekday, sell 08:20 NY the next trading day, no stop; 1R = 1% of the entry price (1x notional)
  GH4        reel DhQDuhXu_as: XAUUSD H4 (UTC bars) close > previous H4 high -> buy next H4 open; stop at the signal candle low, target 4R; one position at a time
python replay.py [names]"""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; NY = ZoneInfo('America/New_York'); END = datetime(2026, 12, 19, tzinfo=timezone.utc).timestamp()
SPEC = dict(USTEC=dict(com=0.62, swap=6.20), XAUUSD=dict(com=0.055, swap=0.4758))   # per 1 unit of price move x 1 lot-unit (USTEC 1 contract, XAU per oz)


def bars(sym):
    m = np.load(H / 'bars' / f'{sym}_m1.npy'); m = m[m[:, 0] < END]; return m


def nights(o, c):
    n = 0; d = datetime.fromtimestamp(o, timezone.utc).date(); e = datetime.fromtimestamp(c, timezone.utc).date()
    while d < e:
        d += timedelta(days=1); n += 3 if d.weekday() == 3 else (0 if d.weekday() in (5, 6) else 1)
    return n


def manage(m, i, side, entry, sl, tp, t_exit):
    """walk M1 bars from i; returns exit price, exit time, reason"""
    for j in range(i, len(m)):
        t = m[j, 0]
        if t >= t_exit: return (m[j, 1] if side > 0 else m[j, 5]), t, 'time'
        if side > 0:
            o, hi, lo = m[j, 1], m[j, 2], m[j, 3]
            if sl is not None and lo <= sl: return (min(o, sl)), t, 'stop'
            if tp is not None and hi >= tp: return (max(o, tp) if o > tp else tp), t, 'target'
        else:
            o, hi, lo = m[j, 5], m[j, 6], m[j, 7]
            if sl is not None and hi >= sl: return (max(o, sl)), t, 'stop'
            if tp is not None and lo <= tp: return (min(o, tp) if o < tp else tp), t, 'target'
    return (m[-1, 4] if side > 0 else m[-1, 8]), m[-1, 0], 'end'


def trade(sym, side, entry, ex, o, c, risk, why):
    gross = side * (ex - entry); com = SPEC[sym]['com']; sw = -SPEC[sym]['swap'] * nights(o, c) if side > 0 else 0.0
    return dict(o=o, c=c, side=side, r=(gross - com + sw) / risk, gross_r=gross / risk, cost_r=(com - sw) / risk, why=why)


def ny_ts(d, hh, mm): return datetime(d.year, d.month, d.day, hh, mm, tzinfo=NY).timestamp()


import holidays
HOL = holidays.NYSE(years=range(2019, 2028))


def early_close(d):
    import calendar
    thanks = [x for x in HOL if x.year == d.year and x.month == 11]
    if thanks and d == max(thanks) + timedelta(days=1): return True
    if d.month == 12 and d.day == 24: return True
    return d.month == 7 and d.day == 3 and d not in HOL


def nqbox(trend):
    m = bars('USTEC'); t = m[:, 0]; out = []
    if trend:
        k = (t // 900).astype(np.int64); i0 = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; c15 = m[np.r_[i0[1:], len(k)] - 1, 4]; t15 = k[i0] * 900 + 900   # close time
        cs = np.cumsum(np.r_[0, c15]); s50 = np.full(len(c15), np.nan); s200 = np.full(len(c15), np.nan)
        s50[49:] = (cs[50:] - cs[:-50]) / 50; s200[199:] = (cs[200:] - cs[:-200]) / 200
    d = datetime(2020, 1, 2).date()
    while d < datetime(2026, 12, 19).date():
        if d.weekday() < 5 and d not in HOL:
            cl_t = ny_ts(d, 13, 0) if early_close(d) else ny_ts(d, 16, 0)
            a, b = np.searchsorted(t, ny_ts(d, 9, 0)), np.searchsorted(t, ny_ts(d, 9, 30))
            if b - a >= 20:
                hi, lo = m[a:b, 2].max(), m[a:b, 3].min(); sig = None
                for close_min in range(35, 91, 5):
                    tc = ny_ts(d, 9, 30) + (close_min - 30) * 60; j = np.searchsorted(t, tc) - 1   # last M1 bar of the M5 bar
                    if j < b or t[j] < tc - 300: continue
                    cl = m[j, 4]
                    if cl > hi or cl < lo: sig = (1 if cl > hi else -1, j + 1); break
                if sig and sig[1] < len(m) and t[sig[1]] < cl_t:
                    side, i = sig; ok = True
                    if trend:
                        q = np.searchsorted(t15, t[i], 'right') - 1; ok = not np.isnan(s200[q]) and ((s50[q] > s200[q]) if side > 0 else (s50[q] < s200[q]))
                    if ok:
                        entry = m[i, 5] if side > 0 else m[i, 1]; sl = lo if side > 0 else hi; risk = abs(entry - sl)
                        if (side > 0 and entry > sl) or (side < 0 and entry < sl):
                            tp = entry + side * 3 * risk; ex, tx, why = manage(m, i + 0, side, entry, sl, tp, cl_t)
                            out.append(trade('USTEC', side, entry, ex, t[i], tx, risk, why))
        d += timedelta(days=1)
    return out


def gnight():
    m = bars('XAUUSD'); t = m[:, 0]; out = []; d = datetime(2020, 1, 2).date()
    while d < datetime(2026, 12, 18).date():
        if d.weekday() < 5:
            i = np.searchsorted(t, ny_ts(d, 13, 30))
            if i < len(m) and t[i] < ny_ts(d, 13, 35):
                nd = d + timedelta(days=1)
                while nd.weekday() >= 5: nd += timedelta(days=1)
                j = np.searchsorted(t, ny_ts(nd, 8, 20))
                if j < len(m) and t[j] < ny_ts(nd, 12, 0):
                    entry = m[i, 5]; ex = m[j, 1]; out.append(trade('XAUUSD', 1, entry, ex, t[i], t[j], 0.01 * entry, 'time'))
        d += timedelta(days=1)
    return out


def gh4():
    m = bars('XAUUSD'); t = m[:, 0]; k = (t // 14400).astype(np.int64); i0 = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; e0 = np.r_[i0[1:], len(k)] - 1
    hi = np.maximum.reduceat(m[:, 2], i0); lo = np.minimum.reduceat(m[:, 3], i0); cl = m[e0, 4]; out = []; free = 0
    for q in range(1, len(i0) - 1):
        if t[i0[q + 1]] < free or cl[q] <= hi[q - 1]: continue
        i = i0[q + 1]; entry = m[i, 5]; sl = lo[q]; risk = entry - sl
        if risk <= 0: continue
        ex, tx, why = manage(m, i, 1, entry, sl, entry + 4 * risk, 1e18); out.append(trade('XAUUSD', 1, entry, ex, t[i], tx, risk, why)); free = tx + 1
    return out


def stats(rows, a, b):
    x = [r for r in rows if a <= r['o'] < b]
    if not x: return dict(trades=0)
    R = np.array([r['r'] for r in x]); eq = np.cumsum(R); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (b - a) / 86400 / 30.4375
    days = defaultdict(float)
    for r in x: days[datetime.fromtimestamp(r['c'], timezone.utc).date()] += r['r']
    wd = (b - a) / 86400 * 5 / 7
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / wd, 2), R=round(float(R.sum()), 1), gross_R=round(sum(r['gross_r'] for r in x), 1),
                PF=round(float(R[R > 0].sum() / -R[R < 0].sum()), 2) if (R < 0).any() else None, win=round(100 * float((R > 0).mean()), 1), avg_R=round(float(R.mean()), 3),
                dd_R=round(dd, 1), worst_day_R=round(min(days.values()), 2), costs_R=round(sum(r['cost_r'] for r in x), 1))


def ts(y, mo=1, d=1): return datetime(y, mo, d, tzinfo=timezone.utc).timestamp()


def report(name, rows):
    W = dict(all=(ts(2020), END), dev_2020_23=(ts(2020), ts(2024)), val_2024=(ts(2024), ts(2025)), oos_2025_26=(ts(2025), END), last12m=(ts(2025, 12, 19), END),
             **{str(y): (ts(y), ts(y + 1) if y < 2026 else END) for y in range(2020, 2027)})
    res = {w: stats(rows, a, b) for w, (a, b) in W.items()}; print(name, json.dumps(res['all'])); print('   years', {y: res[y].get('R') for y in map(str, range(2020, 2027))},
                                                                                                    'dev/val/oos', [res[w].get('R') for w in ('dev_2020_23', 'val_2024', 'oos_2025_26')], 'last12m', res['last12m'].get('R'), flush=True)
    return res


if __name__ == '__main__':
    F = dict(NQBOX=lambda: nqbox(False), NQBOX_TR=lambda: nqbox(True), GNIGHT=gnight, GH4=gh4)
    out = json.loads((H / 'RESULTS.json').read_text()) if (H / 'RESULTS.json').exists() else {}
    for n in (sys.argv[1:] or list(F)):
        rows = F[n](); out[n] = report(n, rows); json.dump(rows, open(H / f'trades-{n}.json', 'w'))
        (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
