"""Raw replay of the monthly 12-month SMA rule (RULES.md). python study.py -> RESULTS.json"""
import json, gzip, glob
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
BARS = dict(USTEC='Index IBS Frequency Raw 2026-12-03', US500='Index IBS Frequency Raw 2026-12-03', US30='Index IBS Frequency Raw 2026-12-03', DE30='Noise Band Raw 2026-11-11',
            UK100='Best 1-Step Since 2019 2026-12-15', XAUUSD='Best 1-Step Since 2019 2026-12-15', USDJPY='Best 1-Step Since 2019 2026-12-15', ETHUSD='Best 1-Step Add ETH Trend 2026-12-23')
BH = dict(USTEC='Noise Band Raw 2026-11-11', US500='Noise Band Raw 2026-11-11', US30='Two EAs UK100 DE30 Raw 2026-11-16', XAUUSD='Donchian Scalper Raw 2026-12-20',
          USDJPY='USDJPY Range Breakouts Raw 2026-12-20', ETHUSD=None)
T0 = int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()); NOT = 10000.0; RU = 100.0


def ts(s): return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def daily(m):
    d = (m[:, 0] // 86400).astype(np.int64); last = np.r_[np.nonzero(np.diff(d))[0], len(d) - 1]; return d[last], m[last, 4]


def swap_rate(sym, m):
    if sym == 'ETHUSD': p = B / 'ETH 30 Day Trend Raw 2026-12-23/native/nw-ETHUSD-BH-all'
    elif BH.get(sym) is None: return None
    else: p = B / BH[sym] / f'buy-hold-native/nw-{sym}-BUYHOLD-all'
    t = json.loads(gzip.open(p / 'trades.json.gz').read())[0]; a, b = ts(t['open_time']), ts(t['close_time'])
    dd, dc = daily(m); sel = (dd * 86400 >= a) & (dd * 86400 < b)
    contract = t['volume'] and abs((t['profit'] if t.get('profit') else 0)) or None
    notional_days = (dc[sel] * t['volume']).sum() * (100 if sym == 'XAUUSD' else 100000 / dc[sel] if sym == 'USDJPY' else 1)  # contract sizes: XAU 100 oz, USDJPY 100k, others 1
    return 0.0 if t['swap'] == 0 else t['swap'] / notional_days * 365  # per $ notional per year


def run(sym, rate):
    m = np.load(B / BARS[sym] / f'bars/{sym}_m1.npy'); t = m[:, 0].astype(np.int64)
    ym = np.array([datetime.fromtimestamp(x, timezone.utc).year * 12 + datetime.fromtimestamp(x, timezone.utc).month - 1 for x in t[::1440]])  # coarse helper
    mon = np.array([(datetime.fromtimestamp(int(x), timezone.utc).year * 12 + datetime.fromtimestamp(int(x), timezone.utc).month - 1) for x in t]) if len(t) < 0 else None
    yr = (t.astype('datetime64[s]').astype('datetime64[M]').astype(np.int64))
    last = np.r_[np.nonzero(np.diff(yr))[0], len(yr) - 1][:-1]  # last bar of each COMPLETE month (current month dropped)
    mc, mt = m[last, 4], t[last]; dec = int(round(-np.log10(np.median(np.diff(np.unique(m[-20000:, 4])))))) if True else 2
    pt = 10.0 ** -dec; sp = m[last, 6] * pt
    sma = np.convolve(mc, np.ones(12) / 12, 'valid'); sig = np.r_[np.zeros(11), (mc[11:] > sma).astype(int)]
    trades, i = [], 0
    while i < len(mc) - 1:
        if sig[i] == 1 and mt[i] >= T0 - 40 * 86400:
            j = i
            while j + 1 < len(mc) - 1 and sig[j + 1] == 1: j += 1
            e, x = mc[i] + sp[i] / 2, mc[j + 1] - sp[j + 1] / 2; days = (mt[j + 1] - mt[i]) / 86400
            gross = NOT * (x - e) / e; sw = (rate or 0) * NOT * (mc[i:j + 2].mean() / e) * days / 365
            trades.append(dict(op=int(mt[i]), cl=int(mt[j + 1]), entry=float(e), exit=float(x), days=round(days, 1), gross_r=gross / RU, swap_r=sw / RU, r=(gross + sw) / RU)); i = j + 1
        else: i += 1
    trades = [x for x in trades if x['op'] >= T0 - 40 * 86400]
    a = np.nonzero(mt >= T0 - 40 * 86400)[0][0]; bh_g = NOT * (mc[-1] - mc[a]) / mc[a]
    dd_b = mc[a:] / np.maximum.accumulate(mc[a:]) - 1
    eq = [0.0]; pk = 0; mdd = 0
    for x in trades: eq.append(eq[-1] + x['r']); pk = max(pk, eq[-1]); mdd = max(mdd, pk - eq[-1])
    # intramonth-free monthly equity DD of the strategy (month-end marks)
    pos = sig[a - 1:-1] if a > 0 else sig[:-1]; rets = np.diff(mc[a - 1:]) / mc[a - 1:-1] if a > 0 else np.diff(mc) / mc[:-1]
    sm = np.cumsum(pos[:len(rets)] * rets * NOT / RU); smdd = float(np.max(np.maximum.accumulate(np.r_[0, sm]) - np.r_[0, sm]))
    months = (mt[-1] - mt[a]) / 86400 / 30.44; wins = [x for x in trades if x['r'] > 0]; gp = sum(x['r'] for x in wins); gl = -sum(x['r'] for x in trades if x['r'] <= 0)
    yrs = {}
    for x in trades: y = datetime.fromtimestamp(x['cl'], timezone.utc).year; yrs[y] = round(yrs.get(y, 0) + x['r'], 1)
    return dict(sym=sym, trades=len(trades), per_month=round(len(trades) / months, 3), per_day=round(len(trades) / months / 21.7, 4), in_market=round(float(pos.mean()), 3),
                r=round(sum(x['r'] for x in trades), 1), gross_r=round(sum(x['gross_r'] for x in trades), 1), swap_r=round(sum(x['swap_r'] for x in trades), 1),
                pf=round(gp / gl, 2) if gl else None, win=round(100 * len(wins) / max(1, len(trades)), 1), closed_dd_r=round(mdd, 1), monthend_dd_r_gross=round(smdd, 1),
                swap_rate_per_year=None if rate is None else round(rate, 4), bh_gross_r=round(bh_g / RU, 1), bh_swap_r=round((rate or 0) * NOT * float(np.mean(mc[a:] / mc[a])) * months * 30.44 / 365 / RU, 1),
                bh_monthend_dd_pct=round(float(-dd_b.min() * 100), 1), years=yrs, first=datetime.fromtimestamp(int(mt[a]), timezone.utc).date().isoformat(),
                last=datetime.fromtimestamp(int(mt[-1]), timezone.utc).date().isoformat(), list=trades)


if __name__ == '__main__':
    out = {}; us5 = None
    for s in ('US500', 'USTEC', 'US30', 'XAUUSD', 'USDJPY', 'ETHUSD', 'DE30', 'UK100'):
        m = np.load(B / BARS[s] / f'bars/{s}_m1.npy', mmap_mode='r'); rate = swap_rate(s, m) if s not in ('DE30', 'UK100') else us5
        if s == 'US500': us5 = rate
        out[s] = run(s, rate); r = out[s]; print(s, {k: r[k] for k in r if k not in ('list', 'years')}, r['years'], flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
